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
Rhys subsequently confirms that these PowerShell commands work.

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

### System information and 2D follow-up

Rhys supplied [system-info.txt](evidence/linux-native/system-info.txt) from the
affected session. Its retained copy has the same SHA-256 as the supplied file.
It identifies Blender 5.2.1 LTS (`9e2066aef7ef`), Linux kernel 5.4.0-132,
glibc 2.31 and X11. The active renderer is **NVIDIA GeForce GT 640**, with
**NVIDIA 470.141.03**, **OpenGL 4.6** and Blender's **OPENGL** backend. This is
the NVIDIA hardware-rendering path, with no software renderer named in the report.
The expected dedicated `beta-5.2` profile and installed extension are present.

Rhys also confirms that M33 display is smooth in "2D", including heightfields.
This narrows the performance issue toward the 3D stack's drawing workload. The
code uses an opaque appearance group for 2D and blended transparency for the 3D
stack (`viewer/geometry.py:appearance_group`, `material` and `build_cube`). Smooth
heightfields make a general inability to draw textured geometry less likely.
They do not rule out a shader/driver issue specific to the overlapping stack,
texture/memory pressure or ordinary workload limits. No VRAM capacity or measured
GPU timings are established by this report. The one-off closure remains separate
and unresolved.

Rhys subsequently tested a second, much newer/higher-performance Linux machine.
M33 was again unusably sluggish. Hardware specifications are unavailable, and
"Save System Info" failed with
`EGL Error (0x3003): EGL_BAD_ALLOC: EGL failed to allocate resources for the requested operation.`
This is a graphics-resource allocation error, not a diagnosis of its cause or
proof that physical GPU memory was exhausted. This machine also has known
graphics/UI problems in TOPCAT, where a blue row selection visibly moves without
input. That makes this a confounded comparison. Neither a universal Linux issue
nor a shared driver cause is established by the two machines.

A student may test a third Linux machine known to work well. The same candidate,
Blender 5.2.1 and M33 cube, with approximately matched settings/view/window size,
remain the useful bounded comparison. Rhys prefers to investigate Mint GPU driver
updates before FRELLED-code investigation. The original GT 640 uses NVIDIA
470.141.03. NVIDIA documents its legacy 470 family and a later compatible
470.256.02 release. Availability in Mint depends on the configured repositories.
The proposed check uses Mint's "Update Manager" refresh and "Driver Manager",
with `apt-cache policy nvidia-driver-470` as a read-only package-version check.
No update has yet been reported, and no performance improvement is claimed.

The third, reportedly well-functioning Linux machine subsequently displays M33
considerably better, but remains laggy compared with FRELLED 5. Rhys reports
FRELLED 6 is much faster than FRELLED 5 on Windows. These comparisons do not yet
isolate OS from hardware/backend differences. The corrected third-machine report
is retained as [system-info-third.txt](evidence/linux-native/system-info-third.txt).
Its SHA-256 matches the supplied file:
`bedbfae381fd42ed3091ae602d936ff67b0431ff31d6861c279edcd246870457`.

| Item | First Mint machine | Third machine |
| --- | --- | --- |
| Blender | 5.2.1, `9e2066aef7ef` | Same build |
| Renderer | NVIDIA GeForce GT 640 | Mesa Intel UHD Graphics 620 (KBL GT2) |
| Driver | NVIDIA 470.141.03 | Mesa 25.2.8-0ubuntu0.24.04.2 |
| Backend | OpenGL 4.6 | OpenGL 4.6 |
| Window system | X11 | Wayland |
| Kernel / glibc | 5.4.0-132 / 2.31 | 7.0.0-28 / 2.39 |

The third report names the Intel hardware renderer, not a software renderer.
UHD 620 is integrated graphics. This is a different vendor/driver/window stack,
so NVIDIA 470 or X11 alone cannot explain both observed regressions. The common
OpenGL backend remains a variable to compare with the Windows session, whose
GPU/backend are not established here. The report does not establish the desktop
distribution name, free graphics memory or a measured rendering bottleneck.

