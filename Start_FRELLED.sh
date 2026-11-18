#!/bin/sh
set -eu
export FRELLED_ISOLATED=1
frelled_root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
exec sh "$frelled_root/Open_FRELLED.sh" "$@"
