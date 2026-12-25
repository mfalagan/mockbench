#!/bin/bash
# Builds the image into dist/. Needs arm64 Linux, or arm64 emulation.
# First run: sudo image/build.sh --install-deps
set -euo pipefail

# rpi-image-gen v2.10.0
generator=https://github.com/raspberrypi/rpi-image-gen
generator_commit=465677024ad3396144819fdb81646cce882af14f

top=$(cd "$(dirname "$0")/.." && pwd)
work=${WORK:-$top/work}
dist=$top/dist
mkdir -p "$work"

if [ ! -d "$work/rpi-image-gen" ]; then
	git init -q "$work/rpi-image-gen"
	git -C "$work/rpi-image-gen" fetch -q --depth 1 "$generator" "$generator_commit"
	git -C "$work/rpi-image-gen" checkout -q FETCH_HEAD
fi

if [ "${1-}" = --install-deps ]; then
	exec "$work/rpi-image-gen/install_deps.sh"
fi

build=$(git -C "$top" rev-parse HEAD)
if [ -n "$(git -C "$top" status --porcelain)" ]; then
	build=$build-dirty
fi

rm -rf "$dist" "$work/package" "$work/build"
mkdir -p "$dist" "$work/build"
cp -r "$top/package" "$work/package"
install -d "$work/package/usr/lib/mockbench"
echo "$build" > "$work/package/usr/lib/mockbench/build"
sed -i "s/@BUILD@/${build%-dirty}/" "$work/package/DEBIAN/control"
chmod -R u=rwX,go=rX "$work/package"
dpkg-deb --root-owner-group --build "$work/package" "$work/mockbench.deb"

# image_version is only a directory name in the build area.
"$work/rpi-image-gen/rpi-image-gen" build -S "$top/image" -c mockbench.yaml -B "$work/build" -- \
	IGconf_mockbench_deb="$work/mockbench.deb" \
	IGconf_artefact_version=build

mv "$(find "$work/build" -name mockbench.img -type f | head -n 1)" "$dist/mockbench.img"

# The first four bytes of a Raspberry Pi OS image. If they are zero, the resize
# on first boot gives the disk a new ID, and the system cannot find its root.
printf '\xfa\xf4\xeb\xfd' | dd of="$dist/mockbench.img" conv=notrunc status=none

echo "$build" > "$dist/build"
