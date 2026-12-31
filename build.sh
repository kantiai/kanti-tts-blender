#!/bin/sh
# Gets the voice from PyPI, checks it, and builds the extension with Blender's own tool.
set -eu
cd "$(dirname "$0")"
mkdir -p kanti_tiny/wheels dist
curl -sfL https://pypi.org/pypi/kanti-tts/1.0.1/json | python3 -c '
import json, os, sys, urllib.request
for u in json.load(sys.stdin)["urls"]:
    f = u["filename"]
    if f.endswith(".whl") and "musllinux" not in f and "aarch64" not in f:
        urllib.request.urlretrieve(u["url"], os.path.join("kanti_tiny/wheels", f))
'
(cd kanti_tiny/wheels && if command -v sha256sum >/dev/null; then sha256sum -c ../../wheels.sha256; else shasum -a 256 -c ../../wheels.sha256; fi)
"${BLENDER:-blender}" --command extension validate kanti_tiny
"${BLENDER:-blender}" --command extension build --source-dir kanti_tiny --output-dir dist
