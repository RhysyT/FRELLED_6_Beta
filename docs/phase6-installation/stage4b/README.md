# Phase 6, Stage 4B — repeatable packages and isolated setup

Completed for **Windows and native Mint validation**, 19 November
2026. The full Windows package exercise passed against build **b10**, source
`becd110d2440e7f7c3ba68c4a6c060bc8b7bbfcd`. The returned Linux package exercise
also passes. Its [native assessment](NATIVE_RESULT_2026-11-19.md) retains the
matching hashes, logs and screenshots. Nothing has been published or
pushed. Earlier Stage 3 evidence retains its accepted scope.

## `tools/build_release.py`

The [builder](../../../tools/build_release.py) exports a recorded Git revision,
using explicit source groups. Working-copy changes and the author's private
files are excluded. It stages a script-free, empty viewer copy, generates the
release identity, platform manifest and dependency pins, then uses Blender's
extension build/validate commands. It verifies the exact extension members and
their hashes before assembling the setup and developer ZIPs.

The selected artifacts are under `../Beta Release Testing/B4/b10/packages/`:

| Artifact | Approximate size |
| --- | --- |
| `FRELLED-6.0.0-beta.1-windows-x64-setup.zip` | 152.3 MiB |
| `FRELLED-6.0.0-beta.1-linux-x64-setup.zip` | 181.3 MiB |
| `FRELLED-6.0.0-beta.1-developer.zip` | 198.5 MiB |
| `FRELLED-6.0.0-beta.1-third-party-sources.zip` | 1.04 GiB |
| `SHA256SUMS.txt` | Checksums for those four downloads |

Each setup ZIP contains the actual Blender extension ZIP. The outer setup ZIP
is not itself the add-on file. Neither Blender nor science data is bundled.
The user extension includes catalogue HTML/JavaScript and all 33 existing help
pages, alongside the Python modules and 24 unchanged platform wheels.

The [archive checks](evidence/archive-checks.json) verify 178 identical runtime
code files across Windows/Linux, the wheel counts, template audit, 2,545 developer
files and the portable writing-guide input. The build receipt and hashes are
retained in [build.json](evidence/build.json).

The builder fixes enclosing folders, member ordering and controllable archive
metadata. This establishes a repeatable recipe and recorded inputs. It does not
claim byte-identical regeneration of Blender-produced binary data or inner
archives. The actual built artifacts are identified by their hashes.

## `tools/release/bootstrap.py` and `blender_setup.py`

The [setup service](../../../tools/release/bootstrap.py) runs in the selected
Blender's bundled Python, using separate configuration, extension, cache and
temporary folders. It checks the OS/architecture and the Blender 5.2.1,
Python 3.13.13, NumPy 2.3.4 and OpenImageIO 3.1.13.1 baseline. No pip or system
Python installation is involved. Installation needs no network connection.

The stable user identity is `bl_ext.frelled_local.frelled`, in an owned
`beta-5.2` profile. Windows uses the existing extended-path extraction contract.
The kit supplies "Install_FRELLED", "Start_FRELLED" and "Remove_FRELLED".
The installed code remains authoritative after the extracted kit moves.

Blender prepares managed wheels when the extension is enabled, so installation
uses its enabled-install route. For editable-source work, "Prepare_Development"
instead enables a no-op dependency carrier in the separate `developer-5.2`
profile. "Start_Development" opens the selected source, with no competing
installed viewer. "Remove_Development" removes that carrier.

Profile ownership records retain the prior location. Explicit reinstallation
after a profile move repairs only the matching, recorded FRELLED repository
entry. It does not search for another installation. The tested recovery is to
select the intended Blender/profile, reinstall, open the saved project and use
the supported FRELLED save operation to regenerate its owned launcher.
Transparent relocation is not promised.

A real Windows attempt printed an extension staging-rename error while Blender
returned zero. The [failure evidence](evidence/windows-staging-rename.txt) is
retained. Setup now checks every expected installed file against the incoming
archive, then allows at most three fresh-process installation attempts. It
reports failure if the content is still incomplete. No manual deletion of
staging trees, registry change or security-software change was used.

The [controlled retry checks](evidence/retry-result.json) passed both cases:
one silent failure followed by a successful second attempt, and persistent
failure stopping after three attempts. Both release the profile lock. These
checks used b9's bootstrap, whose bytes match b10, as recorded in the
[parity receipt](evidence/retry-source-parity.json).

## `FRELLED 6/launch_profile.py`, `installed_dependencies.py` and spectrum launch

The [launch service](../../../FRELLED%206/launch_profile.py) serializes installed
and release-developer profile operations across processes. Ordinary pre-existing
source profiles retain their previous route. Generated installed project
launchers use the same lock, preventing an update while that profile is running.

An existing [dependency diagnostic](../../../FRELLED%206/installed_dependencies.py)
assumed distribution metadata always returned a version string. Missing SciPy
metadata instead returned `None`, producing a generic type error. It now names
the affected package. A missing managed site also receives a readable refusal.

