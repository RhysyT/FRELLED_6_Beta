# Stage 8 — proposed Region mapping GUI

Design accepted with the refinements below, 17 September 2026. The GUI shell is now implemented; see [implementation and validation](REGION_MAPPING_GUI.md). Scientific algorithms and real product actions remain deferred. Stage 7 remains accepted.

Accepted refinements: renzograms always use exactly one level; product association must not depend on the full parent name or its counter; mesh generation has a fixed internal **1,000,000 vertices per region product** limit, cumulative across all levels/components. Exceeding it cancels the staged result and displays none of that new result. User adjustment is deferred to Phase 5. New GUI tooltips use **PLACEHOLDER** until their features are implemented.

## Requirements and proposal status

Rhys requests a product selector first, conditional controls, actual/normalised ranges, live image appearance where possible, colour options, Generate/Select/Delete, region-associated names and ownership, generated-product visibility buttons in rows of four, and deferred Sum flux procedures. Rhys confirmed that external survey controls mean **brightness and contrast**. The screenshot and legacy source are evidence of previous behaviour, not instructions overriding this request.

The broad layout and workflow below were accepted. Scientific details explicitly deferred to backend implementation remain unsettled; placeholder actions do not implement the future selection, regeneration or deletion policies.

## Panel layout

Keep Region mapping in FITS Analysis, beneath Region setup. After the description/help line, the first interactive row is a full-width product dropdown. Do not add a separate category selector: group entries within that menu.

- Data maps: Integrated flux map; Peak flux map; Flux-weighted velocity map (moment 1); Velocity dispersion map (moment 2).
- Data contours/surfaces: Integrated flux contours; Peak flux contours; Renzogram; Isosurfaces.
- External products: Pregenerated segmentation map; Survey image.
- Region geometry: Axes.

Integrated and peak maps/contours remain separate choices, making Select/Delete targets explicit without a second representation dropdown. Peak flux must not inherit the legacy tooltip's incorrect “Moment 1” label.

Below the selector: conditional settings, then Generate / Select / Delete, then generated-product visibility, then Sum flux. Keep a small footer for target count, equivalent physical range, validation and job status. Do not fill the panel with permanent explanatory text; use labels and tooltips. Put optional detailed settings in a collapsed section only when needed.

Example contour layout (schematic; width to be checked in Blender):

```text
Region mapping                                      [?]
Generate maps and contours within selected regions
[Integrated flux contours                            v]
[Actual] [Normalised]            [Additive | Multiply]
[Min: ...] [Step/Factor: ...] [Max: ...] [Thickness: ...]
[Colour scheme: ...                                  v]
[Colour by: Spectral position v] [Range: Global       v]
[Opaque] [Transparent]           [Opacity: ...]*
[Generate]                 [Select]                 [Delete]
Visibility — selected regions
[Int. flux] [Int. contours] [SDSS] [Axes]
Sum flux: [Cubes] [Arbitrary] [Recalculate]
3 regions | Active region: Name_001
Actual levels: ... to ... [units]
```

`*` Opacity appears only with Transparent. Single colour replaces the colour-by/range controls with a swatch. Actual-range footer is conditional. The visibility example assumes those products exist; a fresh file must have no pretend products.

## Controls by product

| Product | Numerical/generation controls | Colour and appearance |
| --- | --- | --- |
| Integrated/peak map | Actual/Normalised; display Min, Max; Linear/Log display | Palette; brightness/contrast; Opaque/Transparent and conditional opacity |
| Moment 1/2 map | Same map controls, with physical units and Linear default | Palette; brightness/contrast; Opaque/Transparent and conditional opacity |
| Integrated/peak contours | Actual/Normalised; Min, Step/Factor, Max, Thickness; Additive/Multiply | Palette or Single colour; colour by Spectral position or Contour level; conditional Global/Local/Selected; opacity |
| Renzogram | Actual/Normalised; exactly one Level and Thickness; no Min/Max/Step/Factor or spacing switch | Spectral-position palette or Single colour; Global/Local/Selected; opacity |
| Isosurfaces | Actual/Normalised; Min, Step/Factor, Max; Additive/Multiply; no line thickness | Palette by level or Single colour; Opaque/Transparent and opacity |
| Pregenerated segmentation | File chooser; external-data interpretation settings to be settled before implementation | Object colours/palette or Single colour; Opaque/Transparent and opacity |
| Survey image | Survey and dataset/band choices; optional custom HiPS identifier and output resolution | Brightness/contrast; Opaque/Transparent and opacity; palette only for scalar/single-band products, preserve native RGB otherwise |
| Axes | Reuse Analysis coordinate/tick conventions; region extent; relevant label size/line width | Axis colour; no intensity range, normalisation or logarithmic controls |

