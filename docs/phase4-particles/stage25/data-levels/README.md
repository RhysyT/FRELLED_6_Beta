# Get data levels for particle components — 2 November 2026

“Get data levels” now operates on the active particle component when one is
present, independently of “Enable display controls”. If a FITS volume is loaded
and every particle component has “Visible” disabled, it uses the existing FITS
path instead. When at least one particle component is visible, the active
component remains the target even if that particular component is hidden.
Without a loaded FITS volume, the active particle remains the target.

Rhys chose this column order: **opacity column, then colour column if opacity is
Custom, then column 4 if both are Custom**. A three-column positions-only table
with both settings Custom reports that an opacity or colour column must be
selected. No extra selector or saved property is added.

Percentiles use the original numeric values from the currently displayed
particle frame, including independently prepared particle time when present.
They ignore logarithmic transfer, manual display cuts and appearance multipliers.
Results go into the existing “Export data range” fields. Display cuts and particle
appearance are left unchanged, so Rhys can copy the estimates to the display
controls. This preserves their existing initialisation and editing behaviour.
Cut validation and linear percentile interpolation reuse the FITS implementation,
including its rejection of equal percentile levels. Invalid requests leave the
previous export fields intact.

`particles.py` selects the component and column. `particle_runtime.data_levels`
queries the retained source. `jobs.start_job` routes the existing levels command
before FITS source validation. `ui.py` paints the existing busy state while
calculating. The public operator keeps Blender's required explicit callback
signature. Particle queries use the loaded source without a new worker. The
existing FITS fallback continues to use its external worker. No help files,
tooltips, templates, launchers or storage implementation were changed.

## Validation

Blender 5.2.1 and the maintained runner passed **four entries, zero failures**:
`particle_levels`, `particle_levels_viewport`, `particle_display_controls`, and
`particle_recovery`. [Aggregate results](regressions.json). The new checks cover
32 background assertions and 34 viewport assertions using tiny numeric tables
and a 60-voxel FITS cube. No large particle test was repeated.

Checks cover the three column choices, component selection, hidden components,
current-frame and prepared-particle-frame selection, 0/100 percentiles, invalid
cuts, export/display isolation, and actual FITS import/levels workers when all
particles are hidden. Existing particle display-controls and recovery checks
also passed. [Background results](checks.json), [viewport results](viewport.json).
The inspected [screenshot](levels.png) shows export estimates **2.5–8.5** while
opacity display cuts remain **2–8** and independent colour cuts **120–450**.
The final viewport test exited normally.

Initial validation attempts caught a direct operator-decorator signature error
in the new implementation and two test-setup errors (querying an asynchronous
source too early and expecting the wrong frame after loading another component).
These were corrected before the passing run. The failed viewport setup also
crashed during error exit. Sandbox Windows-pipe permissions separately blocked
the real FITS worker. The final run used normal permissions and completed both
worker paths and clean viewport shutdown. Earlier failed runner records remain
under runs `a4dc25d0aef7`, `7fb3547d8824` and `87535f505e12` in the same disposable
root as final run `5074ce6ff84b`:
`C:/Users/rhysy/.codex/visualizations/2026/11/02/01a19d08-b05e-71d2-80d4-1cd1ac401d79/millennium-sanity/Runs/`.

Rhys's functional review remains pending. No unrelated runtime bugs were fixed.
