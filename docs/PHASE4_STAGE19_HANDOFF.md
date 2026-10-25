# Phase 4 handoff — Stage 19 GUI design

**Update, 25 October:** Stage 19 is accepted complete, including the
[particle GUI](phase4-particles/stage19/README.md) and
[vector GUI and subsequent-stage contract](phase4-particles/stage19-vectors/README.md).
Next is Stage 20 (N-body implementation) in a new conversation initiated by Rhys.
The contract includes particle pixel coordinates and spectral stretch. The remainder
below preserves the original pre-implementation handoff.

24 October 2026. Rhys reviewed the particle/vector demos and accepts Stage 18 as
complete. **The next conversation is for Stage 19 GUI design.** This document
prepares that conversation; it does not begin implementation.

## Roadmap and next scope

Only the Phase 4 section of [Roadmap.md](../Roadmap.md#phase-4--n-bodies-and-vectors)
was reviewed. Its order is coherent. GUI design comes first because an agreed,
usable interface makes the subsequent rendering work easier to test, and Rhys
expects this stage to require the most direct iteration with him.

| Stage | Scope |
|---|---|
| 18 | Prototyping and feasibility — accepted complete |
| 19 | GUI design — next |
| 20 | N-bodies |
| 21 | Fuzzy particles |
| 22 | Vectors |
| 23 | FITS integration testing |
| 24 | Real simulation files |
| 25 | Cleanup, miscellaneous testing issues and GitHub backup |

Stages 20–23 can use synthetic data. Stage 23 may complete even if fuzzy/FITS
overlay is limited, provided the behaviour is tested and documented. Real files
are deliberately deferred to Stage 24. The roadmap is not authorisation to run
every later stage or push the branch now.

Begin Stage 19 with AGENTS.md, [CURRENT.md](CURRENT.md), this handoff and the Phase 4
roadmap section. Inspect relevant maintained UI/property/registration code narrowly.
Agree panel placement and component workflow with Rhys, build a usable GUI
scaffold, and inspect it in Blender. Iterate on the actual interface. Keep the
rendering integration for Stages 20–22. Later-stage actions must remain clearly
identified placeholders rather than pretending data has been loaded/rendered.
Full help entries remain Rhys's work by default. Consult the project-storage
report before any changes to saves or asset ownership.

## Accepted direction and proposed interface

- **N-bodies:** GPU rectangles are preferred. Retain native points for their useful
  behaviour with transparent FITS slices. Proposed controls are size, base/property
  colour, overall transparency and representation choice.
- **Fuzzy particles:** GPU rectangles only. Proposed controls are base/property
  colour, visual halo profile, and fixed size or supplied kernel size multiplied
  by a factor. Kernel conventions such as h versus 2h still need definition.
- **Vectors:** Rhys likes both appearances and has selected **GPU vectors** for
  implementation. Native solid vectors remain comparative evidence, not a
  requirement for a production method selector. GPU vectors already demonstrate
  optional heads, length/width and magnitude colour.
- Multiple independently configured components are desired. Sources may contain
  additional property columns. Production formats and column mapping are undecided.
- Include external frame-sequence loading and animation in the GUI discussion.
  Component time and its relationship to existing display animation remain undecided.
- Count controls remain Phase 5 work. Do not add them to Stage 19. One million
  logical particles is the internal test ceiling, not a universal supported capacity.

Rhys suggests separate n-body/fuzzy containers, perhaps in their own panel rather
than as special map types. A dedicated panel is a reasonable recommendation,
**not an approved layout**. Vector organisation also needs agreement.

He observed native-point ghosting while orbiting, absent from GPU rectangles.
This is user feedback; its cause has not been isolated. Do not continuously update
inactive native/GPU alternatives. Build on demand is the simpler default candidate.
Retaining and refreshing on selection saves modest repeat-switch time and could
be an optional cache later, rather than another required GUI choice now.

## Technical work to reuse

These source/evidence links are durable. There is no need to repeat feasibility
work before implementing Stages 20–22.

| Work | Evidence and source |
|---|---|
| APIs, alternative approaches, native camera renders, vector timings | [Initial report](phase4-particles/README.md), [prototype](../tools/phase4_feasibility.py) |
| Sharp/soft GPU rectangles, native fallback, switching, mixed displays | [Follow-up report](phase4-particles/round2/README.md), [source](../tools/phase4_round2.py), [summary](phase4-particles/round2/summary.json) |
| Vector appearance, heads, width/length/colour and external vector frames | [Vector report](phase4-particles/vectors/README.md), [source](../tools/phase4_vector_demo.py), [checks](phase4-particles/vectors/validation.json) |

For Stage 20, `QuadRenderer` in `phase4_round2.py` is the successful texture-backed
instanced-rectangle method. Sharp pixel/world-size and soft styles share data.
Do not confuse it with the earlier `gpu_points` experiment, which used GPU point
primitives and did not demonstrate the same advantage. `Display`/`NativeRenderer`
show switching/fallback but are not production lifecycle designs.

Stage 21 can reuse the same rectangle approach with individual radius/colour and
a soft radial profile. Multiple profiles and overall particle opacity still need
implementation and checks. Stage 22 can reuse `GPUVectors` in the vector demo,
which accepts explicit position and directional-component arrays. Larger vector
performance tests are in the initial report.

Reuse algorithms rather than copying demo controls/registration/fixture loaders
wholesale into FRELLED. Production GPU handlers need registration, cleanup and
save/reopen handling. Native alternatives should consume the current source
snapshot, not a separate mesh for every simulation frame.

## Evidence and limits

On the RTX 2060/OpenGL setup, five-second warm-cache playback measured about
60/26 fps for sharp or soft GPU particles and 53/15 fps for native points at
100k/1m. Half-native/half-GPU cases measured 47/12 fps (sharp) and 52/15 fps (soft).
Initial GPU vector tests measured 57/16 fps. These are short synthetic tests on
one computer, not long-sequence or cold-storage measurements.

At 1m, repeated GPU→native switching including redraw took 56 ms on demand,
49 ms retained/stale, or 27 ms keeping both current. Keeping both current reduced
GPU playback from 26 to 14 fps. First native use took 244 ms. Preparation stayed
below one second in these tests; Rhys judged switching effectively instantaneous.

Native points showed expected attenuation behind transparent test planes. GPU
particles respected opaque depth but did not interleave with transparent slices.
These were surrogates, not FRELLED FITS integration. Opacity, scientific colour
management, figure/camera export, project lifecycle, real formats, long sequences
and other hardware/backends remain open. Visual halos are not normalised SPH maps.

## Demos and checkout

Launchers: [fast particles](../tools/Open_Phase4_Fast_Points.cmd),
[switching](../tools/Open_Phase4_Switching.cmd),
[mixed particles](../tools/Open_Phase4_Mixed.cmd),
[vectors](../tools/Open_Phase4_Vectors.cmd). Their controls are in the Tool tab of
the N sidebar. Actual launchers were checked, and reports retain screenshots/JSON.
Disposable fixtures/configs use `%TEMP%/FRELLED-phase4` via `viewer/work_paths.py`.
Recreate disposable fixtures if missing; source/evidence remain in Git.

Continue in `FRELLED-dev` on `phase3-project-assets`. Phase 3 is accepted and backed
up as `phase-3-complete`; `main` retains Phase 2. Studies are local commits
`a77fbb4`, `75d2587` and `323ddc0`, not pushed. Maintained code/template are unchanged.
Rhys's current Roadmap.md edits are his work; preserve them and do not edit/reset
the roadmap. Use local commits for meaningful versions. Push only when requested.

Suggested opening request:

> Read AGENTS.md, docs/CURRENT.md and docs/PHASE4_STAGE19_HANDOFF.md. Begin Phase 4
> Stage 19 GUI design only, following the Phase 4 section of Roadmap.md. Agree
> the component workflow and panel layout with me, then build a usable scaffold
> for testing. Reuse the linked experiments for later stages. Keep rendering
> integration for Stages 20–22 and count controls for Phase 5.
