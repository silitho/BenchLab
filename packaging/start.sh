#!/bin/sh
# Starts the BenchLab page from the ready-made package.
#   ./start.sh [test folder] [options of watch/server.py, such as --port 8766 or --allow-control]
# Without a test folder it uses ~/enginetests and creates it. BENCHLAB_NO_OPEN=1: no browser.
set -eu
here=$(cd "$(dirname "$0")" && pwd)

if ! command -v python3 >/dev/null 2>&1 || ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then
    echo "BenchLab needs Python 3.9 or newer."
    echo "macOS: run  xcode-select --install  or get it from https://www.python.org/downloads/"
    echo "Debian, Ubuntu: sudo apt install python3"
    exit 1
fi

tests=$HOME/enginetests
case "${1:-}" in
    "" | -*) ;;
    *) tests=$1; shift ;;
esac
mkdir -p "$tests"
tests=$(cd "$tests" && pwd)

echo "Test folder: $tests"
echo "To start a test, open a second terminal and type:"
echo "  cd \"$tests\""
echo "  python3 \"$here/sprt/sprt.py\" start --new /path/new-engine --base /path/old-engine"
echo "Stop the page with Ctrl+C. Running tests go on."
echo

if [ -z "${BENCHLAB_NO_OPEN:-}" ]; then
    set -- --open "$@"
fi
exec python3 "$here/watch/server.py" --root "$tests" --cache "$tests/watch-cache.json" "$@"
