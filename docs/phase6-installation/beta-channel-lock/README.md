# Survey failures and channel locking — 25 November 2026

Production-source changes for Rhys's next refinement batch. No extension,
installer, dependency installation, push or live-service test was performed.
Rhys subsequently confirmed channel locking in 3D/2D, with FITS shown/hidden,
and the corresponding cursor behaviour. These are accepted without further
changes. The checks below retain the implementation's offline evidence.

For a Whole Cube M33 region requesting Legacy Survey imagery, Rhys captured
`HTTP Error 404: Not Found` from the main CDS cutout endpoint. The main checkbox
remaining enabled is intentional for this response. The secondary failed and
was disabled, and the fallback supplied the image. The reason for the remote
404 and the secondary's error type have not been established.

## `viewer/survey_worker.py` and `surveys.py`

Survey metadata is resolved once per generation request, with a reusable
seven-day metadata cache. Each region needs its own image/cache lookup. Servers
recognised as unavailable are skipped on subsequent regions unless "Fix sources"
is enabled. This existing distinction is retained.

HTTP 401/403 access refusals and malformed CDS metadata/image responses now count
as unavailable sources. The previous classification could leave the main server
checked after such a failure while disabling a secondary that timed out. Valid
empty coverage, unsupported-dataset responses and ordinary request/field-size
refusals are still distinguished from unavailable services. Local file-access
errors are not reclassified as server outages.

HTTP 404 remains a request-specific failure: try the next source, retaining the
server for other images. It does not establish that the entire service is
unavailable. The [HTTP specification](https://www.rfc-editor.org/rfc/rfc9110.html#name-404-not-found)
defines the resource-level status and provides no response-speed guarantee.
This existing policy is retained, independent of the rapid response Rhys saw.
A brief explanation was added to
[the internal help](../../../FRELLED%206/docs/help/management-survey-mirrors.md).
The existing focused and source-policy checks already assert that a 404 does not
disable a source. No code or tests changed, and no checks were rerun for this
documentation/acceptance update.

CDS metadata requests now use a **10-second connection/read timeout**, previously
the general 60-second default. This is not a strict total wall-clock deadline.
Image-download time budgets and custom HiPS property requests are unchanged.
The client rereads cumulative progress after worker exit, avoiding a race in
which its last failure update could otherwise be missed.

[18 focused checks](mirrors.json) pass: access errors, retained request-error
classification, once-per-request metadata lookup across three regions, timeout
arguments, both persistent source checkboxes, normal/fixed retry policy,
malformed metadata and images, cache reuse and the final-progress race.
The [37 existing source-policy checks](source-policy.json) also pass, including
coverage/field-limit behaviour, tenth-opening resets, fixed choices and rendered
survey opacity. An initial focused assertion incorrectly expected each identical
region to require a fresh secondary download; it was corrected to allow validated
cache hits. No production cache behaviour was changed.

## `viewer/mapping.py` and `renzograms.py`

"Lock to channel" defaults **off**. Its row sits in the right-hand column below
"Spectral colour range". It remains available with "Single colour" selected.
Toggling it updates existing maps without regeneration or requiring region
selection. The choice is saved with the scene.

When enabled, the timeline filters renzograms in **both 2D and 3D**, whether
"Show FITS" is enabled or disabled. Channel means the spectral channel in every
view: sparse exports use the original XY channel indices, including when the
current view is XZ/ZY. Without an XY export, the full spectral index range is
used. With no Display cube, the frame selects the one-based Analysis channel.
This deliberately follows Rhys's requested first revision across both modes.

When FITS is shown in 2D, the existing unavailable-slice safeguard still hides
locked contours for a missing slice. With FITS hidden, that display-image error
does not hide the independently generated contour. With locking off, all
renzogram channels are available subject to the existing visibility controls.

The expanded [71 sparse-cube/geometry checks](renzograms.json) pass. These cover
default-off behaviour, all three projections, FITS visibility, 2D/3D modes,
frame changes, missing hidden FITS images, sparse original-channel indices,
legacy curve maps, visibility gates, editable geometry, transactional failure
preservation and save/reopen persistence. Scientific contour values and existing
numerical tolerances were retained.

The production panel draw was captured in an isolated review tab and the
[screenshot](mapping.png) was inspected. The checkbox is visible in the requested
right-hand column immediately below the spectral colour selector.

## `viewer/navigation.py`

Cursor slice locking now requires "Show FITS" as well as a valid 2D slice. This
condition is shared by frame-driven locking and perspective/orthographic click
placement. Hiding FITS leaves the cursor at its chosen position when the frame
changes; clicking uses its current view-space depth. Showing FITS restores the
usual slice lock independently of the renzogram checkbox.

The sparse-cube checks exercise frame-driven freedom/locking in XY/XZ/ZY.
Another [three GUI-context checks](click-depth.json) confirm hidden-FITS click
depth, absence of a cursor snap during that calculation, and visible-FITS slice
placement. The first GUI attempt lacked property registration for the script-free
fixture. A later depth assertion accidentally put the cursor behind the camera,
exercising the existing view-centre fallback. Registering before loading and using
a front-facing cursor resolved those harness issues without a production change.

Rapid-click handling was left unchanged. FRELLED copies the native cursor
bindings and adds no debounce timer. Rhys observes the same intermittent rapid
click behaviour in an ordinary Blender file; its exact interval was not measured.

## Check tools and isolation

`tools/check_beta_mirror_failures.py` and the updated
`tools/check_stage29_renzograms.py` retain the focused cases.
`tools/review_beta_channel_lock.py` uses the production draw function and the
saved test fixture. The runner now explicitly isolates the image repository and
management settings as well as user resources, temporary/application data and
working products. It checks anticipated paths below 240 characters.
All outputs are under `../Beta Release Testing/OS1/` (about **8 MiB total** with
the preceding batches and exploratory evidence). No cleanup was performed.

Nine affected/check Python files passed syntax parsing; scoped whitespace checks
passed. Task-owned Blender windows were closed. These are Windows Blender 5.2.1
checks. Native Linux and the reason the remote endpoint returned 404 remain unverified.
The known native executable is
`/home/rhys/Programs/blender-5.2.1-linux-x64/blender`.
