#!/bin/sh
# Milestone 1: a freshly flashed Zero is reachable and runs the right build.
# Prints no names, addresses or keys, so its output can be shared.
set -u

usage() {
	cat >&2 <<-EOF
	usage: $0 <build ID> [user@]<host>

	Example: $0 0123abc... mockbench.local
	Waits up to 10 minutes for the Zero to appear. Set WAIT to change it, in seconds.
	EOF
	exit 2
}

[ $# -eq 2 ] || usage
build=$1
target=$2
case $build in *[!0-9a-f]* | "") usage ;; esac
[ ${#build} -eq 40 ] || usage

tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT TERM
failed=0

# A new card has a new host key, so this never touches your known_hosts.
remote() {
	ssh -o UserKnownHostsFile="$tmp/known_hosts" -o GlobalKnownHostsFile=/dev/null \
		-o StrictHostKeyChecking=accept-new -o HashKnownHosts=no -o ConnectTimeout=10 \
		-o ControlPath=none "$@" </dev/null
}

result() {
	if [ "$1" = 0 ]; then
		echo "pass  $2"
	else
		echo "FAIL  $2"
		failed=1
	fi
}

echo "Waiting for the Zero..."
start=$(date +%s)
until remote -o BatchMode=yes "$target" true 2>"$tmp/error"; do
	if [ $(($(date +%s) - start)) -ge "${WAIT:-600}" ]; then
		result 1 "reachable over SSH with a key"
		# Only the kind of failure: the full message holds names and addresses.
		grep -o -i -E 'could not resolve|timed out|no route to host|connection refused|permission denied \([a-z,-]*\)|host key verification failed' \
			"$tmp/error" | sort -u | sed 's/^/      reason: /'
		echo "Result: FAIL"
		exit 1
	fi
	sleep 5
done
result 0 "reachable over SSH with a key, after $(($(date +%s) - start)) s"

got=$(remote -o BatchMode=yes "$target" bench status 2>/dev/null)
[ "$got" = "build $build" ]
result $? "bench status prints the expected build ID"
echo "      expected: build $build"
echo "      printed:  $got"

[ "$(remote -o BatchMode=yes "$target" cat /etc/hostname 2>/dev/null)" = mockbench ]
result $? "the hostname is mockbench"

# Offer no key at all, and read which methods the server would accept.
remote -o PreferredAuthentications=none -o PubkeyAuthentication=no "$target" true 2>"$tmp/error"
grep -q 'Permission denied (publickey)\.' "$tmp/error"
result $? "only SSH keys are accepted"

# Host keys are created on a card's first start, so this changes with each flash.
echo "Card: $(cut -d' ' -f2- "$tmp/known_hosts" | sort | sha256sum | cut -c1-8) (different after every flash)"

if [ $failed = 0 ]; then echo "Result: pass"; else echo "Result: FAIL"; fi
exit $failed
