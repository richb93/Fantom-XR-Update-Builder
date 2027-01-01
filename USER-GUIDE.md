# Fantom-XR Extended Edition v3.00 user guide

[Installation and backups](README.md#how-to-install) · [USB MIDI](#usb-midi) · [User banks](#user-banks) · [MIDI bank selection](#selecting-user-patches-via-midi) · [Virtual SRX](#virtual-srx) · [SysEx](#active-sysex-dumps) · [Sampling](#ping-pong-loops) · [CF cards](#compactflash-cards)

After installation, check **System Version Info** for **3.00**. Before experimenting, save any edits you want to keep. Keep a backup of your internal USER data and card files on a computer.

## USB MIDI

1. Disconnect the USB cable after safely ejecting any mounted XR storage.
2. In the XR's system USB settings, select **MIDI** for **USB Mode** and **GENERIC** for **USB Driver**.
3. Save your system settings, then reconnect the XR. If the host still lists the old device, restart the XR before reconnecting.
4. Select the XR's MIDI input and output in your music software. Send a note on the receive channel of the selected part.

**ROLAND** selects the proprietary driver path. For file transfers, switch to storage mode or use a card reader. USB MIDI carries MIDI messages, including SysEx. Use the XR's audio outputs to hear the instrument.

## User banks

The eight banks, **USR1** through **USR8**, each hold 256 patches, 64 performances and 32 rhythm sets.

1. Find **Ext. User Bank** in the system settings. Choose **INTERNAL** for USER storage or **EXTERNAL** for the CF card. **OFF** disables the expanded banks.
2. Open **User Banks** from the menu. Check the storage location at the top before making changes.
3. Select a bank and press **ENTER** for information. Check the exact file path and status. Press **EXIT** to return to the list.
4. To start a new bank, use **Initialise blank** on an empty bank. Select the corresponding USR bank when choosing or writing a sound. Check both the bank and the destination number before confirming a write.

Changing storage selects a different set of files. Back up both locations before moving data. Numbered bank files live under `ROLAND/SND`, for example `CARD:\ROLAND\SND\USR2.SVD`. If the manager says **Uses internal USER**, preserve the original `FANS.SVD` too.

**Delete bank file** removes the selected file. If you see **CHECK FILES** or **RECOVERY**, copy the entire SND folder to a computer, including any `.BAK` and `.TMP` files, before trying to initialise or delete anything.

### Selecting user patches via MIDI

With **Ext. User Bank** set to **INTERNAL** or **EXTERNAL**, send these three messages in order on the patch receive channel. All values are decimal.

1. Send **CC0** (Bank Select MSB) with value **87**.
2. Send **CC32** (Bank Select LSB) using the column for your patch number.
3. Send **Program Change** from **0 to 127** within that half of the bank. If your sequencer numbers programs from 1 to 128, use 1 to 128 instead.

| Bank | CC32 for patches 001–128 | CC32 for patches 129–256 |
| --- | ---: | ---: |
| USR1 | 0 | 1 |
| USR2 | 2 | 3 |
| USR3 | 4 | 5 |
| USR4 | 6 | 7 |
| USR5 | 8 | 9 |
| USR6 | 10 | 11 |
| USR7 | 12 | 13 |
| USR8 | 14 | 15 |

For example, to select **USR5 130**, send CC0 = 87, CC32 = 9, then Program Change = 1 (program 2 in a sequencer that starts at 1). The original USER bank values 0 and 1 select USR1.

#### Test all eight banks

[Download Fantom-XR-USR1-8.mid](https://github.com/richb93/Fantom-XR-Extended-Edition/raw/refs/heads/main/Fantom-XR-USR1-8.mid) (about 1 minute 37 seconds at 120 BPM).

1. Save any edits you want to keep. Select **Patch** mode, set the patch receive channel to **1** and enable reception of Bank Select and Program Change.
2. Play the file through the XR from the beginning. Make sure your player passes bank and program changes through to the XR.
3. Watch for **001 → 128 → 129 → 256** in each bank, starting with **USR1** and ending on **USR8 256**. Each selection lasts about three seconds. The file plays middle C after each change.

The test checks the first and last patch in both halves of every bank. It sends Program Change 0 and 127 for each CC32 value from 0 to 15. Check the bank and number even if several patches sound alike. The file sends no SysEx or write commands.

## Virtual SRX

### Load a board

1. Create `ROLAND/SRX` on your CF card. Put your unscrambled 32 MB board images directly in that folder with the `.SRX` extension, for example `ROLAND/SRX/SRX-09.SRX`.
2. Insert the card with the XR powered off. Power up and select an internal sound.
3. Open **Virtual SRX** from the menu. Recognised boards appear in board-number order. The browser lists up to 32 entries.
4. Select a board and check the memory requirement. Choose an unused slot from **XP-A** through **XP-F**, then confirm the load. Leave the card inserted until loading finishes.
5. In Patch mode, select the corresponding XP bank. For example, if you load SRX-09 into slot A, select **XP-A** to browse its sounds.

### Memory requirements

These are the M102 display values for each board. The XR expands the compressed audio into sample RAM, so a 32 MB file needs more than 32 MB of free RAM. Check the amount shown on your instrument before confirming.

| Board | RAM | Board | RAM |
| --- | ---: | --- | ---: |
| SRX-01 | 65 MB | SRX-07 | 78 MB |
| SRX-02 | 62 MB | SRX-08 | 70 MB |
| SRX-03 | 69 MB | SRX-09 | 65 MB |
| SRX-04 | 83 MB | SRX-10 | 78 MB |
| SRX-05 | 69 MB | SRX-11 | 61 MB |
| SRX-06 | 67 MB | SRX-12 | 62 MB |

### Find or unload a board

- **Loaded in XP-A** means the board is already available there. The same board cannot be loaded twice.
- To unload, switch any patches or performance parts using the board to internal sounds. Release held notes and sustain, then wait for silence. Select the occupied virtual slot and use **ENTER Unload**. Confirm the board and slot before proceeding.
- **Voices active** means you need to wait for playback to finish. **In use** means a sound or part still references the board. A physical board cannot be unloaded from this menu.
- If only **Info** appears, check the file size and format. Renaming a scrambled dump does not convert it.

## Active SysEx dumps

A dump captures the active edit buffer, including unsaved changes. It is useful for sharing a sound or saving a work in progress. Keep separate backups of samples, expansion data, banks and system settings.

1. Select the sound or performance. Set your computer to capture raw SysEx from a single XR MIDI input. Disable MIDI echo back to the XR and pause editor polling.
2. Open **MENU → Utility**. The command immediately above Factory Reset changes with the current selection.

   | Selection | Command |
   | --- | --- |
   | Patch | Dump Active Patch |
   | Rhythm set in Patch mode | Dump Active Rhythm |
   | Performance | Dump Active Perf. |

3. Start capture, press **ENTER** on the dump command and confirm with **ENTER**. Leave the selection unchanged until **Dump complete**. Save the capture as a `.syx` file.
4. To restore, save any current edits first. Select the matching mode, enable **Receive Exclusive** and match the XR's Device ID to the capture. For a patch or rhythm set use the primary Patch mode part. Play the file back with normal Roland packet spacing.
5. Check the restored sound in the temporary buffer. Use **Write** if you want to keep it after changing sounds.

A performance stores part assignments, mix, effects and controller settings. Capture edited patches and rhythm sets separately. GM patches and GM rhythm sets cannot be dumped individually, but a performance can include GM part assignments.

## Ping-pong loops

Open **Sample Edit**, select **PING-PONG** as the loop mode and set **Start**, **Loop Start** and **End**. Tap **OUTPUT** to audition at low volume. The intro plays once, then playback alternates backwards and forwards between End and Loop Start.

For a clear first test, use a sample with a distinct attack and a long tail. Place Loop Start just after the attack so the attack plays only once. Save the sample when you're happy with the loop.

## CompactFlash cards

Extended Edition supports FAT32 formatting. A 32 GB card has been tested. Formatting erases the card, so copy its contents to a computer first. If the card already works, you can leave it as it is.

Before formatting, disconnect USB storage and wait for all card activity to finish. Choose the card format command on the XR, verify the target, and keep power on until it finishes. Check the free space in **Memory Info** before copying your files back.

| Location on the card | Purpose |
| --- | --- |
| `ROLAND/LINE/fanx.bin` | Installation file generated by the patcher |
| `ROLAND/SND/` | External user bank files |
| `ROLAND/SRX/` | Virtual SRX images |

[Report a problem](https://github.com/richb93/Fantom-XR-Extended-Edition/issues) · [Back to the README](README.md)
