#!/bin/bash
# Creates every tag and release. Only CI runs this: see docs/development.md.
#
#   release.sh next            prints the tag for the next build of the milestone
#   release.sh build <tag>     publishes dist/ as a pre-release
#   release.sh milestone       publishes the tested build as the milestone's version
#
# Needs GH_TOKEN, GH_REPO, SHA (the pull request's last commit) and BODY (its
# description, whose "Closes #n" names the milestone).
set -euo pipefail

issue=$(printf '%s\n' "$BODY" | tr -d '\r' | sed -n -E 's/^Closes #([0-9]+).*/\1/p' | head -n 1)
if [ -z "$issue" ] || [ "$issue" -lt 1 ] || [ "$issue" -gt 16 ]; then
	echo 'The description must have a line "Closes #n", where n is the milestone.' >&2
	exit 1
fi

next() {
	local series="v0.$((issue - 1))." last
	last=$(gh api "repos/$GH_REPO/git/matching-refs/tags/$series" --paginate --jq '.[].ref' |
		sed "s|^refs/tags/$series||" | { grep -x -E '[0-9]+' || true; } | sort -n | tail -n 1)
	echo "$series$((${last:--1} + 1))"
}

build() {
	gh release create "$1" --target "$SHA" --prerelease --title "$1" \
		--notes "Build \`$(cat dist/build)\`. To install it, follow the [guide](https://github.com/$GH_REPO/blob/$SHA/docs/guide/README.md)." \
		dist/mockbench.img.xz dist/mockbench.rpi-imager-manifest
}

milestone() {
	local version="v0.$issue.0" tested
	if [ "$issue" = 16 ]; then version=v1.0.0; fi
	tested=$(gh api "repos/$GH_REPO/releases?per_page=100" \
		--jq "[.[] | select(.target_commitish == \"$SHA\" and (.draft | not))][0].tag_name // empty")
	if [ -z "$tested" ]; then
		echo "No build was published for $SHA." >&2
		exit 1
	fi
	mkdir -p release
	gh release download "$tested" --dir release
	# The manifest names the version and its download. The image stays as tested.
	jq --arg old "$tested" --arg new "$version" '
		.os_list[0].name |= sub($old; $new; "g") | .os_list[0].url |= sub("/\($old)/"; "/\($new)/")
	' release/mockbench.rpi-imager-manifest > manifest
	mv manifest release/mockbench.rpi-imager-manifest
	gh release edit "$tested" --prerelease=false --latest=false
	gh release create "$version" --target "$SHA" --latest --title "$version" \
		--notes "The same image as $tested. To install it, follow the [guide](https://github.com/$GH_REPO/blob/$version/docs/guide/README.md)." \
		release/*
}

case "${1-}" in
next) next ;;
build) build "$2" ;;
milestone) milestone ;;
*) echo "usage: $0 next | build <tag> | milestone" >&2; exit 2 ;;
esac
