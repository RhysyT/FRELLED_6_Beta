"""Offline planar-map placement at fractional depths and changing stretch."""
import importlib.util
import json
import os
from pathlib import Path
from types import SimpleNamespace

import bpy

REPO = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, REPO/'FRELLED 6/viewer'/f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


layers = load('map_layers')
paths = load('work_paths')
out = paths.directory(Path(os.environ['FRELLED_OS_CHECK_OUT']).name+'/maps')
report = {'checks': {}, 'failures': {}, 'examples': []}


def check(name, condition, detail=None):
    report['checks'][name] = bool(condition)
    if not condition:
        report['failures'][name] = detail


def plane(scene, owner, kind, depth, variant=''):
    ob = bpy.data.objects.new(kind, None)
    scene.collection.objects.link(ob)
    ob['frelled_map_plane'] = True
    ob['frelled_mapping_product'] = kind
    ob['frelled_mapping_variant'] = variant
    ob['frelled_mapping_region'] = owner
    ob['frelled_map_depth'] = depth
    return ob


# Survey-first generation makes a subsequently generated flux map test the
# existing plane's rounded coordinate, rather than starting in a different slot.
for depth in (438.1234567, 1234.56789, 87.654321):
    real = bpy.data.scenes.new('Survey first')
    settings = SimpleNamespace(spectral_stretch=2.7)
    scene = SimpleNamespace(objects=real.objects, frelled=settings)
    owner = bpy.data.objects.new('Region', None)
    real.collection.objects.link(owner)
    survey = plane(real, owner, 'SURVEY', depth, 'Legacy Survey')
    layers.initialize(scene)
    flux = plane(real, owner, 'FLUX', depth)
    layers.initialize(scene)
    gap = abs(flux.location.y-survey.location.y)
    check(f'survey_first_{depth}', gap >= .999, [flux.location.y, survey.location.y])
    report['examples'].append(dict(depth=depth, flux=flux.location.y, survey=survey.location.y))
    for ob in list(real.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.scenes.remove(real)


# Real Blender Objects retain float32 transforms. A lightweight scene wrapper
# isolates placement from unrelated viewer callbacks and scientific I/O.
for stretch in (.1, .37, 1., 2.7, 10.):
    real = bpy.data.scenes.new('Map placement check')
    settings = SimpleNamespace(spectral_stretch=stretch)
    scene = SimpleNamespace(objects=real.objects, frelled=settings)
    owners = [bpy.data.objects.new(f'Region {i}', None) for i in range(3)]
    fluxes = []
    for owner, depth in zip(owners, (438.1234567, 1234.56789, 87.654321)):
        real.collection.objects.link(owner)
        fluxes.append(plane(real, owner, 'FLUX', depth))
    layers.initialize(scene)
    # Stretch before/during the simulated asynchronous survey request.
    settings.spectral_stretch = stretch*1.3
    layers.apply_stretch(scene)
    surveys = []
    for i, (owner, flux) in enumerate(zip(owners, fluxes)):
        survey = plane(real, owner, 'SURVEY', float(flux['frelled_map_depth']), 'Legacy Survey')
        layers.initialize(scene)
        surveys.append(survey)
        gap = survey.location.y-flux.location.y
        check(f'initial_gap_{stretch}_{i}', gap >= .999, gap)
        if gap < .999:
            report['examples'].append(dict(stretch=settings.spectral_stretch,
                depth=flux['frelled_map_depth'], flux=flux.location.y, survey=survey.location.y))
    # Regeneration replaces only one owner's flux map, retaining its survey.
    for i, (owner, old, survey) in enumerate(zip(owners, fluxes, surveys)):
        depth = float(old['frelled_map_depth'])
        bpy.data.objects.remove(old, do_unlink=True)
        fresh = plane(real, owner, 'FLUX', depth)
        layers.initialize(scene)
        check(f'regenerated_gap_{stretch}_{i}', abs(survey.location.y-fresh.location.y) >= .999,
              [fresh.location.y, survey.location.y])
        fluxes[i] = fresh
    before = [ob.location.y for ob in [*fluxes, *surveys]]
    settings.spectral_stretch = 0
    layers.apply_stretch(scene)
    check(f'collapse_{stretch}', all(ob.location.y == 0 for ob in [*fluxes, *surveys]))
    settings.spectral_stretch = stretch*1.3
    layers.apply_stretch(scene)
    check(f'restore_{stretch}', all(abs(ob.location.y-y) < .001
          for ob, y in zip([*fluxes, *surveys], before)))
    # Adding a later survey at a non-integral scaled gap still needs a full gap.
    settings.spectral_stretch *= .37
    layers.apply_stretch(scene)
    for i, (owner, flux, survey) in enumerate(zip(owners, fluxes, surveys)):
        peak = plane(real, owner, 'PEAK', flux['frelled_map_depth'])
        layers.initialize(scene)
        check(f'fractional_slot_{stretch}_{i}', min(abs(peak.location.y-ob.location.y)
              for ob in (flux, survey)) >= .999, [flux.location.y, survey.location.y, peak.location.y])
        later = plane(real, owner, 'SURVEY', flux['frelled_map_depth'], 'Second survey')
        layers.initialize(scene)
        check(f'later_gap_{stretch}_{i}', min(abs(later.location.y-ob.location.y)
              for ob in (flux, survey, peak)) >= .999, [flux.location.y, survey.location.y, later.location.y])
    # Manual translation is preserved by subsequent initialization and stretch.
    fluxes[0].location.y += 7
    chosen = fluxes[0].location.y
    layers.initialize(scene)
    check(f'translation_{stretch}', fluxes[0].location.y == chosen)
    settings.spectral_stretch *= 2
    layers.apply_stretch(scene)
    check(f'translated_stretch_{stretch}', abs(fluxes[0].location.y-2*chosen) < .001)
    for ob in list(real.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.scenes.remove(real)

report['passed'] = all(report['checks'].values())
(out/'checks.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
print('MAP_PLACEMENT', sum(report['checks'].values()), '/', len(report['checks']),
      'passed;', len(report['failures']), 'failures', flush=True)
if not report['passed']:
    print('EXAMPLES', report['examples'][:3], flush=True)
    raise AssertionError('Map placement checks failed. See '+str(out/'checks.json'))
