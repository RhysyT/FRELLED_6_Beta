# Live colour and shared 2D/3D images — 2026-09-09

Implemented the agreed colour/export stage. Tests used M33, a tiny crop of M33,
and synthetic scalar boundary/ramp calculations only. No NGC2903 test or FPS
benchmark was run. The laptop was on battery. Full 2D navigation remains deferred.

## Behaviour and maintenance

- All 27 legacy palettes are live choices in Display controls. Grey remains the
  default and keeps the existing continuous scalar shader. The colour picker is
  a multiplicative tint. Palette choice does not change transparency or exports.
- `viewer/palettes.py` preserves the reference's eight custom colourbar sections,
  comments and scheme order. Standard maps use installed Matplotlib's registry;
  custom maps are instantiated directly, avoiding obsolete global registration.
  The 256-entry sRGB palette is converted to scene-linear RGB once and stored in
  a small packed float lookup texture. Nearest sampling addresses texel centres;
  categorical palettes are not interpolated. Grey bypasses that lookup.
- `viewer/geometry.py` versions appearance groups and upgrades old saved groups.
  `appearance_group(..., opaque=True)` shares the colour calculation and bypasses
  the transparency mix. `material(..., image=existing_image)` reuses the same
  scalar image datablock. A future 2D controller must isolate a slice; making all
  3D planes opaque would hide the interior. Opaque encoded-zero pixels retain
  the palette minimum even after brightness/contrast changes. Invalid and
  below-export-range values are indistinguishable by design in this stage.
- The adapted `viewer/External_RenderImages.py` retains the relevant legacy
  sequence, projection extraction, comments and parmap loop. Modern FITS selection,
  JSON requests/results, 16-bit encoding and the accepted vertical flip replace
  old globals/OperationsFile.txt and baked colour/alpha output. The legacy
  reference remains untouched. Independent colour/alpha ranges, multivolume,
  velocity maps and sparse sampling were not ported.
- The coordinator scales once with the unchanged `fits_data.scale_cube`, writes
  a temporary uint16 `.npy`, and starts the selected number of workers sharing it read-only through
  memory maps. `parmap.map_async` in batches of 25 permits dead-worker and stalled-
  batch detection; the timeout is 120 seconds per batch. The serial diagnostic
  request uses `workers: 1` and `parmap.map(..., pm_parallel=False)`. Since 2026-09-10, the default is max(1, available logical CPUs minus two), using the shared worker_config module. Both launch paths derive the containment cap from this count; serial and percentile operations need only one process.
- All scientific work is external. Windows spawn imports definitions only; a
  stdin handshake prevents pool startup before assignment to a Windows Job
  Object. `viewer/process_tree.py` verifies its active-process and kill-on-close
  flags. Cancellation, coordinator failure and Blender exit stop the owned tree.
  No breakaway flag is enabled. Successful completion validates all slices
  before the Blender transaction replaces the prior dataset.
- CPython's Windows pool launcher passes creationflags=0, and this Blender
  installation does not include pythonw.exe. A narrowly scoped `HiddenSpawnAPI`
  adapter supplies CREATE_NO_WINDOW only in the external multiprocessing module,
  restoring its API reference after pool shutdown. Recheck this private CPython
  interface when upgrading Python. It does not patch Blender or system Python.
- Windows job accounting includes hidden `conhost.exe` processes here: successful
  parallel runs accounted for three Python processes and three console hosts.
  A separate quota test confirmed the three-Python-process cap is enforced;
  with a one-process cap an attempted additional Python process failed with
  WinError 1816. During the deliberately killed-worker test, Python's pool briefly
  started a replacement before the coordinator detected the failure and aborted;
  no export retry was performed and all processes were stopped.
- Slice PNG/cache format remains version 1. Palette state and worker count are
  excluded from cache selection. The exporter source hash changes, so an older
  cache needs a fresh export once; existing saved viewers can still use its PNGs.
  Normal completion/cancel/shutdown removes the working `.npy`. An abrupt OS kill
  can leave temporary files in an unsuccessful cache directory; it cannot make
  that directory a successful reusable export. No general cache pruning was added.

## Range comparison findings

Evidence: `work/viewer-checks/colour-2d/ranges/checks.json` and
[`comparison.png`](../work/viewer-checks/colour-2d/ranges/comparison.png).
The test rendered M33 slices 39–41 as a three-slice transparent stack and slice
40 as an opaque image, holding camera, exposure and rendering settings constant.
The baseline source is preserved under `work/viewer-checks/colour-2d/baseline/`.

| Export → live range | Maximum M33 scalar difference | Maximum opaque / stack RGBA8 difference |
| --- | ---: | ---: |
| Linear .001–1 → .01–.1 | 0.00009155 | 1 / 3 counts |
| Log .001–1 → .01–.1 | 0.00001526 | 1 / 1 counts |
| Log −.1–1 → −.01–.1 | 0.78682 | 209 / 212 counts |
| Linear .001–1 → .05–.0501 | 0 in these M33 slices | 0 / 0 counts |

