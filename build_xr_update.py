#!/usr/bin/env python3
"""Build a Fantom-XR KAR update locally from the original 2.02 KA2 archive.

    python3 build_xr_update.py
    python3 build_xr_update.py fanx2.bin v300.patch
    python3 build_xr_update.py fanx2.bin v300.patch --verify fanx.bin

No external modules, network, instrument, or raw card access.
"""

# Shared edits live in docs/patches.json. Use this list for private edits only.
# Each tuple is (zero-based offset, expected hex bytes, replacement hex bytes).
# Same-length, non-overlapping edits only. The sample below is illustrative.
PATCHES = [
    # (0x1234AA, "0000", "0001"),
    # (0x1234AC, "2020", "1234"),
    # (0x1234AE, "5849303A", "AB584AC2"),
]

import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import zlib


INPUT_SHA = "a7c684c8de7431155779356be9907b925992d133c798512e2f50b01d063402ef"
INPUT_SIZE = 11705607
PROGRAM_NAME = b"ROLAND/FANX.PRG"
PROGRAM_SIZE = 0x450000
EXPANDED_SIZE = 9400692
MAGIC = b"XRDELTA1"
# Format, expanded length, forced-literal count, four SHA-256 digests:
# original archive, target expanded application, target PRG, target archive.
HEADER = struct.Struct(">8sII32s32s32s32s")
MAX_HINTS = EXPANDED_SIZE // 3
MAX_PATCH = 32 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).digest()


def uint(data):
    return int.from_bytes(data, "big")


def read_file(path, limit, exact=False):
    require(path.is_file(), f"File not found or not a regular file: {path}")
    size = path.stat().st_size
    require(size == limit if exact else size <= limit,
            f"Unexpected file size for {path}: {size:,} bytes")
    with path.open("rb") as f:
        data = f.read(limit + 1)
    require(len(data) == size, f"File changed while being read: {path}")
    return data


def locate_program(data, kind):
    """Validate archive framing and walk its records without extracting files."""
    require(data[:16] == kind + b" FNTMX Series" and data[-10:-2] == b"ENDOF" + kind,
            "Wrong archive header or end marker")
    require(uint(data[44:48]) == len(data) - 48, "Archive length mismatch")
    require(uint(data[-2:]) == sum(memoryview(data)[:-2]) & 0xffff,
            "Archive checksum mismatch")
    pos, end, found = 48, len(data) - 10, None
    while pos < end:
        entry = data[pos:pos+272]
        require(pos + 272 <= end and entry[:12] in (b"SUBHEAD DIR ", b"SUBHEAD FILE"),
                f"Bad archive record at 0x{pos:X}")
        size = uint(entry[12:16])
        name = entry[16:].split(b"\0", 1)[0]
        pos += 272
        require(pos + size <= end and (entry[:12] == b"SUBHEAD FILE" or size == 0),
                f"Bad length for entry {name!r}")
        if name == PROGRAM_NAME:
            require(found is None and size == PROGRAM_SIZE, "Duplicate or wrong-sized FANX.PRG")
            found = pos
        pos += size
    require(found is not None and pos == end, "Missing FANX.PRG or incomplete archive")
    return found


def program_sum(data):
    """The PRG sums big-endian words. The outer archive sums individual bytes."""
    return sum(n for n, in struct.iter_unpack(">H", memoryview(data)[:-2])) & 0xffff


def expand(prg, matches=None):
    """LZ98L016 with a zero-filled 4096-byte window and overlapping copies."""
    require(len(prg) == PROGRAM_SIZE and prg[:32] == b"Roland FNTMX application program"
            and prg[36:44] == b"LZ98L016" and prg[-16:-10] == b"FANXR ",
            "Unexpected XR program format")
    require(uint(prg[32:36]) == uint(prg[64:68]) == EXPANDED_SIZE,
            "Unexpected expanded program length")
    require(program_sum(prg) == uint(prg[-2:]), "Program checksum mismatch")
    out = bytearray()
    src = memoryview(prg)[68:-16]
    i = 0
    try:
        while len(out) < EXPANDED_SIZE:
            flags = src[i]
            i += 1
            for bit in range(8):
                if flags & (1 << bit):
                    out.append(src[i])
                    i += 1
                else:
                    lo, ctrl = src[i], src[i+1]
                    i += 2
                    if matches is not None:
                        matches[len(out)] = 1
                    dist = (len(out) - 18 - lo - ((ctrl & 0xf0) << 4)) % 4096 or 4096
                    length = (ctrl & 15) + 3
                    if len(out) + length > EXPANDED_SIZE:
                        raise ValueError("LZ match crosses the end of the program")
                    for _ in range(length):
                        out.append(out[-dist] if dist <= len(out) else 0)
                if len(out) == EXPANDED_SIZE:
                    break
    except IndexError as exc:
        raise ValueError("Truncated LZ98L016 stream") from exc
    require(all(x == 255 for x in src[i:]), "Invalid program padding")
    return bytes(out)


