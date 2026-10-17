# Survey-image planning — 18 September 2026

Historical planning record. Rhys subsequently authorised implementation, including a native pixel-size floor. See [Survey images](SURVEY_IMAGES.md) for the implemented behaviour and checks.

Requested: add DSS2 and 2MASS to existing SDSS, Legacy, GALEX, Pan-STARRS. Closely match the region sky footprint. Aim for native image sampling. Limit both dimensions to 4096 pixels and reduce resolution for larger fields, retaining aspect/footprint. User-configurable resolution deferred to Phase 5. Single-band mode only where supported, with a dropdown of available bands (not field-specific availability). Missing coverage may be blank. Rhys asks whether all surveys can be implemented together using the same backend.

Confirmed through the CDS catalogue: RGB and single-band HiPS products exist for all six. Candidate stable IDs/bands:

- CDS/P/SDSS9/{color,u,g,r,i,z}
- CDS/P/DESI-Legacy-Surveys/DR10/{color,g,r,i,z}
- CDS/P/GALEXGR6_7/{color,FUV,NUV}
- CDS/P/PanSTARRS/DR1/{color-i-r-g,g,r,i,z,y}
- CDS/P/DSS2/{color,blue,red,NIR}
- CDS/P/2MASS/{color,J,H,K} (user-facing Ks)

Use exact IDs, not keyword matches (service says ambiguous matches choose a product randomly). Metadata verification and small real downloads per product remain implementation work. Catalogue existence does not prove current retrieval succeeds for every endpoint/band.

Nominal source image sampling: Legacy .262 arcsec/pixel, SDSS .396, Pan-STARRS .25, DSS2 about 1, 2MASS atlas about 1 (detector 2), GALEX 1.5. These are pixel scales, not PSF widths. HiPS has already resampled the original data. Check each RGB/band product's maximum order, tile width and pixel-scale metadata before choosing output sampling. Do not imply that finer output pixels recover lost detail. Pan-STARRS colour metadata shows a pixel-scale/order inconsistency, reinforcing the need for endpoint properties and cutout checks during implementation.

One shared download/WCS/cache/geometry pipeline with a declarative dataset table is appropriate. RGB uses the survey colour product; scalar bands should retain FITS data for live colour mapping. Custom HiPS remains an ID/URL input and cannot assume bands from its family. For ordinary separable celestial WCS, derive output WCS from the region crop rather than requesting only centre/FOV and stretching a texture. Test corners, edge samples and orientation, including RA wrap and rotated WCS. Distortion/coupled axes may need local reprojection or explicit rejection. Proposed geometric validation target is <0.1 output pixel; this is an implementation target, not a measured accuracy claim or guarantee of survey/input astrometry.

4096^2 = 16,777,216 pixels. A float32 scalar plane is 64 MiB; float RGBA is 256 MiB, before staging/GPU copies. Bound temporary copies and process region downloads sequentially. A per-image cap does not bound total memory for many retained maps. At .262 arcsec/pixel the native-sampling limit spans about 17.9 arcmin on the long side. A 1-degree field at 4096 pixels samples at about .879 arcsec/pixel. Preserve field extent when reducing sampling.

No-coverage may mean invalid FITS pixels or blank raster pixels; do not conflate service/network failures with valid blank maps. Actual no-coverage responses need checking.

Sources checked:

- [CDS catalogue](https://aladin.cds.unistra.fr/hips/list)
- [HiPS2FITS API, explicit WCS and 50-million-pixel cap](https://alasky.u-strasbg.fr/hips-image-services/hips2fits)
- [Astroquery query_with_wcs](https://astroquery.readthedocs.io/en/latest/hips2fits/hips2fits.html)
- [Legacy DR10 sampling and optical bands](https://www.legacysurvey.org/dr10/description/)
- [SDSS sampling](https://www.sdss4.org/dr17/imaging/images/)
- [Pan-STARRS r metadata](https://alasky.cds.unistra.fr/MocServer/query?ID=CDS%2FP%2FPanSTARRS%2FDR1%2Fr&fmt=html&get=record)
- [DSS2 NIR metadata](https://alasky.cds.unistra.fr/MocServer/query?ID=CDS%2FP%2FDSS2%2FNIR&fmt=html&get=record)
- [2MASS H metadata](https://alasky.cds.unistra.fr/MocServer/query?ID=CDS%2FP%2F2MASS%2FH&fmt=html&get=record)
- [GALEX image products](https://www.galex.caltech.edu/researcher/techdoc-appa.html)
