#!/bin/sh
set -eu
frelled_root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
exec sh "$frelled_root/FRELLED 6/Open_FRELLED_v6.0.0_dev.sh" "$@"
