#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 tools/static_audit.py
python3 tools/test_neoradio.py
python3 tools/test_refresh_offline.py
python3 tools/build_release.py
python3 tools/verify_packages.py build/current
