# Files and Region Setup help review — 16 October 2026

**Status:** Rhys has revised both files and accepts the retained wording described
below. The first-pass findings are historical context, not an open acceptance
checklist. No application changes were requested by this follow-up.

## Re-check and accepted decisions

Re-read both saved help files and the rename implementation. No help files or
application code were edited and Blender was not run.

### analysis-files.md

The Navigation panel reference and saved-project/future-output explanation have
been updated. Rhys retains the project-folder button description because a
button change is already planned. Revisit the wording with that implementation.

### analysis-regions.md

The saved revision adds the "Add" instruction, corrects "Whole Cube" and its
reserved prefix, scopes counter-zero selection to the specified prefix,
describes selected-only numbered exports, replaces the import placeholder,
explains deletion of associated objects and clarifies appearance controls.

Rhys retains the rename wording. With contiguous names `Name_001`, `Name_002`
and `Name_003`, changing the prefix to `Thing` with the counter unchanged at 1
assigns `Thing_001`, `Thing_002` and `Thing_003` to the corresponding objects
when available. The first review overstated its objection to this ordinary
workflow. The implementation assigns available numbers from the panel counter
rather than explicitly copying each old suffix, but further qualification is
outside the accepted introductory-help scope.

Rhys also retains right-click selection instructions and plans to enforce the
desired keymap in the launcher later. This follow-up does not authorise that
implementation. The optional spectral-stretch warning remains omitted.

One new spelling error remains: `brightend` should be `brightened`. The earlier
minor grammatical suggestion, "added to or removed from", remains optional.

## First-pass review (historical)

Reviewed the current `help/analysis-files.md` and `help/analysis-regions.md`
against the relevant external Python source, following
[TechGuide.md](../../docs/TechGuide.md). This is a source-based review. No help
files or application code were changed, and Blender was not run. Help-window
layout and the user's active keymap were not inspected. Display help is accepted
according to Rhys's latest instruction and was outside this review.

## analysis-files.md

The main description agrees with `viewer/analysis.py`: choosing the main Display
path updates Analysis, choosing Analysis does not update Display, and there is
no separate Analysis loading button. The introductory explanation of loading
when needed is adequate for this help. The header is read on selection, but
that implementation detail does not require qualification here. The matching
dimensions/WCS advice and Display-based "Peak cursor" exception are appropriate.

### Corrections and useful additions

- **Line 7:** "Navigation" is a panel, rather than a tab. Use "the 'Peak cursor'
  button in the 'Navigation' panel".
- **Line 11:** Naming "Choose / create folder" and "Use FITS file location"
  would make the instruction easier to follow. The latter uses the **Analysis
  FITS file's directory**, falling back to Display if no existing Analysis file
  is available. It uses that directory as the project folder itself. It does
  not create a separately named project folder inside it. The current "parent
  folder" description is reasonable for the generated subfolders but could be
  more explicit.
- **Optional short addition:** "The project folder is saved with the Blender
  viewer. Changing it sends future outputs to the new location. Existing files
  stay in their original folder." This describes the practical consequence of
  changing the setting. Changing the FITS file also retains the project folder.

There are no obvious spelling errors. The informal tone needs no correction.
Detailed README contents, relocation rules and directory layout can remain in
separate workflow documentation.

Evidence: `viewer/analysis.py:34–55,73–92,208–218,248–264`,
`viewer/navigation.py:302–309`, and
`viewer/project_folder.py:25–44,64–71,126–145,290–364`.

## analysis-regions.md

The basic region purposes, ordinary cursor placement, shape choice, collision
avoidance when adding, selected-region appearance controls, automatic wireframe
when generating maps, and G/S/R transformation instructions agree with the
source. The humour does not obscure the instructions and can stay.

### Functional corrections

1. **Lines 11–13 — finish the creation instruction.** After choosing the name,
   counter and shape, explicitly say **press "Add"**. The current paragraph
   describes the settings but omits the action that creates the object.

2. **Line 15 — distinguish the shape label and reserved prefix.** The dropdown
   says **"Whole Cube"**. Selecting it sets the prefix to **"WholeCube"** and
   disables the name field. The new region matches the **Analysis** cube's
   dimensions and position, independently of the cursor, and starts in wireframe.
   The existing statement that it can subsequently be manipulated is correct.
   A concise addition is: "'Whole Cube' uses the fixed prefix 'WholeCube' and
   creates a region matching the Analysis cube, wherever the cursor is placed."

