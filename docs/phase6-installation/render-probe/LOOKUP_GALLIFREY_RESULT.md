# Gallifrey lookup result and boundary verification

20 November 2026. Rhys returned the
[lookup report](evidence/lookup-r1/gallifrey-result.json) and manual observations.
The lookup improves Gallifrey's controlled display and is ready to become an
integration task. Production renderer and UI changes are not implemented by
this result assessment.

## Performance and manual observations

The three completed samples are F/L/F in ZY, 300 planes, pixel size 1, one Eevee
sample and opacity 0.1. View rotation, location, orthographic distance 750,
1574 by 906 viewport, display configuration and source identity match. No error
is recorded. Hardware remains GT 640/NVIDIA 470.256.02/OpenGL/Linux.

| Sequence | Median drawing-callback interval |
| --- | --- |
| F, existing shader | 134.67 ms |
| L, lookup shader | 80.42 ms |
| F, existing shader again | 135.23 ms |

L's interval is 40.3--40.5% shorter than the two F runs. F's return is consistent
with its first run. The protocol includes event scheduling and synchronous
readback and excludes final composition/presentation, so this is not an FPS
measurement. The result agrees with Rhys's readily apparent visual advantage.

Rhys also loaded M33 with a single matching projection in production FRELLED.
The lookup probe was unquestionably more responsive. It may be slightly slower
than earlier minimal probes, but repeated visual inspection could not establish
that difference confidently. Those earlier probes were separate runs and have
less display functionality, so no small cross-probe penalty is established.

Opacity adjustment is extremely responsive and all eight display presets appear
correct. Probe panels are highly responsive, whereas production FRELLED's GUI
is very sluggish on Gallifrey. The JSON retains one table update, about 9.2 ms
calculation and 12.7 ms total CPU work. It does not contain a timed slider sweep
or an independent measurement of panel latency.

These results support changing the shader first. Slower drawing can itself
delay handling of UI work, so better rendering may also improve the full GUI.
That remains an inference. Other panels, timers, scene features and update
handlers are still candidates if full-viewer lag remains after integration.
The observations do not identify a CPU architecture fault or establish a
hardware scaling law. No further settings matrix is required now.

## Narrow-range opacity finding resolved

The earlier [prototype report](LOOKUP_PROBE.md) reversed the direction of the
zero-opacity discrepancy. Reading the saved numerical render from the Windows
prototype validation establishes:

- Encoded PNG16 index **43690**, exactly two thirds of 65535.
- Logarithmic encoding 0.001--1 maps that value to **0.1**.
- The tested live range was **0.1--0.10001**. Its lower boundary should have
  zero opacity under the existing transfer definition.
- The existing F graph returned approximately **0.000149** alpha. L returned
  **zero**, agreeing with the independent reference.

The extra opacity is a small numerical residual in the existing GPU calculation,
not missing emission in the lookup. It is about 0.15% of the configured maximum
opacity 0.1. The narrow interval amplifies finite-precision differences. Matching
that residual by adding opacity to the lookup would move it away from the
defined transfer calculation. No lookup algorithm change was needed.

The new [focused checker](../../../tools/check_lookup_narrow_ranges.py) compares
lookup values against an independent Decimal calculation at 80-digit precision.
It uses direct physical-value/logarithmic equations rather than calling the
production remapping function for its expected results. The
[evidence](evidence/lookup-r1/narrow.json) retains **128 configurations and 1,664
point comparisons**, with widths 0.001, 0.00001, 0.0000001 and 0.000000001,
anchors near 0.01 and 0.1, both range directions, linear/logarithmic display,
and anchors at endpoints/interior positions. Neighbouring scalar indices and
the encoded endpoints are included. Maximum absolute alpha error was about
5.5e-9 against a declared 1e-7 tolerance. All cases passed, and the original
boundary is explicitly checked to have exactly zero lookup alpha.

This closes the identified boundary finding locally. It is not an exhaustive
test of every possible range or display mode. The earlier 65,536-value domain
tests and addressing checks remain relevant, and production integration still
needs feature/lifecycle coverage. Original EXR evidence and the user-supplied
JSON remain untouched. New numerical evidence uses `viewer.work_paths` beneath
the existing beta testing root.

## Accepted integration scope and UI requirement

Rhys prioritises a fully operational limited beta over maximum optimisation.
The direct GPU renderer remains desirable follow-on work. The next implementation
should integrate the lookup through the existing Eevee material path, retaining
the current graph for unsupported/unverified cases. Persistence, resource sharing,
opaque/paired/multivolume display, clipping and export/animation still need the
coverage set out in the earlier assessment. This report does not mark them done.

When modifying production code, also:

- Rename **Encoding controls** to **Encoding and performance controls**.
- Expose the native scene viewport pixel-size setting there, allowing the user
  to trade image quality for responsiveness. Preserve current saved/default
  values rather than changing the rendering resolution merely by adding a UI.
- Keep the existing help-file identity and let Rhys update its contents after
  implementation, as requested.

The current panel is `FRELLED_PT_encoding` in `viewer/encoding_controls.py`,
with its help-title mapping in `viewer/panel_help.py`. Blender's existing
`scene.render.preview_pixel_size` is already the setting used by the probes.
No duplicate rendering mechanism is needed for the new control. No production
panel, property, help text or renderer source was changed in this assessment.
