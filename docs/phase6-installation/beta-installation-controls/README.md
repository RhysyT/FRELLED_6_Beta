# Installation refinements — 25 November 2026

Source changes for the next release build. No extension, installer ZIP or HTML
manual was rebuilt. Existing beta.4 artifacts remain unchanged. No push or
dependency installation was performed.

## `tools/release/bootstrap.py`

The baseline probe now reports detected versions to the setup terminal instead
of asserting exact matches. Differences from tested Blender 5.2.1, Python
3.13.13, NumPy 2.3.4 or OpenImageIO 3.1.13.1 produce one warning and the prompt
"Continue anyway? [y/N]". "y" or "yes" continues. Other responses, EOF and
keyboard interruption cancel. Matching versions need no confirmation.

The Python interpreter must still belong to the selected Blender, confirmed
against that Blender's reported Python prefix. The setup platform must match.
Missing/unimportable libraries, actual installation errors and package-integrity
failures remain errors. In particular, accepting the warning cannot make
incompatible binary wheels work on another Python version. No wheel pins or
extension compatibility metadata were changed.

## `tools/build_release.py`

Generated CMD/sh entry points read Blender's reported major/minor series and
locate its bundled Python instead of requiring a `5.2` resource folder and a
`python3.13` executable. Windows retains CRLF, and Linux retains LF/executable
scripts. Paths and forwarded arguments remain quoted.

"Install_FRELLED" and "Prepare_Development" print "Installation complete" after
the bootstrap succeeds. Errors retain their exit code and skip the success
message. Start/remove entry points do not print installation completion.

The shared setup README generator now includes both Command Prompt and Windows
PowerShell procedures, including `$env:FRELLED_BLENDER` and `.\` script invocation.
It describes the version choice and success message. README generation is callable
without building an extension, allowing the focused checks to exercise the actual
release text. Both platform README previews are retained with the disposable test
output, using explicitly dummy release/developer identities.

## `FRELLED 6/launch_profile.py` and `tools/release/blender_setup.py`

The installed launcher's dependency probe uses its running bundled interpreter
and Python-version-specific managed library folder. The removal audit uses the
same dynamic Python library layout.

Neither source launchers nor the inspected beta.4 CMD/sh launchers force an
OpenGL/Vulkan backend. No backend-setting code needed removal. The generated
wrappers also supply no backend option. Existing Blender preferences determine
the choice in an installed profile. The focused checks intercept launch argv
and confirm absence of an override while preserving preference-fixture bytes.
They do not establish the performance or compatibility of either backend.

## Manual command corrections

`FRELLED 6/docs/manual/install_windows.md` had `FRELLED_BLENDER=` inside the quoted
PowerShell path. That command now assigns only the executable path.
`install_linux.md` now exports the variable so the subsequently launched scripts
receive it, and uses the known native executable
`/home/rhys/Programs/blender-5.2.1-linux-x64/blender`.
These were apparent command errors encountered during the requested documentation
work. Rhys was informed. The broader manual revision remains for the next task.

## Validation

[`tools/check_beta_installation_controls.py`](../../../tools/check_beta_installation_controls.py)
passes [74 focused checks](checks.json): the real isolated Blender 5.2.1 baseline,
controlled version differences and input choices, preserved interpreter/platform
checks, actual CMD success/failure propagation, PowerShell invocation, POSIX-shell
success/failure propagation, quoting, line endings, backend-neutral launch argv,
dynamic dependency-probe paths and both generated README variants.

The `.sh` checks used Git's POSIX shell on Windows with a simulated Blender
9.7.2 resource series and Python 3.15 executable. Windows wrappers used the real
Blender/Python executables with a recording bootstrap instead of an installer.
Version-warning branches used controlled probe metadata. This is not a full
installation on a newer Blender/Python or native Linux compatibility evidence.

All five affected/check Python files passed syntax parsing. Scoped whitespace
checks passed. Test output is retained under
`../Beta Release Testing/OS1/Jobs/ins/eeaa2731b59f4183b1f800a0a65588da/`.
The real baseline used separate existing profile resource directories. No normal
preferences, shared image repository or scientific inputs were changed.
