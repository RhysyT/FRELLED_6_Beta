# Stage 4B native Mint package result — 19 November 2026

The returned `Return_Results.zip` reports a passing finished-package exercise
for **6.0.0-beta.1**, source
`becd110d2440e7f7c3ba68c4a6c060bc8b7bbfcd`. Its CRC check passes. The recorded
setup, developer, runner, science fixture, four support scripts and handoff
manifest hashes match the issued r1 handoff. The returned archive SHA-256 is
`a3ff25fdf63e9195e8cddd5b2a868a1789a51234335423366b1875fcc97c11c0`.

The [unchanged returned result](evidence/linux-native/result.json), logs and
images are retained under `evidence/linux-native/`. This assessment reads the
returned evidence. It does not rerun the native exercise.

## Recorded checks

- All 22 first-session assertions pass, including real FITS conversion, an
  independently checked peak map, supported save and two child-Blender frames.
- All nine saved-project reopening assertions pass through the generated
  launcher after the extracted kit moved.
- Catalogue HTML/JavaScript generation and 33 readable help pages pass.
- The installed spectrum worker opens native Qt **6.9.3** using **xcb**, exports
  its plot and closes through owned cancellation. Six-channel arithmetic agrees
  with the independent FITS mean within `4e-7 Jy/beam` absolute error.
- The deliberate missing-SciPy test returns nonzero, names SciPy and preserves
  the saved project, workspace and launcher. Its refusal log is expected.
- Controlled replacement by version `6.0.0-beta.2`, removal and reinstallation
  retain the checked project and settings. This newer version is a test fixture.
- Profile relocation passes reinstall, open/save and regenerated-launcher
  reopening. The Blender executable remains at
  `/home/rhys/Programs/blender-5.2.1-linux-x64/blender`.
- The editable developer bundle starts with managed dependencies and no
  competing installed viewer.
- All 36 enumerated normal-preference/stock-metadata files match before/after.
  Owned controllers exit.

Visual inspection of the [reopened viewer](evidence/linux-native/reopen-viewer.png)
shows the restored cube, map and FRELLED panels. The
[native spectrum screenshot](evidence/linux-native/spectrum-window.png) shows
the six-channel plot and its controls. The synthetic short-profile fitting
messages in `spectrum.log` do not change the passing extraction/window result.
All six returned PNGs pass image-integrity checks. Both animation frames are
160 by 120 pixels and their file hashes differ.

## Subsequent manual testing reported by Rhys

On 19 November, Rhys reports that the Windows setup/launcher route opens the
viewer and preliminary use passes cube loading, display adjustments and spectrum
generation. More extensive Windows testing remains planned.

The setup examples used Command Prompt syntax. The existing `.cmd` wrappers can
also be invoked from PowerShell, from the extracted setup folder:

```powershell
$env:FRELLED_BLENDER = 'C:\path\to\blender.exe'
.\Install_FRELLED.cmd
.\Start_FRELLED.cmd
```

The example executable path needs the chosen Blender location. The environment
assignment applies to that PowerShell session and is inherited by the wrappers.
This does not require new launcher code or a PowerShell execution-policy change.

Native Linux manual observations extend the automated result:

- The initial blank viewer spends over ten seconds compiling shaders.
- The first M33 "Load data" attempt closed Blender near the point of display,
  without a visible error. Several later attempts succeeded without reproducing
  the closure. Its cause remains unresolved.
- Cube drawing and GUI interaction are very slow. Hiding the FITS display helps
  significantly. Appending all objects into an ordinary blend preserves the
  slowdown. The same M33 file displays significantly better in FRELLED 5 on this
  older GPU.
- Supported save and reopening through the generated launcher work. Spectrum
  display and external images also work.

The source explicitly selects Material Preview for a blank viewer
(`viewer/runtime.py:configure_view`), so engine shader preparation without loaded
FITS is plausible. This does not establish whether the reported delay is
reasonable on that machine. The appending comparison points away from launcher
or profile overhead, but retains the FRELLED geometry/materials. Driver/backend
behaviour, shader cost and memory pressure remain possibilities, not diagnoses.
The automated tiny-cube pass does not establish acceptable M33 performance.

The useful next diagnostic is Blender's "Help" > "Save System Info" from the
affected Linux session, to identify the actual renderer, GPU and driver. A
comparison of M33 in "2D" and "3D" would help distinguish single-slice drawing
from the transparent stack's workload. No renderer or driver changes have been
made or validated here.

## Startup and remaining scope

Rhys separately reports successful installation and persistence after restarting
fresh ZIP Blender installations on both Windows and Linux. That manual report
is additional evidence, distinct from the automated isolated-profile exercise.

Enabling the candidate registers its viewer classes, but its panels require a
scene marked `frelled_viewer`. A normal Blender scene therefore shows no FRELLED
interface. The setup kit's `Start_FRELLED` opens the supplied viewer layout.
`Install_FRELLED` first installs into the dedicated profile used by that launcher.
Manual installation into ordinary Blender preferences is a separate profile.
This follows the current code and is not a general distinction between Blender
extensions and older add-ons. No code change was needed for this assessment.
Rhys accepts this startup route for initial testing. A clearer end-user entry
point remains a final-release usability consideration, not an implementation
assignment.

Stage 4B now has passing finished-package evidence for Windows and native Mint.
Mint did not test moving the Blender executable. Wider Linux desktops, GPU
coverage, OS-native dialogs and macOS remain outside this result. Publication,
pushes, RTD setup and wider beta distribution require a separate assignment.
The manual Linux slowdown and one-off closure above remain unresolved even though
the automated package exercise passes.
