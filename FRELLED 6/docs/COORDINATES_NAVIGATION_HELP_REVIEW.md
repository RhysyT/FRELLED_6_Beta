# Coordinate configuration and Navigation help review — 16 October 2026

**Status: revised and accepted with Rhys's wording decisions below.** The
first-pass findings are historical context, not an open acceptance checklist.

## Re-check after revisions

Re-read both saved help files. No help text or application code was edited and
Blender was not run.

### analysis-coordinates.md

The revised text describes preserving an existing sky-projection layout on the
first redraw of a different Analysis FITS, narrows the FITS-keyword claim,
explains that existing axes/maps do not update automatically, uses NAXIS and
fixes the earlier spelling errors. These revisions are sufficient for the
introductory help. The existing Redraw explanation provides the update action.

### analysis-navigation.md

The revision identifies SIMBAD and Sesame, describes unchanged coordinates on
lookup failure, explains that enabling Auto reads the current cursor location,
corrects the sexagesimal wording, qualifies independent world/pixel fields with
Auto disabled, clarifies Centre cursor and fixes the earlier typos.

Rhys deliberately retains the existing centre-slice and Peak cursor wording.
Further clarification of the nearest available slice is unnecessary for the
intended audience. Zero-based indexing and an explicit link between the
spectral field and Coordinate configuration are also omitted for concision.
Do not reopen these points as acceptance requirements. Other optional workflow
details from the first pass remain suggestions for longer documentation.

## First-pass review (historical)

Reviewed [analysis-coordinates.md](help/analysis-coordinates.md) and
[analysis-navigation.md](help/analysis-navigation.md) against the relevant
external Python source, following [TechGuide.md](../../docs/TechGuide.md).
No help files or application code were changed and Blender was not run. This
review does not establish the layout of the new text in native help windows.
Line numbers refer to the versions reviewed on this date.

The accepted launcher/keymap decision from the Region Setup review remains in
force. This review does not reopen the choice to document the desired legacy
mouse controls while enforcing that keymap in the launcher remains deferred.

## analysis-coordinates.md

The rest-frequency presets and manual entry, spectral-convention choices,
all-axis pixel fallback, native/equatorial/Galactic sky choices, live appearance
settings, Analysis source and most of the header-editor description agree with
the code. "J2000" is an acceptable familiar shorthand here: the explicit
equatorial choice is ICRS and the code also uses J2000 display shorthand.

### Corrections

1. **Line 27 — first redraw after changing Analysis FITS.** It does not
   unconditionally reset the axes to the sky projection. Initial axes use XY.
   The first redraw after selecting a different Analysis file preserves an
   **existing XY layout**, even if the view has since rotated. Otherwise the
   normal current-view layout is used. Suggested concise wording: "Initial
   axes use the sky projection. When a different Analysis FITS file is selected,
   an existing sky-projection layout is preserved on its first redraw.
   Subsequent redraws adapt the axes to the current view."

