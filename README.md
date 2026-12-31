# Fantom-XR Extended Edition 3.00

**[Open the browser update builder](https://richb93.github.io/Fantom-XR-Update-Builder/)**

Select your original Roland Fantom-XR 2.02 `fanx2.bin` and download the verified `fanx.bin`. Everything runs locally. No Python installation, firmware upload or separate patch download is needed. This repository includes the r2 builder and patch only. Supply your own stock update.

**Unofficial firmware for the XR rack only.** Back up your data before installing. The r2 output was successfully installed on a physical Fantom-XR using the CF card method. Flashing custom firmware can leave your instrument unusable. A matching hash verifies the file contents only.

Copy the verified file to `ROLAND\LINE\fanx.bin` on your CF card and power on the Fantom-XR with the card inserted. Do not interrupt power during installation.

## Python builder

Use Python 3.9 or newer with the standard library. This version also supports custom edits and alternative patches.

Keep the repository layout and open a terminal in the folder containing the script. You need these files.

- `build_xr_update.py`
- `v300.patch`
- `docs/patches.json` in the `docs` subfolder
- `fanx2.bin` from your original XR 2.02 download

Run the following command.

```sh
python3 ./build_xr_update.py
```

With one visible `.patch` file the builder uses it automatically. With several, enter the number beside the one you want or type `q` to cancel. With none it stops. File discovery ignores case and hidden dot files. The tool searches the working folder first. If it finds no `fanx2.bin` there, it looks beside the script. The selected patch and the new `fanx.bin` are in the same folder as the discovered input. The `--auto` flag has the same behaviour.

To specify both inputs, run the following instead.

```sh
python3 ./build_xr_update.py fanx2.bin v300.patch
```

With both input paths specified, the output defaults to `fanx.bin` in the working folder. Use `-o other-name.bin` to select a new path. Existing files are never replaced. On Windows you can substitute `py -3` for `python3`.

## Verify before use

```sh
python3 ./build_xr_update.py fanx2.bin v300.patch --dry-run
python3 ./build_xr_update.py fanx2.bin v300.patch --verify fanx.bin
```

The first command performs a complete build in memory. The second compares an existing output byte for byte with a fresh build. Neither command writes files. The builder checks the source SHA-256, verifies the outer archive and inner program, decompresses the program, applies the selected changes, recompresses and verifies the final expansion. All archive entries outside the program are preserved. Both the KAR header and ENDOFKAR footer are set. The program checksum uses big-endian 16-bit words and the archive checksum uses bytes.

Expected SHA-256 digests with the supplied patch and no local edits follow.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| Original fanx2.bin | 11,705,607 | `a7c684c8de7431155779356be9907b925992d133c798512e2f50b01d063402ef` |
| Supplied v300.patch | 109,071 | `fd427e36034cd8c61d97076b5138d676bbe525438450de43d3bcdf21683a3642` |
| New fanx.bin | 11,705,607 | `80ea91b8b147e0f1573f86f48480ef2719067e5a98233272fe41a0cdc9bcd13f` |
| Packed M78 FANX.PRG inside the new archive | 4,521,984 | `b15ed048e142af30b5e47f01ec582aac6e1ffa7db58a8732ef8a6bc323dc3a19` |

The program checksum is `C3C7` and the archive checksum is `6909`. The application reports 3.00. The original `FANXR v202b018` program trailer and date are retained for an exact M78 match. Only use patches from a trusted source. The built-in digests check consistency and do not authenticate the publisher.

The intended factory-update location is `ROLAND\LINE\fanx.bin`. Keep this workflow separate from the development RAM-boot card. The generated archive contains the original 67 entries. The builder does not add RAM-boot companions, modify the boot ROM or supply a licence. This kit targets the XR only.

## Shared edits for both builders

Edit [docs/patches.json](docs/patches.json) to change both builds. The default `[]` keeps the original 3.00 output. Each row contains an offset in the decompressed application after the base patch, the expected bytes and their replacement. This example illustrates the syntax only.

```json
[
  ["0x1234AA", "0000", "0001"],
  ["0x1234AC", "2020", "1234"]
]
```

Use quoted hexadecimal offsets and equal-length byte strings. JSON does not allow comments or a trailing comma. Every expected value must match the same unedited base. Overlaps and edits that exceed the available compressed space stop the build. Both builders verify the base release before repacking edits and checking the result. Published output hashes above apply with empty edit lists.

Committed edits are public. After Pages deploys, reload the site and choose the original update again. For Python, pull the latest repository or download a fresh copy. The script always reads the list beside it under `docs/` and applies it to the selected patch, including alternative patches. Neither builder silently skips a missing list. Patch creation with `--make-patch` uses the supplied target directly.

## Optional local edits

Leave `PATCHES = []` empty for the supplied release. To customise the result, edit the list near the top of the script. The commented examples use illustrative values only.

```python
PATCHES = [
    (0x1234AA, "0000", "0001"),
    (0x1234AC, "2020", "1234"),
    (0x1234AE, "5849303A", "AB584AC2"),
]
```

Offsets are zero-based **inside the 9,400,692-byte decompressed application after the selected patch**. Do not add the archive offset, PRG header or load address. Each tuple specifies an offset, the bytes expected at that location and an equal number of replacement bytes. Spaces within the hexadecimal strings are accepted.

Alternatively, provide a UTF-8 JSON array with `--extra edits.json`. Use arrays in place of tuples and quote hex offsets, for example `[["0x1234AA", "0000", "0001"]]`. The tool validates both lists together against the same image. Overlaps, missing bytes, wrong expected values, invalid hex, size changes and out-of-range offsets stop the build. An edit that will not fit in the original compressed envelope also stops the build. Keep the same edits for subsequent verification. A customised build has its own hashes.

## Making patches for later builds

The builder stays the same for future patches based on this exact XR 2.02 source. With an empty PATCHES list, a maintainer can generate a new delta from a local target application.

```sh
python3 ./build_xr_update.py fanx2.bin --make-patch ROLAND/FANX.PRG -o next.patch
python3 ./build_xr_update.py fanx2.bin next.patch --dry-run
```

A packed target must reproduce exactly using the original envelope and compatible LZ98L016 matches. A flat, uncompressed application of the original length is also accepted. In that case the builder chooses a new packing based on the original program. Keep the original and target files private when distributing a patch.

The data-only XRDELTA1 format stores a compressed XOR difference between the original and target applications, offsets for compression choices and integrity digests. No Python instructions are loaded from the patch. This version changes 107,952 expanded bytes and preserves 64 otherwise redundant literal choices from previous builds.

The optional integration test uses private temporary copies of the inputs and removes its outputs on completion.

```sh
python3 -B test_xr_update.py /path/to/original/fanx2.bin
```

## Web development

The static site lives in `docs/`. Publish from the main branch's /docs folder in GitHub Pages. The page uses Web Crypto and DecompressionStream. It checks the exact source and patch before decoding, then verifies the expanded application, packed program and complete output. The base patch is embedded in a local script. The page requests only the shared JSON list from the same site when building. No firmware bytes are sent. Run `python3 embed.py` to regenerate it. New releases also require updating the pinned hashes in `docs/builder.js`.

Compare the browser algorithm against a fresh Python build with Node.js 22 or newer from the repository root.

```sh
python3 build_xr_update.py /path/to/fanx2.bin v300.patch -o reference.bin
node test_web.mjs /path/to/fanx2.bin reference.bin
```
