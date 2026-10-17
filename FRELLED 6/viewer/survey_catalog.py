"""Explicit HiPS products and source image sampling (arcsec per pixel)."""
MAX_SIDE = 4096
CATALOG = {
    'SDSS': dict(label='SDSS', root='CDS/P/SDSS9', rgb='color', bands=('u','g','r','i','z'), native=.396),
    'LEGACY': dict(label='Legacy', root='CDS/P/DESI-Legacy-Surveys/DR10', rgb='color', bands=('g','r','i','z'), native=.262),
    'GALEX': dict(label='GALEX', root='CDS/P/GALEXGR6_7', rgb='color', bands=('FUV','NUV'), native=1.5),
    'PANSTARRS': dict(label='Pan-STARRS', root='CDS/P/PanSTARRS/DR1', rgb='color-i-r-g', bands=('g','r','i','z','y'), native=.25),
    'DSS2': dict(label='DSS2', root='CDS/P/DSS2', rgb='color', bands=('blue','red','NIR'), native=1.),
    '2MASS': dict(label='2MASS', root='CDS/P/2MASS', rgb='color', bands=('J','H','K'), native=1.),
}
BAND_LABELS = {'blue':'Blue', 'red':'Red', 'NIR':'Near-infrared', 'K':'Ks'}
# Keep enum tuples alive for Blender's dynamic enum string lifetime.
BAND_ITEMS = {key: [(b, BAND_LABELS.get(b,b), 'Use the '+BAND_LABELS.get(b,b)+' band', i)
                    for i,b in enumerate(value['bands'])] for key,value in CATALOG.items()}
BAND_ITEMS['CUSTOM'] = [('CUSTOM', 'Dataset', 'Use the supplied single-band HiPS dataset', 0)]


def band_items(props, context):
    return BAND_ITEMS.get(props.survey, BAND_ITEMS['CUSTOM'])


def band(props):
    choices = CATALOG.get(props.survey, {}).get('bands', ('CUSTOM',))
    return props.survey_band if props.survey_band in choices else choices[0]


def product(props):
    if props.survey == 'CUSTOM':
        hips = props.dataset.strip()
        if not hips: raise ValueError('Enter a Custom HiPS identifier or URL.')
        return dict(hips=hips, rgb=props.survey_format == 'RGB', native=None,
                    variant='Custom '+props.survey_format, survey='CUSTOM')
    entry = CATALOG[props.survey]
    rgb = props.survey_format == 'RGB'
    selected = entry['rgb'] if rgb else band(props)
    return dict(hips=entry['root']+'/'+selected, rgb=rgb, native=entry['native'],
                variant=entry['label']+' '+('RGB' if rgb else BAND_LABELS.get(selected,selected)),
                survey=props.survey)
