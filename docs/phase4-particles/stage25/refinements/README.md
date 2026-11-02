# Stage 25 minor cleanup refinements — 2 November 2026

Accepted by Rhys after all manual checks passed. Rhys confirmed the initial disabled loading controls, tooltip
changes and flight-mode flicker fix. These refinements finish the assigned minor
cleanup scope. One further significant feature and documentation work will be
assigned separately. Phase 4 is not marked complete.

## Changes

- The explicit particle "Cancel" button stops the worker and removes its
  component from the container, including when cancelling a reload. Rhys
  explicitly chose removal rather than keeping an unloaded entry. Other runtime
  cleanup paths retain component definitions. Tracking and runtime data are
  released before the collection entry is removed. The Cancel operator supports
  undo, and the remaining active-list index is kept in range.
- Standard Blender numerical entry/slider widgets are restored for regular and
  particle opacity/colour Min/Max. The custom formatted control module and its
  operators have been removed. Custom scientific-notation thresholds are dropped.
  A blank native label avoids the old internal-property-name tooltip heading.
  The saved float values, ranges and existing transfer updates are unchanged.
- Help icons for "Advanced camera/animation control" and "Animate ALL THE
  THINGS!" now occupy a right-aligned row at the top of their panel bodies. They
  are absent from collapsed headers.
- Plain A in FRELLED's object-mode 3D viewport uses Blender's existing select-all
  toggle. If the resulting selection is empty, the active object is also set to
  None. This uses an addon keymap entry with a FRELLED-only poll, preserving normal
  behaviour outside the viewer and in other editing modes. Saved keymaps and
  preferences are not changed.
- "Particle display" now has `DEFAULT_CLOSED`. Existing saved/user panel state
  can still override Blender's default.

The initial custom-widget tests invoked the drag operator directly. They did
not establish that clicking the actual button reliably entered typed-input mode.
Rhys's real UI result supersedes that earlier usability conclusion. The current
test drives the native field with actual window mouse/key events.

## Validation

The maintained runner passed `stage25_cleanup`, `stage25_cleanup_viewport` and
`particle_display_controls`. The final viewport recheck includes the native-label
adjustment. Only M33 was opened as a FITS input. Tiny text fixtures exercise
particle animation handoff. The accepted Fly/clipping checks were not repeated.

- [Background](background.json): **20 assertions**, including process shutdown,
  container removal, loaded-reload cancellation, worker errors, M33's 5,633,920
  particles, sequence gaps/count changes, Single metadata, scoped select-all,
  active-object clearing, locked-object exclusion and lifecycle cleanup.
- [Viewport](viewport.json): **20 assertions**, including actual A-key toggling,
  typing `0.001234` into the actual native opacity Min field, cancellation and
  component-list removal. Native operator registration/default panel states and
  absence of header help callbacks are also checked.
- Existing particle display controls: **34 assertions**, including transfer
  numerics and M33 save/reopen. [Focused run](focused-regressions.json),
  [final viewport run](viewport-regression.json) and
  [inventory audit](inventory-audit.json) retain the results. The full suite was
  not run.

Inspected [native entry](native-typing.png), [native tooltip](native-tooltip.png),
[collapsed Figure panels](figure-help-collapsed.png),
[expanded Figure panels](figure-help-expanded.png), and the
[empty cancelled container](cancelled-list.png). The native field was entered
using Ctrl-click, text selection, key events and Enter, with its saved value
checked afterwards. The particle panel was initially collapsed without a test
override. Test-only overrides collapse other panels to keep relevant controls
visible in the 1600x1000 test window.

Disposable logs remain in the temporary `FRELLED-stage25-refinements` and
`FRELLED-stage25-native-final` working roots. The maintained template, launchers,
scientific inputs and user preferences were not changed. No unrelated bug fixes
were included.
