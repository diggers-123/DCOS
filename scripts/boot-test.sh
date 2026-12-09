#!/usr/bin/env bash
# Boots dcos.iso in QEMU with no screen and checks that it reaches the DCOS login.
# Usage: scripts/boot-test.sh path/to/dcos.iso [bios|uefi]
set -euo pipefail

iso="${1:?path to dcos.iso}"
mode="${2:-bios}"
log="${LOG:-boot-$mode.log}"
limit="${BOOT_TIMEOUT:-600}"

accel=(-accel tcg)
[[ -w /dev/kvm ]] && accel=(-accel kvm -cpu host)

firmware=()
if [[ "$mode" == uefi ]]; then
  # A combined OVMF image (code + settings) is simplest for a throwaway boot.
  ovmf="$(ls /usr/share/ovmf/OVMF.fd /usr/share/edk2/x64/OVMF.4m.fd /usr/share/edk2-ovmf/x64/OVMF.fd 2>/dev/null | head -1)"
  [[ -n "$ovmf" ]] || { echo "No OVMF firmware found for UEFI test"; exit 1; }
  firmware=(-bios "$ovmf")
fi

: > "$log"
qemu-system-x86_64 "${accel[@]}" -m 2048 -smp 2 "${firmware[@]}" \
  -cdrom "$iso" -boot d -display none -serial "file:$log" -no-reboot &
qemu=$!
trap 'kill $qemu 2>/dev/null || true' EXIT

for ((t = 0; t < limit; t += 5)); do
  if grep -qa "dcos login:" "$log"; then
    echo "PASS ($mode): DCOS reached the login prompt after ~${t}s"
    grep -m1 -a "DCOS " "$log" || true
    exit 0
  fi
  kill -0 $qemu 2>/dev/null || break
  sleep 5
done

echo "FAIL ($mode): no DCOS login prompt within ${limit}s. Last lines of the console:"
tail -n 40 "$log"
exit 1
