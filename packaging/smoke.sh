#!/bin/sh
# Unpacks a package as a user would and uses it: the page answers, and a short match runs with the
# fastchess of the package.
#   packaging/smoke.sh dist/BenchLab-<version>-<platform>.zip
set -eu
zip=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
work=$(mktemp -d)
cd "$work"
unzip -q "$zip"
package=$work/$(basename "$zip" .zip)
"$package/bin/fastchess" -version
BENCHLAB_NO_OPEN=1 "$package/start.sh" "$work/tests" --port 8799 >server.log 2>&1 &
server=$!
trap 'kill $server 2>/dev/null || true' EXIT
for i in 1 2 3 4 5 6 7 8 9 10; do
    curl -fsS -o page.html http://localhost:8799/ && break
    sleep 1
done
grep -qi '<html' page.html || { cat server.log; exit 1; }
cd "$work/tests"
code=0
python3 "$package/sprt/sprt.py" start --new "$package/tests/fake_engine.py" --base "$package/tests/fake_engine.py" \
    --name smoke --tc 2+0.05 --max-games 4 --concurrency 2 --no-bench --no-live --wait || code=$?
test "$code" = 0 || test "$code" = 3
grep -r "$package/bin/fastchess" runs/*/*.json >/dev/null
echo "package works"
