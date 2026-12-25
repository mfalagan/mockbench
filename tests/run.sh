#!/bin/sh
# Runs every test of the bench, one file for each milestone. Takes no arguments.
# The bench is whatever "ssh mockbench" reaches.
set -u
cd "$(dirname "$0")" || exit 1

failed=
for test in [0-9][0-9]-*.sh; do
	echo "== ${test%.sh}"
	"./$test" || failed="$failed ${test%.sh}"
	echo
done

if [ -n "$failed" ]; then
	echo "Failed:$failed"
	exit 1
fi
echo "All tests passed"
