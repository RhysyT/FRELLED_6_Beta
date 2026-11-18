#!/bin/sh
set -eu
if [ "$#" -gt 1 ]; then
    printf '%s\n' 'Usage: sh Open_FRELLED_v6.0.0_dev.sh [saved-viewer.blend]' >&2
    exit 2
fi
frelled_root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
frelled_file=${1:-"$frelled_root/FRELLED_v6.0.0_dev.blend"}
case "$frelled_file" in
    /*) ;;
    *) frelled_file="$PWD/$frelled_file" ;;
esac
if [ -z "${FRELLED_BLENDER:-}" ]; then
    for candidate in "$frelled_root/../blender-5.2.1-linux-x64/blender" "$frelled_root/../../blender-5.2.1-linux-x64/blender"; do
        if [ -x "$candidate" ]; then
            FRELLED_BLENDER=$candidate
            break
        fi
    done
fi
if [ -z "${FRELLED_BLENDER:-}" ]; then
    FRELLED_BLENDER=$(command -v blender || true)
fi
if [ -z "${FRELLED_BLENDER:-}" ] || [ ! -x "$FRELLED_BLENDER" ]; then
    printf '%s\n' 'Blender was not found. Set FRELLED_BLENDER to the full path of the Blender executable.' >&2
    exit 1
fi
case "$FRELLED_BLENDER" in
    /*) ;;
    *) FRELLED_BLENDER="$PWD/$FRELLED_BLENDER" ;;
esac
if [ ! -f "$frelled_file" ]; then
    printf 'FRELLED file not found: %s\n' "$frelled_file" >&2
    exit 1
fi
export FRELLED_BLENDER
export PYTHONDONTWRITEBYTECODE=1
cd -- "$frelled_root"
if [ "${FRELLED_ISOLATED:-0}" = 1 ]; then
    blender_dir=$(CDPATH= cd -- "$(dirname -- "$FRELLED_BLENDER")" && pwd -P)
    exec "$blender_dir/5.2/python/bin/python3.13" -I -B "$frelled_root/launch_profile.py" --blender "$FRELLED_BLENDER" "$frelled_file"
fi
exec "$FRELLED_BLENDER" --enable-autoexec "$frelled_file" --python "$frelled_root/viewer/launch_keymap.py"