Renzograms use one threshold per channel and will never offer multiple levels, as requested by Rhys. Isosurfaces have level spacing but no contour-line thickness. Axes derive coordinates, not intensity levels.

Text size from the old panel belongs with axes and, later, contour/renzogram legends; it need not occupy the common action row. Annotation, camera and point-cloud visibility remain with their eventual features rather than appearing as nonfunctional mapping toggles.

## Scaling and scientific values

Separate two meanings of the old x / Logs toggle:

1. Maps: **Display stretch — Linear / Log**, affecting appearance only.
2. Contours/surfaces: **Level spacing — Additive / Multiply**, changing Step to Factor and controlling generated levels.

Use the existing accepted live-log convention only after checking it against product storage and units. Velocity maps should default to Linear; any signed/shifted log display must be explicit in help and retain actual physical-value labels. Multiplicative contour thresholds must not silently adopt an offset used for image colouring.

For finite product minimum `a` and maximum `b`, normalised fraction `f` maps to `a + f*(b-a)`. This follows Rhys's requested 0=min, 1=max definition, not the legacy fraction-of-maximum wording. Ignore NaN/Inf; identify constant and all-invalid products explicitly. A normalised additive Step scales by `b-a`; a Factor is dimensionless. Recommended rule: normalised multiplication acts in the entered fractional coordinate, with actual resulting levels available in the preview/footer; it is not generally a geometric sequence in physical units when `a != 0`.

Show equivalent actual endpoints and units at the panel bottom. Before computation, say “Actual range available after generation”, not an invented estimate. Switching Actual/Normalised should preserve represented endpoints when statistics exist. If several regions have different ranges, identify the active region in the footer and provide a details view for the others; never imply one conversion applies to all. Keep normalisation per product/region by default; shared actual limits already allow direct comparison. The Global/Local/Selected control concerns colour mapping and must not silently change intensity normalisation.

Validation: finite inputs; positive additive Step; Factor > 1; strictly positive starting value in the coordinate being multiplied; increasing multi-level bounds; nonnegative thickness with a useful positive minimum; bounded level/object count; stop on overflow or numerical non-progress. A zero start with multiplication must show an actionable message. Min = Max yields one level. Invalid input should produce a short visible reason rather than silently rewriting scientific settings.

For map display, reversed endpoints can reverse the colour transfer, as in the viewer; contour generation instead requires ascending levels. Constant-map display needs a deterministic fallback and honest range label. No hardwired unit such as Jy is justified without the product's metadata.

Full live range adjustment requires retaining an unclipped scientific product, with its finite-data statistics. Reusing a clipped, colour-baked legacy PNG would not recover values outside its old limits. This storage requirement belongs to the first map backend, not the placeholder UI.

## Live controls versus regeneration

- Live appearance: map display bounds/stretch, palette, single colour, brightness/contrast, transparency and opacity; contour colour/thickness where the representation allows it.
- Generate/regenerate: scientific source, region mask/extent, contour levels, surface extraction and survey/dataset choice. Expensive work must never run during panel drawing or every slider event.
- Region movement/shape changes mark existing derived products as out of date; changing the display-only spectral stretch should move associated geometry consistently without recomputing scientific values. Exact transforms and 2D slice/projection visibility need product-specific decisions and checks. Do not automatically inherit the region wire's slice-hiding rule for every map.
- Recommended Generate behaviour: one current result per region/product variant; show Regenerate if all matching products already exist. Build a replacement first, then exchange it on success, retaining the previous result on failure/cancellation. Mixed existing/missing selection can say Generate/update. Survey/dataset identity must allow SDSS and GALEX to coexist.

Opaque means opaque wherever the product has valid coverage; invalid/no-coverage pixels should not become a false opaque rectangle. Default Transparent to a simple uniform opacity control. Intensity-dependent opacity can be considered separately; brightness/contrast should change colour, not unexpectedly change transparency.

## Selection, ownership and naming

Resolve targets from selected FRELLED regions, ignoring Region setup's prefix/counter. Show the count. Proposed actions apply to all selected regions; matching products that do not exist are skipped with a useful count.

Select should choose matching products, make one active and reveal them if necessary. Recommended selection rule: retain the owner regions as selected so subsequent mapping actions retain their targets; clear unrelated product selections. An optional later refinement can infer owners from selected products, but must show the resulting region targets and avoid an invisible cached selection.

Current regions have type/ownership tags but no complete product association system. Add persistent region identity and product-group identity when building that foundation. Each product member, legend and helper points to its owner and product group. Handle duplicate region IDs from native duplication before attaching products. Save the originating Analysis FITS, product parameters, region geometry signature and units. Analysis FITS is the proposed scientific source, independent of display caches/sampling or multi-volume colour companions; show that source explicitly in details.

