# BlenderMask and WCSMask file syntax

FRELLED region-mask files are plain-text descriptions of geometric regions. They are not FITS arrays containing one mask value per voxel. A row describes a region's name, shape and position, with enough geometry to reconstruct it in Blender and use it for analysis.

The file format changed substantially between the earlier FRELLED releases and FRELLED 6. Current exports use a common, self-describing format for both BlenderMask and WCSMask. The importer also recognises the simpler legacy layouts.

## Legacy BlenderMask files

The old pixel-coordinate layout has seven columns:

```text
Name Xpixel Ypixel Zpixel SizeX SizeY SizeZ
Cloud_001_RegionWire 100 30 80 20 12 16
```

The position is the region centre, and the sizes are **full widths**, not radii or half-widths. These are unstretched Blender coordinates. In the usual cube arrangement, Blender X is the first spatial coordinate, **Blender Y is spectral**, and Blender Z is the second spatial coordinate. They are therefore not in NumPy's usual `(spectral, spatial Y, spatial X)` array order, or simply the FITS `(X,Y,Z)` order.

The example describes a cuboid centred at `(100,30,80)`, with widths `(20,12,16)`. Spectral stretching has already been removed from the stored Y position and width. FRELLED 6 applies the current stretch when constructing the displayed region.

## Legacy WCSMask files

The old world-coordinate layout has five columns:

```text
Name RA Dec Velocity VelWidth
Cloud_001_RegionWire 23.5 30.2 1000 50
```

RA and Dec are decimal ICRS degrees, rather than sexagesimal strings. Velocity and its full width are in **optical km/s**. FRELLED 6 interprets these as optical velocities regardless of the current convention selected for displayed axes.

The format contains no sky-size columns. Import therefore uses the legacy **5 × 5-pixel** sky footprint. Spectral depth is obtained by converting the two endpoints `Velocity ± VelWidth/2` through the Analysis FITS WCS. This also handles a nonlinear relation between frequency and optical velocity.

Both legacy formats describe cuboids. A region with the reserved `WholeCube` prefix retains the special whole-cube shape tag. The trailing `_RegionWire` suffix is removed on import, and the normal current naming rules are applied. A legacy zero counter is moved to 001.

Legacy recognition depends on the filename beginning with `BlenderMask` or `WCSMask`, case-insensitively. Whitespace, tabs and commas are accepted between legacy fields. The headings shown above are optional, and may be commented or left as the recognised literal headings.

## Current format: fifteen columns

Every current row has this structure:

```text
# Name Shape Space C1 C2 C3 U1 U2 U3 V1 V2 V3 W1 W2 W3
Cloud_001 CUBOID PIXEL 100 30 80 20 0 0 0 12 0 0 0 16
```

The first three fields are text. The remaining twelve are finite numbers, which may use scientific notation. Fields are separated by whitespace. Current rows are not comma-separated. Comments begin with `#`, including comments at the end of a row. Current column headings must be commented.

Shape and coordinate-space tags are case-sensitive, using the capitalised forms below.

| Fields | Meaning |
| --- | --- |
| `Name` | Region name, normally `Prefix_001` |
| `Shape` | `CUBOID`, `SPHERE`, `CONE`, `CYLINDER`, `MONKEY` or `WHOLE_CUBE` |
| `Space` | `PIXEL`, `ICRS_HZ_XY`, `ICRS_HZ_XZ` or `ICRS_HZ_ZY` |
| `C1 C2 C3` | Centre coordinates |
| `U1 U2 U3` | First full-width vector |
| `V1 V2 V3` | Second full-width vector |
| `W1 W2 W3` | Third full-width vector |

For `PIXEL`, the centre and vectors use unstretched Blender X,Y,Z. The example above describes the same cuboid as the legacy BlenderMask row.

The vectors encode both size and orientation. A cuboid point can be written:

```text
P = C + uU + vV + wW
```

where each of `u`, `v` and `w` runs from −0.5 to +0.5. Thus `U = (20,0,0)` describes a full 20-unit edge. It does not mean that the centre-to-face distance is 20.

The other shapes use their base primitive within this local box, transformed by the same vectors. Vectors need not point along the displayed Blender axes, and can describe an oblique or sheared region. They must jointly enclose a nonzero volume. Zero-length or degenerate combinations are rejected.

For example, this rotates the cuboid's spatial axes through 90 degrees around the spectral axis:

```text
Cloud_002 CUBOID PIXEL 100 30 80 0 0 20 0 12 0 -16 0 0
```

## Current world-coordinate rows

The three `ICRS_HZ_*` spaces use:

| Quantity | Coordinates or components |
| --- | --- |
| Centre | ICRS RA in degrees, Dec in degrees, frequency in Hz |
| Each width vector | Local east in degrees, local north in degrees, frequency difference in Hz |

**The vector's first component is an eastward angular displacement, not a raw RA difference.** The local conversion includes the `cos(Dec)` factor. Position and width-vector components therefore have deliberately different interpretations.

For example:

```text
Cloud_001 CUBOID ICRS_HZ_XY 23.5 30.2 1420405750 0.01 0 0 0 0 100000 0 0.01 0
```

This uses a local sky width of 0.01 degrees in each direction and a full frequency width of 100,000 Hz. Its centre is at the stated RA, Dec and frequency. The frequency vector is the second shape vector in this example, matching the usual spectral Y direction.

The `XY`, `XZ` or `ZY` suffix records the projection convention used at export. FRELLED's image-plane positions include half-pixel offsets, while slice positions use integer indices. Retaining the convention prevents a half-pixel shift if a world mask is later imported while viewing another projection. It does not reorder the RA, Dec and frequency fields.

World export evaluates the WCS at the centre and uses its local linear transformation for the width vectors. Import inverts that transformation using the selected Analysis FITS file. Regions therefore remain straight, affine Blender geometry. The format does not define a curved mesh following celestial projection distortions over a large field. It also does not supply a spectral reference-frame correction between different observations.

## Names, imports and exports

Current names require a nonempty prefix and a positive integer counter. Prefixes cannot contain whitespace, quotes, `#` or path separators. Prefixes beginning with `FRELLED` or `Axes` are reserved, and `WholeCube` is reserved for `WHOLE_CUBE`. Prefixes are limited to 48 UTF-8 bytes, and generated Blender names to 63 bytes.

The `Space` field makes current rows self-describing, so they can be imported from an arbitrary filename. Pixel rows need no celestial WCS. World rows require usable celestial and spectral WCS in the Analysis FITS file, with an appropriate rest frequency where conversion requires it. The source FITS identity and rest frequency are not stored in each row.

Export writes matched numbered `BlenderMask_###.txt`, `WCSMask_###.txt` and `QuickCat_###.txt` files. The first two use the fifteen-column geometry format. QuickCat is a separate catalogue summary, not another copy of the mask syntax. Import checks the records before constructing regions, then uses the normal skip/renumber handling for name conflicts.

Implementation reference: `viewer/region_masks.py` defines parsing, validation and WCS conversion. `viewer/regions.py` handles scene construction, spectral stretching and export.
