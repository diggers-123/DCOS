#!/usr/bin/env bash
# Builds dcos.iso. Run as root on Arch Linux (CI runs it in an archlinux container).
# It starts from archiso's official "releng" profile and layers DCOS on top,
# so we stay in step with upstream Arch while everything visible says DCOS.
set -euo pipefail

repo="$(cd "$(dirname "$0")/.." && pwd)"
work="${WORK_DIR:-/tmp/dcos-work}"
out="${OUT_DIR:-$repo/out}"
build="$work/profile"

# shellcheck source=../profile/dcos.conf
. "$repo/profile/dcos.conf"

pacman -Sy --noconfirm --needed archiso

rm -rf "$work"
mkdir -p "$work" "$out"
cp -r /usr/share/archiso/configs/releng "$build"

# 1. Our files go over the top of releng's.
cp -a "$repo/profile/airootfs/." "$build/airootfs/"
echo "$DCOS_HOSTNAME" > "$build/airootfs/etc/hostname"

# Fill in @DCOS_VERSION@ / @DCOS_CODENAME@ placeholders.
for f in etc/motd etc/issue usr/lib/dcos/os-release; do
  sed -i -e "s/@DCOS_VERSION@/$DCOS_VERSION/g" \
         -e "s/@DCOS_CODENAME@/$DCOS_CODENAME/g" "$build/airootfs/$f"
done

# Extra packages for DCOS, one per line in profile/packages.txt.
if [[ -f "$repo/profile/packages.txt" ]]; then
  grep -vE '^\s*(#|$)' "$repo/profile/packages.txt" >> "$build/packages.x86_64"
  sort -u -o "$build/packages.x86_64" "$build/packages.x86_64"
fi

# Brand assets: wallpapers and logos for later phases, plus the boot menu look.
mkdir -p "$build/airootfs/usr/share/dcos"
cp -r "$repo/branding/logo" "$repo/branding/wallpapers" "$build/airootfs/usr/share/dcos/"
cp "$repo/branding/splash.png" "$build/syslinux/splash.png"
cp "$repo/profile/syslinux/archiso_head.cfg" "$build/syslinux/archiso_head.cfg"

# Text console in DCOS colours, set on the kernel command line so it applies
# from the very first line of boot.
vt_r="" vt_g="" vt_b=""
for hex in "${DCOS_VT_COLORS[@]}"; do
  vt_r+="0x${hex:0:2},"; vt_g+="0x${hex:2:2},"; vt_b+="0x${hex:4:2},"
done
vt_args="vt.default_red=${vt_r%,} vt.default_grn=${vt_g%,} vt.default_blu=${vt_b%,}"

# 2. Image name, label and publisher.
sed -i \
  -e "s/^iso_name=.*/iso_name=\"dcos\"/" \
  -e "s/^iso_label=.*/iso_label=\"DCOS_${DCOS_VERSION//./}\"/" \
  -e "s/^iso_publisher=.*/iso_publisher=\"DCOS <https:\/\/github.com\/diggers-123\/DCOS>\"/" \
  -e "s/^iso_application=.*/iso_application=\"DCOS live\"/" \
  -e "s/^iso_version=.*/iso_version=\"$DCOS_VERSION\"/" \
  "$build/profiledef.sh"
for bin in "$repo"/profile/airootfs/usr/local/bin/dcos-*; do
  echo "file_permissions+=([\"/usr/local/bin/$(basename "$bin")\"]=\"0:0:755\")" >> "$build/profiledef.sh"
done

# 3. Boot menus say DCOS, and also print to the serial port so CI can watch boot.
find "$build/syslinux" "$build/grub" "$build/efiboot" -type f \( -name '*.cfg' -o -name '*.conf' \) -print0 |
  xargs -0 sed -i \
    -e 's/Arch Linux install medium/DCOS live/g' \
    -e 's/Arch Linux/DCOS/g' \
    -e "s/archisolabel=%ARCHISO_LABEL%/& $vt_args console=tty0 console=ttyS0,115200/" \
    -e "s/archisosearchuuid=%ARCHISO_UUID%/& $vt_args console=tty0 console=ttyS0,115200/"

# Fall straight into the default entry faster in the BIOS menu.
sed -i 's/^TIMEOUT .*/TIMEOUT 50/' "$build/syslinux/archiso_sys.cfg" 2>/dev/null || true

mkarchiso -v -w "$work/build" -o "$out" "$build"

iso="$(ls -t "$out"/dcos-*.iso | head -1)"
mv "$iso" "$out/dcos.iso"
(cd "$out" && sha256sum dcos.iso > dcos.iso.sha256)
echo "Built $out/dcos.iso"
