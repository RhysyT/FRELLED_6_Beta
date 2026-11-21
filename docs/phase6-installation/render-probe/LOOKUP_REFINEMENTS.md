# Colour-state and interface refinements

21 November 2026. Rhys confirms the modified-image exit warning and duplicate
installed/source console messages are gone. This pass addresses the remaining
precision/mode colours and storage notification. No Linux package was built in
this pass.

**Accepted by Rhys later on 21 November**, at source checkpoint `e6e19c4`.
He confirms the visual appearance, first-use/independent 2D/3D colour behaviour
and full → half colour preservation. Grey boxed menus are acceptable and no
further styling or radical colour changes are warranted. Final local testing is
the next conversation's scope. A Linux ZIP rebuild still awaits a request.

## Precision and first-use colour schemes

`encoding_controls.half_changed` now stashes the live appearance before
`volumes.update_all` reapplies the stored banks. Previously, loading Grey and
then choosing Viridis left the stored 3D bank at Grey until another operation
stashed it. Precision changes first updated the live graph, then overwrote its
parameters with that stale bank. The menu still said Viridis. This was not a
half-precision lookup-table calculation error.

The earlier follow-up fixture selected Viridis **before loading**, so its initial
bank also held Viridis and missed the reported case. The new regression loads
Grey, changes the live scheme afterwards, and explicitly demonstrates the Grey
shader control when the new stash is omitted. With the fix enabled, the actual
half-precision checkbox retains colour in the already-drawn M33 viewport.
Screenshots avoid offscreen render-init updates that could refresh appearance
and conceal a live-view problem. The real viewer tick remains active.

`volumes.py` tracks each volume's used colour modes. A first switch copies the
current scheme to the unvisited mode. Once both modes have been used, their
schemes remain independent across switching, reload and save/reopen. Only the
scheme is seeded, not opacity, transfer limits or other mode-specific appearance
settings. Older saved viewers infer previous use from retained mode geometry.
The separate-image-variant assembly path marks successful mode activation too.

The retained [API report](evidence/lookup-refinements/api.json) contains twelve
behaviour assertions from a successful fifteen-assertion source run. Three
low-impact style/metadata assertions were subsequently removed from the maintained
checker. It covers the failing stale-bank mechanism, full → half, first-use
inheritance in both directions, independent subsequent choices, reload,
save/reopen and separate variants. The [native report](evidence/lookup-refinements/gui.json)
passes eleven checks, including the real half checkbox, changed-after-load
precondition, live viewport chroma and native 2D/3D buttons.

Inspected [half precision](evidence/lookup-refinements/half-live.png) and
[first 2D entry](evidence/lookup-refinements/first-2d.png). No transfer mathematics,
scalar encoding, FITS data or durable image repository was changed.

## Storage notification

The title is **Central image storage – file size notification**. Requested width
is halved from 600 to 300 UI units. Proportional text measurement uses the known
dialog width and display scale. Stacked native confirmation controls avoid
Blender expanding two equal-width footer buttons around the long action label.

The preferred **Open project management** action is brighter green. Its tooltip
is Rhys's requested text. Native confirmation closes the notification before a
short deferred callback selects "FITS Management". There is one **Close** button,
with no extra "Cancel". The selected suppression checkbox is retained on either
dismissal path. The [two notification checks](evidence/lookup-refinements/notification.json)
exercise the preferred action and closing without opening management. Inspected
[the compact notification](evidence/lookup-refinements/storage-notification.png)
and [the dismissed popup with management visible](evidence/lookup-refinements/notification-dismissed.png).

## Interface contrast choice

Filled grey unselected toggles, green file buttons, lighter help backgrounds and
visible disabled 0.0/1.0 range placeholders were inspected in
[the blank viewer](evidence/lookup-refinements/empty-controls.png). Placeholders
do not create live-range values or alter scientific loading defaults.

Rhys selected **filled grey toggles with grey boxed menu entries** after comparing
the available compromises. Stock menu drawing retains text and hover feedback.
The result deliberately has grey boxes,
rather than claiming to match the unboxed standard Blender menus. Unembossed
variants lost hover feedback or text and were discarded. Green file buttons,
bright preferred actions and lighter neutral controls remain distinct. No broader
replacement of Blender's UI machinery is proposed.
The [menu capture](evidence/lookup-refinements/file-menu-hover.png) retains a
hover highlight. No extra menu-class overrides are retained. A broad experimental
override caused an isolated Blender access violation in `menu_contents` and was
removed. The task-owned failed process was closed. Other unsuccessful variants
and the initial draw-region measurement error remain in the disposable evidence.

## Output inventory and development route

The [inventory](evidence/lookup-refinements/output-inventory.json) measures only
the named task-owned folders. No deletion was performed.

| Location below `../Beta Release Testing/` | Approximate size | Retention |
| --- | ---: | --- |
| `B4/lk1/`, excluding `packages/` | 2.15 GB | Disposable build staging. The authoritative source is in Git. |
| `B4/lk1/packages/` | 1.53 GB | Keep the requested ZIPs and their checksums. |
| `LF1/delivery/` | 190 MB | Disposable extracted copy of the Linux delivery. |
| Rest of `LF1/` | 18 MB | Small previous check fixtures and logs, useful through Monday. |
| `LI1/` | 76 MB | Initial integration fixtures, useful through Monday. |
| `LR1/` | A few MB | This refinement's isolated checks. |

The source launcher in `FRELLED-dev/FRELLED 6` remains appropriate for ordinary
development testing. It imports the authoritative checkout. The extension route
is a separate packaging/integration check and is not required for each source
refinement. The named disposable staging/test folders are not the normal working
folder or central image repository. Old diagnostic scripts referring to removed
fixtures would need their inputs regenerated. Keeping the small fixtures through
Monday is useful. The multi-GB staging copies are rebuildable and are not needed
for that review. Cached dependency downloads were not part of this cleanup scope.
