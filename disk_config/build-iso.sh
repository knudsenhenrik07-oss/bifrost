#!/bin/bash
# Bygger Bifrosts installations-ISO av den färdiga imagen på ghcr.io.
# Resultatet hamnar i output/bootiso/install.iso.
#
#   sudo disk_config/build-iso.sh

set -euo pipefail
cd "$(dirname "$0")/.."

image=${1:-ghcr.io/knudsenhenrik07-oss/bifrost:latest}
# shellcheck source=image-template.env
source image-template.env

podman pull "$image"

# Fedora 45 har flyttat sina paketförråd till /usr/share/dnf5/repos.d, men
# byggverktyget läser bara /etc/yum.repos.d. En hjälpimage som bara används
# under bygget har dem på den gamla platsen.
podman build -t localhost/bifrost-iso-builder -f - . <<CONTAINERFILE
FROM $image
RUN mkdir -p /etc/yum.repos.d && \
    for f in /usr/share/dnf5/repos.d/fedora*.repo; do \
        [ -e "\$f" ] || continue; \
        [ -e "/etc/yum.repos.d/\${f##*/}" ] || cp "\$f" /etc/yum.repos.d/; \
    done; \
    ls -l /etc/yum.repos.d; grep -l '^\[fedora\]' /etc/yum.repos.d/*.repo
CONTAINERFILE

mkdir -p output
podman run --rm --privileged --net=host \
    --security-opt label=type:unconfined_t \
    -v "$PWD/disk_config/iso.toml:/config.toml:ro" \
    -v "$PWD/output:/output" \
    -v /var/lib/containers/storage:/var/lib/containers/storage \
    "$BIB_IMAGE" \
    --type anaconda-iso \
    --rootfs btrfs \
    --use-librepo=True \
    --build-container localhost/bifrost-iso-builder \
    "$image"

ls -lh output/bootiso/install.iso