The third-machine observation keeps an interaction between FRELLED's 3D
rendering and Linux graphics stacks in contention, rather than attributing every
case to a faulty driver. Source inspection confirms overlapping blended slices
and full-precision textures by default. The existing "Half precision textures"
control, a smaller drawing window and comparison of actual Windows/third-machine
graphics backends offer bounded ways to separate texture/memory pressure from
screen-space drawing cost and backend behaviour. In "FITS Management" >
"Encoding controls", "Half precision textures" changes the existing scene's
texture configuration, so that comparison does not require a new FITS export.
A smaller-window test should keep the same cube, projection and framing. A large
improvement would support a screen-space shader/blending bottleneck, while an
improvement with half precision would support a texture-memory/bandwidth effect.
Neither result would uniquely establish a cause. Subsequent manual comparisons
are recorded below. These remain hypotheses, not measured code defects.

### Expanded five-machine results

Rhys reports three users have now installed FRELLED on five machines without
installation warnings, errors or other apparent installation problems. These
are manual user reports, not five repeated automated package exercises.

Robert reports responsive Linux display. His supplied system-info report was
read successfully at `Desktop/system-info_Robert.txt`. It identifies the same
Blender 5.2.1 build, **AMD Radeon Pro WX 3200** (`polaris12`), **Mesa 23.1.4**,
**OpenGL 4.6/OPENGL**, **Wayland**, kernel `4.18.0-553.40.1.el8_10.x86_64` and
glibc 2.28. The supplied path disappeared before the raw report could be copied,
and a narrow search of Desktop/User Stuff did not find it again. This paragraph
retains the inspected fields, not an independently retained full report. The
positive display result establishes that the current implementation can be
responsive on Linux/OpenGL with Mesa. It is not a measured FPS comparison.

Vojta tested his workstation with known graphics problems and his dual-boot
Windows/Linux laptop. On the laptop M33 is laggy in both FRELLED 5 and FRELLED 6
under both operating systems. FRELLED 6 rotation seems better than 5, while
translation and zoom seem no better. Reducing the window size helps somewhat.
Half-precision textures make no appreciable improvement and may be slightly
worse. Even the window-close button's hover highlight is delayed. GPU use
approaches 100%, and "Inspect textures" reports about 75 MiB for the cube.
The current report does not independently identify the laptop's graphics stack.

`inspect_textures` estimates base storage for loaded FITS scalar textures, not
all Blender/driver/compositor graphics memory. Nevertheless, modest reported
texture storage plus no observed half-precision benefit makes texture-memory
capacity a lower-priority explanation for this case. The smaller-window benefit
and high GPU use support a drawing-throughput or graphics-scheduling bottleneck.
They do not distinguish shader arithmetic, overlapping-fragment blending,
per-material submission or driver behaviour. The delayed hover is consistent
with broader graphics contention, but does not uniquely diagnose it.

Rhys's original M33 performance above 25 FPS on a circa-2012 GeForce GT 330M
system, and his current GT 640's good FRELLED 5 performance on M33/larger cubes,
remain valid reported baselines. More VRAM does not imply greater throughput for
the new Eevee/material workload. No controlled legacy/new-renderer profile has
yet isolated the regression. Do not infer a Windows/Linux-wide limitation or
claim that legacy performance cannot be recovered from these observations.

Robert also reports an initially off-centre orbit and wheel input which appears
to translate rather than zoom. Source inspection confirms the launcher selects
Blender's bundled 2.7 keymap, where plain wheel events zoom and Shift/Ctrl wheel
events pan. Navigation preferences, input event/modifier state and viewport
centre/lock remain unverified. Rhys subsequently confirms centring worked,
including Alt+Home, while wheel translation and apparently incorrect pivot
updates persisted. This was a fresh installation. The pointer was invisible
until the splash was dismissed. Do not attribute these observations to a custom
keymap or user configuration without further evidence. No navigation settings
or code have been changed.

At Rhys's request, a [standalone minimal-transparency blend](../render-probe/README.md)
is ready for testing on the office Linux machines. It reproduces M33's 80/270/300
slice geometry without image textures or FRELLED activation, with per-slice and
shared-material controls. Saved-file and Windows visual checks pass. Linux
interactive comparison and Rhys's Mint driver-update result remain pending.

Sources checked on 19 November 2026:
[Mint driver instructions](https://linuxmint-installation-guide.readthedocs.io/en/latest/drivers.html),
[Mint Update Manager](https://linuxmint-user-guide.readthedocs.io/en/latest/mintupdate.html),
[NVIDIA legacy drivers](https://www.nvidia.com/en-us/drivers/unix/legacy-gpu/) and
[470.256.02 supported products](https://download.nvidia.com/XFree86/Linux-x86_64/470.256.02/README/supportedchips.html).
No renderer, driver or runtime-code changes have been made or validated here.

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