def compress(template, raw, force=(), reference=None):
    """Reuse verified template matches only when they still decode correctly.

    Invalid references become literals, including references to changed data
    outside the ranges edited. Historical builds can also split valid matches.
    A patch records only the offsets needed to reproduce those choices.
    """
    require(len(raw) == EXPANDED_SIZE, "Expanded program length changed")
    forced = set(force)
    hints = []
    out = bytearray(template[:68])
    bit = flag = 0

    def emit(literal, token):
        nonlocal flag, bit
        if not bit:
            flag = len(out)
            out.append(0)
            bit = 1
        if literal:
            out[flag] |= bit
            out.append(token)
        else:
            out.extend(token)
        bit = (bit << 1) & 255

    # The template was fully parsed and checked by expand().
    i, pos = 68, 0
    while pos < len(raw):
        flags = template[i]
        i += 1
        for k in range(8):
            if flags & (1 << k):
                emit(True, raw[pos])
                i += 1
                pos += 1
            else:
                lo, ctrl = template[i], template[i+1]
                i += 2
                n = (ctrl & 15) + 3
                distance = (pos - 18 - lo - ((ctrl & 0xf0) << 4)) % 4096 or 4096
                start = pos - distance
                want = raw[pos:pos+n]
                if start < 0:
                    prior = (bytes(-start) + raw[:max(0, start+n)])[:n]
                else:
                    prior = raw[start:start+n]
                keep = prior == want
                if keep and reference is not None and not reference[pos]:
                    hints.append(pos)
                    keep = False
                if keep and pos in forced:
                    forced.remove(pos)
                    keep = False
                if keep:
                    emit(False, (lo, ctrl))
                else:
                    for byte in want:
                        emit(True, byte)
                pos += n
            if pos == len(raw):
                break
    require(not forced, "Invalid compression hints in patch")
    spare = len(template) - 16 - len(out)
    require(spare >= 0, f"Compressed program exceeds its original space by {-spare:,} bytes")
    out.extend(b"\xff" * spare)
    out.extend(template[-16:])
    out[-2:] = program_sum(out).to_bytes(2, "big")
    return bytes(out), hints


def rebuild(stock, offset, prg, expected):
    """Change only the program payload, archive markers and archive sum."""
    original = stock[offset:offset+PROGRAM_SIZE]
    require(prg[:68] == original[:68] and prg[-16:-2] == original[-16:-2],
            "Program header or trailer changed")
    data = bytearray(stock)
    data[offset:offset+PROGRAM_SIZE] = prg
    data[:3] = b"KAR"
    data[-10:-2] = b"ENDOFKAR"
    data[-2:] = (sum(memoryview(data)[:-2]) & 0xffff).to_bytes(2, "big")
    data = bytes(data)
    at = locate_program(data, b"KAR")
    require(at == offset and len(data) == len(stock) and data[3:at] == stock[3:at]
            and data[at+PROGRAM_SIZE:-10] == stock[at+PROGRAM_SIZE:-10],
            "Archive changed outside the permitted ranges")
    require(expand(data[at:at+PROGRAM_SIZE]) == expected,
            "Final verification failed: decompressed program differs")
    return data


def xor_bytes(left, right):
    require(len(left) == len(right), "Delta size mismatch")
    return bytes(x ^ y for x, y in zip(left, right))


