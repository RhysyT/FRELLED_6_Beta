# Particle appearance recovery and Millennium test tables — 2 November 2026

Rhys accepted the [initial diagnosis](INITIAL_DIAGNOSIS.md) and requested that
changing from an invalid size column to Custom work without a manual reload.
He also reports approximately four-second loading and smooth display of the
9,925,229-row simplified Millennium FITS table. This is user evidence, not an
automated benchmark. ASCII/FITS loading-speed optimisation remains deferred.

## Recovery behaviour

`viewer/particle_runtime.py` now retains the successfully read source when
display preparation fails. Invalid settings still show their error and hide
particles. Switching to Custom rebuilds directly from the cached rows. It does
not launch a worker or read the file again. A newly selected source in a
particle-only viewer is framed when it first recovers. The source's timeline
is applied even while its display settings are invalid.

Actual read errors continue to unload the source. Source replacement, component
removal and cancellation retain their existing cleanup paths. The accepted
automatic fourth-column size choice and rejection of negative radii remain.
The change also removes a redundant initial packing pass so that display
validation runs through the same update path used by subsequent appearance edits.
Restart FRELLED to load the changed external Python.

## Checks actually run

The maintained runner passed **five entries, zero failures**: `particle_recovery`,
`particle_recovery_viewport`, `particle_appearance`, `particle_images`, and
`stage25_cleanup`. [Aggregate results](regressions.json).

The new check has 22 background assertions and 24 viewport assertions. Tiny
negative-magnitude text/FITS fixtures exercise direct loading and real worker
handoff, repeated recovery in sharp/SPH modes, removal and missing-file cleanup.
During appearance edits the reader is replaced with a function that fails on
any call, proving that recovery needs no reread. The viewport check confirms
automatic centring and GPU texture creation. The inspected
[screenshot](recovered.png) shows both recovered synthetic particles.
[Viewport results](viewport.json).

Both original smaller TOPCAT exports were also checked in background Blender
5.2.1. Switching to Custom recovered all **2,763,275 particles** immediately,
retaining the exact same source object, with valid positions, radii and opacity.
[Real-file results](recovery.json). Their large-data viewport appearance remains
for Rhys to confirm. No new large table was loaded into FRELLED by these checks.

## Requested translated FITS tables

`tools/make_millennium_tiles.py` read the full simplified FITS table, leaving it
unchanged. Both outputs are in the same external directory as that source:
`User Stuff/ParticleTests/Millenium Simulation/croton_etal.BVRIK.ascii/`.

| Output | Particles | Bytes | Source domain arrangement |
| --- | ---: | ---: | --- |
| `MilleniumSimplified_tiled_2x.fits` | 19,850,458 | 635,221,440 | 2 along X |
| `MilleniumSimplified_tiled_4x.fits` | 39,700,916 | 1,270,437,120 | 2 along X and 2 along Y |

Copies are translated by 500 coordinate units. The doubled table contains the
original and `(500,0,0)` copies. The quadrupled table adds `(0,500,0)` and
`(500,500,0)`. Columns remain `x,y,z,MagB`, preserving the magnitudes and the
original particle density while doubling/quadrupling the domain volume.
Structures repeat exactly, so these are display stress tests rather than
independent simulations.

Generation and verification use bounded chunks and memory-mapped files. Astropy
FITS verification passed for each output. Every value in every tile was compared
against the original value plus its prescribed translation. [Results](tiles.json).
No overwrites are permitted by the utility. No ASCII conversion was performed.
Rhys subsequently confirmed that both large tests were feasible. Even the
approximately 40-million-particle table loaded in a few seconds and remained
usable despite reduced FPS. These are his manual observations. His comments
about regular-grid overdraw remain a plausible explanation
for the earlier volume results, rather than a quantified performance conclusion.
