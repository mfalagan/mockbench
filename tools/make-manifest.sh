#!/bin/bash
# Packs dist/mockbench.img and writes the manifest that lets Imager show its
# settings screens for it. The argument is where the packed image will be
# published.
# The names here are shown in Imager.
set -euo pipefail

[ $# -eq 1 ] || { echo "usage: $0 <image URL>" >&2; exit 2; }
url=$1
cd "$(dirname "$0")/../dist"

size=$(stat -c %s mockbench.img)
hash=$(sha256sum mockbench.img | cut -d' ' -f1)
xz -T0 -f mockbench.img

jq -n --arg url "$url" --arg build "$(cat build)" --arg date "$(date -u +%F)" \
	--argjson size "$size" --arg hash "$hash" \
	--argjson packed "$(stat -c %s mockbench.img.xz)" \
	--arg packed_hash "$(sha256sum mockbench.img.xz | cut -d' ' -f1)" '
"https://downloads.raspberrypi.com/imager/icons/RPi_Zero_2_W.png" as $icon |
{
	imager: {
		devices: [{
			name: "Raspberry Pi Zero 2 W",
			tags: ["pi3-64bit"],
			default: true,
			icon: $icon,
			description: "The only model mockbench runs on",
			matching_type: "exclusive",
			capabilities: []
		}]
	},
	os_list: [{
		name: "mockbench",
		description: "Build \($build[:12])",
		icon: $icon,
		url: $url,
		extract_size: $size,
		extract_sha256: $hash,
		image_download_size: $packed,
		image_download_sha256: $packed_hash,
		release_date: $date,
		init_format: "cloudinit-rpi",
		architecture: "armv8",
		devices: ["pi3-64bit"],
		capabilities: ["user_required"]
	}]
}' > mockbench.rpi-imager-manifest
