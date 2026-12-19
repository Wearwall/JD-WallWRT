#!/usr/bin/env bash
set -Eeuo pipefail
PROJECT_ROOT="${PROJECT_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
SOURCE="https://raw.githubusercontent.com/kenzok8/openwrt-honk/8fbcf0317dfcb56270281523196eb6b7f3d6897c/honk/files/config.dae"
DEST="${1:-package/base-files/files/etc/honk/config.dae}"
mkdir -p "$(dirname "$DEST")"
curl --fail --location --retry 3 "$SOURCE" -o "$DEST"
# Replace package default UI listener with loopback for a safe first boot.
sed -i "s/listen: '0.0.0.0:9527'/listen: '127.0.0.1:9527'/" "$DEST"
