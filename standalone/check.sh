#!/bin/sh
# Standalone health check launcher (macOS / Linux).
# Run:  ./standalone/check.sh   (or sh standalone/check.sh)
# Works from anywhere: resolves the repo root from this script's location.
# Requires: python3 3.11+ and ffmpeg on PATH.
# Optional deps are reported by the check itself; install them with:
#   python3 -m pip install -r standalone/requirements-standalone.txt
# NOTE: no `set -e` here on purpose — the check exits non-zero when
# something FAILs, and this script must still reach the pause + exit code.
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ROOT_DIR=$(dirname "$SCRIPT_DIR")
cd "$ROOT_DIR"
python3 standalone/check_system.py "$@"
status=$?
# Only wait for a keypress when run interactively (stdin is a TTY),
# so non-interactive runs (CI, cron, pipes) never hang here.
if [ -t 0 ]; then
    printf '\nPress any key to close... '
    # Read one character; fall back gracefully if the shell cannot.
    stty -icanon min 1 time 0 2>/dev/null || true
    dd bs=1 count=1 2>/dev/null || read -r _dummy || true
    stty icanon 2>/dev/null || true
    printf '\n'
fi
exit $status
