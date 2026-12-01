# Samsung Odyssey G3 (27") — "always manual" input firmware patch

A 5-byte patch for the Samsung Odyssey G3 27" (S27AG32 / LS27AG32x) firmware that stops the
monitor from switching inputs on its own.

## The problem

Even with **System → Source Detection** set to **Manual**, the stock firmware still:

- jumps to another input (e.g. HDMI) when the current one (e.g. DisplayPort) briefly loses signal,
  which happens every time the PC on that input reboots;
- when there is no signal, cycles between DisplayPort and HDMI every ~3 seconds, several times,
  before showing *Check Signal Cable*.

## What the patch does

The monitor never changes input by itself. It stays on the input you selected and waits for a
signal there.

- Switching inputs from the **on-screen menu** (Source) works normally.
- Switching inputs over **DDC/CI** (e.g. `ddcutil setvcp 60 0x0f`) works normally.
- The **Source Detection** menu option no longer has any effect (it behaves as *Manual* in both settings).
- Not changed: after ~1 minute with no signal the monitor still shows *Check Signal Cable* and goes
  to standby, and it wakes up when the signal returns on the selected input.

## Compatibility

| | |
|---|---|
| Monitor | Samsung Odyssey G3 27" — **S27AG32** / LS27AG32x (G32A series) |
| Base firmware | `MJE-G3227AGLA-1003.0` (Samsung, November 2023) |
| Patched firmware | `MJE-G3227AGLA-1007.0` |

**Use it only on the 27" S27AG32.** The 24" (S24AG32) and 32" (S32AG32) use different firmware
files, and this patch will not apply to them (the script refuses any other input file).

To check your model and current firmware: **Menu → Support → Information**.

> [!WARNING]
> Flashing modified firmware is at your own risk. It can void your warranty and may leave the monitor
> unusable. The patch was tested on one monitor (LS27AG32x, made in 2021) and works as described
> above, but there are no guarantees. Do not turn the monitor off or remove the USB stick while it updates.

## Getting the firmware file

### Option A: build it yourself (recommended)

1. Download Samsung's official firmware `S27AG32.zip` (0.42 MB, "Firmware File (S27AG32 Firm ware)")
   from your region's Samsung support page for the monitor, under *Manuals & Downloads*.
   For example: [samsung.com/tr/support/model/LS27AG32ANUXUF](https://www.samsung.com/tr/support/model/LS27AG32ANUXUF).
2. Build the patched file (Python 3.9+, no dependencies):

   ```sh
   python3 patch.py S27AG32.zip
   ```

   The script checks the SHA-256 of Samsung's file, checks the original bytes before changing them,
   and checks the SHA-256 of the result. It writes `MJE-G3227AGLA-1007.0.bin`.

### Option B: download the prebuilt file

Download `MJE-G3227AGLA-1007.0.bin` from [Releases](../../releases) and check its hash:

```sh
sha256sum MJE-G3227AGLA-1007.0.bin
# 8c6c5b7733fee4b61b12f6a622ae999b1c646f0f253a13be30d048d275f44261
```

## Installing

These steps follow Samsung's official USB update procedure for the G32A series.

1. Format a USB stick as **FAT32**.
2. Copy `MJE-G3227AGLA-1007.0.bin` to the **root** of the stick. Keep it as the only `.bin` file on
   the stick and do not rename it.
3. Plug the stick into the **SERVICE** USB port on the back of the monitor.
4. With the screen on, press the joystick, open the menu, and go to **System → Software Update**.
5. Confirm the update. It takes a few minutes. Do not turn off the monitor or remove the stick.
   When the update finishes, the monitor turns itself off and on.
6. Unplug the monitor's power cable, plug it back in, and turn it on.
7. Check **Menu → Support → Information**: the version should be `MJE-G3227AGLA-1007.0`.

If the monitor shows *Check and try again*, it did not find a valid file. Check that the stick is in
the SERVICE port, is formatted as FAT32, and has the `.bin` file in its root.

## Reverting to stock

The updater may refuse a version number lower than the installed one, so going back uses Samsung's
original code with a higher version number (`1008.0`):

```sh
python3 patch.py S27AG32.zip --revert
# writes MJE-G3227AGLA-1008.0.bin
# sha256 2fe54815a16aaf2c2b559c351c4e07a30857dc706b8abef8f3bafd426966a58d
```

Install it the same way. Apart from the version string, it is byte-for-byte Samsung's firmware.

## Technical details

The firmware runs on an 8051-type CPU, split into sixteen 64 KB banks. While there is no signal, a
search routine in bank 0 (at `0:9368`) picks a port to switch to in one of two ways:

- `0:EC96` returns the **other** port, `(current + 1) & 1`. This makes the monitor alternate between
  inputs every ~3 seconds.
- `0:C00F` checks whether the **other** port has a signal and returns it if so. This makes the
  monitor jump to HDMI when the PC on DisplayPort reboots.

The search switches ports only when the returned port differs from the current one. The patch makes
both routines jump straight to their own existing exit code, which returns the current port, so the
search never switches. No new code is added. These two routines are called only by the search
routine (checked for `LCALL`, `LJMP`, `ACALL` and bank-switch stubs). The menu, joystick and DDC/CI
switch inputs through a separate path (`1:E296`) and are not affected.

| File offset | Location | Original | Patched | Instruction |
|---|---|---|---|---|
| `0x0C00F` | bank 0:`C00F` | `90 A0 09` | `02 C0 9A` | `MOV DPTR,#0xA009` → `LJMP 0xC09A` |
| `0x0EC96` | bank 0:`EC96` | `7F 01` | `80 1C` | `MOV R7,#0x01` → `SJMP 0xECB4` |

The version string `MJE-G3227AGLA-1003.0` is also changed to `1007.0` in all 34 places so the
updater accepts the file as a newer version. In total, 39 bytes differ from Samsung's file.

| File | SHA-256 |
|---|---|
| `S27AG32.zip` (Samsung) | `528e2854a528a96ba531af882f64fe0de1368681bafa08e2e18618fd2530bc8b` |
| `MJE-G3227AGLA-1003.0.bin` (Samsung, inside the zip) | `4541c4b018f1f3cb9e3a1e5bd0ef6ddb3f47dd18827a430bd6c78cf2d65e19f5` |
| `MJE-G3227AGLA-1007.0.bin` (patched) | `8c6c5b7733fee4b61b12f6a622ae999b1c646f0f253a13be30d048d275f44261` |
| `MJE-G3227AGLA-1008.0.bin` (revert) | `2fe54815a16aaf2c2b559c351c4e07a30857dc706b8abef8f3bafd426966a58d` |

## Disclaimer

This project is not affiliated with or endorsed by Samsung. "Samsung" and "Odyssey" are trademarks
of Samsung Electronics. The source in this repository contains no Samsung firmware: the patch script
works only on the file you download from Samsung yourself. The prebuilt file in Releases is derived
from Samsung's firmware.
