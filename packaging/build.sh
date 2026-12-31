#!/bin/sh
# Builds the ready-made package of one platform: dist/BenchLab-<version>-<platform>.zip
#   packaging/build.sh <platform> <folder of a built fastchess checkout>
# It packs the files of the last commit, not those of the working tree.
set -eu
platform=$1
fastchess=$(cd "$2" && pwd)
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"
version=$(python3 -c 'import benchlab_config; print(benchlab_config.VERSION)')
name=BenchLab-$version-$platform
rm -rf "dist/$name" "dist/$name.zip"
mkdir -p "dist/$name/bin"
git archive HEAD -- . ':!website' ':!.github' ':!packaging' | tar -x -C "dist/$name"
cp "$fastchess/fastchess" "dist/$name/bin/fastchess"
cp "$fastchess/LICENSE" "dist/$name/bin/fastchess-LICENSE.txt"
cp packaging/start.sh "dist/$name/start.sh"
case $platform in
    macos-*) cp packaging/start.sh "dist/$name/start.command" ;;  # opens with a double click
esac
chmod +x "dist/$name"/start.* "dist/$name/bin/fastchess"
(cd dist && zip -qr "$name.zip" "$name")
echo "dist/$name.zip"