def make_patch(source, stock, offset, base, original):
    """Author a data-only patch using a local target PRG or flat application."""
    target = read_file(source, EXPANDED_SIZE)
    starts = None
    if len(target) == PROGRAM_SIZE:
        starts = bytearray(EXPANDED_SIZE)
        raw = expand(target, starts)
    else:
        require(len(target) == EXPANDED_SIZE, "Use a packed XR FANX.PRG or expanded application")
        raw = target
    require(raw != original, "Target is identical to stock")
    prg, hints = compress(base, raw, reference=starts)
    if starts is not None:
        require(prg == target, "This PRG uses a different header, trailer or compression layout. "
                "Supply the expanded application to repack it with the original XR envelope.")
    output = rebuild(stock, offset, prg, raw)
    mask = xor_bytes(original, raw)
    print(f"Changed application bytes: {len(mask)-mask.count(0):,}")
    print(f"Compression hints: {len(hints)}")
    print("Expected fanx.bin SHA-256:", digest(output).hex())
    header = HEADER.pack(MAGIC, len(mask), len(hints), digest(stock),
                         digest(raw), digest(prg), digest(output))
    body = mask + b"".join(struct.pack(">I", i) for i in hints)
    encoded = header + zlib.compress(body, 9)
    return encoded + digest(encoded)


def decode_patch(data, original):
    require(len(data) >= HEADER.size + 32 and data.startswith(MAGIC),
            "Not an XRDELTA1 patch")
    require(digest(data[:-32]) == data[-32:], "Patch is incomplete or damaged")
    _, length, count, src, flat, packed, result = HEADER.unpack_from(data)
    require(src.hex() == INPUT_SHA and length == len(original), "Patch targets another firmware")
    require(count <= MAX_HINTS, "Invalid compression hint count")
    limit = length + count * 4
    decoder = zlib.decompressobj()
    payload = decoder.decompress(data[HEADER.size:-32], limit + 1)
    require(len(payload) == limit and decoder.eof and not decoder.unused_data
            and not decoder.unconsumed_tail, "Invalid or truncated patch payload")
    raw = xor_bytes(original, payload[:length])
    require(digest(raw) == flat, "Patched application SHA-256 mismatch")
    hints = [n for n, in struct.iter_unpack(">I", memoryview(payload)[length:])]
    require(all(n < length for n in hints) and all(a < b for a, b in zip(hints, hints[1:])),
            "Invalid compression offsets")
    return raw, hints, packed, result


def custom_edits(raw, rows):
    """Check all expected bytes against the same post-delta image before editing."""
    changes = []
    for index, row in enumerate(rows, 1):
        label = f"Hex edit {index}"
        require(isinstance(row, (list, tuple)) and len(row) == 3,
                f"{label}: expected (offset, old_hex, new_hex)")
        at, before, after = row
        if isinstance(at, str):
            try:
                at = int(at, 0)
            except ValueError as exc:
                raise ValueError(f"{label}: invalid offset {at!r}") from exc
        require(type(at) is int and 0 <= at < len(raw), f"{label}: offset out of range")
        label += f" at 0x{at:X}"
        try:
            old, new = bytes.fromhex(before), bytes.fromhex(after)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{label}: both values must be hexadecimal byte strings") from exc
        require(old and len(old) == len(new), f"{label}: use nonempty equal-length byte strings")
        end = at + len(old)
        require(end <= len(raw), f"{label}: extends beyond the application")
        changes.append((at, end, label, old, new))
    changes.sort()
    previous = 0
    for at, end, label, old, new in changes:
        require(at >= previous, f"{label}: overlapping edits are not allowed")
        previous = end
        actual = raw[at:end]
        if actual != old:
            raise ValueError(f"{label}: expected {old.hex().upper()}, found {actual.hex().upper()}")
    if not changes:
        return raw
    data = bytearray(raw)
    for at, end, label, old, new in changes:
        data[at:end] = new
        print(f"{label}: {old.hex().upper()} -> {new.hex().upper()}")
    return bytes(data)


