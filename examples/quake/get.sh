#!/bin/sh
# Fetches the free levels and pictures of LibreQuake, 53 MB. They stay out of git. Most of it is BSD, see id1/docs that comes with it.
set -e
cd "$(dirname "$0")"
[ -f id1/pak0.pak ] && { echo "It is here already."; exit 0; }
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
curl -fL -o "$work/lite.zip" https://github.com/lavenderdotpet/LibreQuake/releases/download/v0.09-beta/lite.zip
echo "428e736b2f01d953e09a08c60bee975bdc4a0ac2219e97fa095c8af41754da83  $work/lite.zip" | shasum -a 256 -c -
unzip -q "$work/lite.zip" 'lite/id1/pak0.pak' 'lite/id1/docs/*' -d "$work"
mv "$work/lite/id1" id1
echo "Now: ./plexi play examples/quake"
