# Display help review — 15 October 2026

**Status:** Rhys is satisfied with the revisions and accepts the reviewed Display
help sections. Findings below record the earlier review stages, not outstanding
acceptance requirements. Multi-volume help remains outside this review.

## Re-check after Rhys's revisions

Re-read all six current Display help files, excluding multi-volume, and checked
the relevant source again. The review did not edit help files or application code,
run Blender, or visually inspect help windows. The first-pass findings below are
retained as historical context and refer to the earlier text/line positions.

The range reversal, neutral brightness/contrast, default spectral scaling,
per-slice heightfield noise, optional vertex limit, sparse export/import coverage,
preview's persistent projection choice and leftover placeholder have been
addressed. The added explanation that Auto import restores defaults is adequate
for the concise panel help. The unchanged velocity description remains broadly
consistent with the source. Additional detail from the first pass is optional.

### Remaining functional wording

1. `help/display-main.md:17`: “everything above it” follows “the lower value”,
   which makes the upper clipping boundary ambiguous. Use “everything above the
   upper value will be shown at the maximum colour and allowed opacity level”.
   Also change “Display controls” **tab** to **panel**. A useful short addition to
   line 19 is “The live display ranges stay within the exported limits. Widen
   those limits and reload if you need a wider range.”
2. `help/display-controls.md:15`: the individual “Opacity” slider is disabled
   in single-file 2D. It is the **Min/Max range labelled “Opacity”** that controls
   colour when “Different” is off. Suggested replacement: “For a single FITS file
   in 2D, slices are opaque and the 'Opacity' and 'Clip alpha' controls are
   disabled. The Min/Max sliders under 'Opacity' control colour until you enable
   'Different' and use the separate 'Colour' range.”
### Accepted scope and the 2D “Different” option

Rhys accepts the simple introductory transparency example without stipulating
zero Min, linear mapping or neutral brightness/contrast. This is no longer an
outstanding help-panel correction. Rhys has added the non-additive opacity
explanation to the phase 6 technical-documentation roadmap. Treat that detail as
deferred, not a requirement to expand the introductory help. The roadmap was
neither read nor edited by this review.

For a single FITS file in 2D, “Different” adds no new display capability. Off
uses the Min/Max and Log controls under “Opacity” for colour. On uses the
separate “Colour” Min/Max and Log, while disabling the opacity range. The first
enable copies the linked settings. Later toggles can switch between two retained
colour mappings, but there is no simultaneous transparency/colour separation
because the slice is opaque. 2D and 3D already retain separate appearance settings.
With multiple FITS files in 2D, transparency is used to overlay the slices, so
independent opacity and colour mappings have a practical purpose.
Evidence: `viewer/ui.py:87–99,565–599`, `viewer/geometry.py:172–173,282–285`,
`viewer/modes.py:187–194`, `viewer/volumes.py:268`.

### Opacity-combination reference for phase 6 (deferred)

“Builds up” was a vague description of transparency blending. Each slice lets a
fraction 1 - alpha of the background through. Fractions transmitted through
successive slices multiply, so their combined opacity is
`1 - product(1 - alpha_i)`. Two 50%-opaque slices transmit 0.5 x 0.5 = 0.25
of the background, giving 75% combined opacity. Ten 10%-opaque slices give
about 65.1% combined opacity. Opacity addition approximates this only while the
combined opacity remains small.

The earlier optional panel wording was “Overlapping slices become progressively
more opaque, with foreground slices obscuring those behind them.” Rhys has
deferred the detailed explanation to phase 6. This follows the current transparent/emission shader mix and
BLENDED materials (`viewer/geometry.py:168–171,321–322`), rather than a new
renderer test. Display colours also contribute to the visible result, so combined
opacity should not be interpreted as a direct measure of displayed brightness.

### Remaining typos, labels and layout

| Current location | Existing | Correction |
| --- | --- | --- |
| `display-main.md:13` | take affect | take effect |
| `display-main.md:17` | will be show | will be shown |
| `display-main.md:23` | intial | initial |
| `display-main.md:23` | “Display” panel | “Display controls” panel |
| `display-main.md:27` | “Advanced import settings” | “Advanced import options” |
| `display-controls.md:11` | therfore | therefore |
| `display-controls.md:19` | contol | control |
| `display-controls.md:27` | “Plain surfaces” | “Plain surface” |
| `display-advanced.md:11` | there spectral axis | their spectral axis |
| `display-heightfields.md:11` | a an adjustable limit | an adjustable limit |
| `display-import.md:7` | PNGS | PNGs |

Add a blank line before each heightfield list item (lines 12–13) and before the
first sparse-sampling list item (line 16). Without these paragraph breaks, the
help reader joins the adjacent lines into the preceding paragraph. The other
sparse entries already have blank lines between them. The factor-above-1 entry
could still be made clearer as “Multiply the strides calculated for factor 1 by
the chosen factor”, but its intended meaning is consistent with the code.

