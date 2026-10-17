# Region setup — Stage 7

Stage 7 complete and accepted by Rhys on 17 September 2026. The final layout-only change gives (Un)select, colour, Wire and Solid equal horizontal widths; no further manual review was requested. The earlier scientific and interaction checks below were not rerun for this cosmetic edit. Restart the normal development launcher and open **FITS Analysis → Region setup**. Analysis maps and data processing remain Stage 8 work.

## Controls

18 September tooltip polish: Rhys accepted the complete native colour pickers and their HSV startup default. Prefix/counter, shape, Add, Import, (Un)select and Wire descriptions now use his supplied wording. Obvious shape entries have no extra explanation, Monkey says “Oook oook oook”, and Whole Cube describes matching the Analysis cube's dimensions and centre. Only tooltip strings changed. Python syntax checked; no behaviour/science tests rerun.

- **Prefix / counter:** names are `Prefix_001`, with at least three digits. Add and Rename start at the entered counter (1 when it is zero), then increase until the name is free across **all objects in the file**, including other scenes and non-regions. Prefixes beginning with `FRELLED` or `Axes` are reserved, case-insensitively; names cannot contain whitespace, quotes, `#`, path separators or control characters. Underscores inside a prefix are supported. Internal ownership uses properties, not name matching.
- **Add:** Cuboid, Sphere (UV sphere), Cone, Cylinder and Monkey create one mesh at the cursor, initially 5 × 5 × 5 displayed Blender units. Ordinary Blender move, rotate, scale and apply-transform operations work. Solid and black are the defaults. Regions live in their own collection and survive FITS replacement; their 2D visibility follows the displayed slice as described below.
- **Whole Cube:** creates a cuboid with the **Analysis FITS** dimensions and centre, including the current spectral stretch; it ignores the cursor. Its prefix is always `WholeCube`. Renaming retains that prefix. Changing the Analysis source does not retarget existing regions; add a new Whole Cube for the new source.
- **Rename / Delete:** operate on selected FRELLED regions only. Rename allocates a deterministic ascending set of available counters; non-region objects are untouched. Delete supports Blender undo.
- **(Un)select:** a positive counter toggles the exact region. Counter zero deselects all currently selected matches, leaving unselected matches alone. If no matches are selected, it selects the entire matching prefix group. Other prefixes and non-regions retain their selection states.
- **Colour:** defaults to black, changes selected regions and becomes the colour for new/imported regions. The full-colour native swatch opens Blender's complete RGB/HSV picker. Choosing RGB is remembered for the current Blender process, but a fresh process starts in HSV. This supersedes the earlier custom RGB-only popup. Existing saved colour choices remain saved. Surfaces use emission materials. Native wire colour uses object colour. The [17 October wire-selection refinement](PHASE2_UX_REFINEMENTS.md#wire-region-selection-follow-up--17-october-2026) adds thicker orange highlighting over all selected wire edges, with a brighter, thicker active region.
- **Wire / Solid:** apply to selected regions and set the mode for future additions/imports. One mesh, no duplicate surfaces, mesh conversion or Hybrid button. Wire uses native viewport wire display with in-front visibility. These are viewport controls; a final camera render still uses the region's surface material. Figure/render controls belong to later work.

Spectral stretch acts along **world Blender Y**, including rotated regions, about the cube origin. The code transforms mesh coordinates without decomposing a sheared matrix into rotation/scale, so the original geometry can be recovered. A zero stretch saves the previous nonzero geometry before collapsing it; positive stretch restores it. Do not edit collapsed regions: restoring stretch discards edits to that collapsed representation. Add/import/export require positive stretch.

## Mask files

Export writes **selected regions** to `BlenderMask_000.txt`, `WCSMask_000.txt` and `QuickCat_000.txt` in a folder chosen through Blender's browser. Subsequent exports use the next number after the largest existing numbered file of any of these three kinds, with one shared counter. Counters are numerical (including beyond 999); files are opened exclusively and never overwritten. All contents are calculated before any file is written. An I/O failure removes only new partial files from that attempt. Export requires usable celestial and spectral WCS in the Analysis FITS so the WCS mask can be produced.

Import always offers a file browser, so users choose the desired file rather than implicitly getting the newest. A BlenderMask needs no FITS source. A WCSMask uses the currently selected Analysis FITS. The complete file is parsed and converted before creation. Conflicts with any existing object, or repeated names inside a file, open a scrollable list with **Skip / Renumber** per conflicting row and **Skip all / Renumber all** choices. Existing objects are preserved. Cancel creates nothing. Construction failure rolls back newly created objects and restores prior selection. Visible imported objects are selected together; off-slice imports remain hidden and unselected in 2D.

### QuickCat

