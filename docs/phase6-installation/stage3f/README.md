# Phase 6, Stage 3F — source and saved-project launchers

**18 November 2026: implemented with 18 passing real-shell checks and 22 passing
isolated Windows Blender save/reopen assertions. The native Mint report is now
assessed as passing all 22 expected assertions.** See the
[native result](NATIVE_RESULT_2026-11-18.md). This follows the assessed
[Stage 3E result](../stage3e/NATIVE_RESULT_2026-11-18.md).

## Behaviour and scope

The source checkout now has [Open_FRELLED.sh](../../../Open_FRELLED.sh) and
[the viewer launcher](../../../FRELLED%206/Open_FRELLED_v6.0.0_dev.sh).
For a source installation with scientific dependencies already configured, the
known-path command from a Linux terminal is:

```sh
FRELLED_BLENDER=/home/rhys/Programs/blender-5.2.1-linux-x64/blender sh Open_FRELLED.sh
```

An optional saved blend path opens that file instead. `FRELLED_BLENDER` selects
the executable, with adjacent official Linux distribution folders and PATH as
fallbacks. Launches enable the trusted startup before opening the blend, then
select the existing session-only Blender 2.7 keymap. Paths are quoted throughout.
The scripts can be run through `sh`, so USB/ZIP transfers need not preserve an
executable bit. They use LF line endings, also required by `.gitattributes`.

[saving.py](../../../FRELLED%206/viewer/saving.py) delegates reopen-file generation
to [project_launchers.py](../../../FRELLED%206/viewer/project_launchers.py).
Windows still gets `.cmd` files. Linux gets `.sh` files that locate the source
launcher relative to the saved project first, with an absolute fallback. This
supports moving the entire tree and moving a project while retaining its source
installation. Custom launcher files retain the existing alternate-name/refusal
protection. Existing `.cmd` files on a Linux project are not removed.

This is **source-launcher portability**, not the complete dedicated installation
launcher. Scientific dependencies must already be available for an ordinary
source launch. The offline test supplies the explicit private-site preparation
proved in Stage 3E, isolated resources and new job/image/settings paths. It does
not implement release dependency discovery, first-run folder choice, extension
installation or a saved-project file association. No scientific algorithms,
display defaults, save ownership contract or Qt pins changed.

## Checks actually run

[check_stage3f_launchers.py](../../../tools/check_stage3f_launchers.py) ran 18
passing checks with Git's real POSIX shell on Windows and a recording fake Blender:

- Root/source and generated shell dispatch, trust ordering, keymap argument and
  working directory.
- Literal spaces, apostrophes, percent signs, ampersands and Greek characters
  in installation/project filenames.
- Relocated whole-tree relative lookup and moved-project absolute fallback.
- Missing-file/executable diagnostics and propagation of a nonzero Blender exit.
- Preservation/refusal for both custom launcher names, on both output formats.
- **Byte-identical Windows output** compared with the preceding accepted writer.

The first two shell-fixture attempts exposed missing Unix utilities in a direct
Git-sh PATH and Windows' default decoding of its UTF-8 output. Both corrections
were confined to the test. No launcher defect was established by those attempts.
Their job fixtures remain outside Git. The final
[shell result](evidence/shell-checks.json) is retained.

[The Blender check](../../../tools/stage3f_launch_checks.py) ran in the separate
stock Windows Blender 5.2.1, using the passing Stage 3E private dependency site
read-only. It used the actual embedded startup and supported
`viewer.saving.save_project` entry point, then reopened the saved project in a
second Blender process. Ten save and twelve reopen assertions passed, including
the saved marker, literal punctuation/Unicode path, project folder, generated
Windows launcher, private Astropy origin, trusted startup, session keymap and
disabled preference autosaving. These are **background Blender API checks**.
They do not establish execution of a POSIX launcher on native Linux or a new
Windows GUI/command-shell test.

The final job is `Stage3F/Jobs/f-yf2v4_u3`. Its
[receipt](evidence/windows-receipt.json), [save](evidence/windows-save.json),
[reopen](evidence/windows-reopen.json) and [owned driver](evidence/windows-driver.json)
record passing results. Normal preferences, **88 selected stock/private-site
metadata files**, and both verified predecessor bundles remained unchanged.
Each owned tree emptied, and final
[enumeration](evidence/remaining-test-processes.json) found no test processes.
Original logs and blends remain in the external job. Completed science, Qt,
extension lifecycle and capacity suites were not rerun.

## Native Mint handoff

The [builder](../../../tools/stage3f_launch_bundle.py) produced
`../Beta Release Testing/Packages/FRELLED_Linux_Stage3F_Launchers.zip`,
**769,344 bytes (751.3 KiB)**. SHA-256:

`433526a7250c5e7d17865f0620c98de7b6839bac7b404373b5894a7468a5d0b4`

CRC and all 211 member hashes passed. The
[manifest](evidence/linux-x64-manifest.json) and
[package receipt](evidence/linux-x64-bundle.json) retain identities. There are no
wheels or FITS inputs. The copied source/template and test tools reuse the
verified C/r2 bundles and the passing r2 job's private dependencies read-only.

To run, extract beside the retained `FRELLED_Linux_Stage3E_Viewer_r2` and
`FRELLED_Linux_Stage3C` folders. From the extracted Stage 3F folder:

```sh
python3 RUN_LAUNCH_TEST.py /home/rhys/Programs/blender-5.2.1-linux-x64/blender
```

[Full instructions](INSTRUCTIONS.txt) describe optional folder arguments and the
ASCII `LINUX_STAGE3F_LAUNCH_REPORT.txt` to return. Blender should open twice:
first through the copied source launcher, then through the newly generated
saved-project launcher. Both close automatically. The new test project is empty,
so it does not repeat conversion or extraction. Saved screenshots are optional
additional visual evidence.

[The runner](../../../tools/stage3f_launch_runner.py) verifies manifests, selects
a previously passing private site, and scopes outputs/settings to a fresh job.
On Linux only, a task-owned executable shim inserts private dependency preparation
before the source launcher's trusted file load and appends the test observer.
The source and generated launchers themselves are unchanged. The actual launcher
chain is therefore exercised with explicit test preparation, rather than an
installed-extension promise. The maintained process ownership service bounds
both runs. Linux retains monitored limits and its supervisor/`/proc` requirement.

## Next boundary

Stage 3F is complete for its bounded Windows/Mint source-launcher scope. No repeat
run is requested. [Stage 3G](../stage3g/README.md) continues with isolated source
profiles and first-run working folders. It also corrects generated Windows batch
line endings after real CMD dispatch exposed the LF defect. The byte-identity
comparison above describes Stage 3F before that fix. Installed-viewer lifecycle
still needs its own integration. Qt release policy, native OS dialogs, animations, broad
GPU testing, Mac, licensing and user/developer release packages remain separate.
