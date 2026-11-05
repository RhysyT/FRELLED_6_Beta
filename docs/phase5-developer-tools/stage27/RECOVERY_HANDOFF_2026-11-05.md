# Stage 27 recovery cosmetics — shutdown handoff

Historical interruption point: work resumed and the final regular-font screenshots
were reviewed. Scoped checks and the local checkpoint followed. See the
[current refinement report](README.md#recovery-cosmetic-refinement--5-november-2026)
for the resulting state. The pending actions below describe the shutdown state.

## Resume point

Rhys requested this handoff on 5 November 2026 to shut down his computer.
The accepted functionality is at commit **9e55a5d**, branch phase3-project-assets,
eight commits ahead of origin. The current cosmetic changes are **uncommitted**.
No push is authorised. The development blend remains restored to Git.

The latest regular-font native UI run passed, but its final screenshots still
need visual review. Do not mark the cosmetic pass complete yet.

## Request and clarification

Fix deletion wrapping and the prematurely wrapped recovery-status message.
Make the recovery popup 450 UI units wide, matching Inspect. Put the FITS label
above its field. State that regeneration uses previous settings. Remove the
“Other sets remain listed…” and “Regeneration starts…” text, the no-op Continue
action and the changed/moved-source checkbox. Use central/project destination
toggles and the supplied tooltips. Rename Locate's field “Images directory”.

Screenshot reference: C:/Users/rhysy/Desktop/Screenshot.png.
Rhys clarified that premature wrapping occurs at the **regular font size**.
Larger-font testing was only extra QA in isolated configuration, never a change
to his preferences. Prioritise normal-font visual review.

## Changes on disk

In FRELLED 6/viewer/project_management.py:

- Recovery width 760 → 450. Locate/Regenerate are the only actions.
- Labels sit above identifier/path fields. Requested text/tooltips are applied.
- Destination is a central/project toggle. Project is disabled without a project
  folder and validated on Apply.
- UI Apply passes accept_changed=True. A blank replacement uses the recorded
  FITS source. The low-level recovery API and compatibility/multi-export guards
  remain unchanged.
- Successful Locate now clears the stale missing-image status when all sets are
  available. This additional small bug fix was explained to Rhys.
- Popup wrapping measures proportional text in configured dialog units rather
  than unreliable invoking-popup dimensions. Final padding was reduced from 32
  to 8 UI units to avoid needless regular-font filename breaks.
- Panel status uses measured sidebar width and View2D zoom, replacing the fixed
  48-character wrapping.

In tools/review_stage27_management.py:

- FRELLED_RECOVERY_REVIEW=1 selects focused native recovery checks.
- Tests click Delete inside Inspect, cancel recovery, Locate a renamed bundle,
  and regenerate real PNGs to both destinations using previous settings.
- A replacement FITS source is accepted without the removed checkbox and receives
  a new export identity.
- FRELLED_RECOVERY_LARGER_FONT=1 is optional stress testing. It was **unset in the
  final run**. Regular-font review is the priority.
- Repeated runs centralise their loaded fixture and choose a fresh replacement
  filename. Only isolated TEMP fixtures are moved.

Roadmap.md already had three added lines at the start. They were not read or
altered. Standing instructions permit including them unchanged in a checkpoint.
No supplied FITS inputs, user projects, normal preferences/settings or development
blend were changed. image_recovery.py is unchanged.

## Completed checks

- [97 integration assertions](recovery-refinement-blender-checks.json) passed.
- [Five focused native checks](recovery-refinement-gui-checks.json) passed with
  zero audited draw errors. Both actual regeneration workers preserved previous
  settings. Cancel, Locate, both destinations and a replacement source were tested.
- [Final regular-font log](recovery-refinement-gui.log). The test-owned Blender
  window exited normally. No task-owned check remains running.
- Earlier regular/larger-font screenshots were inspected. The final margin
  adjustment followed that inspection. The final regular-font screenshots below
  have been copied into this repository but **not yet visually reviewed**.

## Final screenshots to inspect

- [Deletion](recovery-refinement-delete-nested.png)
- [Locate](recovery-refinement-recover-locate.png)
- [Regenerate/project](recovery-refinement-recover-regenerate-project-default.png)
- [Regenerate/central](recovery-refinement-recover-regenerate-central.png)
- [Replacement source](recovery-refinement-recover-replacement.png)
- [Central status](recovery-refinement-recovered-central-status.png)
- [Project status](recovery-refinement-recovered-project-status.png)
- [Initial status](recovery-refinement-recovered-status.png)

Detailed disposable fixtures remain at %TEMP%/FRELLED-stage27-recovery-final/.
The evidence linked above is preserved independently of TEMP. The full regression
suite was not rerun.

## Next actions

1. Review the final **regular-font** screenshots for clipping, early line breaks,
   label placement and toggle appearance. Adjust only relevant layout if needed.
2. Inspect the source diff, run scoped syntax/whitespace checks, and normalise any
   trailing blank lines in retained logs before staging.
3. Update Stage 27's main report and the current handoff. Preserve older evidence.
4. Create a local checkpoint when review is complete. Existing Roadmap edits may
   be included unchanged. No push. Mention the successful Locate status correction.

For another GUI run, use the existing isolated config and maintained review script
with FRELLED_CHECK_DIR, BLENDER_USER_CONFIG, FRELLED_RECOVERY_REVIEW=1 and
--enable-event-simulate. Leave the larger-font flag unset. Use the approved external
Blender installation. Fresh integration fixtures can be generated with
tools/check_stage27_management.py, but do not repeat the 97 checks without a
relevant source change or unresolved concern.
