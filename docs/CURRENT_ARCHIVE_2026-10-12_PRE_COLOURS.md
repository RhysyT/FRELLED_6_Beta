# Current handoff — 2026-10-12

## Current scope and next action

Stage 10 is complete and accepted. Rhys requested the cosmetic Stage 10a GUI
refinement on 12 October. The requested layout, button colours, sidebar filtering,
advanced-query closure and minimum timeline height are implemented in external
Python and have bounded Blender checks. Rhys found the first pass an improvement
and requested alignment refinements and a taller timeline using a modified screenshot.
Rhys accepted all three alignment refinements. Normal-startup timeline resizing
needed a further correction. **Rhys's timeline review is next.** Colours are
explicitly reserved for the next pass. Restart
the usual viewer launcher to pick up these changes. Neither roadmap was edited.
The other roadmap notes are not authorisation for additional work.

See the [Stage 10a report](../FRELLED%206/docs/GUI_STAGE10A.md) for implementation,
screenshots and limitations. The [pre-10a handoff](CURRENT_ARCHIVE_2026-10-12_PRE_10A.md)
preserves the accepted M7 implementation and detailed check history. The
[M7 report](../FRELLED%206/docs/SPECTRAL_M7.md) and [Miriad Roadmap](MIRIAD_ROADMAP.md)
remain the detailed references for the internal Python spectrum tool.

## Stage 10a implementation and decisions

Authoritative source remains under the inner `FRELLED 6/viewer/` directory.
`ui.py` puts heightfield vertex controls before the lock/generate row, with
"Lock projection" on the left and "Generate / enable" on the right. Its final row
now aligns with the controls above. The velocity colour dropdown is left of "Enable",
with the same column gap as the Opacity/Colour controls. These are layout changes only.
`analysis.py` draws "Sky coordinates" beside its dropdown. Both coordinate rows use
the same label column, aligning the dropdown with the "Label size" entry above, preserving the
existing disabled state for pixel coordinates and the other coordinate controls.

`runtime.py` colours ordinary Blender operator buttons pale green with dark text.
This includes "Load data", "Load selected file", import and Analysis actions.
Selected toggle colours remain blue. Blender exposes this as a session-wide widget
theme rather than an individual button colour. Other ordinary operator buttons in
the same Blender process consequently share the green, including inactive operator
buttons used as mode choices. The original theme colours and preference-autosave
setting are retained and restored when the viewer unregisters. Autosave is disabled
while the temporary colours are installed. No user preferences file was saved.

`__init__.py` re-registers the existing non-FRELLED sidebar panels around their
scene-specific visibility filter. Merely assigning a Python poll did not install
the native callback on panels which originally lacked one. Parent panels are
registered before children. This should hide "View", "Animation" and "Tool" in
FRELLED while retaining the original visibility outside FRELLED scenes. The original
poll methods and registrations are restored on unregister. This correction is
within the requested removal of default tabs.

`catalogue_queries.py` uses Blender's native `template_popup_confirm` to replace
the automatic Close/Cancel footer with one "Close" button. It occupies the lower
right, using the same nested column proportions as the "Query FOV" field. A small
no-op close operator supplies the exact tooltip "Closes the window without altering
any settings". Existing query settings still update immediately. The existing dialog
cleanup runs on closure. Help windows and their "Close help" button are unchanged.

`runtime.configure_timeline` enlarges an undersized timeline on viewer setup to
give its body about 1.8 times the height of its header (58 physical pixels with
the reviewed 32-pixel header). Rhys's modified screenshot supersedes the first
20-UI-pixel minimum, which was below the saved viewer's existing body height and
therefore made no visible change there. It respects UI scaling and leaves larger
timelines as they are. Existing saved blends do not
need rebuilding. No timeline values or scientific calculations were changed.

Normal startup cached an active screen region, causing Blender's boundary-resize
poll to reject the operation. `runtime.configure_timeline` now performs two native
editor swaps if needed to clear that cache, restoring the editor contents before
redraw, then resizes the boundary. No mouse movement or source-blend rewrite is used.

## Checks actually run

Background Blender 5.2.1 registered and unregistered the viewer successfully,
verified that all 82 filtered native sidebar panels reject a FRELLED scene, and
checked restoration of the original operator colours and preference-autosave flag.
The earlier manual setup test reached 58 pixels but did not reproduce embedded
startup. The normal-launch test reproduced the poll failure, then verified the
correction enlarges the body from 40 to 58 pixels. View rotation, location, distance,
perspective, shading, sidebar width/alignment, editor types and frame were retained.
Clicking the lower area selected frame 53. First-pass
checks of query closure and theme restoration remain valid. The query closed by mouse click and Enter.
Escape also closed it. The FOV setting remained 12.5 through these closures and
reopening, and popup-region tracking was cleared each time.
The affected layout screenshots were inspected, including the heightfield rows,
"Load selected file", and the displayed exact Close tooltip.

Screenshots and logs are under `FRELLED 6/work/stage10a/`. The GUI used an asserted
isolated config and a disposable viewer copy, without saving the source blend or
query products. The first screenshots included Blender's disabled-startup notice.
The latest check used normal trusted embedded startup in an isolated config,
without factory startup or manual setup calls. Only its test startup Text gained
the config assertion and autosave disable. The source blend was not rewritten.
Earlier manual-test screenshots are superseded for startup validation. Reproduction
and correction evidence are in `work/stage10a/startup/`.
No spectrum calculations, network queries or cube benchmarks were rerun for this
cosmetic scope. No unrelated bugs were changed.

## Accepted science and remaining limits

M0–M7 and Stage 9 remain accepted. Position-fitting improvements are deferred until
reproducible unexplained failures are available. Point extraction retains its
original rectangle after fitting, with fitted coordinates centring beam weights.
Masks exclude baseline samples, not FITS voxels. Mask Auto requires a clipped
footprint spanning at least three pixels in both spatial directions.

Pre-Hanning remains a saved integer entry. Use 3 for the usual already-smoothed
AGES cubes. The default is 0. It declares one prior binomial pass without resampling
and does not smooth data. Generalised ALFALFA S/N uses combined-kernel FWHM, robust
moment 0 and maximised W50. Existing separable-WCS, beam-metadata and historical
library limitations remain. The Sum flux placeholder and wider functionality work
remain deferred. User launchers preserve keymaps and enable trusted project startup.
