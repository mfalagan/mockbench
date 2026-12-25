#!/bin/sh
# Checks tools/check-design-changes.sh.
set -u
check=$(dirname "$0")/../tools/check-design-changes.sh
failed=0

expect() {
	printf '%b' "$2" | "$check" 2>/dev/null
	got=$?
	[ "$got" = "$1" ] || { echo "FAIL  expected $1, got $got: $2"; failed=1; }
}

expect 0 '## Design changes\n\nNone\n'
expect 0 '## Measured\n\nx\n\n## Design changes\r\n\r\nNone.\r\n'
expect 0 '## Design changes\n<!-- why -->\nThe port changed.\n\n---\nfooter'
expect 1 ''
expect 1 '## What changes\n\nThings.\n'
expect 1 '## Design changes\n\n<!-- "None", or\neach change -->\n'
expect 1 '## Design changes\n\n## Other\n\nNone\n'
expect 1 '## Design changes\n\nGenerated with [Claude Code](https://claude.com/claude-code)\n\nhttps://claude.ai/x\n'
"$check" < "$(dirname "$0")/../.github/PULL_REQUEST_TEMPLATE.md" 2>/dev/null && { echo "FAIL  the empty template passes"; failed=1; }

[ $failed = 0 ] && echo pass
exit $failed
