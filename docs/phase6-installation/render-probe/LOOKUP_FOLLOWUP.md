# Lookup follow-up fixes and Gallifrey package

Follow-up: the [21 November refinements](LOOKUP_REFINEMENTS.md) identify a
changed-after-load stale-bank case missed by this pass's precision fixture.
Its menu contrast conclusions are also superseded by that review.

20 November 2026. Rhys reports faster-feeling M33 display and quieter fans on the
development machine. NGC 2903 appears improved and the large, signal-rich VLAGPS
cube is usable, especially with larger viewport pixels. These are useful manual
observations, not matched timings. Full-viewer Gallifrey review waits until Monday.

## Fixes

- `display_parameters.update` and `lookup_transfer.update` now pack their internal
  control images in memory after changing pixels. Blender's modified-image flag
  is cleared, avoiding separate-image save offers for these implementation
  resources. This does not write external image files or suppress warnings for
  unrelated edited images. Supported project saves still preserve the textures.
- `lookup_transfer.route` refreshes the existing owned mesh batches when its
  connected shader changes. Full → half → full precision retains Viridis without
  reopening the colour menu. The finite PNG lookup still falls back to the
  existing shader for half-precision images.
- `runtime.configure_action_colours` retains Blender's native menu-item background,
  including transparency, instead of replacing it with an action-button fill.
  FRELLED action buttons remain green. Neutral icons and dropdown entries retain
  their neutral appearance, and File/Edit menus use the standard undivided style.
- `viewer.register` hands the session over from another active FRELLED namespace
  before registering source classes. An installed extension is disabled with
  `default_set=False`, retaining its saved preference entry and installation.
  This removes its wrapper callbacks, viewer handlers, diagnostic capture and
  theme changes before source activation. The ordinary user extension directory
  contains FRELLED, so overlap is a plausible explanation for the supplied
  duplicate-class avalanche and consequent console-drain timeout. The enabled
  state of the user's live session was not inspected or changed.
- `launch_keymap.py` skips reloading an already active Blender 2.7 keymap, avoiding
  duplicate key-config preference registration.
- Rhys's `management-encoding.md` edit is included without editorial changes.

## Focused validation

All checks used isolated resources/settings/repositories below
`../Beta Release Testing/LF1/`. Supplied M33 was read only. No installed extension,
normal user preferences, Blender distribution or maintained template was changed.

- [19 API assertions](evidence/lookup-followup/checks.json) cover a separately
  namespaced installed runtime handing over to source, RNA ownership, wrapper
  timer/handler removal, diagnostic-pipe cleanup, native menu colour retention,
  repeat keymap activation, eight opacity updates leaving both internal textures
  packed and clean, an unrelated edited image retaining its warning, exact
  save/reopen pixels and clean images after reopen.
- [The same 19 assertions with genuine Windows console streams](evidence/lookup-followup/native.json)
  passed and the final child exited normally. The initial background driver did
  not provide `_WindowsConsoleIO`. A subsequent native driver completed the
  checks but required task-owned process termination because it requested quit
  synchronously during CLI startup. Deferring quit to the event loop corrected
  the driver. These were test-driver changes, not diagnostic-code suppression.
- [Eight native M33 assertions](evidence/lookup-followup/gui.json) cover all 80 XY
  planes, full → half → full precision, retained Viridis without menu refresh,
  clean internal images at every stage, and no dirty images at closing. Bright
  image pixels retained essentially the same chroma in all three captures.
- Inspected [controls/help icons](evidence/lookup-followup/controls.png),
  [native File menu](evidence/lookup-followup/file-menu.png),
  [grey dropdown entries](evidence/lookup-followup/dropdown.png) and
  [half precision](evidence/lookup-followup/half.png).
- In-memory packing of the 1 MiB probe took about 1.5 ms locally. The API opacity
  sweep's median total update was about 12 ms, including the first cold update.
  This is CPU work, not a viewport or Gallifrey responsiveness measurement.
- The no-modified-images result is established by `Image.is_dirty`/packing checks.
  An additional close-confirmation capture was abandoned because direct Python
  edits did not set Blender's main-file unsaved flag, so quit completed directly.
  A later attempt to force that flag was also a driver-only failure. No successful
  visual capture of the save-before-closing dialog is claimed.

The full regression, installation matrix and lookup domain sweep were not rerun.
Transfer mathematics are unchanged. The preceding
[production validation](PRODUCTION_LOOKUP.md) remains relevant.

## Extension activation scope

The requested ordinary-extension activation/deactivation is deferred under Rhys's
caveat. The existing wrapper registers RNA and waits for an isolated launcher to
choose the working folder and open the script-free FRELLED layout. It does not
capture an arbitrary current workspace's area/header/overlay/shading/navigation
state for restoration on disable. The first-run chooser currently belongs to a
bootstrap that opens the template. Restoring that whole current-session contract
would be a separate lifecycle task, not a small activation-hook change.

The new Linux package therefore retains the established Install/Start workflow,
persistent working-folder choice and stable installed module identity.

## Delivered Linux candidate

The [build receipt](evidence/lookup-followup/build.json) identifies **6.0.0-beta.2**,
source **`59548d60c86c017f025c2e7d3f24b08454e65c1a`**, built by the unchanged Stage 4B
recipe using cached, verified dependencies. The delivery is:

`../Beta Release Testing/B4/lk1/packages/FRELLED-6.0.0-beta.2-linux-x64-setup.zip`

Size: **190,126,523 bytes** (about 190 MB or 181 MiB).

SHA-256: `f47701e986b1f24fb26a8b25c70f5b79a56d7de48a93350f41c7e0a2909dd675`.

The outer ZIP contains the real Linux extension ZIP and the existing
`Install_FRELLED.sh` / `Start_FRELLED.sh` / `Remove_FRELLED.sh` entry points.
The README includes `/home/rhys/Programs/blender-5.2.1-linux-x64/blender`.
Corresponding developer and third-party-source archives and checksums are beside
it. Nothing has been published or pushed.

The [delivery check](evidence/lookup-followup/delivery.json) passed: matching outer
folder, CRCs, actual extraction, every kit file hash, Linux/version manifest,
24 pinned wheels, exact committed runtime files and Rhys's help text. Blender's
extension build/validate commands also passed. This Linux candidate was not
installed on Windows, and new native Linux execution is pending Gallifrey.

Final [output accounting](evidence/lookup-followup/budget.json) is about **3.9 GB**,
including build staging, source archives and the disposable delivery extraction.
It stayed below the 5 GB alert threshold. Longest actual generated path: 224
characters, below the ordinary-path target. No cleanup or dependency installation
was performed. The broader conservative path samples in the build monitor included
Git paths outside the builder's selected export groups.
