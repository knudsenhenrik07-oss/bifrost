#!/bin/bash
# Provar installations-ISO:n i en virtuell dator med UEFI:
#  1. startar den som ett USB-minne och sparar skärmbilder av installationen
#  2. installerar automatiskt på en tom disk, utan nätverkskälla för systemet
#  3. startar den installerade disken och kontrollerar att det är Bifrost
#
#   sudo tests/iso.sh output/bootiso/install.iso out/

set -euo pipefail

iso=$(realpath "$1")
mkdir -p "$2"
out=$(realpath "$2")
work=$(mktemp -d -p "$PWD")
mnt=$work/iso
mkdir "$mnt" "$work/www"

qemu_pid=
web_pid=
cleanup() {
    [ -z "$qemu_pid" ] || kill "$qemu_pid" 2>/dev/null || true
    [ -z "$web_pid" ] || kill "$web_pid" 2>/dev/null || true
    umount "$mnt" 2>/dev/null || true
    rm -rf "$work"
}
trap cleanup EXIT

ovmf=/usr/share/OVMF/OVMF_CODE_4M.fd
# shellcheck disable=SC2054 # kommatecknen hör till QEMU:s argument
common=(-machine q35 -accel kvm -cpu host -smp 4 -m 8192 -display none -vga virtio
    -monitor "unix:$work/monitor,server,nowait"
    -netdev user,id=net0,hostfwd=tcp:127.0.0.1:2222-:22 -device "virtio-net-pci,netdev=net0")
uefi=(-drive "if=pflash,format=raw,readonly=on,file=$ovmf" -drive "if=pflash,format=raw,file=$work/vars.fd")
cp /usr/share/OVMF/OVMF_VARS_4M.fd "$work/vars.fd"
qemu-img create -q -f qcow2 "$work/disk.qcow2" 80G
disk=(-drive "file=$work/disk.qcow2,if=none,id=hd0,cache=unsafe" -device "virtio-blk-pci,drive=hd0")

screenshot() {
    echo "screendump $work/shot.ppm" | socat - "unix-connect:$work/monitor" >/dev/null
    sleep 2
    convert "$work/shot.ppm" "$out/$1.png"
    # Texten på skärmen, så att loggen visar vad som syntes.
    convert "$out/$1.png" -resize 200% -colorspace gray "$work/ocr.png"
    tesseract "$work/ocr.png" "$out/$1" -l swe+eng 2>/dev/null
    echo "=== Skärmen $1"
    grep -v '^[[:space:]]*$' "$out/$1.txt" || true
}

press() {
    echo "sendkey $1" | socat - "unix-connect:$work/monitor" >/dev/null
}

mount -o ro,loop "$iso" "$mnt"
label=$(blkid -o value -s LABEL "$iso")
for ks in "$mnt"/*.ks; do
    echo "=== ${ks##*/}"
    cat "$ks"
    cp "$ks" "$out/"
done

echo "::group::Starta ISO:n som USB-minne"
qemu-system-x86_64 "${common[@]}" "${uefi[@]}" "${disk[@]}" \
    -device qemu-xhci -drive "file=$iso,format=raw,if=none,id=usb0,readonly=on" \
    -device usb-storage,drive=usb0,bootindex=0 &
qemu_pid=$!
sleep 15
screenshot 1-startmeny
sleep 240
screenshot 2-oversikt
grep -qi 'installation' "$out/2-oversikt.txt"
# Inget får skrivas till disken innan någon har valt den.
written=$(du -k "$work/disk.qcow2" | cut -f1)
kill "$qemu_pid"; wait "$qemu_pid" || true; qemu_pid=
echo "Skrivet till disken: $written kB"
test "$written" -lt 10240
echo "::endgroup::"

echo "::group::Installera automatiskt"
ssh-keygen -q -t ed25519 -N '' -f "$work/key"
{
    grep -hv '^%include' "$mnt"/*.ks
    cat <<KS
text
zerombr
clearpart --all --initlabel
autopart --type=btrfs
rootpw --lock
user --name=prov --groups=wheel --password=prov --plaintext
sshkey --username=prov "$(cat "$work/key.pub")"
poweroff
%post --erroronfail
systemctl enable sshd
echo 'prov ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/prov
%end
KS
} > "$work/www/prov.ks"
(cd "$work/www" && exec python3 -m http.server 8000 --bind 127.0.0.1) &
web_pid=$!
cp /usr/share/OVMF/OVMF_VARS_4M.fd "$work/vars.fd"
timeout 60m qemu-system-x86_64 "${common[@]}" "${uefi[@]}" "${disk[@]}" -no-reboot \
    -drive "file=$iso,format=raw,if=none,id=cd0,media=cdrom,readonly=on" -device ide-cd,drive=cd0 \
    -kernel "$mnt/images/pxeboot/vmlinuz" -initrd "$mnt/images/pxeboot/initrd.img" \
    -append "inst.stage2=hd:LABEL=$label inst.ks=http://10.0.2.2:8000/prov.ks inst.text inst.cmdline console=ttyS0" \
    -serial stdio </dev/null | tee "$out/installation.log"
echo "::endgroup::"

echo "::group::Starta den installerade datorn"
qemu-system-x86_64 "${common[@]}" "${uefi[@]}" "${disk[@]}" -serial "file:$out/start.log" &
qemu_pid=$!
vm() {
    ssh -i "$work/key" -p 2222 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null \
        -o LogLevel=ERROR -o ConnectTimeout=10 prov@127.0.0.1 "$@"
}
for _ in $(seq 60); do
    vm true 2>/dev/null && break
    sleep 10
done
vm true || { screenshot 3-fel; exit 1; }
sleep 60
screenshot 3-inloggning
vm 'systemctl get-default; systemctl status display-manager --no-pager' | tee "$out/grafik.txt" || true
vm cat /etc/os-release | tee "$out/os-release"
vm sudo bootc status | tee "$out/bootc-status.txt"
vm sudo bootc upgrade --check
vm 'df -h /; lsblk -f; systemctl --failed; flatpak list --app; flatpak remotes; ls /usr/share/ublue-os; ujust --list' > "$out/system.txt" 2>&1 || true
cat "$out/system.txt"
vm 'localectl; timedatectl' | tee "$out/sprak.txt"
grep -qx 'graphical.target' "$out/grafik.txt"
vm systemctl is-active display-manager
grep -q 'sv_SE' "$out/sprak.txt"
grep -q 'X11 Layout: se' "$out/sprak.txt"
grep -q 'Europe/Stockholm' "$out/sprak.txt"
grep -qx 'NAME="Bifrost"' "$out/os-release"
grep -q 'ghcr.io/knudsenhenrik07-oss/bifrost:latest' "$out/bootc-status.txt"
echo "::endgroup::"
echo "ISO:n installerar och startar Bifrost."
