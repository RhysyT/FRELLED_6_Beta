# Phase 6, Stage 3E — full source viewer and FITS-to-spectrum integration

**18 November 2026: the isolated Windows harness passed 23 integration assertions.
The Mint report and extra images have now been assessed: all 23 assertions pass,
native xcb uses the private cursor library, and spectrum screenshots are readable.**
See the [native assessment and continuation](NATIVE_RESULT_2026-11-18.md).
This continues the [Stage 3D handoff](../stage3d/NATIVE_RESULT_2026-11-18.md).
It retains experimental Qt 6.9.3 and the private cursor library. Accepted release
pins remain 6.11.2. No supported-OS or dependency-maintenance decision was made.

## Offline Mint check

The transfer file is `../Beta Release Testing/Packages/FRELLED_Linux_Stage3E_Viewer_r2.zip`,
**21,820,654 bytes (20.81 MiB)**. SHA-256:

`45425a7139fd63e1c7a645c73ac8859794e8ac0e51b295cdc7667b7d46a7c541`

To run it, extract it beside the retained Stage 3C, Stage 3D Qt and Stage 3D Cursor
folders. From the new extracted folder, use the same Blender executable as before:

```sh
python3 RUN_VIEWER_TEST.py /home/rhys/Programs/blender-5.2.1-linux-x64/blender
```

The [transfer instructions](INSTRUCTIONS.txt) describe optional folder arguments
and the returned `LINUX_STAGE3E_VIEWER_REPORT.txt`. No repeat run is requested.
The report and saved viewer/window/plot PNGs are retained in the linked native assessment. Mint remains
offline. There is no apt, pip, new wheel download or OS-library installation.
The earlier, unsent unsuffixed Stage 3E ZIP is superseded by **r2** and retained
as preparation evidence. The three earlier Stage 3C/D folders and jobs are reused
read-only, not replaced or cleaned.
The source README command was corrected after Rhys's run to include the recorded
executable path. The tested transfer ZIP and its checksums remain unchanged.

The final Linux ZIP passed CRC and hashes for all 208 members, including the
manifest. It contains the viewer's 163 Python modules, six animation-support
modules needed at registration, help resources, the empty template, test tools
and an exact copy of the supplied **M33.fits**. It carries no new wheels: fresh
private dependencies are extracted from the verified earlier C/Qt bundles.
The [manifest](evidence/linux-x64-manifest.json) and
[package receipt](evidence/linux-x64-bundle.json) retain exact file identities.

## Experimental wrapper and scope

[The builder](../../../tools/stage3e_viewer_bundle.py) snapshots authoritative
source without changing it. [The offline runner](../../../tools/stage3e_viewer_runner.py)
verifies every bundle against the retained manifest chain. All user resources,
Astropy/Matplotlib paths, temporary files, working products, project image assets
and the image registry are scoped to a new job beneath Beta Release Testing.
Windows uses the shorter `Stage3E/Jobs/e-*` location and extended-path extraction.
Linux uses `Beta Release Testing/stage3e-viewer-*` inside the new extracted bundle.

This is a **source-viewer integration wrapper**, not an installed FRELLED extension.
The test adds a private dependency site to Blender before opening the copied
template and supplies that explicit site to `runtime_locations.dependency_sites`
in this process. Wheels live outside Blender's managed extension `.local` tree.
The empty extension resource folder remains separate. This avoids Blender
pruning wheels which have no registered owning extension. The eventual installed
wrapper and its managed dependency discovery remain separate implementation work.

The template opens with trusted startup enabled after preparation. Its exact
embedded startup registers the actual full viewer. Neither the template nor
viewer source is rewritten. The source-viewer UI, load handlers and region/spectrum
operators run in a visible Blender session. Automatic preference saving is disabled
before startup. Splash suppression is saved only to the asserted disposable config.

[The test observers](../../../tools/stage3e_viewer_checks.py) route the spectrum
worker through the maintained interpreter/bootstrap and ProcessTree services.
The worker observer shares the real bootstrap's completed containment handshake.
It calls the unchanged `spectrum_job.main` and instruments `SpectrumWindow` only
to inspect its real entries, export/capture its drawing and automate closure.
It does not supply synthetic spectra or replace extraction/plotting algorithms.
Qt remains outside Blender. Inherited Qt settings are cleared in child environments.
Settings have a private identity and INI location. Linux cursor-library lookup is
added only to the spectrum child, and its loaded library path is checked through
`/proc/self/maps`. Native xcb is required. The returned Mint report now establishes
this Linux-only observation separately from the Windows result.

An outer owned driver bounds viewer runtime and cleans descendants after failure
or timeout. It runs in bundled Python so the Linux supervisor discovers the correct
interpreter. Linux retains monitored process-budget enforcement and requires a
working supervisor and `/proc`. It does not acquire Windows' instantaneous kernel cap.

## Windows checks actually run