2. **Line 31 — FITS keywords.** FITS does have mandatory structural keywords,
   including `BITPIX` and `NAXIS`, so "does not enforce specific keywords" is
   too broad. The intended distinction is missing or incomplete scientific
   metadata. Suggested replacement: "FITS headers can still lack the coordinate
   or other metadata needed for analysis. The header editor lets you add or
   correct these values." Mandatory keywords and validation are described in
   [Astropy's FITS verification documentation](https://docs.astropy.org/en/stable/io/fits/usage/verification.html).

3. **After line 37 — applying edits to existing products.** Add a short action
   instruction: "After accepting coordinate-header edits, press 'Redraw' to
   update the axes. Regenerate any affected maps or spectra." Accepted edits
   affect subsequent calculations. They do not recalculate already generated
   products automatically.

4. **Line 43 — keyword name.** Use **`NAXIS`**, rather than `NAXES`, for the
   standard axis-count keyword. Protected structural/scaling edits prompt at
   "Accept". The existing warning is otherwise adequate and need not become a
   long list of protected cards.

### Correct behaviours worth retaining

- "Accept" installs an in-memory header overlay without writing the FITS file.
- "Revert" restores the current disk header, removing accepted overrides as
  well as editor drafts. "Cancel" also removes overrides and closes the window.
  Thus the draft's descriptions of those two actions are consistent with the
  implementation, including when an accepted edited header has been reopened.
- "Save modifications" offers a new filename or overwrite of the Analysis FITS.
  Only accepted edits are saved. Existing data bytes are retained.
- Apostrophes for strings, T/F logical values, COMMENT/HISTORY text in "Value",
  and "Add new" appending a row agree with the editor.

### Typos and small wording suggestions

- Line 15: `pear-shape` → `pear-shaped`.
- Line 25: `redraw the axis` → `redraw the axes`.
- Line 41: `usin` → `using`.
- Line 41: "Coordinate configuration" **panel**, rather than **window**.
- Line 43: `NAXES` → `NAXIS`, as above.
- Optionally use the exact labels "Label size", "Line width" and "Save
  modifications" in the corresponding instructions.
- A short practical addition could say that "FREQ" uses the units entered with
  the rest frequency, e.g. MHz versus GHz. The field accepts positive frequency
  quantities, not a wavelength entered in metres.

Evidence: `viewer/analysis.py:34–71,102–130,154–195,267–290`,
`viewer/axes.py:216–237,256–283,414–431`,
`viewer/coordinates.py:26–34,71–92,130–159,211–224`,
`viewer/header_editor.py:28–54,84–127,192–263,317–382`,
`viewer/fits_headers.py:78–130,211`.

## analysis-navigation.md

The default-off Auto mode, immediate cursor movement from edited pixels,
independent Navigation sky frame, decimal-degree RA, stored-coordinate return
workflow, Display-based peak search and projection choices agree with the
implementation. The Alt+Home cursor-centering shortcut is present in the
bundled Blender keymap. The humour and concise approach remain suitable.

### Corrections

1. **Line 13 — source service.** The primary resolver is **SIMBAD**. If that
   lookup fails, the implementation falls back to **Sesame** for sky coordinates.
   Replace "NED (or is it SIMBAD ?)" with "SIMBAD, with a fallback for sky
   coordinates" or name both services. A catalogue redshift is converted to
   the chosen Analysis spectral convention. If it is absent or cannot be
   converted, the existing spectral value is retained. A short useful addition
   is "If no spectral coordinate is available, its previous value is kept."

2. **Line 17 — angle representation.** `DD:MM:SS.SS` is degree-based
   **sexagesimal**, not decimal. Replace "decimal DD:MM:SS.SS" with "degrees,
   arcminutes and arcseconds for Galactic longitude". RA uses hours, minutes
   and seconds, and the separate decimal RA field correctly uses degrees.

3. **Line 21 — qualify with Auto off.** The assertion that world edits do not
   update pixels and pixel edits do not update world fields is correct only
   with **"Auto" disabled**. With Auto enabled, cursor placement synchronises
   the fields in both directions. Prefix the paragraph with "With 'Auto'
   disabled". This keeps the explanation consistent with line 9.

4. **Line 45 — nearest available slice.** Replace "correspond to the centre"
   with "show the available slice nearest the region's centre". Sparse loading
   may mean that the exact centre slice is unavailable. One selected region is
   sufficient for this projection-button behaviour, regardless of how it was
   selected. "(Un)select" is particularly useful because it can temporarily
   reveal regions outside the current slice.

### Useful short additions

- **Auto activation (lines 7–9):** "Enabling 'Auto' first reads the cursor's
  current position into the fields." It does not move the cursor to previously
  entered world coordinates. This matters for the saved-position workflow:
  enabling Auto replaces that saved readout with the current cursor position.
- **Pixel fields:** state that pixel coordinates are **zero-based**, with the
  first voxel at `(0, 0, 0)`. Astronomers may otherwise assume FITS one-based
  pixel indexing. Positive spectral stretch is required to locate the cursor.
- **Spectral field:** a short sentence could identify its units/convention as
  coming from "Coordinate configuration". Navigation retains a usable world
  coordinate scheme when the axes use "Pixels", so the axes' pixel fallback
  does not disable Navigation sky coordinates.
- **Line 33:** explain what "Centre cursor" does: "Place the cursor at the
  centre of the Analysis cube." It does not centre the view on the cursor.
  The separate Alt+Home instruction already covers that action.
- **Line 35:** "along the line of sight through the cursor, using the nearest
  major viewing axis" would make the scope of "Peak cursor" clearer. It
  searches the full Display-cube axis through that sky/plane position, not the
  global cube peak or only a selected region.
- **2D behaviour:** the cursor remains locked to the displayed image plane even
  with Auto off. Pixel edits and "Take me there !" can select the nearest
  available slice. A one-sentence slice-lock note would help if space permits.

These extra details need not all enlarge the introductory panel help. The Auto
activation and zero-based pixel convention are especially useful for avoiding
surprising navigation results. Detailed inverse WCS, half-pixel positioning,
catalogue redshift conversions and observer-frame limitations can remain in
later technical documentation. A later workflow guide could show using Auto
off to retain a target while placing several regions, and selecting a hidden
region before jumping to its nearest loaded slice.

### Typos

- Line 17: `lables` → `labels`.
- Line 19: `sexigesimal` → `sexagesimal`.
- Line 21: `updates it sexagesimal entries` → `updates its sexagesimal entries`.
- Line 45: `cente` → `centre`.

Evidence: `viewer/navigation.py:25–124,127–290,302–309,316–344,397–462,480–514`,
`viewer/navigation_coordinates.py:11–32,96–134`, `viewer/resolve_source.py:25–43`,
`viewer/runtime.py:169–177`, and bundled
`5.2/scripts/presets/keyconfig/keymap_data/blender_default.py:1879`.