The [spectrum child environment](../../../FRELLED%206/viewer/runtime_locations.py)
clears inherited Qt/QML overrides and uses the private Linux cursor library only
when system lookup does not find it. This environment is passed to the owned
spectrum worker, without changing Blender's process environment. The library is
the previously tested Ubuntu `libxcb-cursor0` 0.1.1-4ubuntu1 binary and notice.
The returned native Mint result passes the final Linux kit's spectrum exercise.

## `LICENSE`, `LICENSING.md` and upstream notices

[GPL-3.0-or-later](../../../LICENSING.md) is applied to the original release code
and release tools, with the full [licence text](../../../LICENSE). MIRIAD's
GPL-2.0-or-later source notice and pinned provenance are retained. Third-party
libraries and other material retain their own terms.

The Linux PySide wheel lacks the licence file found in its Windows counterpart.
The packages therefore also retain upstream Qt/PySide notices from the exact
source archives. These are consolidated into indexed files, rather than thousands
of installed files. All **5,498 selected original notice records** were recovered
by byte offset and matched against their original SHA-256 hashes for each target.
Some notices cover unshipped source modules. The redistribution inventory
separately identifies actual native members of each wheel.

The source companion contains the unchanged Qt 6.9.3 and PySide/shiboken 6.9.3
source archives, with their build material and published checksums. The ordinary
user download does not include those large archives. The developer download
contains FRELLED source, tools, retained reports, a portable instruction file and
the approved writing guide. The four release downloads and checksums form the
distribution set. Official Blender Extensions moderation and additional asset/
network requirements remain later work.

Matched Qt 6.9.3 remains the **initial limited-beta choice**. Final Qt policy is
deferred to actual beta results on newer Linux systems, as agreed in the
[assessment](../stage4a/QT_AND_LICENSING.md). No second variant or automatic Qt
selection was introduced. The established development dependencies are unchanged.

## `tools/check_release_package.py` and focused setup checks

The [finished-package exercise](../../../tools/check_release_package.py) uses a
fresh profile and a tiny synthetic cube. It reuses the accepted Stage 3M science/
animation fixture, with test-only observers. Installed code needs neither a
checkout nor preceding stage bundles. The [Windows result](evidence/windows-result.json)
passes the following checks:

| Area | Recorded result |
| --- | --- |
| Installed FITS/map/save/animation | 22 assertions, including an independently checked peak map and two actual child-Blender frames |
| Saved project reopening | Nine assertions through the actual generated launcher after the kit moved |
| Catalogue/help resources | Actual HTML/JS snapshot generation and 33 readable help pages |
| Spectrum | Actual installed extraction and native Qt 6.9.3 window, PNG export and owned cancellation |
| Spectrum arithmetic | Six channels agree with an independent FITS mean within an absolute `4e-7 Jy/beam` |
| Dependency refusal | SciPy is named, the launch returns nonzero and saved project/workspace/launcher bytes are retained |
| Update/remove/reinstall | Controlled newer-version replacement and removal/reinstall retain the checked project and settings |
| Explicit relocation | Moved profile and a second identical clean Blender location recover through reinstall/start/save. The regenerated launcher then reopens the project. |
| Developer bundle | Extracted editable source starts with managed dependencies and no competing installed viewer |
| Preservation/shutdown | The enumerated 45 normal-preference/stock-metadata files match before/after. Owned controllers and GUI trees exit. |

The [seven focused checks](evidence/contract-checks.json) also pass ownership and
tamper refusal, concurrent lock/reuse, invalid metadata naming and private
cursor-environment scope. The source reports earlier GUI shutdown observation
timing and test-request/observer corrections through retained failed jobs.
No completed broad science regression suite was repeated.

The final [reopened viewer](evidence/reopen-viewer.png),
[native spectrum window](evidence/spectrum-window.png),
[export](evidence/spectrum.png) and both animation frames are retained for review.
The initial working folder was supplied explicitly in this exercise. The prior
working-folder chooser evidence remains accepted. OS-native dialogs, wider GPU
coverage and macOS execution were not established by this run.

## `tools/prepare_release_handoff.py`

The [handoff builder](../../../tools/prepare_release_handoff.py) produced
`../Beta Release Testing/Packages/FRELLED_Linux_Stage4B_r1.zip` (about 380 MiB).
It contains the b10 Linux setup/developer ZIPs, exact check scripts, instructions
and a hash manifest. Its [receipt](evidence/linux-handoff-receipt.json) and
[manifest](evidence/linux-handoff.json) are retained. No native execution is
claimed from assembling or validating this archive.

To run the check after extracting it into a local folder outside Blender:

```sh
python3 RUN_PACKAGE_TEST.py --blender /home/rhys/Programs/blender-5.2.1-linux-x64/blender
```

The windows open and close automatically. The runner creates a fresh job under
the extracted folder's `Beta Release Testing/` and prints its location. The file
to return is that job's `Return_Results.zip`. No previous Stage 3 bundle, FITS
input, network connection or OS package installation is required. The extra
Blender-location copy was a Windows check. Mint checks profile relocation using
its existing executable.

The returned Mint result has now been assessed and passes within the scope
recorded in the [native assessment](NATIVE_RESULT_2026-11-19.md). Publication,
repository pushes, RTD setup, wider beta invitations and optional Mac work remain
separate assignments.
