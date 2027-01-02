# Fantom-XR Extended Edition, v3.00

This is a custom OS update I've been working on for the Roland Fantom-XR. It adds new ways to connect the XR, organise your sounds and use sample RAM, and fixes some issues I've run into with the original OS.

[Open the web patcher](https://richb93.github.io/Fantom-XR-Extended-Edition/) · [Read the user guide](USER-GUIDE.md) · [Report a problem](https://github.com/richb93/Fantom-XR-Extended-Edition/issues)

**Updated v3.00 (M102)** fixes the Patch Play bank display when selecting extended user patches over MIDI. If you built v3.00 before this fix, use the original Roland v2.02 file to generate a fresh update. The version screen still shows 3.00.

## Features

- **Class-compliant USB MIDI** – Connect to a compatible USB MIDI host without installing proprietary Roland drivers.
- **8× user bank capacity** – Store up to 2,048 patches, 512 performances and 256 rhythm sets across eight user banks, using internal storage or a CompactFlash (CF) card. [MIDI bank selection table](USER-GUIDE.md#selecting-user-patches-via-midi) · [Download the 32-step MIDI test](https://github.com/richb93/Fantom-XR-Extended-Edition/raw/refs/heads/main/Fantom-XR-USR1-8.mid)
- **User Bank Manager** – Check bank files and manage your banks directly on the XR.
- **Active SysEx dump** – Capture the current patch, performance or rhythm set, including unsaved edits. Play the SysEx back into the XR to restore it.
- **Ping-pong sampling** – Play a sample forwards and backwards between its loop points.
- **Virtual SRX** – Load your own unscrambled SRX board dumps into sample RAM and use them like physical boards. Up to six virtual boards can be active, subject to available slots and RAM.
- **Large CF card support** – Format large cards as FAT32 and avoid the original OS's problems with larger capacities. I've tested cards up to 32 GB.

## How to install

> [!CAUTION]
> **Before doing anything else, back up all your Fantom-XR user data.** Keep a separate copy of any files on your CF card.

> [!IMPORTANT]
> This update is for the **Fantom-XR rack module only**. Do not use it on a Fantom-X6, X7 or X8 keyboard.

1. Download [Roland's official Fantom-XR System Update v2.02](https://www.roland.com/uk/support/by_product/fantom-xr/updates_drivers/ce57faa8-5536-4c48-bf2b-a2c9538bbce3/).
2. Extract the ZIP and locate the original `fanx2.bin`.
3. Open the [Extended Edition web patcher](https://richb93.github.io/Fantom-XR-Extended-Edition/) and select `fanx2.bin`.
4. Choose **Download patched fanx.bin**. Follow the on-screen instructions to copy it to `ROLAND\LINE\fanx.bin` on your CF card and start the update. Keep the power on and the card inserted until the update finishes.

**Already booting from CF?** Choose **Download FANX.PRG** to get just the packed program. With [Fantom-XR Bootloader v1.0](https://github.com/richb93/Fantom-XR-Bootloader), back up any existing file, copy the program to `ROLAND\OS\FANX.PRG` and choose **Boot OS from card**. This file alone does not make a card bootable. Use `fanx.bin` for internal installation.

The patcher runs entirely in your browser. Your firmware stays on your computer. The repository contains the patch and tools only.

## Other notes

**Memory configurations.** I've tested this OS on a Fantom-XR with a 512 MB DIMM installed. I expect other configurations to work, but I haven't tested them.

**Virtual SRX memory.** An SRX board holds 32 MB of ROM. Because of how the XR addresses DPCM-compressed samples, Virtual SRX decompresses them as it loads the board. The XR shows the required RAM before loading. The [board-by-board guide](USER-GUIDE.md#virtual-srx) lists the current figures, which range from 61 to 83 MB. You need your own unscrambled dumps. No SRX ROMs are included.

**Installation testing.** The program inside this update matches the M102 program tested from CF byte for byte. Installation of this particular build through `ROLAND\LINE` still needs hardware confirmation.

## Disclaimer

> [!WARNING]
> **USE OF THIS PROJECT IS ENTIRELY AT YOUR OWN RISK. I AM NOT RESPONSIBLE FOR ANY DAMAGE, DATA LOSS OR FAULTS TO YOUR DEVICE THAT MAY BE CAUSED BY THIS UPDATE.**

This is an independent project. Roland is not affiliated with it and has not endorsed it.

## Testing and feedback

I tested all 32 selections in the MIDI file on a Fantom-XR running M102 from CF. It selected patches 001, 128, 129 and 256 in each bank from USR1 to USR8. The [MIDI test instructions](USER-GUIDE.md#selecting-user-patches-via-midi) explain what to look for on the display.

If you encounter a problem, please [open an issue](https://github.com/richb93/Fantom-XR-Extended-Edition/issues). Please include your installed RAM, CF card capacity, physical or virtual expansion boards, and the steps needed to reproduce the problem. Tell me what you expected and what happened instead.

## FAQ

### How do I restore the original v2.02 OS?

Restoring v2.02 is possible, but it requires a specially prepared update file. If you'd like to go back, please [get in touch](https://github.com/richb93/Fantom-XR-Extended-Edition/issues). Renaming the stock file won't prepare it for rollback.

### Do I need Python?

No. The web patcher handles everything locally. If you'd prefer to work from a terminal, the Python builder is included below.

### Do I need physical SRX boards to use Virtual SRX?

No. Virtual SRX uses your sample RAM. Each installed physical board occupies a slot that would otherwise be available to Virtual SRX.

---

<details>
<summary><strong>Technical documentation · Python builder, verification and development</strong></summary>

## Python builder

Use Python 3.9 or newer with the standard library.

Keep the repository layout and open a terminal in the folder containing the script. You need these files.

- `build_xr_update.py`
- `v300.patch`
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

### Export FANX.PRG only

Run `python3 build_xr_update.py --prg-only` for automatic discovery, or specify both input files.

```sh
python3 build_xr_update.py fanx2.bin v300.patch --prg-only
python3 build_xr_update.py fanx2.bin v300.patch --prg-only --verify FANX.PRG
```

The builder verifies the complete update in memory and writes only the packed `FANX.PRG`. Use `-o` to choose another output path. The verification command writes nothing.

## Verify before use

```sh
python3 ./build_xr_update.py fanx2.bin v300.patch --dry-run
python3 ./build_xr_update.py fanx2.bin v300.patch --verify fanx.bin
```

The first command performs a complete build in memory. The second compares an existing output byte for byte with a fresh build. Neither command writes files. The builder checks the source SHA-256, verifies the outer archive and inner program, decompresses the program, applies the selected changes, recompresses and verifies the final expansion. All archive entries outside the program are preserved. Both the KAR header and ENDOFKAR footer are set. The program checksum uses big-endian 16-bit words and the archive checksum uses bytes.

Expected SHA-256 digests with the supplied patch follow.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| Original fanx2.bin | 11,705,607 | `a7c684c8de7431155779356be9907b925992d133c798512e2f50b01d063402ef` |
| Supplied v300.patch | 113,844 | `a2b7e9fa7ab95f366e64929f3d1fcfc1b80ef53d40f231c164e9764c75c64db3` |
| New fanx.bin | 11,705,607 | `60253975e8a2337bd24d7e4a6e564876d3e599339593c31105dfd7483c648cf7` |
| Packed M102 FANX.PRG inside the new archive | 4,521,984 | `bcff328b46fa13c93b46191feef536bb42350bb9f603f720988c38bedb43a546` |

The program checksum is `250A` and the archive checksum is `C455`. The application reports 3.00. The original `FANXR v202b018` program trailer and date are retained for an exact M102 match. Only use patches from a trusted source. The built-in digests check consistency and do not authenticate the publisher.

The intended factory-update location is `ROLAND\LINE\fanx.bin`. Keep this workflow separate from the development RAM-boot card. The generated archive contains the original 67 entries. The builder does not add RAM-boot companions, modify the boot ROM or supply a licence. This kit targets the XR only.

## Making patches for later builds

The builder stays the same for future patches based on this exact XR 2.02 source. A maintainer can generate a new delta from a local target application.

```sh
python3 ./build_xr_update.py fanx2.bin --make-patch ROLAND/FANX.PRG -o next.patch
python3 ./build_xr_update.py fanx2.bin next.patch --dry-run
```

A packed target must reproduce exactly using the original envelope and compatible LZ98L016 matches. A flat, uncompressed application of the original length is also accepted. In that case the builder chooses a new packing based on the original program. Keep the original and target files private when distributing a patch.

The data-only XRDELTA1 format stores a compressed XOR difference between the original and target applications, offsets for compression choices and integrity digests. No Python instructions are loaded from the patch.

The optional integration test uses private temporary copies of the inputs and removes its outputs on completion.

```sh
python3 -B test_xr_update.py /path/to/original/fanx2.bin
```

## Web development

The static site lives in `docs/`. Publish from the main branch's /docs folder in GitHub Pages. The page uses Web Crypto and DecompressionStream. It checks the exact source and patch before decoding, then verifies the expanded application, packed program and complete output. The release delta is embedded in the site. The browser requires no network requests after the page loads. To publish a new delta, replace `v300.patch`, run `python3 embed.py`, update the pinned hashes in `docs/builder.js` and `test_xr_update.py`, and refresh the script version parameters in `docs/index.html`.

Compare the browser algorithm against a fresh Python build with Node.js 22 or newer from the repository root.

```sh
python3 build_xr_update.py /path/to/fanx2.bin v300.patch -o reference.bin
node test_web.mjs /path/to/fanx2.bin reference.bin
```

</details>
