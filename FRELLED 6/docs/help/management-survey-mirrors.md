# Survey mirrors

The mirror shows many things... things that are, things that were, and some things that are offline due to a cybersecurity incident.

Here you can control which servers are used for the external survey images retrieved in the "Region Mapping" panel, arranged roughly in order of their usual priority. CDS is strongly preferred as it imposes the fewest restrictions on the downloaded images (see below), but during prolonged downtime it can be worth disabling this.

FRELLED's behaviour is to follow the approximate chain of enabled servers. If one is found to be offline, this is then disabled. By default, it will not repeat checks on an unavailable server unless you re-enable its checkbox here. Additionally, every tenth time FRELLED is opened, all source checkboxes are re-enabled in case a server has gone there and back online again. These sources are then tried when you next request an image.

If a server replies "404: Not Found", FRELLED tries the next enabled source but leaves that server's checkbox enabled (other images may still be available there, and 404s are usually very rapid). To skip that server for future requests, its checkbox can be disabled manually.

The "Fix sources" checkbox lets you override FRELLED's behaviour and force it to use the sources specified, as well as avoiding the tenth-reloaded check. This is useful if you expect a server to have lengthy downtime, but then you'll have to remember to uncheck this yourself.

## A chain of mirrors

For reference, details of the sources used for the requested image and the restrictions they impose on the downloaded images are given below.

### Image restrictions

The "Survey image pixels per side" limit in the "Safety limits" panel imposes FRELLED's own restriction on downloaded images (default 4,096 pixels) and applies whichever image source is used. However, the image source itself can impose a smaller limit, so increasing this setting will not always produce a more detailed map.

For image sources which impose their own pixel limits, FRELLED degrades the resolution to fit the whole region rather than cropping the image. A large region can therefore look much less detailed than a small one retrieved from the same source. The limits used by FRELLED are :

- "Legacy Surveys" : 512 pixels per side. This applies to all images retrieved from this server, including its versions of SDSS, Pan-STARRS and GALEX images.

- "SDSS SkyServer" : 2,048 pixels per side. This source supplies SDSS RGB images only.

- "NASA SkyView" : 4,096 pixels per side. It supplies RGB and individual-band images for SDSS, DSS2 and 2MASS.

- "STScI Pan-STARRS" : a field of view of about 25' per side, corresponding to 6,000 pixels at its native sampling. Reducing the output pixel count cannot enlarge this field. Wider RGB and g/r/i requests can use "Legacy Surveys", but z/y have no equivalent backup. For these bands, reduce the region size or use CDS when available.

- CDS and "ESA DSS2 HiPS" : these routes do not have the smaller cutout pixel limits listed above. FRELLED's own limit still applies, and the available detail depends on the survey images. ESA supplies DSS2 RGB only.

Note that the final map can be smaller in pixel dimensions than these limits because the source image also needs to allow for the region's orientation on the sky and a small surrounding margin.

A final concern is that RGB maps use the colour images supplied by the source, and different sources can give different colour renditions, resolution and coverage for the same survey (FRELLED does not create its own colour image from individual bands). The status line in "Region mapping" shows the source used and the resulting image dimensions.

### Search order

FRELLED first tries "CDS main server", then "CDS secondary server", skipping either if its checkbox is unchecked. If neither supplies the image, the remaining chain depends on the survey and whether you selected RGB or an individual band :

- Legacy and GALEX : "Legacy Surveys".

- DSS2 RGB : "ESA DSS2 HiPS", then "NASA SkyView". Individual bands use "NASA SkyView".

- SDSS RGB : "SDSS SkyServer", then "Legacy Surveys", then "NASA SkyView". Individual bands try "NASA SkyView" first, followed by "Legacy Surveys" for g/r/i only. The u/z bands have no Legacy backup.

- Pan-STARRS : "STScI Pan-STARRS", then "Legacy Surveys" for RGB or g/r/i. The z/y bands have no Legacy backup.

- 2MASS : "NASA SkyView".

- Custom HiPS : the two CDS servers only. FRELLED has no automatic backup for a custom dataset.

Only enabled sources that support the selected survey and band are tried. The search stops at the first usable image. If none of your enabled sources can supply the image, enable a suitable source here and try again.

## Catalogue mirrors

This panel also controls which sources are used for online queries for retrieving tables and other basic object data. They function in the same way as the image mirrors described above. Two additional controls :

- SDSS release : Specified which version of the SDSS to use for the online queries. DR16 and earlier have the useful "Explore" function which links to NED. DR17 and above are flashier but don't have this, which sucks.

  
- Maximum retries : Sets how many times to try a catalogue source before sodding off and going home. 
