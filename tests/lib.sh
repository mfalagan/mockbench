# shellcheck shell=sh disable=SC2034
# Shared by the test files. Each runs in its own shell and starts with this.
# Needs ssh, curl, xz and mtools.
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
	reach_bench "$@" </dev/null
}

# bench_send <file> <command...>: runs a command on the bench that reads a file.
bench_send() {
	file=$1
	shift
	reach_bench mockbench "$@" <"$file"
}

reach_bench() {
	ssh -o UserKnownHostsFile="$tmp/known_hosts" -o GlobalKnownHostsFile=/dev/null \
		-o StrictHostKeyChecking=accept-new -o HashKnownHosts=no \
		-o BatchMode=yes -o ConnectTimeout=10 -o ControlPath=none \
		-o ServerAliveInterval=15 -o ServerAliveCountMax=20 \
		"$@" 2>"$tmp/error"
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

# --- The published image of the build on the bench ----------------------------
# The bench runner replaces these two when it arrives.

# Prints the release that holds the build on the bench, as a download address.
release_url() {
	build=$(bench_ssh mockbench bench status | sed -n 's/^build //p')
	[ -n "$build" ] || return 1
	curl -sSf 'https://api.github.com/repos/mfalagan/mockbench/releases?per_page=100' |
		tr ',' '\n' | awk -v build="$build" '
			/"target_commitish"/ { found = index($0, build) }
			found && /"browser_download_url".*\.img\.xz"/ { gsub(/.*"browser_download_url": *"|".*/, ""); print; exit }'
}

# Asks the bench to update itself to the build it already runs.
update_bench() {
	url=$(release_url)
	[ -n "$url" ] || { echo "      this build has no release"; return 1; }
	tag=${url%/*}
	bench_ssh mockbench bench update "${tag##*/}" >/dev/null
}

get_image() {
	url=$(release_url)
	[ -n "$url" ] || { echo "      this build has no release"; return 1; }
	curl -sSfL -o "$1" "$url"
}

# --- Deliberately broken builds -----------------------------------------------

# break_image <image> <fault> <result>: every fault is in the boot partition of
# system A, which starts at 72 MiB and is 256 MiB long. Only that part of the
# image is packed again: xz reads several packed files in a row as one.
break_image() {
	parts=$tmp/parts
	if [ ! -d "$parts" ]; then
		mkdir "$parts" || return 1
		xz -dc "$1" | {
			dd of="$parts/head" bs=1048576 count=328 iflag=fullblock 2>/dev/null
			xz -1 -T0 >"$parts/tail.xz"
		}
	fi
	cp "$parts/head" "$parts/broken" || return 1
	boot=$parts/broken@@72M
	mcopy -n -i "$boot" ::cmdline.txt "$parts/cmdline" || return 1
	case $2 in
	"does not start")
		# A kernel image that stops at its first instruction. The firmware
		# checks nothing but the mark "ARM\144" at byte 56.
		{
			printf '\000\000\000\024\000\000\000\000'
			printf '\000\000\000\000\000\000\000\000\000\000\001\000\000\000\000\000\012\000\000\000\000\000\000\000'
			head -c 24 /dev/zero
			printf 'ARM\144\000\000\000\000'
			head -c 65472 /dev/zero
		} >"$parts/kernel"
		mcopy -D o -i "$boot" "$parts/kernel" ::kernel8.img || return 1
		;;
	"hangs")
		# The first program does nothing, for ever.
		sed 's|$| init=/usr/bin/sleep -- infinity|' "$parts/cmdline" >"$parts/new"
		mcopy -D o -i "$boot" "$parts/new" ::cmdline.txt || return 1
		;;
	"has no SSH")
		sed 's|$| systemd.mask=ssh.service systemd.mask=ssh.socket|' "$parts/cmdline" >"$parts/new"
		mcopy -D o -i "$boot" "$parts/new" ::cmdline.txt || return 1
		;;
	esac
	xz -1 -T0 <"$parts/broken" >"$3" && cat "$parts/tail.xz" >>"$3"
}
