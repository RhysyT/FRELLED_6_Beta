# NGC2903 overlay: bounded memory check and tooltip polish

13 September 2026. Rhys accepts independent multi-volume behaviour and controls. He reports smooth M33 overlays and smooth individual original/synthetic NGC2903 cubes, but substantial slowdown with the two NGC2903 cubes together. Requested scope: basic checks only; no renderer changes or extended investigation.

## Findings

**Memory pressure is a strong candidate, not a measured diagnosis of the user's slow session.** No Blender process was active during the initial system check. The latest original and synthetic NGC2903 cache exports both use sparse factor 0 and all three projections: 221 XY, 1,102 XZ, 816 ZY images per source. Cached export coverage does not prove which subset Rhys imported.

The actual production `geometry.dataset_image` path was used to upload representative cached images. `gpu.texture.from_image(...).format` reports **R32F**, four bytes per GPU texel. This is important: PNG disk size and 16-bit encoding do not describe resident GPU storage. The viewer explicitly disables half precision to retain the accepted transfer accuracy; that setting was not changed.

| Quantity | One dense NGC2903 source | Two dense NGC2903 sources |
| --- | --- | --- |
| Cached slices across all projections | 2,139 | 4,278 |
| Texture pixels across all projections | 596,190,816 | 1,192,381,632 |
| R32F base GPU texture storage | 2.22 GiB | 4.44 GiB |
| Approximate storage with a full mip chain | 2.96 GiB | 5.92 GiB |
| Nominal four-channel float32 CPU image buffers | 8.88 GiB | 17.77 GiB |

Hardware checks show an **RTX 2060 with 6 GiB VRAM** and **16 GiB installed RAM**. Mipmap numbers are estimates (approximately 4/3 of base storage), not measured complete residency. Driver, viewport, material, operating-system and application allocations are additional. CPU buffers may be evicted or allocated differently over time; the table is not an exact measured process total.

Small allocation check, after three representative images had initialized the GPU path: load **12 further distinct XY images**, 10,790,784 texels, without cube meshes or material rendering. Process working memory rose **571.84 → 749.19 MiB** (+177.35); private committed memory **938.46 → 1197.35 MiB** (+258.89); device-wide NVIDIA memory usage **512 → 590 MiB** (+78). These deltas include allocator/driver overhead, and the GPU counter includes the desktop. They support substantial resident-memory cost without justifying exact linear extrapolation of every allocation.

For scale, three dense M33 sources total 58.32 million texture pixels, only about **0.217 GiB of base R32F textures**. The dense NGC2903 pair has roughly twenty times that texture population. It also doubles the transparent layers and material submissions relative to either individual NGC cube, independently of memory pressure.

## Stop point and practical implications

No full pair was loaded for this check; no FPS benchmark, paging trace, driver tuning or deeper renderer investigation was performed. Thus actual VRAM eviction/RAM paging during Rhys's session is **not confirmed**. Memory capacity and the extra transparent drawing work are sufficient straightforward explanations to stop at the requested boundary.

Existing controls offer a useful later comparison: import Sparse factor 1, or only the required projection(s). Dense caches can already supply these subsets without a conversion worker. Importing only XY cuts base GPU texture storage of the pair to approximately 1.48 GiB. This is optional guidance, not a change to defaults or display behaviour.

## GUI changes and verification

`viewer/ui.py`: remove tooltip “Remove the selected volume”; arrow tooltips “Change volume order”; explicit operator descriptions remove “Undocumented operator”. Add a disabled help placeholder. The file path tooltip is “Full path of the additional FITS file to load”; an explicit existing FRELLED chooser replaces Blender's generic automatic path-browser button, with label/tooltip “Select a FITS file to load”. Loading tooltip is “Overlay the selected file...”. Choosing still only fills the pending path; no data-loading behaviour changes.

`tools/check_multivolume_memory_basic.py` checks registered property/operator descriptions and the real GPU format/allocation. Its final output is `work/viewer-checks/multi-volume-memory-basic/probe.json`. An initial format probe used Blender's default image settings and returned R16F; it was corrected to the production image loader before conclusions were drawn. A factory-startup panel screenshot was obscured by the splash screen and was not used as UI evidence.

`tools/check_multivolume_tooltips_gui.py` uses the actual trusted master with isolated preferences, opens the panel in a disposable session, and captures `tooltips-panel.png`; layout inspected. Source caches, supplied FITS, synthetic samples, renderer and master blend remain unchanged.