## First pass (historical)

Reviewed the six Display help files other than multi-volume against
[TechGuide.md](../../docs/TechGuide.md) and the current external Python source.
This is a source-based documentation review. No Blender session, runtime tests
or visual checks were performed. The help files and application code are unchanged.

The informal tone and short, action-oriented sections suit the intended audience.
The jokes do not need removing. The findings below concern instructions that
could mislead users, useful omissions, and spelling. Suggested text is illustrative,
not a request to change implementation to match the help.

## Corrections affecting use

1. **Export limits saturate values rather than excluding everything outside the
   range.** [Main data controls, lines 17–19](help/display-main.md#data-levels-and-export-range)
   says both tails are excluded and suggests the display can be adjusted freely
   afterwards. Values at/below the lower limit become zero in the exported images,
   while values at/above the upper limit become the maximum. The upper tail remains
   visible at maximum intensity. Original distinctions outside these limits cannot
   be recovered using live sliders. In single-file 2D, zero also appears at the
   bottom of the colour scale rather than disappearing through transparency.
   Suggested wording: “Values below the lower limit use the bottom of the display
   range, and values above the upper limit use the top. Choose a range wide enough
   to include the values you want to distinguish. To display a wider range later,
   increase these limits and press 'Load data' again.” Explain the 3D transparency
   behaviour separately if needed.
   Evidence: `viewer/fits_data.py:55–73`, `viewer/geometry.py:196–218,268–277`.

2. **The range-reversal instruction has the inequality backwards.**
   [Display controls, line 21](help/display-controls.md#opacity-and-colour-ranges):
   replace “maximum value to be higher than the minimum” with “Min higher than
   Max” (or “Max lower than Min”). The numerical-entry explanation is otherwise
   consistent with the adaptive slider limits. Numerical entry still cannot
   exceed the exported range, which is worth stating here.
   Evidence: `viewer/transfer.py:50–66`, `viewer/geometry.py:249–277`.

3. **Long spectral axes are compressed on ordinary loading.**
   [Advanced display controls, lines 11–13](help/display-advanced.md#spectral-stretching)
   says cubes with more spectral channels than X pixels are not stretched by
   default. The loading paths use X pixels / spectral channels without restricting
   that ratio to values above one. Thus 100 X pixels and 200 channels gives 0.5,
   compressing the spectral axis to match X. Suggested wording: “On loading,
   FRELLED scales the spectral axis to match the X extent. This expands short
   spectral axes and compresses long ones. Set 'Spectral stretch' to 1 for the
   original proportions, or use 'Stretch to cube' to match X again.”
   Evidence: `viewer/spectral.py:10–11`, `viewer/modes.py:262–265`,
   `viewer/volumes.py:376–378`, `viewer/loading_shortcuts.py:50–58`.

4. **Neutral brightness is 0, and neutral contrast is 1.**
   [Advanced display controls, line 7](help/display-advanced.md#brightness-contrast-and-transparency)
   gives 1.0 for both and repeats “transparency” where it means “contrast”.
   Suggested wording: “With 'Affect transparency' off, brightness and contrast
   affect colour only. Opacity uses the unadjusted mapping (brightness 0,
   contrast 1).”
   Evidence: `viewer/ui.py:187–192`, `viewer/geometry.py:111–128`.

5. **Explain the single-file 2D controls.**
   [Display controls, lines 11–19](help/display-controls.md#colour-scheme-clip-alpha-and-opacity)
   describes opacity without a mode qualification. Single-file 2D slices are
   opaque: 'Opacity' and 'Clip alpha' are disabled. With 'Different' off, the range
   labelled 'Opacity' controls colour. With 'Different' on, the separate colour
   range is used and the opacity range is disabled. This is worth a short explicit
   note because it tells users which controls to use when switching modes.
   'Affect transparency' is also disabled in that mode.
   Evidence: `viewer/geometry.py:172–173`, `viewer/ui.py:565–600,649–654`.

6. **The opacity example needs a relative-range qualification.**
   [Display controls, line 13](help/display-controls.md#colour-scheme-clip-alpha-and-opacity)
   describes 10% of the maximum data value as giving 10% opacity. That holds only
   for a linear range starting at zero with neutral brightness/contrast and no
   clipping. A concise replacement is “With linear mapping and the default
   brightness and contrast, a value one tenth of the way from Min to Max gets one
   tenth of the 'Opacity' setting.” Replace “Opacity is summed along the line of
   sight” with “Opacity builds up as you look through more slices.” The shader
   uses transparency blending, so arithmetic summation is misleading.
   Evidence: `viewer/geometry.py:95–136,168–171,321–322`.

7. **Describe what 'Auto import' chooses.**
   [Main data controls, line 25](help/display-main.md#loading-and-previews)
   gives reassurance without telling users what happens. Keep the joke if desired,
   then add that it restores default settings, switches to 3D, exports the full
   finite data range, loads all slices in all projections, and initially displays
   the 50th–95th percentile range. This also explains why their chosen sparse
   sampling or display settings are replaced.
   Evidence: `viewer/fits_data.py:44–53`, `viewer/jobs.py:83–90,118–121`,
   `viewer/loading_shortcuts.py:32–58`.

8. **Explain how to return from preview to full coverage.**
   [Main data controls, line 27](help/display-main.md#loading-and-previews)
   correctly says preview uses the shortest projection, but it also leaves the
   export/import projection toggles set to that projection. Pressing 'Load data'
   afterwards therefore keeps that coverage until the user re-enables the other
   projections. Add: “To load the other projections afterwards, enable them under
   'Advanced import options' and press 'Load data'.” “Shortest” means the projection
   with the fewest slices. Preview preserves the chosen display settings and
   sparse factor, while overriding projection selection.
   Evidence: `viewer/jobs.py:87–90,118`, `viewer/loading_shortcuts.py:8–10,61–64`,
   `viewer/volumes.py:383`.

9. **Height scaling is relative to each slice's noise.**
   [Heightfield display, lines 3–7](help/display-heightfields.md#height-function-and-scale)
   could imply that identical data values always have identical heights. The
   original FITS values are divided by a noise estimate calculated separately
   for each slice before the chosen function and scale factor are applied.
   Suggested addition: “Heights are scaled relative to the noise in each slice,
   so the same data value can have different heights in different slices.”
   This matters when comparing channels or watching playback. Negative values
   retain their sign under logarithmic and square-root mapping.
   Evidence: `viewer/heightfields.py:54–72,134–151`.

## Useful small additions and presentation fixes

- [Heightfield mesh detail](help/display-heightfields.md#mesh-detail-and-viewing-direction):
  name 'Limit vertices' and 'Vertices' explicitly, and explain that unchecking
  'Limit vertices' uses full resolution. Raising the budget only adds detail if
  the slice was being reduced. At reduced resolution, small features can be
  missed. 'Lock projection' preserves the current slice projection while allowing
  the user to orbit, rather than locking the camera view.
  Evidence: `viewer/ui.py:136–139`, `viewer/heightfields.py:13–21,134–148`,
  `viewer/modes.py:175–176`.
- [Sparse sampling](help/display-import.md#sparse-sampling): it affects exported
  slices as well as imported slices. “Export and load every nth slice” would
  describe that more fully. For values above 1, say “Multiply the strides
  calculated for factor 1 by the chosen factor.” Put blank lines between the
  three entries: the help reader joins the current consecutive lines into one
  paragraph, losing their list layout.
  Evidence: `viewer/sampling.py:16–20`, `viewer/jobs.py:118`,
  `viewer/External_RenderImages.py:173`, `viewer/catalogue_help.py:79–88`.
- [Velocity colour map](help/display-velocity.md): its short description is
  broadly consistent with the code. A useful extra sentence is “With 'Enable'
  on, colours follow spectral channel instead of the usual 'Colour scheme' and
  'Colour picker'.” Those ordinary colour controls are disabled. In 3D, opacity
  still follows data values. In single-file 2D, data brightness also modulates
  the channel colour. These are channel colours, so avoid implying a calculated
  velocity field or a velocity convention selected in Analysis.
  Evidence: `viewer/ui.py:556–573`, `viewer/velocity.py:23–45`,
  `viewer/spectral.py:109–144`.
- [Advanced display controls, line 16](help/display-advanced.md): remove the
  leftover “PLACEHOLDER: Add help for this group of controls here.” The panel's
  controls have now been described.

## Typos and exact control names

| File and line | Existing | Suggested |
| --- | --- | --- |
| `display-main.md:13` | convers | converts |
| `display-main.md:17` | This function as clips | Rewrite as in correction 1 |
| `display-main.md:23` | intial | initial |
| `display-main.md:23` | 'Display' panel | 'Display controls' panel |
| `display-main.md:27` | 'Advanced import settings' | 'Advanced import options' |
| `display-controls.md:11` | therfore | therefore |
| `display-controls.md:17` | contol | control |
| `display-controls.md:25` | 'Plain surfaces' | 'Plain surface' |
| `display-advanced.md:11` | there spectral axis | their spectral axis |
| `display-heightfields.md:11` | a an adjustable limit | an adjustable limit |
| `display-import.md:7` | PNGS | PNGs |

Use quotation marks consistently around named controls and options, especially
'Min', 'Max', 'Different', 'Log', 'Limit vertices' and 'Vertices'. There is no
need to remove the informal language simply to make it more formal.

## Material for a separate user guide

Three short worked examples would add more value than more implementation detail
in these panels: choosing an export range and adjusting the live display without
reloading; previewing a large cube and then loading additional projections;
and comparing heightfields across channels with per-slice noise scaling and a
vertex budget. A 2D/3D control comparison and the fact that each mode remembers
its appearance settings would also help. Exact shader formulas, cache identities
and mesh construction details can remain in the existing technical reports.
