"""Platform-specific trusted reopen files. No Blender imports."""
import os
from pathlib import Path
import shlex

WINDOWS_MARKER = 'rem FRELLED generated trusted-file launcher'
POSIX_MARKER = '# FRELLED generated trusted-file launcher'


def write(filepath, installation, *, windows=None, profile=None, installed=None):
    windows = os.name == 'nt' if windows is None else windows
    path = Path(filepath).resolve()
    suffix, marker = ('.cmd', WINDOWS_MARKER) if windows else ('.sh', POSIX_MARKER)
    launcher = Path(installation).resolve() / ('launch_profile.py' if installed else 'Open_FRELLED_v6.0.0_dev'+suffix)
    target = path.with_name('Open_'+path.stem+suffix)
    if target == launcher:
        return launcher
    if target.exists() and marker not in target.read_text(encoding='utf-8', errors='replace'):
        target = path.with_name('Open_'+path.stem+'_FRELLED'+suffix)
        if target.exists() and marker not in target.read_text(encoding='utf-8', errors='replace'):
            raise ValueError('A custom launch file already exists; it was not overwritten.')
    if installed:
        if not profile:
            raise ValueError('An installed launcher requires its isolated profile.')
        module, python, blender = installed
        arguments = [python, '-I', '-B', str(launcher), '--blender', blender, '--profile', str(profile), '--extension-module', module]
        if windows:
            quote = lambda value: '"'+str(value).replace('%','%%')+'"'
            if any('"' in str(v) or '\n' in str(v) or '\r' in str(v) for v in [*arguments,path.name]):
                raise ValueError('The launcher path contains unsupported command characters.')
            content = ('@echo off\n'+marker+'\nsetlocal DisableDelayedExpansion\nchcp 65001 >nul\n'
                +' '.join(quote(v) for v in arguments)+' "%~dp0'+path.name.replace('%','%%')+'"\n')
        else:
            content = ('#!/bin/sh\n'+marker+'\nset -eu\n'
                +'project_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)\n'
                +'exec '+' '.join(shlex.quote(str(v)) for v in arguments)+' "$project_dir"/'+shlex.quote(path.name)+'\n')
    elif windows:
        quote = lambda value: str(value).replace('%', '%%')
        try:
            relative = '%~dp0'+quote(os.path.relpath(launcher, path.parent))
        except ValueError:
            relative = quote(launcher)
        content = ('@echo off\n'+marker+'\nsetlocal DisableDelayedExpansion\nchcp 65001 >nul\n'
                   +('set "FRELLED_ISOLATED=1"\nset "FRELLED_PROFILE_DIR='+quote(profile)+'"\n' if profile else '')
                   +'set "FRELLED_LAUNCHER='+relative+'"\n'
                   +'if not exist "%FRELLED_LAUNCHER%" set "FRELLED_LAUNCHER='+quote(launcher)+'"\n'
                   +'"%FRELLED_LAUNCHER%" "%~dp0'+quote(path.name)+'"\n')
    else:
        relative = Path(os.path.relpath(launcher, path.parent)).as_posix()
        content = ('#!/bin/sh\n'+marker+'\nset -eu\n'
                   +('export FRELLED_ISOLATED=1\nexport FRELLED_PROFILE_DIR='+shlex.quote(str(profile))+'\n' if profile else '')
                   +'project_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)\n'
                   +'frelled_launcher="$project_dir"/'+shlex.quote(relative)+'\n'
                   +'if [ ! -f "$frelled_launcher" ]; then\n'
                   +'    frelled_launcher='+shlex.quote(str(launcher))+'\n'
                   +'fi\n'
                   +'exec sh "$frelled_launcher" "$project_dir"/'+shlex.quote(path.name)+'\n')
    data = (content.replace('\n', '\r\n') if windows else content).encode('utf-8')
    if not target.exists() or target.read_bytes() != data:
        target.write_bytes(data)
    return target
