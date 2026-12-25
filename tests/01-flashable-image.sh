#!/bin/sh
# Milestone 1: a blank card becomes a bench that answers over SSH, twice in a row.
. "$(dirname "$0")/lib.sh"

prints_build() {
	status=$(bench_ssh mockbench bench status) || return 1
	echo "      $status"
	echo "$status" | grep -q -x -E 'build [0-9a-f]{40}'
}

# Offers no key, and reads which methods the server would accept.
only_keys() {
	bench_ssh -o PreferredAuthentications=none -o PubkeyAuthentication=no mockbench true
	grep -q 'Permission denied (publickey)\.' "$tmp/error"
}

# Each card creates its own identity on its first start.
new_identity() {
	sort "$tmp/known_hosts" >"$tmp/identity"
	! cmp -s "$tmp/identity" "$tmp/last_identity"
}

for flash in first second; do
	echo "-- $flash flash"
	flash_card
	check "the bench answers over SSH" bench_answers || exit 1
	check "the card is freshly flashed" new_identity
	check "bench status prints its build" prints_build
	check "only SSH keys are accepted" only_keys
	mv "$tmp/identity" "$tmp/last_identity"
done

exit "$failed"
