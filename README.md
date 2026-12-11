# DCOS

My personal operating system. DCOS uses the Linux kernel underneath for hardware
support, and everything you see and touch on top is built and branded as DCOS.

The full step-by-step plan lives in the project's "DCOS build plan" doc.

## Status

**Phase 1: first bootable image.** The ISO boots (BIOS and UEFI) to a DCOS
terminal with the DCOS name, banner and boot menu.

## Try it in a virtual machine

1. Open the repo's **Releases** page and download `dcos.iso` from the newest build.
2. Install a free VM app: [VirtualBox](https://www.virtualbox.org/) on Windows/Linux/Intel Mac,
   or [UTM](https://mac.getutm.app/) on an Apple Silicon Mac (choose *Emulate*, x86_64).
3. Make a new VM: type *Linux / Arch Linux (64-bit)*, 2 GB memory or more, no hard disk needed yet.
   Attach `dcos.iso` as the optical drive and start it.
4. Pick **DCOS live** in the boot menu (or wait a few seconds). You land at the DCOS terminal.
   Try `dcos-info` or `fastfetch`.

Nothing is installed to any disk in this phase.

## How it's built

| Path | What it is |
| --- | --- |
| `profile/dcos.conf` | Name, version, codename, hostname |
| `profile/airootfs/` | Files copied into the DCOS system (banner, login text, OS identity, `dcos-info`) |
| `profile/packages.txt` | Extra packages DCOS adds |
| `scripts/build-iso.sh` | Takes Arch's official live profile, applies DCOS on top, runs `mkarchiso` |
| `scripts/boot-test.sh` | Boots the ISO in QEMU with no screen and checks it reaches the DCOS login |
| `.github/workflows/build-iso.yml` | On every push: build, boot-test (BIOS + UEFI), publish the ISO as a pre-release |

Build locally on an Arch machine (needs root and ~10 GB free):

```sh
sudo ./scripts/build-iso.sh        # writes out/dcos.iso
./scripts/boot-test.sh out/dcos.iso
```
