"""User-wide survey source choices, independent of saved project state."""
from . import image_repository

# Actual order depends on the requested survey and band.
SOURCES = (
    ('cds_main', 'CDS main server'),
    ('cds_secondary', 'CDS secondary server'),
    ('esa', 'ESA DSS2 HiPS'),
    ('sdss', 'SDSS SkyServer'),
    ('stsci', 'STScI Pan-STARRS'),
    ('skyview', 'NASA SkyView'),
    ('legacy', 'Legacy Surveys'),
)
CATALOGUE_SOURCES = (
    ('catalogue_cds', 'CDS catalogues'),
    ('catalogue_harvard', 'Harvard mirror'),
    ('catalogue_idia', 'South African mirror'),
)
SDSS_RELEASES = (19, 18, 17, 16, 15, 14, 13, 12)


def sdss_release():
    value = int(image_repository.settings().get('sdss_query_release', SDSS_RELEASES[0]))
    return value if value in SDSS_RELEASES else SDSS_RELEASES[0]


def set_sdss_release(value):
    if value not in SDSS_RELEASES:
        raise ValueError('Choose an available SDSS data release.')
    image_repository.settings(sdss_query_release=value)


def choices(catalogues=False):
    saved = image_repository.settings().get('catalogue_sources' if catalogues else 'survey_sources', {})
    return {key: bool(saved.get(key, True)) for key, _ in (CATALOGUE_SOURCES if catalogues else SOURCES)}


def fixed():
    return bool(image_repository.settings().get('survey_sources_fixed', False))


def wait_retries():
    return max(1, min(1000, int(image_repository.settings().get('catalogue_wait_retries', 10))))


def set_wait_retries(value):
    image_repository.settings(catalogue_wait_retries=max(1, min(1000, int(value))))


def set_fixed(value):
    image_repository.settings(survey_sources_fixed=bool(value))


def set_choice(key, value, catalogues=False):
    selected = choices(catalogues)
    selected[key] = bool(value)
    image_repository.settings(**{'catalogue_sources' if catalogues else 'survey_sources': selected})


def failed(keys, catalogues=False):
    if fixed():
        return
    selected = choices(catalogues)
    for key in keys:
        if key in selected:
            selected[key] = False
    image_repository.settings(**{'catalogue_sources' if catalogues else 'survey_sources': selected})


def opening(count):
    if count % 10 == 0 and not fixed():
        image_repository.settings(survey_sources={key: True for key, _ in SOURCES})
        image_repository.settings(catalogue_sources={key: True for key, _ in CATALOGUE_SOURCES})