The additional catalogue is a simple aligned whitespace table: **source name, RA/longitude, Dec/latitude, spectral coordinate**. Sky coordinates are decimal degrees in the Analysis panel's Native, ICRS or Galactic frame. The spectral column follows the Analysis panel's current convention and units, including the chosen rest-frequency unit for FREQ and dimensionless redshift. With Pixels selected, it still supplies sky coordinates, with the spectral column in original channel pixels. Comments identify the frame, units, source FITS and projection. It uses region centres and the same image-plane/texel offsets as Navigation and masks. It is a catalogue, not an importable mask; shape/rotation information stays in the two mask files.

## Refinements — 17 September 2026

The controls now follow the legacy three-row layout: prefix/counter/shape/Rename, Add/Delete/Import/Export, and (Un)select/colour/Wire/Solid. The counter and colour swatch are compact. Native viewport text is enabled, including the active object's name and Blender's additional view/frame/collection text. Scene Statistics is enabled at FRELLED startup; the status bar displays the selected object count.

FITS image meshes, including existing saved stacks, 2D slices and heightfields, have `hide_select=True`; any prior image selection is cleared when display state is applied. Region selection/outlines remain enabled. Phase 5 can later introduce explicit image-selection controls. A scoped addon key binding consumes unmodified RMB drag in FRELLED Object mode, including the 2.7 right-select keymap. RMB clicking still selects; ordinary G/R/S operations and the user's saved keymap remain available.

In 2D with FITS visible, a region is shown only if its transformed mesh crosses or touches the current slice plane. Depth comes from the displayed mesh's original slice index, so sparse sampling, projection changes and spectral stretching agree. Actual transformed vertices handle rotation and nonuniform scale; the check is against slice depth, not a region centre or an axis-aligned local bounding box. It tests the plane extending across space, rather than clipping the region against the finite image rectangle. Region movement and mesh edits trigger reevaluation through a guarded dependency-graph handler. Returning to 3D, hiding FITS, or losing the current slice reveals all regions. Viewport and render hiding follow the same rule. This uses the baseline slice plane when heightfields are enabled, not their intensity-dependent surface relief.

### Reopening saved viewers

The master launcher already passed `--enable-autoexec`; the reported warning alone does not establish that preferences or this command were altered. It now also accepts a saved `.blend` argument, including drag-and-drop onto the launcher. Saving a FRELLED viewer creates an adjacent **`Open_<filename>.cmd`** helper that calls that launcher for the saved file. It tries a relative path first for copied project trees, then the recorded code location. It preserves pre-existing custom helpers and never overwrites the maintained master launcher. A helper write failure leaves the successfully saved blend intact and reports the problem in the console.

Use that helper to reopen saved viewers consistently with trusted project startup enabled. Native double-clicking a `.blend` still follows Windows' Blender association and that invocation's script settings. No file associations or global script-security preferences were changed. User preferences are not saved by these runtime changes; GUI tests use a separate, asserted config with preference autosave disabled.

### Refinement verification

`tools/check_region_refinements.py` passed **39 targeted checks** with bounded M33 data: protected new/existing FITS meshes; all-shape intersection/movement checks for XY/XZ/ZY; grazing boundaries; sparse frames; stretch; Show FITS and 3D restoration; selection of visible imports only; QuickCat in all three sky systems and seven spectral settings; shared numbering beyond 999; three-file write rollback; helper creation, relative resolution and preservation of custom launch files; trusted save/reopen and registration cleanup.

`tools/check_region_refinements_gui.py` inspected the actual compact panel and RGB popup using isolated preferences. A simulated RMB press/drag/release under the Blender 2.7 keymap selected the region with FITS visible and left its location unchanged. Native text and Scene Statistics were verified, and explicit trusted reopening reported no autoexec failure. Evidence: `work/viewer-checks/region-refinements/checks.json` and `gui/` screenshots/results. An initial misplaced indentation in runtime integration was corrected before the tests. No non-M33, large-catalogue performance, or arbitrary Windows file-association test was run.

## Mask text format v1

Each whitespace-separated row has 15 fields:

```text
Name Shape Space C1 C2 C3 U1 U2 U3 V1 V2 V3 W1 W2 W3
Name_001 CUBOID PIXEL 150 40 135 5 0 0 0 5 0 0 0 5
```

`Shape` is `CUBOID`, `SPHERE`, `CONE`, `CYLINDER`, `MONKEY` or `WHOLE_CUBE`. `Space` is `PIXEL`, `ICRS_HZ_XY`, `ICRS_HZ_XZ` or `ICRS_HZ_ZY`. The example is a five-unit axis-aligned cuboid. The centre is `C`; `U`, `V`, `W` are the three **full-width** vectors of the primitive's bounding box. A rotation changes their directions; scaling changes their lengths. This also preserves the affine distortion introduced by global spectral stretching of a rotated object. The original primitive topology is retained; no curvature-dependent mesh is generated. On import, orientation is baked into the mesh, so the rotation fields start at zero even though the saved orientation is retained.

