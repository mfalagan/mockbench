#!/bin/sh
# Milestone 2: the bench updates itself, goes back on request, and undoes a bad
# update without being touched. Starts from the card that milestone 1 flashed.
. "$(dirname "$0")/lib.sh"

say() {
	bench_ssh mockbench bench status | sed -n "s/^$1: *//p;s/^$1 //p"
}

runs_system() { [ "$(say system)" = "$1" ]; }
last_change() { [ "$(say 'last change')" = "$1" ]; }

# Leaves a file in the home folder, named after the argument.
leave() { bench_ssh mockbench "echo $1 >mockbench-test-$1"; }
kept() { [ "$(bench_ssh mockbench "cat mockbench-test-$1")" = "$1" ]; }

# Wi-Fi and the key need no check of their own: without them nothing answers.
# A new identity would make bench_ssh refuse to connect.
same_settings() {
	bench_ssh mockbench 'id -un; id -Gn; hostname; cat /etc/machine-id' >"$tmp/settings" || return 1
	[ -s "$tmp/settings" ] || return 1
	[ -e "$tmp/first_settings" ] || cp "$tmp/settings" "$tmp/first_settings"
	cmp -s "$tmp/settings" "$tmp/first_settings"
}

boot() { bench_ssh mockbench cat /proc/sys/kernel/random/boot_id; }

# settles <command...>: runs a command that restarts the bench, and waits until
# the bench has restarted and decided which system to keep. A trial that fails
# takes over 10 minutes.
settles() {
	before=$(boot)
	"$@" || return 1
	deadline=$(($(date +%s) + 1500))
	while [ "$(date +%s)" -lt "$deadline" ]; do
		now=$(boot)
		if [ -n "$now" ] && [ "$now" != "$before" ]; then
			case $(say 'last change') in
			'' | *'being tried') ;;
			*) return 0 ;;
			esac
		fi
		sleep 10
	done
	return 1
}

roll_back() { bench_ssh mockbench bench rollback >/dev/null; }
send() { bench_send "$1" bench update - >/dev/null; }

check "the bench answers over SSH" bench_answers || exit 1
check "a freshly flashed card runs system A" runs_system A || exit 1
check "the settings can be read" same_settings
leave first

echo "-- update"
check "an update over the network finishes" settles update_bench
check "the new system is kept" last_change "B was kept"
check "system B is running" runs_system B || exit 1
check "the settings are the same" same_settings
check "the home folder is the same" kept first
leave second

echo "-- roll back"
check "a rollback finishes" settles roll_back
check "system A is running" runs_system A || exit 1
check "the settings are the same" same_settings
check "the home folder is the same" kept first
check "what was stored after the update is still there" kept second

echo "-- interrupted update"
get_image "$tmp/image.xz" || { echo "FAIL  the image could not be downloaded"; exit 1; }
head -c 20000000 "$tmp/image.xz" >"$tmp/part.xz"
refused() { ! send "$tmp/part.xz"; }
check "half an image is refused" refused
check "the bench still answers" bench_answers
check "the half-written system cannot be used" [ "$(say 'spare B')" = "unfinished update" ]

for fault in "does not start" "hangs" "has no SSH"; do
	echo "-- a system that $fault"
	break_image "$tmp/image.xz" "$fault" "$tmp/broken.xz" || { echo "FAIL  the broken image could not be made"; exit 1; }
	check "it is undone without being touched" settles send "$tmp/broken.xz"
	check "the bench says so" last_change "B was not healthy, so A was kept"
	check "system A is running" runs_system A || exit 1
	check "the settings are the same" same_settings
	check "the home folder is the same" kept second
done

bench_ssh mockbench rm -f mockbench-test-first mockbench-test-second
exit "$failed"
