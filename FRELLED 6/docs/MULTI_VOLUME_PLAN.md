# Stage 3 plan: multiple volumes and two-file colour/opacity

Planning document, 12 September 2026; progress updated 13 September. **Rhys selected interleaved planes after the completed [Step 1 experiments](MULTI_VOLUME_EXPERIMENTS.md). Independent 3D/2D multi-volume display is now implemented:** see the [implementation and validation report](MULTI_VOLUME_DISPLAY.md). The latest authorization explicitly excludes two-file colour/opacity component mode (Step 4 below), which remains for a future query. The original proposals below record the planning context; user interaction feedback is the next checkpoint, and Stage 3 is not marked wholly complete.

## Confirmed scope

- Any number of independent volume entries, with no fixed two-volume limit. Actual capacity remains limited by memory, draw cost and Blender/GPU resources; measure and report practical limits.
- Each volume has its own palette, tint, colour/opacity ranges and linear/log choices, overall opacity, Clip Alpha and advanced brightness/contrast controls. Preserve the existing fast live updates and separate 2D/3D appearance snapshots.
- A compact GUI, with additional settings collapsible.
- Simultaneous overlays in 2D, confirmed by Rhys.
- Initially, already aligned FITS cubes on the same pixel/channel grid, confirmed by Rhys. Require matching dimensions. Matching dimensions alone do not prove scientific registration: inputs are user-prealigned; do not imply WCS alignment has been performed. Automatic reprojection, resampling, offsets and independent spatial transforms are deferred.
- No velocity maps in multi-volume mode. Remember their single-volume settings without applying them while multiple sources are in use.
- A distinct two-file mode: one FITS supplies opacity and one supplies colour. Exactly two source roles, not an arbitrary network of components.
- Retain the accepted geometry convention: data `(x,y,channel)` maps to Blender `(x,channel,y)`, image-plane n at n, corner-based unit pixels, shared spectral Y stretch and native Front/Top views.

## Why test the renderer first

The current viewer has one shared appearance group and parameter image per viewing mode, one combined mesh per imported 3D projection, original-index scalar PNG caches, and staged replacement. This is a useful foundation, but scene settings, ownership, cleanup and mode handling currently assume one dataset.

