# shellcheck shell=sh disable=SC2034
# Shared by the test files. Each runs in its own shell and starts with this.
set -u

tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT TERM
# Read by the test files.
failed=0

# Runs a command on the bench. Everything about how to reach it comes from the
# "mockbench" entry in the SSH configuration. A flashed card has a new identity,
# so the known hosts are kept apart from the user's.
bench_ssh() {
	ssh -o UserKnownHostsFile="$tmp/known_hosts" -o GlobalKnownHostsFile=/dev/null \
		-o StrictHostKeyChecking=accept-new -o HashKnownHosts=no \
		-o BatchMode=yes -o ConnectTimeout=10 -o ControlPath=none \
		"$@" </dev/null 2>"$tmp/error"
}

# check <what> <command...>: passes if the command succeeds.
check() {
	what=$1
	shift
	if "$@"; then
		echo "pass  $what"
	else
		echo "FAIL  $what"
		failed=1
		return 1
	fi
}

# Waits up to 10 minutes, or $WAIT seconds, for the bench to answer.
bench_answers() {
	deadline=$(($(date +%s) + ${WAIT:-600}))
	until bench_ssh mockbench true; do
		if [ "$(date +%s)" -ge "$deadline" ]; then
			# Only the kind of failure: the full message holds names and addresses.
			grep -o -i -E 'could not resolve|timed out|no route to host|connection refused|permission denied \([a-z,-]*\)|host key verification failed' \
				"$tmp/error" | sort -u | sed 's/^/      reason: /'
			return 1
		fi
		sleep 5
	done
}

# Puts a freshly flashed card in the Zero and starts it. This is the only step
# that needs a person. The bench runner replaces it in milestone 3.
flash_card() {
	cat <<-EOF
	Flash the card with Imager, as the guide says. Then put it in the Zero and
	connect the power. Press Enter when that is done.
	EOF
	read -r _ || { echo "Nobody is here to flash the card."; exit 1; }
	rm -f "$tmp/known_hosts"
}
