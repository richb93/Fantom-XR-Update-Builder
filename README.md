# Fantom-XR Extended Edition 3.00

**[Open the browser update builder](https://richb93.github.io/Fantom-XR-Update-Builder/)**

Select your original Roland Fantom-XR 2.02 `fanx2.bin` and download the verified `fanx.bin`. Everything runs locally. No Python installation, firmware upload or separate patch download is needed. The 3.00 (M99) delta includes all changes in one file. Supply your own stock update.

**Unofficial firmware for the XR rack only.** Back up your data before installing. The embedded program matches the CF-tested M99 program byte for byte. Installation of this M99 update through `ROLAND\LINE` has not yet been verified on hardware. Flashing custom firmware can leave your instrument unusable. A matching hash verifies the file contents only.

Copy the verified file to `ROLAND\LINE\fanx.bin` on your CF card and power on the Fantom-XR with the card inserted. Do not interrupt power during installation.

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
| Supplied v300.patch | 113,796 | `354aa6aa40bf94880c3ce455eb9c4c80b77e9e3585d7e8b530e394a2562a0833` |
| New fanx.bin | 11,705,607 | `704776d2ecc6717bf368ae749cc155845bbbfcc618f325a9c17ed69b708af264` |
| Packed M99 FANX.PRG inside the new archive | 4,521,984 | `57bae44045ccfce030326d73813550d34a375736c992ae6b4f71da91f006040b` |

The program checksum is `591B` and the archive checksum is `6642`. The application reports 3.00. The original `FANXR v202b018` program trailer and date are retained for an exact M99 match. Only use patches from a trusted source. The built-in digests check consistency and do not authenticate the publisher.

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
