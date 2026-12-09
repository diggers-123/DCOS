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
  # UEFI firmware: read-only code plus a throwaway copy of the settings store.
  code="" vars=""
  for c in /usr/share/OVMF/OVMF_CODE_4M.fd /usr/share/OVMF/OVMF_CODE.fd \
           /usr/share/edk2/x64/OVMF_CODE.4m.fd /usr/share/edk2/x64/OVMF_CODE.fd; do
    if [[ -f "$c" ]]; then
      code="$c"
      vars="${c/CODE/VARS}"
      break
    fi
  done
  if [[ -z "$code" || ! -f "$vars" ]]; then
    echo "No OVMF UEFI firmware found for the UEFI test"
    exit 1
  fi
  cp "$vars" "./ovmf-vars-$$.fd"
  firmware=(-machine q35 \
    -drive "if=pflash,format=raw,readonly=on,file=$code" \
    -drive "if=pflash,format=raw,file=./ovmf-vars-$$.fd")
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
