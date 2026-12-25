#!/bin/sh
# Reads a pull request description from standard input. Fails unless its
# "Design changes" section says something. Comments and the footer do not count.
set -eu

section=$(tr -d '\r' | perl -0777 -pe 's/<!--.*?(-->|\z)//gs' | awk '
	/^---+[ \t]*$/ || /^_?Generated (with|by) \[Claude Code\]/ { inside = 0 }
	/^#+[ \t]/ { inside = tolower($0) ~ /^#+[ \t]+design changes[ \t]*$/; next }
	inside
' | tr -d '[:space:]')

if [ -z "$section" ]; then
	echo 'Fill in the "Design changes" section: list each change with its reason and where it was approved, or write "None".' >&2
	exit 1
fi
