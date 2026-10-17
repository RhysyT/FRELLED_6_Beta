"""Object-type choices for the Stage 9 query panel.

The service adapters will map these saved choices to each catalogue's native
taxonomy. Keep identifiers stable so saved Blender scenes survive menu edits.
"""

GROUPS = (
    ('ALL', 'All objects', 'Include every object type from the selected catalogues'),
    ('GALAXIES', 'Galaxies and parts', 'Galaxies, their components, pairs, groups and clusters'),
    ('QUASARS', 'Quasars and active nuclei', 'Quasars and active galactic nuclei'),
    ('STARS', 'Stars and stellar systems', 'Stars, binaries and variable stars'),
    ('CLUSTERS', 'Clusters and associations', 'Star clusters and stellar associations'),
    ('NEBULAE', 'Nebulae and H II regions', 'Nebulae, molecular clouds and H II regions'),
    ('SUPERNOVAE', 'Supernovae and remnants', 'Supernovae and supernova remnants'),
    ('COMPACT', 'Compact objects', 'Pulsars, white dwarfs and related sources'),
    ('OTHER', 'Other sources', 'Sources without one of the above classifications'),
)

# Curated native choices for the GUI review. The adapters must validate these
# against live service metadata before offering catalogue-backed searches.
NED = (
    ('G', 'Galaxy'), ('PofG', 'Part of galaxy'), ('GPair', 'Galaxy pair'),
    ('GTrpl', 'Galaxy triple'), ('GGroup', 'Galaxy group'),
    ('GClstr', 'Galaxy cluster'), ('G_Lens', 'Lensed galaxy'),
    ('QSO', 'Quasar'), ('QGroup', 'QSO group'), ('Q_Lens', 'Lensed QSO'),
    ('*', 'Star or point source'), ('**', 'Double star'),
    ('*Ass', 'Stellar association'), ('*Cl', 'Star cluster'),
    ('EmObj', 'Emission object'), ('HII', 'H II region'),
    ('MCld', 'Molecular cloud'), ('Neb', 'Nebula'),
    ('PN', 'Planetary nebula'), ('RfN', 'Reflection nebula'),
    ('Nova', 'Nova'), ('SN', 'Supernova'), ('SNR', 'Supernova remnant'),
    ('Psr', 'Pulsar'), ('WD*', 'White dwarf'), ('V*', 'Variable star'),
    ('RadioS', 'Radio source'), ('XrayS', 'X-ray source'),
    ('UvS', 'Ultraviolet source'), ('IrS', 'Infrared source'),
    ('Other', 'Other classification'),
)

SIMBAD = (
    ('G', 'Galaxy'), ('GiG', 'Galaxy in group'), ('GiC', 'Galaxy in cluster'),
    ('GrG', 'Group of galaxies'), ('ClG', 'Cluster of galaxies'),
    ('AGN', 'Active galactic nucleus'), ('QSO', 'Quasar'),
    ('*', 'Star'), ('**', 'Double star'), ('V*', 'Variable star'),
    ('Cl*', 'Star cluster'), ('As*', 'Stellar association'),
    ('HII', 'H II region'), ('PN', 'Planetary nebula'),
    ('SNR', 'Supernova remnant'), ('SN*', 'Supernova'),
    ('Psr', 'Pulsar'), ('WD*', 'White dwarf'),
    ('Rad', 'Radio source'), ('X', 'X-ray source'),
)


def choices(tab, search=''):
    entries = GROUPS if tab == 'GROUPS' else NED if tab == 'NED' else SIMBAD
    needle = search.strip().casefold()
    return [(tab + ':' + key, label, description) for key, label, *rest in entries
            for description in [rest[0] if rest else key]
            if needle in key.casefold() or needle in label.casefold()]


def label(key):
    tab, _, native = key.partition(':')
    return next((name for token, name, _ in choices(tab) if token == key), native)
