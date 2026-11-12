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


def choices():
    saved = image_repository.settings().get('survey_sources', {})
    return {key: bool(saved.get(key, True)) for key, _ in SOURCES}


def fixed():
    return bool(image_repository.settings().get('survey_sources_fixed', False))


def set_fixed(value):
    image_repository.settings(survey_sources_fixed=bool(value))


def set_choice(key, value):
    selected = choices()
    selected[key] = bool(value)
    image_repository.settings(survey_sources=selected)


def failed(keys):
    if fixed():
        return
    selected = choices()
    for key in keys:
        if key in selected:
            selected[key] = False
    image_repository.settings(survey_sources=selected)


def opening(count):
    if count % 10 == 0 and not fixed():
        image_repository.settings(survey_sources={key: True for key, _ in SOURCES})