Readable names may remain region-derived, e.g. `Name_001_SDSS`, but Rhys explicitly does not require the full region name/counter. Membership, selection and deletion must use ownership, never substring matching. Reuse current reserved-prefix/valid-name checks where applicable, reserve internal helper names and allocate collision-free public names across all Blender objects. Do not reinstate legacy bans on every underscore or substring such as Image; remove unnecessary naming restrictions when the real association system permits it. Native Blender renames must not sever associations. Validation should flag conflicting reserved names at mapping actions rather than claim Blender's own rename UI is inherently blocked.

Mapping Delete removes only the matching product group for target regions. Region setup Delete removes selected regions and all their owned product groups. Both support undo; unrelated objects and shared resources survive. Native deletion must be accounted for so missing objects cannot leave phantom visibility buttons; choose safe orphan handling during the product-lifecycle implementation.

## Generated-product visibility

Draw only product types/variants present for current target regions, in stable menu order, four equal-width buttons per row. Distinguish integrated and peak maps/contours, and each survey variant. Include hidden products until deleted. Short labels get full-name tooltips.

Show all-visible, all-hidden and mixed states. Suggested mixed behaviour: click shows all matching products; click when all are visible hides all. Missing products remain missing. Manual Blender visibility/deletion and undo should be reflected on redraw. An empty selection or no products gets a short explanatory line, not inactive rows for everything.

## Survey and segmentation extensions

Survey image reveals a second dropdown starting with the requested SDSS, Legacy Survey, GALEX and Pan-STARRS families. Family is not a sufficient retrieval identifier: individual releases/bands/RGB products need verified HiPS IDs. Keep the catalogue extendable and allow a custom ID/URL. Use cached metadata; no network request on panel redraw.

HiPS2FITS supports WCS-defined cutouts and FITS/JPG/PNG outputs ([official Astroquery documentation](https://astroquery.readthedocs.io/en/stable/hips2fits/hips2fits.html)). This supports an aligned-cutout design, but does not establish that every requested family has an equivalent native RGB product. Verify availability, coverage and attribution per dataset during implementation. Preserve service/dataset provenance and cache downloads; changing appearance should not requery the survey. Progress, cancellation and no-coverage errors belong to that backend.

Segmentation must respect Rhys's requirement that disconnected surfaces can become separate objects even at the same level. Do not assume that means only integer-labelled masks. Defer binary/scalar/labelled input interpretation, connectivity and label-vs-component splitting to that product's implementation; reserve its own settings area. Component objects belong to one managed product group. Verify external grid/WCS alignment before overlaying.

## Bounded implementation sequence

1. **Review this plan.** Settle broad interaction choices; no need to decide every scientific algorithm now.
2. **GUI shell only.** New external module(s), provisionally `viewer/mapping.py` or `mapping_ui.py`, with saved per-product settings and a declarative capability table; register under the existing Analysis panel infrastructure. Product changes reveal only relevant controls and restore previous values. Generate/Select/Delete/Sum flux report “Not implemented yet” without producing maps or changing objects. File controls may choose paths but do no processing. Actual-range footer remains unavailable. Build a visibility-draw seam; use explicitly marked disposable fixtures for layout review, never fake products in the user's viewer.
3. **Review and verify the shell.** Check every product, Single colour, normalised values, transparent opacity, survey choices, narrow/default panel widths and no-selection states. Validate setting persistence, save/reopen and unregister/re-register. Use isolated Blender preferences and disposable files following BLENDER_WORKFLOW.md. Confirm no FITS reads, downloads or scientific outputs occur from placeholder actions. No performance benchmark or scientific-success claim is justified at this step.
4. **Shared product lifecycle plus first backend.** Proposed first backend: integrated flux map, establishing retained data, statistics, naming/ownership, live display and genuine select/delete/visibility. Scientific integration/masking/units are agreed before coding; this plan does not settle them. Test region rename/delete and undo/reopen here, when real associations exist.
5. **One backend at a time.** Suggested order: peak map; integrated/peak contours; moment 1; moment 2; renzograms; isosurfaces; segmentation; survey family support; region axes. Order is adjustable. Reuse axes code and map statistics where appropriate; give each backend its own scientific and visual acceptance checks.
6. **Sum flux later.** Keep Cubes / Arbitrary / Recalculate placeholders in the shell. Do not implement masks, beam corrections, units, recalculation or output semantics until Rhys describes the procedures.

## Evidence and limits

Inspected current Region setup docs/code, the legacy Region mapping panel/properties, naming and selection scripts, and the supplied screenshot. Dynamic control composition is consistent with the documented Blender [UILayout API](https://docs.blender.org/api/5.2/bpy.types.UILayout.html); actual layout and responsiveness remain to be tested in the installed Blender 5.2.1.

The original planning task performed no Blender run or implementation. Subsequent GUI-shell changes and checks are documented separately in [REGION_MAPPING_GUI.md](REGION_MAPPING_GUI.md); no scientific map backend is implemented.