A few extra objects are not necessarily expensive. The harder issue is transparent depth order. Blender 5.2 documents that Blended materials are sorted at object level, without automatic per-triangle/per-pixel sorting. Consequently, two overlapping combined stacks can be rendered in the wrong relative order even when each stack is internally ordered correctly. This is a risk to test, not a measured failure of a new implementation yet. [Blender 5.2 material settings](https://docs.blender.org/manual/en/5.2/render/eevee/material_settings.html).

The legacy source supports Rhys's recollection: `inventory/exports/SetTextureModes.py` assigns primary/secondary texture slots on the same material, while the reference `External_RenderImages.py` selects primary scalar slices for alpha and secondary scalar slices for colour in its Colour mode. Preserve the useful behaviour, not the old blend-mode control matrix.

## Step 1 — bounded rendering experiments

Build disposable prototypes, leaving the working viewer intact. Compare these candidates:

| Candidate | Construction | Main question |
| --- | --- | --- |
| Separate stacks | One mesh per projection per volume; independent materials | Does whole-object sorting make overlapping volumes incorrect? Establish the simplest control and actual object cost. |
| Interleaved stack — leading candidate | One combined mesh per projection containing planes from every volume, sorted together by physical depth; each plane retains its own volume's material/group | Can the existing material-slot ordering mechanism reliably interleave volumes, including coincident slices, while retaining fast independent controls? |
| Shared planes, composed colours/alpha | One plane per retained slice, with separately named volume transfer groups feeding an explicit compositor | Does less geometry outweigh shader size, texture-sampler limits, compile time and the cost of rebuilding the compositor when volumes are added? |

Independent user controls do not require independent mesh objects. The interleaved candidate aims for the current three-object 3D structure with independent logical volume materials; geometry/material counts still grow with the total slice count. Conversely, shared planes need not expose complicated texture blending to the user: their node complexity can stay behind the same clear volume controls.

If these candidates fail correctness or scalability, run one small Dithered-material fallback test. Evaluate noise and cost at the existing accepted settings, and separately at a modest higher sample count. Do not change production render defaults to make a candidate appear better. Native volumetric grids/custom ray marching are a later fallback investigation, not the starting assumption.

### Define the comparison before judging it

Use ordinary front-over-back alpha compositing, computed in float64 from quantized scalar values, as the initial reference. For samples at different depths, geometric order always wins. For coincident planes, use a stable volume-list order (top row has priority), independent of viewing side. The current whole-list reverse operation will need to reverse depth groups while preserving order within a tied group. Do not add artificial spatial offsets to hide sorting problems.

Test two differently coloured fields with interleaving front/back features, overlapping and disjoint footprints, opaque/transparent endpoints, missing signal, same-depth samples and reversed viewing directions. Fixed list order is an explicit visualization choice at coincident positions, not a statement about physical radiative transfer. If the ordered overlay looks unsuitable for scientific comparison, agree one alternative mixing rule from reference images before committing to it; do not add a large collection of blending options speculatively.

Use small synthetic cubes with 1, 2, 4 and 8 entries, six principal views plus a few oblique rotations. Test both 3D and 2D; repeated palette/range edits and visibility changes must not rebuild geometry. Then use sampled M33 copies/derived fixtures for a bounded realistic comparison. Record cold preparation, warm redraw/control latency, geometry/material/image counts, available memory measures, shader compile time and add/remove latency. Separate those measurements from full import time. Do not repeat the settled single-volume FPS suite.

**Deliverable:** rendered correctness comparisons and a short measured decision report. Select the simplest candidate that passes correctness, live responsiveness and useful scaling. Do not promise an unlimited single shader; if shared-plane shaders hit sampler/resource limits, retain the interleaved route or record a specific follow-up architecture requirement.

## Step 2 — volume state and transactional loading

After the rendering decision, separate three kinds of state:

1. Source/cache records: FITS identity, original dimensions/grid declaration, encoding/export bounds, validated projection/index coverage and shared scalar images.
2. Volume entries: stable ID/name, source reference, visibility and independent 2D/3D appearance settings.
3. Render assembly: whichever meshes/material associations implement the selected candidate, with explicit ownership separate from the source images and volume controls.

This prevents deleting one volume from deleting images used by another volume, the other viewing mode or the two-file mode. Reuse images for identical validated source/cache entries. Keep assembly resources and per-volume appearance groups distinguishable for rollback and cleanup.

Use a shared projection selection and sparse factor for the aligned first release. They define the same original slice grid across volumes and both modes; export bounds and scalar encodings remain independent per source. A linear-encoded volume and a log-encoded volume may coexist because each has its own transfer constants. Do not impose the existing within-one-dataset encoding rule across distinct sources.

An added source must provide every projection/index required by the current assembly. Dense caches can satisfy sparse requests. Import-only may not generate missing images; report the missing coverage and retain the current scene instead of silently omitting a volume in some views. Users can deliberately choose a smaller common projection set before loading. Changes to common sampling/projections prepare a replacement assembly transactionally.

Stage Add/Reload/Remove operations and commit only after construction succeeds. Cancellation, worker/construction failure and missing images preserve all existing displayed entries and appearances. Reuse the external-worker/process-tree model, initially one loading operation at a time. Adding/reloading one entry preserves the shared stretch and camera; an explicit whole-scene replacement retains the existing reset-to-1 rule. Export-only continues to leave the display untouched. Keep next-load selections separate from loaded state.

Migrate an old single-volume viewer to a one-entry registry without changing its appearance. Move only the necessary single-dataset assumptions in `jobs.py`, `geometry.py`, `modes.py`, runtime polling and saving; keep the accepted source/cache format wherever possible.

## Step 3 — compact UI and independent overlays

Proposed panel: **Volumes**, collapsed by default for a single source. Show a short list of loaded names with visibility toggles, an active row, Add/Remove and ordering arrows. Selecting an entry exposes its existing familiar Display controls; it does not hide the others. Only one full set of controls is expanded at a time, avoiding a long stack of duplicated panels. File/export/import details remain collapsible. Make the target of Load/Reload explicit so adding an entry cannot accidentally replace the scene.

Each entry receives independent linked/independent colour/opacity ranges, log switches and palette/tint, including remembered advanced settings. Visibility should update a small control value or the selected backend's existing visibility mechanism; it must not trigger exports or mesh reconstruction. Add/remove/reorder are structural edits and may rebuild a staged assembly. Main Show FITS remains a global display toggle; per-entry eye controls remain separate.

Choose one projection for the entire aligned assembly, with the existing hysteresis and native-axis mapping. Keep the shared spectral factor and common origin for all entries. Per-entry stretching would misregister otherwise aligned data and is outside this first release.

### 2D overlays

All entries show the same original slice index, with one shared timeline enumerating the retained sequence. Do not allow each file to run its own frame counter or select a different nearest slice silently.

The current single-volume 2D shader is opaque. Simply stacking those quads would hide earlier layers. Multi-volume 2D therefore needs explicit compositing coverage: use each entry's opacity transfer and opacity control for its contribution, enable those controls in 2D overlay mode, and composite the result over black. Keep 2D settings separate from 3D so a useful overlay opacity does not change the volumetric view. Prototype defaults and visual consequences in Step 1: using intensity for both colour and alpha can darken faint emission, and should not be introduced without looking at the results. Preserve the existing opaque path for ordinary single-volume 2D viewing.

Velocity controls are inactive whenever multiple volume sources or the two-file mode are active, even if an entry is temporarily hidden. Do not switch colour semantics merely because an eye toggle is clicked. Returning to ordinary single-volume viewing restores remembered velocity settings.

## Step 4 — two-file colour/opacity mode

Provide a separate display choice, labelled **Colour + opacity**, with clearly identified **Opacity FITS** and **Colour FITS** source roles. It is a single displayed volume, using exactly two registered inputs, not two overlaid volumes. Do not expose the old primary/secondary blend-mode matrix.

- Opacity source A feeds its own range/log transfer, overall opacity, Clip Alpha and existing optional brightness/contrast alpha behaviour.
- Colour source B feeds its own range/log transfer, palette/tint and colour brightness/contrast.
- The two inputs can have different stored bounds and linear/log encodings. Each branch uses constants derived from its own source metadata; colour controls must never reinterpret A using B's export bounds.
- Generate no combined-colour PNGs. Reuse two scalar image sequences on one geometry set. Refactor the shared appearance logic to accept separate scalar colour/opacity inputs; ordinary single-volume materials connect the same image to both.
- Pair frames by projection plus original index, not list position alone. Both sources need the same registered dimensions and required coverage. Missing files prevent replacement; they do not silently mix frames from different channels.
- Encoded zero in A retains its opacity mask. Encoded zero in B maps to the low end of B's colour scale and does not change A's alpha. Current scalar caches cannot distinguish NaN from clipped/below-range encoded zero; do not claim a new independent validity mask without changing storage.
- In 2D, render the paired colour/opacity result over black, using explicit opacity coverage as above. This is distinct from the ordinary opaque single-file slice path.
- Loading/replacing the pair is atomic. Disabling the pair restores normal single-file behaviour and remembers the pair settings. Entering this mode from a multi-volume scene parks the independent list/settings, rather than destructively removing it; only the two chosen roles render until returning to Independent volumes.

An internal proof of the two-input transfer branch can be included in Step 1 because it helps both compositor candidates. Production UI/lifecycle integration follows the volume registry, avoiding two separate rewrites of the loader.

## Step 5 — validation and delivery

- Single-volume regression: old viewer migration, unit/origin/native views, live controls, scalar-image reuse, sparse positions, ordering, save/reopen and the existing opaque 2D path.
- Independent-volume correctness: 1/2/4/8 entries, different palettes/ranges/log encodings, colour-only changes leave their alpha unchanged, one entry's edits leave others' transfer results unchanged, and disjoint/overlapping fields match the selected compositor reference.
- Depth and interaction: tied planes, six directions, oblique orbit, projection transitions, Show FITS/eye toggles, live sliders and GPU preparation. Test two source files with different transfer settings rather than only identical duplicates.
- 2D: synchronized original indices, sparse playback, simultaneous overlays, layer-order changes, separate mode appearances and zero/background behaviour.
- Two-file mode: A changes alpha only; B changes colour only; different source encodings/ranges, zeros, reversed ranges, frame pairing and missing-cache handling. Where semantics coincide, A=B with linked controls should reproduce the corresponding single-source calculation.
- Lifecycle: add/reload/remove/park/re-enable, cancellation and injected failures at worker/build/activation boundaries, shared-image cleanup, velocity restoration, save/reopen and retained per-entry appearances.
- One bounded NGC2903 subset comparison after the synthetic and M33 checks pass. No full FPS-suite rerun or oversized test cubes.

Update CURRENT and the roadmap at each meaningful boundary, with tests actually completed and unresolved limits. Stage 3 becomes complete only after both independent overlays and the two-file mode are delivered and assessed; this plan itself does not mark either complete.

The recommended next work item is **Step 1 only: renderer/compositing experiments and a decision report**, followed by an agreed production implementation. No code or runtime settings were changed during this planning task.
