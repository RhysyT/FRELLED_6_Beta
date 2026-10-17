# Multi-volume help review — 15 October 2026

## `help/display-volumes.md`

### Re-check after revisions

Re-read the revised help and checked the relevant source. This review did not
edit the help or application code, run Blender, or inspect a rendered help window.

**Accepted wording and scope:** The existing sentence about system-dependent
performance and no intrinsic count/size limit is clear in context. The proposed
file-count-only replacement is withdrawn. Rhys prefers the practical ordering
description and its note that ordinary display settings are usually more useful.
Do not require the detailed depth/coincident-slice explanation in introductory
help. The earlier technical explanation below is reference, not an open request.
The revised dimension requirement, no-alignment/resampling statement, secondary
replacement explanation, and mention of disabled velocity colouring address the
main earlier points.

**Further accepted decisions:** Rhys retains “velocity maps don't work” and
“full independent control”. Do not treat these as outstanding wording or grammar
corrections. He considers the mode transitions sufficiently clear from the rest
of the description, so no additional transition explanation is requested. The
latest revision fixes the malformed parenthesis and explicitly calls the
mode-specific data ranges “displayed” ranges, which is sufficient here.

Remaining functional point:

- **Line 17:** the sentence includes all of “Advanced display controls”, but
  “Spectral stretch” is shared across files. A short exception is sufficient:
  “'Spectral stretch' applies to all files.”

Remaining spelling/layout:

- The saved revision fixes “priority” and “adjusting”. No outstanding spelling
  corrections from this review remain.
- Put blank lines before introductory numbered items at lines 4–5 so the help
  reader displays them as separate paragraphs.

Evidence: `viewer/ui.py:551–599,648–659,695–697`,
`viewer/volumes.py:109–123`, `viewer/modes.py:187–206`,
`viewer/components.py:6–7`, `viewer/catalogue_help.py:79–88`.

### First pass (historical)

Reviewed against [TechGuide.md](../../docs/TechGuide.md) and current external
Python source. This is a source-based review, without running Blender or visually
inspecting the help window. The help file and application code are unchanged.
The other Display help sections remain accepted. Rhys's accepted decisions about
the simple introductory opacity example and phase 6 opacity mathematics apply.

The core explanation agrees with the implementation: primary opacity plus
secondary colour in 3D component mode, independent overlays in multi-volume mode,
fixed component roles when reordering, primary-colour fallback when the secondary
is hidden, disabled multi-file heightfields, and separate live appearance settings
for 2D and 3D. The density/temperature example is useful. The informal language
does not need removing.

### Corrections and useful short additions

1. **Line 7 — dimensions and alignment are requirements.** “Should have exactly
   the same dimensions” understates the dimension check, which rejects mismatched
   inputs. Matching world-coordinate systems is also weaker than matching pixel
   and channel locations. Even two RA/Dec cubes can have different sky centres,
   pixel sizes or channel sampling. Alignment matters to the scientific meaning
   of an overlay whether or not the user displays world-coordinate labels.
   Suggested wording: “All cubes must have identical dimensions and already be
   aligned on the same spatial and spectral grid. FRELLED checks dimensions but
   does not automatically align or resample the cubes.” The system-dependent
   performance caveat is useful. The original count/size wording is now accepted.
   The earlier proposed file-count-only alternative is withdrawn.
   Evidence: `viewer/jobs.py:108–115`, `viewer/volumes.py:198–212,282–291`.

2. **Line 13 — qualify the ordering effect.** In independent multi-volume
   display, upper entries are composited over lower ones at coincident slice
   positions. In 3D, slices at different positions still follow physical depth.
   Reordering does not change the current 3D component result, although the
   implementation still rebuilds it. Suggested wording: “In 'Multi volume',
   upper files have display priority where slices coincide. In 3D, physical depth
   still determines the order of slices at different positions. Reordering does
   not change the opacity/colour roles or the displayed result in 'Multi
   component', but currently still requires a refresh.” The refresh description
   may remain informal. These are automatic rebuilds using cached slice images,
   not a request for the user to export the FITS data again.
   Evidence: `viewer/volumes.py:261–293,311–355`,
   `viewer/geometry.py:438–457`, `viewer/components.py:10–11,35–53`.

3. **Line 15 — the selected row controls appearance, not every setting.**
   Viewing mode, projection, spectral stretch and common slice sampling belong
   to the combined display. In component mode, selecting the secondary row also
   leaves the file path and export bounds in “Main data controls” pointing to the
   primary. Suggested wording: “Select a row to adjust that file's appearance in
   'Display controls' and 'Advanced display controls'. Viewing mode, projection,
   spectral stretch and slice sampling are shared.” If the loading workflow is
   described in this panel, add that “Main data controls” reloads the primary in
   component mode, while “Load selected file” loads/replaces the secondary.
   Evidence: `viewer/volumes.py:93–123,191–195`,
   `viewer/ui.py:292–294,551–599`.

4. **Lines 11 and 19–23 — describe the buttons for changing modes and replacing
   the secondary.** A brief instruction to choose “Multi component” or “Multi
   volume” using the buttons above the list would help a new user act on the
   explanation. In component mode, once two files are present, “Load selected
   file” replaces the secondary rather than adding a third. The two-file limit
   is correctly stated, but this button behaviour is worth making explicit.
   Evidence: `viewer/ui.py:292–294,520–538`, `viewer/volumes.py:191–201`.

5. **Line 23 — the claim that all single-file controls function needs an
   exception.** “Velocity colour map” is disabled whenever multiple files are
   loaded, in both viewing modes. This applies even when some files are hidden.
   Add a short exception alongside the heightfield limitation already stated.
   Evidence: `viewer/ui.py:695–697`, `viewer/volumes.py:156–158`.

6. **Line 25 — explain the 2D transition and distinguish display limits from
   export limits.** Suggested addition: “Switching from 'Multi component' to 2D
   displays the files as independent translucent overlays. Returning to 3D
   restores their component roles. All files show the same slice index.” In 2D,
   opacity controls remain available for each overlay, unlike a single opaque
   slice. This is a useful sentence because the single-file 2D help explains
   that those controls are disabled. “Different” consequently has a practical
   purpose here. The final statement about independent 2D/3D data levels should
   explicitly refer to **live display ranges**. Export limits belong to the file
   and are shared by both modes.
   Evidence: `viewer/components.py:6–7`, `viewer/volumes.py:268,113–119`,
   `viewer/modes.py:111–151,187–206`, `viewer/ui.py:565–599`.

### Typos and layout

| Line | Existing | Suggested |
| --- | --- | --- |
| 5 | overlay an an | overlay an |
| 5 | indpedendent | independent |
| 21 | is determine | is determined |
| 23 | full independent control | fully independent control |

Put blank lines before each introductory numbered item at lines 4–5. The help
reader joins consecutive lines into one paragraph, so the current two items lose
their separation. References to the buttons should use the displayed names
“Multi component” and “Multi volume”, although hyphenated forms are fine in
ordinary prose. Evidence for paragraph joining: `viewer/catalogue_help.py:79–88`.

### Useful material for a separate workflow guide

A short density/temperature example could show choosing suitable export ranges
for each incoming cube, selecting each row to adjust appearance, switching between
the two combination methods, and checking the 2D overlay. The current “Load
selected file” uses the export range currently entered in “Main data controls”,
so an incoming temperature cube may need very different limits from a density
cube. This is useful practical guidance without adding shader or cache details
to the panel help. Evidence: `viewer/jobs.py:79–84,116–119`.