def build(stock, offset, base, original, patch, edits):
    raw, hints, packed_hash, final_hash = decode_patch(read_file(patch, MAX_PATCH), original)
    desired = custom_edits(raw, edits)
    prg, _ = compress(base, raw, hints)
    require(digest(prg) == packed_hash, "Recompressed base program SHA-256 mismatch")
    if edits:
        # Check the selected release independently, before layering local edits.
        require(digest(rebuild(stock, offset, prg, raw)) == final_hash,
                "Base release SHA-256 mismatch")
        prg, _ = compress(prg, desired)
    result = rebuild(stock, offset, prg, desired)
    if not edits:
        require(digest(result) == final_hash, "Final release SHA-256 mismatch")
    print("Expanded SHA-256:", digest(desired).hex())
    print("FANX.PRG SHA-256:", digest(prg).hex())
    print(f"Program checksum: {prg[-2:].hex().upper()}   KAR checksum: {result[-2:].hex().upper()}")
    print("KAR SHA-256:", digest(result).hex())
    return result


def discover(folder):
    """Keep all automatic inputs and the default output in one folder."""
    files = sorted((p for p in folder.iterdir() if not p.name.startswith(".") and p.is_file()),
                   key=lambda p: (p.name.casefold(), p.name))
    return ([p for p in files if p.name.casefold() == "fanx2.bin"],
            [p for p in files if p.suffix.casefold() == ".patch"])


def choose_patch(options, folder):
    require(options, f"No .patch files found in {folder}")
    if len(options) == 1:
        print(f"Auto-selected {options[0].name}")
        return options[0]
    print(f"Available patches in {folder}:")
    for i, path in enumerate(options, 1):
        print(f"  {i}. {path.name}")
    while True:
        try:
            answer = input("Choose a patch number, or q to cancel: ").strip()
        except EOFError as exc:
            raise ValueError("No selection. Specify the desired .patch on the command line.") from exc
        if answer.lower() in ("q", "quit"):
            raise KeyboardInterrupt
        if answer.isascii() and answer.isdecimal() and len(answer) < 10:
            number = int(answer)
            if 1 <= number <= len(options):
                return options[number-1]
        print(f"Enter a number from 1 to {len(options)}.")


def save_new(path, data):
    """Verify a local staging file. Never replace an existing output."""
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".xr-", suffix=".tmp",
                                     delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        require(read_file(temp, len(data), exact=True) == data, "Staged file readback failed")
        if os.name == "nt":
            os.rename(temp, path)  # Windows refuses an existing destination.
        else:
            # A hard link publishes the verified file without replacing any
            # existing path. On filesystems without links, reserve a new name
            # exclusively before renaming the already verified file into it.
            try:
                os.link(temp, path)
            except FileExistsError:
                raise
            except OSError:
                with path.open("xb") as reservation:
                    try:
                        os.replace(temp, path)
                    except BaseException:
                        if path.exists() and os.path.samestat(os.fstat(reservation.fileno()), path.stat()):
                            path.unlink()
                        raise
    finally:
        temp.unlink(missing_ok=True)


def parse_args(argv=None):
    ap = argparse.ArgumentParser(
        description="Fantom-XR 2.02 update builder. Omitting both paths selects auto mode.",
        epilog="Only use trusted patches. Verification checks files, not hardware installation.")
    ap.add_argument("firmware", nargs="?", type=Path, help="Original XR 2.02 fanx2.bin")
    ap.add_argument("patch", nargs="?", type=Path, help="XRDELTA1 file such as v300.patch")
    ap.add_argument("--auto", action="store_true", help="Discover the firmware and .patch files")
    ap.add_argument("--extra", type=Path, help="Additional JSON list of [offset, old_hex, new_hex]")
    ap.add_argument("-o", "--output", type=Path, help="New output path. Default: fanx.bin")
    actions = ap.add_mutually_exclusive_group()
    actions.add_argument("--verify", type=Path, metavar="FILE",
                         help="Compare a previously built archive with a fresh rebuild, without writing")
    actions.add_argument("--dry-run", action="store_true",
                         help="Build and verify in memory only")
    actions.add_argument("--make-patch", type=Path, metavar="TARGET",
                         help="Author a new .patch from an existing XR FANX.PRG or expanded application")
    args = ap.parse_args(argv)
    if args.auto and args.firmware is not None:
        ap.error("--auto takes no positional paths")
    if args.output is not None and (args.verify is not None or args.dry_run):
        ap.error("-o cannot be combined with --verify or --dry-run")
    if args.make_patch is not None:
        if not args.firmware or args.patch or args.extra or not args.output:
            ap.error("usage: build_xr_update.py fanx2.bin --make-patch FANX.PRG -o name.patch")
        if args.output.suffix.casefold() != ".patch":
            ap.error("Choose an output ending in .patch")
        if PATCHES:
            ap.error("Clear PATCHES before authoring. The target file must include the desired edits.")
    return args