The final successful harness is `FRELLED_Windows_Stage3E_Harness_r7`, job
`Stage3E/Jobs/e-0b_hhxzv`, using the separate stock Blender 5.2.1 installation and
bundled Python 3.13.13. [The receipt](evidence/receipt.json) and
[assertions](evidence/integration.json) record:

- Actual trusted template startup and full viewer registration.
- M33 quick preview: 80 XY maps exported and loaded through the maintained worker
  and Blender construction path. Loaded image files remain inside this job.
  The probe uses one conversion worker. Stage 3C multiprocessing is not repeated.
- The real `Analyse spectra` operator extracts a 3-by-3 spatial average centred
  on zero-based pixel (150, 135), with all 80 channels, no smoothing or baseline fit.
  Region `M33_001` spans the line for profile measurements.
- Both actual Qt windows receive the real extraction. An independent float64
  mean of FITS pixels x=149..151, y=134..136 agrees to a maximum absolute difference
  of about **1e-7** native intensity units. The check uses rtol/atol 2e-6 for
  ordinary float32 extraction rounding. It is a bounded integration comparison,
  not a replacement for the accepted science/parity suite.
- Normal window closure returns zero and records the preview as closed. Full
  spectral products are saved. A second real extraction opens another native
  window, then Blender's `Cancel / close plot` action stops its owned tree while
  retaining completed science status.
- A third operator launch is cancelled at a deterministic observer barrier before
  extraction. The real cancellation stops the worker/tree, records cancelled
  status and leaves no unfinished staging products. Cancellation mid-extraction
  is not established by this barrier check.
- The viewer and outer driver exit zero. All three spectrum processes stop,
  the outer tree is empty, and final enumeration finds **zero test processes**.
  Qt/shiboken are absent from Blender's imported modules. Matplotlib may be
  imported by full viewer dependencies and is not forbidden there.
- Normal preferences, 40 selected stock metadata files, the copied source/input
  and the preceding C/Qt bundles retain their recorded hashes.

The [viewer screenshot](evidence/viewer-startup.png),
[native spectrum window](evidence/normal-close-window.png) and
[export](evidence/normal-close-spectrum.png) were independently inspected.
The final viewer image has no blocked-startup popup. Axes and the selected region
are visible. The cube preview is very faint at the retained display defaults,
so this is not evidence of satisfactory volume contrast or broader GPU behaviour.
The spectrum, controls, profile bounds and width markers are readable without
obvious clipping. Native OS dialogs were not opened.
The [viewer log](evidence/viewer.log), [worker observations](evidence/normal-close.json),
[Blender-close observation](evidence/blender-close.json),
[ownership result](evidence/outer-tree.json) and
[final enumeration](evidence/remaining-test-processes.json) retain bounded evidence.
The retained log normalises line endings and trailing whitespace. Its original
remains in the external job. Manifest references use transfer receipts so Git's
newline conversion cannot change the expected hashes when rebuilding.

## Harness corrections and retained failures

All earlier ZIPs/jobs remain outside Git. Attempt receipts 1–6 are retained here.
These runs diagnosed the new harness, not failures of previously accepted suites:

1. [Missing animation support package](evidence/attempt-1.json) during registration.
2. [Windows MAX_PATH](evidence/attempt-2.json) creating a deeply nested FITS-export
   folder. A shorter harness job root resolved this case. Production working-folder
   length remains a launcher requirement. No registry or source change was made.
3. [Over-strict observer assumptions](evidence/attempt-3.json): volume ownership
   differs from the scene dataset token, and full startup can import Matplotlib.
4. [Invalid test region name](evidence/attempt-4.json). Its shutdown also exposed
   Blender pruning the unregistered private `.local` wheel tree. Subsequent
   attempts keep dependencies outside that managed tree.
5. [Duplicated bootstrap state in the observer](evidence/attempt-5.json), corrected
   by sharing the existing handshake module rather than consuming a second gate.
6. [Passing numerical/lifecycle run](evidence/attempt-6.json), whose screenshot
   exposed the blocked-startup popup. The final run uses actual trusted startup,
   after dependency preparation, rather than explicit execution after a blocked load.

No apparent viewer/scientific defect was fixed. No production Python, release pin,
established Blender installation, supplied FITS file, durable image asset or normal
preference was changed. Completed import, synthetic Qt, lifecycle, packaging and
science suites were not rerun. The fresh integration harness was repeated only
after the specific corrections above.

## Remaining boundary

Stage 3E's bounded Windows/Mint source-viewer integration is complete. The
[assessed native result](NATIVE_RESULT_2026-11-18.md) records the submitted report
and images, including the shader-compilation screenshot limitation. The next
bounded assignment is [source/project launcher portability](../stage3f/README.md).
Installed extension lifecycle,
platform/project launchers, first-run folders, project saves/reopens, OS-native
dialogs, animations, broader GPU/performance work and macOS remain separate.
This experiment does not decide Qt release support, maintenance or native-library
distribution/licensing policy.