Ordinary linear and positive-log pairs looked alike on visual inspection.
Negative-log pairs visibly differed: live adjustment retains the export's offset,
whereas a fresh export computes a new one. This accepted rule was not changed.
The very narrow example retains only about 6.56 encoding levels; a synthetic
scalar ramp found a 0.06978 maximum error even though these M33 slices did not
sample its transition. A fresh narrow export is preferable when precision matters.

The export-zero mask also matters with non-neutral brightness/contrast: values
below a new live minimum can become visible again, whereas the same values may
be encoded zero and permanently transparent in a fresh narrow export. The
brightness +0.2 comparison found alpha differences of 0.2 for linear/positive-log
cases. This existing behaviour is documented, not silently changed.

These observations support one shared image set within its useful range; they do
not claim arbitrary live adjustments are equivalent to exporting again. Recovering
clipped values, revising negative-log semantics or providing greater precision
requires a separate storage/transfer design. Separate 2D PNGs were not introduced.

## Checks actually run

All evidence below is under `work/viewer-checks/colour-2d/`.

- `ranges/checks.json`: original-shader numerical and Eevee comparisons above.
- `materials.json`: all 27 palette source tables and actual Eevee premultiplied
  RGB/alpha passed; Grey was pixel-for-pixel identical to the old graph. Three
  additional combinations checked live ranges, brightness/contrast,
  scalar alpha, Affect transparency, opacity and clipping. The opaque test reused
  the image, had alpha one and kept encoded zero at the palette minimum. Packed
  palette values, saved settings and appearance-group upgrades passed reopen.
- `parallel/checks.json`: tiny M33 bootstrap, PNG write failure, active cancellation,
  forced worker death and whole-tree cleanup passed. All 650 decoded slices in
  all three projections matched the old exporter in both serial and parallel modes.
- `containment/checks.json`: quota enforcement, shortened test timeout and forced
  owner death passed. The timeout test substitutes a short deadline in a disposable
  helper; production remains 120 seconds.
- `lifecycle.json`: full M33 Blender import (three objects, 650 scalar images), cache
  reuse after palette change with unchanged PNG timestamps, cancellation/failure
  preserving prior data, actual older M33 viewer upgrade and save/reopen passed.
- `shutdown-pids.json` / `shutdown-run.log`: background Blender quit during an
  active M33 export; subsequent process inspection found none of the recorded
  coordinator/worker PIDs alive and no working `.npy` remaining.
- `final.json`: persisted shutdown audit, unchanged empty-master/Grey default,
  27 available enum entries and external M33 percentile calculation passed.
- `ui.json` and [`M33-colour-ui.png`](../work/viewer-checks/colour-2d/M33-colour-ui.png):
  actual M33 viewport with Viridis, all 27 enum entries and preserved selection
  outlines. The new selector and export-range label fit the accepted sidebar
  layout. The temporary GUI process closed without saving. The development
  master blend, launcher, preferences and render defaults were not changed.

One end-to-end export timing each was recorded: serial 2.267 s, parallel 2.488 s.
Both include coordinator startup and export, but not Blender image import. These
are single battery-powered M33 trials, not evidence of a speedup. The old in-process
export took 1.524 s but excludes interpreter startup, so it is not directly comparable.
No repeat performance suite was run.

Initial test corrections: a material fixture lacked its manifest source field
(save callback logged an error; corrected fixture rerun passed). Initial process
assertions incorrectly counted console hosts as extra workers; executable-path
inspection and an independent quota test resolved that distinction. An attempted
pythonw route was rejected because this bundled interpreter has no pythonw.exe;
the hidden-spawn adapter above is the tested implementation.

## Automatic worker follow-up (2026-09-10)

Rhys accepted live colour behaviour, reported no perceived performance loss, and
found live/export ranges visually indistinguishable in his tested available ranges.
At his request the fixed two-worker default became available logical CPUs minus
two, with a minimum of one. On this laptop the policy chooses 10 workers from 12
logical CPUs. The shared policy handles unknown CPU counts conservatively and
retains explicit positive diagnostic worker counts. No CPU affinity is imposed.

`tools/check_auto_workers.py` passed single/dual/three/four/eight/twelve CPU boundary
cases, unavailable-count fallback, actual ten-worker M33 export parity for all
650 slices, and cancellation/working-array cleanup. Evidence:
`work/viewer-checks/auto-workers/checks.json`. No new performance benchmark or
NGC2903 test was run. The first comparison fixture used earlier exact-decimal
bounds rather than Blender's rounded FloatProperty bounds; the corrected test
compares exactly identical settings. Earlier timing and process-count evidence
above describes the original two-worker implementation.

## Next action

Restart through the existing development launcher and try Colour scheme in
Display controls. Rhys has accepted the colour behaviour. Full 2D slice
selection/layout and any later FPS checks remain separate tasks.
