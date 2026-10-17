# Optional 2D heightfields — 14 September 2026

Available for a single loaded FITS file in 2D only, in **Heightfield display**. Restart through the existing launcher to load the external source changes. The master blend and exporter are unchanged.

Controls: Linear / Logarithmic / Square root, multiplicative Scale factor, Generate / enable, Lock projection, Limit vertices and its adjacent vertex slider. The existing Display controls shading selector is reused. Disabling restores a four-vertex textured plane. The feature and projection lock are inactive when multiple files are loaded; their settings are remembered. Auto import resets them to defaults.

## Height convention

Rhys selected automatic noise scaling with signed nonlinear functions. Read the original FITS slice (Astropy section access, physical BSCALE/BZERO values), independently of exported image bounds or live appearance settings. Estimate sigma using five iterations of 2-sigma clipping on finite data, before resolution reduction. Set q = data/sigma. Displacement is scale times q, sign(q)*ln(1+abs(q)), or sign(q)*sqrt(abs(q)). Zero remains zero; missing/nonfinite values remain on the baseline. Constant or zero-noise slices use sigma=1 to avoid division by zero. This deliberately replaces the old export-range-normalised log/square-root behaviour.

Displacement is in native voxel coordinate units: XY along negative Blender Y, XZ along positive Z, ZY along positive X. The existing spectral stretch multiplies Blender Y, including XY heights. Each frame's baseline remains at its original retained slice index (stretched for XY). Noise is estimated per slice, as in the legacy viewer, so height scales can change during playback.

Rectangular grids span the same [0,N] extents and UV bounds as flat image planes. Full resolution uses N by M vertices (at least two along a singleton axis); nearest-pixel sampling at the grid UVs is consistent with existing Closest textures. A cap reduces both axis counts proportionally; at least four vertices are required. Downsampling can miss narrow features; no averaging is performed. Only the current projection retains its detailed mesh. Changing frame, function or scale reuses topology; changing resolution or projection rebuilds it. Signed transforms operate on original data, so colour clipping never flattens heights.

## Validation and timing

`tools/check_heightfields_m33.py` checks all M33 projections, frames, functions, slice baselines, topology reuse, projection locking, limiting/unlimited resolution, flat restoration, both modes and save/reopen. It also checks signed, zero, constant and missing-value transforms. `tools/check_heightfields_lifecycle_m33.py` checks a single M33 file for original-slice noise at reduced resolution, UV extent, independence from display/export controls, missing-source hiding/recovery, Auto import defaults and registration. Both passed on the final single-file implementation. A harness initially wrote integer ID properties for floating display ranges; corrected to float values before the final successful run.

`tools/check_heightfields_gui.py` uses a disposable window and isolated preferences. Inspected M33 surface screenshots in Plain surface and Full data shading, with the new panel expanded. This is not a natural interaction/FPS guarantee. Existing source meshes remain selectable. A missing or changed FITS source reports a slice error; disabling heightfields restores cached flat display.

Bounded background Blender 5.2.1 benchmark on this machine, using only an M33 slice resampled to larger meshes (no larger FITS/image cube generated). Build includes sample creation, noise/height computation, mesh/UV creation and dependency-graph update; update includes a transformed displacement and graph update. One sample per size, not a statistical benchmark or a GPU upload measurement:

| Vertices | Build + displacement | Displacement update |
| ---: | ---: | ---: |
| 81,000 | 0.175 s | 0.026 s |
| 999,192 | 1.965 s | 0.283 s |
| 1,998,090 | 3.843 s | 0.536 s |
| 3,996,768 | 7.745 s | 1.033 s |

The five-second threshold lies between the tested two- and four-million meshes. Retain the proposed **1,000,000 vertex default** for headroom. Original FITS I/O, source slice size, memory pressure and interactive drawing add costs; the cap bounds mesh resolution, not FITS decompression or full-slice noise estimation. Larger compressed/scaled source files were not benchmarked. Only M33 was used; multi-volume support is explicitly out of scope.

Evidence: `work/viewer-checks/heightfields/checks.json`, `lifecycle.json`, `M33-heightfield.blend`, `M33-heightfield-solid.png`, `M33-heightfield-textured.png`. The blend is a disposable review fixture. Authoritative code: `viewer/heightfields.py`, with UI, slice/projection update and bulk spectral-UV integrations in `ui.py`, `modes.py`, `runtime.py`, `spectral.py`.

## Frame-read follow-up — 15 September 2026

Rhys accepts the heightfield appearance/functionality, but reported slow ZY frame changes. The former Astropy `.section` path recursively read strided slices: M33 XY is one contiguous plane, XZ needs 80 rows, and ZY needs 21,600 individual pixel reads. This explains why similar mesh sizes did not imply similar update times. XY still has more vertices and more full-slice noise-estimation work than XZ.

Ordinary unscaled, uncompressed images now use Astropy memory mapping and NumPy slice copying. Only the requested slice is copied to float64; the mapping is released on return, with no persistent cube cache. Scaled images, BLANK handling, tile-compressed and externally compressed files retain Astropy section reads, so those formats may still exhibit the previous slowdown. Height normalization, sampling and geometry are unchanged.

`tools/check_heightfield_slice_reads.py` compared five successive M33 frames per projection, then complete frame changes including mesh/dependency-graph updates in background Blender 5.2.1. Medians in milliseconds:

| Projection | Previous read | Mapped read | Previous frame update | Mapped frame update |
| --- | ---: | ---: | ---: | ---: |
| XY | 1.38 | 1.24 | 60.86 | 60.48 |
| XZ | 4.50 | 1.34 | 29.33 | 26.62 |
| ZY | 816.38 | 7.96 | 849.23 | 34.40 |

All compared slices matched exactly, including NaNs. Tiny integer, scaled+BLANK, unsigned, singleton-axis, tile-compressed, gzip and image-extension fixtures also matched the prior reader on first/last frames of every axis. Actual viewer frame updates reported no slice errors. The requested per-mode tooltip description callback registered and returned both exact strings. No GUI hover/redraw benchmark or larger-source test was run; restart and user interaction remain the next check. Evidence: `work/viewer-checks/heightfield-slice-reads/checks.json`; earlier blends/evidence preserved.
