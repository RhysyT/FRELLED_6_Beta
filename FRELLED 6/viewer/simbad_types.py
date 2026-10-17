"""SIMBAD primary-type groups for formatted web criteria searches.

Snapshot checked against CDS otype_nodes.json and otype_links.json, 2026-09-29:
https://simbad.cds.unistra.fr/guide/otypes/json/otype_nodes.json
https://simbad.cds.unistra.fr/guide/otypes/json/otype_links.json
Includes candidate codes. Galaxies exclude QSO and its descendants, while
Seyferts can belong to both galaxy and active-nucleus groups. Exact native
choices are handled separately. Refresh mappings if CDS changes its taxonomy.
"""

GROUPS = {'GALAXIES': ('AG?', 'AGN', 'BiC', 'C?G', 'CGG', 'ClG', 'EmG', 'G', 'G?', 'GiC', 'GiG', 'GiP',
              'Gr?', 'GrG', 'H2G', 'IG', 'LIN', 'LSB', 'LeG', 'PCG', 'PCG?', 'PaG', 'PoG', 'SBG',
              'SC?', 'SCG', 'Sy1', 'Sy2', 'SyG', 'bCG', 'rG'),
 'QUASARS': ('AG?', 'AGN', 'BL?', 'BLL', 'Bla', 'Bz?', 'LIN', 'LeQ', 'Q?', 'QSO', 'Sy1', 'Sy2',
             'SyG', 'rG'),
 'STARS': ('*', '**', '**?', 'AB*', 'AB?', 'Ae*', 'Ae?', 'BD*', 'BD?', 'BS*', 'BS?', 'BY*', 'BY?',
           'Be*', 'Be?', 'C*', 'C*?', 'CV*', 'CV?', 'Ce*', 'Ce?', 'EB*', 'EB?', 'El*', 'El?', 'Em*',
           'Er*', 'Er?', 'Ev*', 'Ev?', 'HB*', 'HB?', 'HS*', 'HS?', 'HV*', 'HX?', 'HXB', 'Ir*',
           'LM*', 'LM?', 'LP*', 'LP?', 'LX?', 'LXB', 'MS*', 'MS?', 'Ma*', 'Ma?', 'Mi*', 'Mi?', 'N*',
           'N*?', 'No*', 'No?', 'OH*', 'OH?', 'Or*', 'PM*', 'Pe*', 'Pe?', 'Psr', 'Pu*', 'Pu?',
           'RB?', 'RC*', 'RC?', 'RG*', 'RR*', 'RR?', 'RS*', 'RS?', 'RV*', 'RV?', 'Ro*', 'Ro?', 'S*',
           'S*?', 'SB*', 'SB?', 'SN*', 'SN?', 'SX*', 'Sy*', 'Sy?', 'TT*', 'TT?', 'V*', 'V*?', 'WD*',
           'WD?', 'WR*', 'WR?', 'WV*', 'WV?', 'XB*', 'XB?', 'Y*?', 'Y*O', 'a2*', 'a2?', 'bC*',
           'bC?', 'cC*', 'dS*', 'gD*', 'pA*', 'pA?', 's*b', 's*r', 's*y', 's?b', 's?r', 's?y',
           'sg*', 'sg?'),
 'CLUSTERS': ('As*', 'As?', 'Cl*', 'Cl?', 'Gl?', 'GlC', 'MGr', 'OpC', 'St*'),
 'NEBULAE': ('CGb', 'Cld', 'DNe', 'GNe', 'HH', 'HII', 'HVC', 'ISM', 'MoC', 'PN', 'PN?', 'RNe',
             'SFR', 'bub', 'cor', 'flt', 'glb', 'of?', 'out', 'sh'),
 'SUPERNOVAE': ('SN*', 'SN?', 'SNR', 'SR?'),
 'COMPACT': ('BH', 'BH?', 'N*', 'N*?', 'Psr', 'WD*', 'WD?'),
 'OTHER': ('?', 'EmO', 'FIR', 'GWE', 'HI', 'IR', 'LI?', 'LS?', 'Le?', 'LeI', 'Lev', 'MIR', 'Mas',
           'NIR', 'Opt', 'Pl', 'Pl?', 'PoC', 'Rad', 'ULX', 'UV', 'UX?', 'X', 'blu', 'cm', 'err',
           'ev', 'gB', 'gLS', 'gLe', 'gam', 'grv', 'mR', 'mm', 'mul', 'rB', 'reg', 'smm', 'var',
           'vid')}

# Galaxy selection includes primary galaxy subtypes, but not quasars or galaxy sets.
GALAXY_TYPES = ('AG?', 'AGN', 'BiC', 'EmG', 'G', 'G?', 'GiC', 'GiG', 'GiP', 'H2G', 'LIN', 'LSB', 'SBG', 'Sy1', 'Sy2', 'SyG', 'bCG', 'rG')
