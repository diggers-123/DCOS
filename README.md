# DCOS

My personal operating system. DCOS uses the Linux kernel underneath for hardware
support, and everything you see and touch on top is built and branded as DCOS.

The full step-by-step plan lives in the project's "DCOS build plan" doc.

## Status

**Phase 3: the DCOS desktop.** The live ISO boots (BIOS and UEFI) through the
DCOS boot menu straight into the DCOS desktop: overlapping windows with
Windows 10 style snapping, a bottom taskbar with a Start button, and
notifications, a lock screen and a terminal, all in DCOS colours.

### Desktop shortcuts

| Keys | Does |
| --- | --- |
| Super, or the DCOS button | Start menu (type to search apps) |
| Super + Enter | Terminal |
| Super + Left / Right | Snap window to left / right half |
| Super + Up / Down | Maximise / restore |
| Alt + Tab | Switch windows |
| Alt + F4 | Close window |
| Super + L | Lock |
| Super + X | Power menu |
| Print Screen | Screenshot to ~/Pictures |

The desktop is built from labwc (windows), Waybar (taskbar), fuzzel (Start menu),
mako (notifications), swaylock (lock screen) and foot (terminal). DCOS's settings for
all of them live in `profile/airootfs/usr/share/dcos/config/`; anything you put in
`~/.config/<app>/` overrides them. Keyboard layout defaults to UK (`gb`) in
`config/labwc/environment`.

## Look

Dark, flat and solid, with a hint of Windows 10: straight lines, angled cuts,
very slightly softened cuts, and every corner just barely rounded. No gradients or glass.

| Colour | Hex | Used for |
| --- | --- | --- |
| Night | `#181A2F` | Backgrounds, console background |
| Navy | `#242E49` | Panels |
| Slate | `#37415C` | Borders, muted shapes |
| Crimson | `#B4182D` | Accent, selection |
| Wine | `#54162B` | Deep accent |
| Text | `#E6E8F0` | Text on dark |

Every logo, the boot splash and the wallpapers are drawn by `scripts/make-branding.py`
(needs Pillow) into `branding/`. Change a colour or shape there and re-run it.

## Try it in a virtual machine

1. Open the repo's **Releases** page and download `dcos.iso` from the newest build.
2. Install a free VM app: [VirtualBox](https://www.virtualbox.org/) on Windows/Linux/Intel Mac,
   or [UTM](https://mac.getutm.app/) on an Apple Silicon Mac (choose *Emulate*, x86_64).
3. Make a new VM: type *Linux / Arch Linux (64-bit)*, 2 GB memory or more, no hard disk needed yet.
   Attach `dcos.iso` as the optical drive and start it.
4. Pick **DCOS live** in the boot menu (or wait a few seconds). You land on the DCOS desktop.
   In VirtualBox, set Display > Graphics Controller to **VMSVGA** for smooth graphics.

Nothing is installed to any disk in this phase.

## How it's built

| Path | What it is |
| --- | --- |
| `profile/dcos.conf` | Name, version, codename, hostname |
| `profile/airootfs/` | Files copied into the DCOS system (banner, login text, OS identity, `dcos-info`) |
| `profile/packages.txt` | Extra packages DCOS adds |
| `profile/syslinux/archiso_head.cfg` | Boot menu layout and colours |
| `branding/` | Logos, boot splash, wallpapers (generated) |
| `scripts/build-iso.sh` | Takes Arch's official live profile, applies DCOS on top, runs `mkarchiso` |
| `scripts/boot-test.sh` | Boots the ISO in QEMU with no screen and checks it reaches the DCOS login |
| `.github/workflows/build-iso.yml` | On every push: build, boot-test (BIOS + UEFI), publish the ISO as a pre-release |

Build locally on an Arch machine (needs root and ~10 GB free):

```sh
sudo ./scripts/build-iso.sh        # writes out/dcos.iso
./scripts/boot-test.sh out/dcos.iso
```
