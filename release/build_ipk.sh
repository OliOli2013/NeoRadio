#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
sh tools/check_release.sh