- **PIXEL:** centre and vectors use **unstretched Blender X,Y,Z** (FITS X, spectral, FITS Y), with volume boundaries starting at zero. The current spectral display factor is applied on import. Export strips that factor without changing objects, the cursor, navigation fields or Analysis settings.
- **ICRS_HZ_XY/XZ/ZY:** the centre is RA in degrees, Dec in degrees and frequency in Hz. Each vector has eastward angular displacement in degrees, northward displacement in degrees and frequency displacement in Hz. The east component includes `cos(Dec)`. These are mixed-unit components, not a Euclidean length in world units. The fixed frame/units and export projection are carried by the row, independently of the navigation and axes display choices on import.

WCS centres use the existing forward/inverse science layer and the same image-plane convention as Navigation. From `(Blender X, Blender Z, Blender Y/stretch)`, export subtracts the active projection's FITS-order offset: XY `(0.5,0.5,0)`, XZ `(0.5,0,0.5)` or ZY `(0,0.5,0.5)`. Slice planes are placed at integer indices; in-plane texel centres have a half-pixel offset. The row retains the export projection, so import restores the same geometry even when another projection is active. Size and orientation use a central-difference local WCS Jacobian at the region centre (step 0.01 pixel). Import applies the inverse local Jacobian at the restored centre. Longitude differences wrap at 360°. The operation is a single affine transformation of the original primitive: it does not warp a cube into a curved mesh. It is deliberately a local approximation, not an exact large-region sky footprint or an observer-frame correction. A different FITS grid can change lengths and angles under that affine conversion.

Every exported file includes `#` column labels and convention notes. Blank lines, UTF-8 BOM, full-line comments and trailing `#` comments are supported; **headers are optional** because each data row identifies its shape and coordinate system. The format is not compatible with old FRELLED masks, as agreed. Colour and viewport mode use the import panel settings rather than being saved in masks.

Mask export supports the affine transforms of these primitives, including mirrored objects and applied transforms. It rejects modified topology, non-affine mesh edits, active modifiers, non-finite or degenerate sizes and unsupported names, instead of silently approximating arbitrary meshes. Ordinary `.blend` saving retains all Blender object data.

## Source and checks

Authoritative sources: `viewer/regions.py`, `viewer/region_masks.py`, `viewer/interactions.py`; registration in `viewer/__init__.py`; spectral-change integration in `viewer/ui.py`; FITS protection in `viewer/geometry.py`; reopen and viewport setup in `viewer/runtime.py`; saved-file helpers in `viewer/saving.py` and the maintained `.cmd` launcher. The development master blend, exporter and reference sources/FITS were not modified. Normal user preferences were not explicitly saved.

The initial implementation's `tools/check_regions.py` passed **48 checks** in Blender 5.2.1 before the refinement above:

- All six shapes, cursor and Whole Cube dimensions, global naming collisions, batch rename and selection rules, colour, native wire/solid topology preservation and deletion scope.
- World-axis stretching of rotated, nonuniformly scaled primitives; zero-collapse/recovery; native apply transforms including a mirror; face-only topology-edit rejection; save/reopen and unregister/re-register.
- M33 all-shape WCS/pixel round trips, Navigation-aligned centres and geometry recovery for all three projection conventions, and an independent finite-difference scale comparison; actual WCS import at a changed spectral stretch; comments/headerless files, malformed files and degenerate geometry rejection.
- Paired numbered exports without overwrite; unchanged selection/cursor/navigation during export; individual/all conflict outcomes and real registered conflict operators; injected import construction failure rollback.
- A real two-slice M33 load, cache reuse, 2D/3D switching and Show FITS, preserving region objects and visibility.

Evidence: `work/viewer-checks/regions/checks.json`, mask files and disposable `regions-check.blend`. The initial checks exposed mixed degree/Hz conditioning in geometric validation, corrected by row equilibration. Two test-harness mistakes (record ordering and the mode-switch function name) were corrected; the final run passed.

`tools/check_regions_gui.py` uses an asserted, pre-created isolated config with preference autosave disabled. Actual Material Preview screenshots show the panel, coloured unselected wires against black, native selected wire outlines, solid emission surfaces with outlines, and the scrollable conflict dialog. Explicit undo/redo snapshots restored region geometry and names. Initial native theme-coloured wires were black; selecting object wire colour solved visibility without a custom draw handler. Evidence: `work/viewer-checks/regions/gui/`. No non-M33 WCS suite, large region-count timing or final-camera wire rendering was performed.