def main(argv=None):
    args = parse_args(argv)
    source, patch = args.firmware, args.patch
    default = Path("fanx.bin")
    if source is None:
        folder = Path.cwd()
        inputs, options = discover(folder)
        script_folder = Path(__file__).resolve().parent
        if not inputs and folder != script_folder:
            folder = script_folder
            inputs, options = discover(folder)
        require(inputs, "Put the original fanx2.bin and .patch in the working folder or beside this script.")
        require(len(inputs) == 1, "Ambiguous fanx2.bin names. Give explicit file paths.")
        source = inputs[0]
        patch = choose_patch(options, folder)
        default = folder / "fanx.bin"
    elif patch is None and args.make_patch is None:
        patch = choose_patch(discover(source.parent)[1], source.parent)
        default = source.parent / "fanx.bin"

    output = args.output or default
    if not args.dry_run and not args.verify:
        require(not os.path.lexists(output), f"{output} already exists. Use --verify, or -o with a new filename.")
        require(output.parent.is_dir(), f"Output folder does not exist: {output.parent}")
    print(f"Input: {source}")
    stock = read_file(source, INPUT_SIZE, exact=True)
    actual = digest(stock).hex()
    require(actual == INPUT_SHA, "Wrong firmware. Use the original Fantom-XR 2.02 fanx2.bin.\n"
            f"Expected SHA-256 {INPUT_SHA}\nReceived SHA-256 {actual}")
    print("Verified original Fantom-XR 2.02 SHA-256.")
    offset = locate_program(stock, b"KA2")
    base = stock[offset:offset+PROGRAM_SIZE]
    original = expand(base)
    if args.make_patch is not None:
        data = make_patch(args.make_patch, stock, offset, base, original)
        expected = decode_patch(data, original)
        require(digest(compress(base, expected[0], expected[1])[0]) == expected[2],
                "Patch failed its creation check")
        print("Patch SHA-256:", digest(data).hex())
    else:
        print(f"Patch: {patch}", flush=True)
        require(isinstance(PATCHES, (list, tuple)), "PATCHES must be a list of triples")
        shared = Path(__file__).resolve().parent / "docs" / "patches.json"
        edits = json.loads(read_file(shared, 2 * 1024 * 1024).decode("utf-8-sig"))
        require(isinstance(edits, list), "Expected a JSON list in docs/patches.json")
        for i, row in enumerate(edits, 1):
            require(isinstance(row, list) and len(row) == 3,
                    f"Shared edit {i}: expected [offset, old_hex, new_hex]")
            at = row[0]
            if isinstance(at, str):
                require(at[:2].lower() == "0x" and len(at) > 2 and
                        all(c in "0123456789abcdefABCDEF" for c in at[2:]),
                        f"Shared edit {i}: use a hexadecimal offset such as 0x1234")
        edits.extend(PATCHES)
        if args.extra is not None:
            extra = json.loads(read_file(args.extra, 2 * 1024 * 1024).decode("utf-8-sig"))
            require(isinstance(extra, list), "Expected a JSON list of triples in --extra")
            edits.extend(extra)
        data = build(stock, offset, base, original, patch, edits)
        print("Verified archive, both checksums and expanded application.")
    if args.verify:
        require(read_file(args.verify, len(data), exact=True) == data,
                f"{args.verify} does not match the rebuilt archive")
        print(f"Verified {args.verify} byte for byte. No files written.")
    elif args.dry_run:
        print("Dry run complete. No files written.")
    else:
        save_new(output, data)
        require(read_file(output, len(data), exact=True) == data,
                f"Saved file verification failed for {output}")
        print(f"Created {output} ({len(data):,} bytes).")
        if args.make_patch is None:
            print(r"Update built successfully. Copy to ROLAND\LINE\fanx.bin on your CF card "
                  "and power on your Fantom-XR with the card inserted to update.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nCancelled.")
    except (OSError, ValueError, zlib.error, RecursionError) as exc:
        sys.exit(f"Stopped: {exc}")