3. **Line 17 — renaming does not preserve each object's existing suffix.**
   `rename()` starts from the panel's current counter for each selected region,
   assigning available names in alphabetical order of their old names. For
   example, renaming `Old_017` with prefix `New` and counter 1 produces `New_001`
   if available. Suggested wording: "'Rename' applies the entered prefix and
   starts numbering from the current counter, increasing it as needed to avoid
   existing names. Only selected regions are renamed." Whole Cube regions keep
   their reserved prefix.

4. **Line 21 — mouse selection depends on the keymap.** The launcher preserves
   saved preferences and FRELLED does not enforce right-click selection. Qualify
   this as right-click selection when using that keymap, or say "Click a region
   with your Blender selection button. Hold 'Shift' to select multiple regions."
   The active mouse preference was not checked in this review.

5. **Line 23 — counter zero operates on the matching prefix only.** Having an
   unrelated region selected does not cause it to be deselected. Suggested
   wording: "With the counter at 0, '(Un)select' deselects any selected regions
   with the entered prefix. If none of those regions are selected, it selects
   them all. Regions with other prefixes are unaffected." The nonzero-counter
   description is otherwise correct for selection state.

6. **Lines 27–33 — exports are selected-only and numbered.** The first set is
   `BlenderMask_000.txt`, `WCSMask_000.txt` and `QuickCat_000.txt`. Later exports
   use the next number after the highest existing export set in the chosen
   folder. Describe these as examples or numbered filename patterns, and say
   that only selected regions are exported. QuickCat contains each region's
   name and centre coordinates in the chosen Analysis coordinate settings. It
   does not contain the masks' full geometry. The mask descriptions of shape,
   scaling and rotation are correct.

7. **Line 34 — replace the import placeholder.** Suggested text: "'Import'
   reads either a BlenderMask or WCSMask file. If an imported name conflicts
   with an existing object, choose 'Skip' to omit that incoming region or
   'Renumber' to import it with the next available counter. You can choose
   individually or apply one choice to all conflicts. Existing objects are
   kept." QuickCat is not an importable region-mask file.

8. **Line 38 — clarify which appearance settings apply.** Replace "All three
   of these settings" with "'Wire', 'Solid' and the colour picker apply to
   selected regions and set the appearance of new regions." The configured
   default colour is black, but black wireframes are displayed as white so they
   remain visible against the background. A short qualification here would help.
   Selection-outline colours follow Blender's theme rather than these controls.

### Typos and small wording fixes

- Line 17: `numerial` → `numerical`.
- Line 21: `on or a near` → `on or near`.
- Line 21: close the quotation mark after `"(Un)select"`.
- Line 23: `added or removed to` → `added to or removed from`.
- Line 23: `other object's selection state` → `other objects' selection states`.
- Line 34: `overwites` → `overwrites` (or remove with the replacement above).
- Line 38: quote the actual "Wire" and "Solid" button labels.

### Optional practical additions and later documentation

- One sentence after "Delete" could explain that it removes selected regions
  **and their associated maps, axes and query markers**. Previously written
  output/history files are retained. The joke can remain alongside that useful
  consequence.
- A short warning in the manipulation section would be useful: restore positive
  "Spectral stretch" before editing collapsed regions. Restoring from zero
  discards edits made while collapsed. Adding, importing and exporting also
  require positive stretch.
- A longer workflow guide could cover regions hidden outside the current 2D
  slice and revealing them with "(Un)select", the role of spectral stretch in
  region coordinates, and choosing pixel masks versus WCS masks when transferring
  regions. It should also explain that the primitive mask format cannot store
  arbitrary mesh edits or active modifiers. Those details need not enlarge this
  introductory help panel.

Evidence: `viewer/regions.py:16–18,66–75,88–105,201–229,236–287,289–313,335–399,410–500,533–654,657–688`,
`viewer/region_masks.py:18–57`, `viewer/maps.py:295`,
`viewer/flux_contours.py:213–214`, `viewer/renzograms.py:147`,
`viewer/isosurfaces.py:213`, `viewer/segmentation.py:170–171`,
`viewer/interactions.py`, and `Open_FRELLED_v6.0.0_dev.cmd`.
