# Particle view and camera tracking — 27 October 2026

## Behaviour

The compact "Track" toggle shares the existing source-file row. One component
can be tracked per scene. Enabling another component turns the preceding one off.
The current frame's component-wise median is mapped into displayed Blender
coordinates, including spectral stretch, and assigned to an invisible,
unselectable empty. A single-particle source therefore gives its exact position.
Hidden components can still supply tracking positions.

Blender's normal object view lock follows this empty. Orbit and zoom remain
available. On activation, regular 3D views frame a sphere containing the nearest
90% of particle centres, with 10% framing margin and allowance for viewport
projection/aspect. A nearest-rank radius avoids interpolating towards distant
outliers. Later frames preserve the user's rotation and zoom. Single-point or
collapsed distributions retain their current zoom. Existing camera views retain
their camera framing. Camera distance and projection are not adjusted by "Track".

If exactly one region is selected at activation and it already owns a figure
camera, that camera follows the same target. The attachment remains with that
camera after selection changes. A camera is never created by tracking. Its target
X/Y/Z controls are grey-disabled, and their setters reject changes while attached.
Camera rotation and distance remain available subject to their existing animation
rules. Region-relative offsets are kept untouched, so turning tracking off
immediately restores the former camera target definition. The region itself is
not moved. An unattached camera retains its ordinary behaviour.

Newly loaded/saved tracking state does not repeat initial framing. Reloading data
refreshes the median. An unreadable source releases tracking. Disabling tracking
or removing the component deletes the empty and removes the camera override.
Prior viewport object/cursor locks are restored within the live session, and an
otherwise unlocked view remains at its last target. Camera binding and tracking
survive project reopening, undo/redo and add-on re-registration. A deleted tracking
empty is rebuilt from the source. Sequence gaps use the reader's held frame.

## Implementation

- `viewer/particle_tracking.py`: empty ownership, cached medians, initial framing,
  viewport locks, camera attachment and cleanup. Medians are recomputed when the
  source, frame or stretch changes, rather than for appearance-only edits.
- `viewer/particles.py`: saved toggle and camera pointer, source-row UI and removal.
- `viewer/particle_runtime.py`: tracking alongside frame/reload/restore lifecycle,
  including invisible tracking components and source-load failure cleanup.
- `viewer/camera_animation.py`: refresh tracking before camera application, use
  the median as an override, protect offsets and disable the target controls.

No viewer template, launchers, input tables or scientific data were changed.
FITS/particle occlusion remains the previously accepted low-priority limitation.
Full particle help remains a placeholder. Rhys subsequently confirmed that
tracking works as expected with particles and a single moving-coordinate file.

## Validation

[Background checks](background-checks.json): **39 assertions passed**, covering
median versus mean with extreme outliers, all coordinate axes/stretch, distant
movement, one-particle files, hidden sources, camera binding/restoration, blocked
setters, editable camera orbit, selection changes, component switching, deleted
empty recovery, saving/reopening, registration cleanup, component removal,
sequence gaps, GPU/native/SPH display and unreadable-source cleanup.

[Viewport checks](viewport-checks.json): **14 assertions passed** with a native
Blender 5.2.1 window and isolated preferences. Perspective and orthographic views
both enclosed 90.909% of the 1,100-particle fixture (100 distant outliers). Actual
orbit/zoom operators remained available and their results survived subsequent
frame changes. Undo/redo restored ownership without duplicate empties. Playback
readback at viewport draw time gave a maximum centring error of **0.004721 pixels
over 61 draws**, and remained centred after playback stopped.

Screenshots were inspected: [source-row toggle](track-control.png),
[translated frame](tracked-frame2.png), and
[disabled camera target controls](camera-target-disabled.png). The helper empty
does not appear in the viewport. The ordinary test region remains selectable.

[Maintained regression selection](regression-results.json): **five entries passed**:
`particle_tracking`, `particle_sequence` (the Stage 20 fixture prerequisite),
`stage20_nbody`, `stage21_sph` and `stage20_single_ux`.
The new background check is registered in `tools/regression_manifest.json`.
The GADGET converter and native tracking-review utility have manual-validation
dispositions. The inventory audit passes at 383 tools and 121 check entries.
The complete 121-entry suite was not run.

Disposable projects, sources and final logs are retained under
`../User Stuff/Testing/Stage24 particle tracking/`. An initial background
test used the wrong ID-property type for its stretch fixture and was corrected.
Initial GUI attempts encountered fixture naming, stale scene references after
undo, and first-run/splash/unsupported-option problems. One playback check read
the view matrix between redraws and was replaced with actual draw-time readback.
The particle region fixture was changed to wireframe to expose its interior.
These were test-harness corrections. Final checks and unobscured screenshots are
the retained evidence linked above. An early direct Stage 20 run lacked its
sequence fixture. The successful maintained-runner selection prepared it normally.
