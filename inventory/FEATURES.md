# Feature parity checklist

Source-level inventory, 2026-09-05. Every item below is **unported and not runtime-verified in this stage**. Grouping reflects observed source; it does not assert every historical option is production-ready. Exact class/operator declarations are in UI_INDEX.md; dependencies and source locations are in static-analysis.json.

| Feature family | Principal source entry points | Proposed acceptance evidence |
|---|---|---|
| Startup, saved workspace and help | MainSetup; four FRELLED GUI scripts; DisplaySetup; HelpFiles | Clean registration, reopen, disable/re-enable, no duplicate handlers; help reachable |
| FITS selection, auto-import, preview | FRELLEDGUI; SetSensibleDisplay; GetCut; CheckForCommonProblems | M33 loads; bad paths/headers produce understandable errors; preview settings reproducible |
| 3D slices, projections and sampling | LoadDataButton; External_RenderImages; LoadImages; ThreeDViewAuto | Orientation and visible structure correct in XY/XZ/ZY and reverse views; sampling/opacity documented |
| 2D frame-based slice browsing | LoadImages2D; ViewModeButton; ViewXY/XZ/ZY; pixel-position functions | First/last slice, frame range, coordinates and projection changes agree with FITS |
| Colour, alpha and display presets | SetTextureModes; ApplyVMaps; Save/LoadGUIDisplayFile | Separate colour/alpha ranges and logs, clipping, preset round-trip |
| Multiple volumes / colour source | FRELLEDGUI; External_RenderImages; LoadImages | Independent ranges and visibility; second source alignment; reload does not leave old planes |
| Heightfields and animation | EnableHeights; CreateHeightObjects; AnimateHeightfield | Heights, slice updates, scaling and visibility match chosen values |
| Axes and spectral conventions | WriteHeader; RealAxes; FakeAxes; GetWCSCoordType; RestFqUpdate | Known pixel/WCS positions, negative increments, rest-frequency conventions and fallback axes |
| Navigation and cursor measurements | WhereAmI; TakeMeThere; PeakCursorButton; AngularSeparation | Pixel↔world round trips, peak positions and separations match independent answers |
| Region lifecycle and visibility | Add/Delete/Rename/SelectRegion; HideAndReveal; AnimateMaskVisibility | Create/select/rename/delete; associated maps follow region; slice intersection behaviour |
| Region interchange and FITS products | Import/ExportRegionButton; ImportRegions; MakeFITSButton; MaskFITSButton | BlenderMask/WCSMask round-trip; output FITS array, mask and header comparisons |
| Integrated and peak maps | GenerateRegionMapButton; MakeMap_Flux; MakeMap_PeakFlux | Array-level expected values, threshold/mask behaviour and projected placement |
| Velocity and dispersion | MakeMap_Velocity; MakeMap_VelDisp | Known synthetic spectra; weighting, units and NaN handling |
| Flux contours and renzograms | MakeMap_FluxContours; MakeMap_PeakFluxContours; MakeMap_Renzo | Contour levels, positions and channel colours; compare numerical inputs as well as images |
| Isosurfaces and labelled segmentation | GenerateIsos; GenerateRegionMapButton | Known geometry/levels; object-ID boundaries; orientation and transparency |
| Total flux and arbitrary regions | MakeMap_SumFlux variants; SumCorrect; FRELLEDAnalysis | Cuboid and arbitrary mesh integration; beam/channel corrections; establish active variants |
| SDSS image overlays | MakeMap_SDSS; QuerySDSSButton | Cached deterministic fixture alignment plus separate optional live-service check |
| NED/SDSS queries and name resolution | QueryNEDButton; QuerySDSSButton; ResolveNameButton | Correct coordinates/queries; offline failure behaviour; live endpoint tests separate |
| MIRIAD quick/full spectra | TestMiriad; MiriadQuickButton; MiriadFullButton | Parameter-file comparison first; optional installed MIRIAD comparison afterwards |
| Annotations, figure appearance and presets | AddAnnotationButton; FRELLEDFigures; Save/LoadFigureDisplay | Positions, text, visibility, colours and preset round-trip |
| Region cameras and figure rendering | ActivateRegionCamera; RenderRegionCamera; CameraControl | Framing, scale, labels, projection and saved outputs |
| Turntables and sequence animation | AnimateDisplayButton; AnimatecamFunc; ScriptedAnimation; External_AnimationFiles | Frame endpoints, transitions, control-file opt-in and repeatable outputs |
| Developer recovery tools | FRELLEDDeveloper; RestoreDefaultProperties; Append; Create/RemoveBlanks | Restore known state; clearly scoped deletion; optional/manual status agreed |
| Existing manual VR conversion | ConvertVolumeToVR; ConvertIsosToVR; LoadFITS_VR; LoadIsos_VR | Preserve recipe as reference; native 5.2 VR deferred until core display passes |

Initial review checkpoints: (1) a complete M33 load/navigation/save-reopen path; (2) synthetic WCS and numerical analysis fixtures; (3) figures and animation; (4) optional external integrations. Choose thresholds for acceptable speed and visual differences during feasibility rather than inventing pass criteria after implementation.
