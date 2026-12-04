"""Per-volume mode associations. Immutable image files are never moved here."""
import copy


def manifests(item):
    return [item['manifest'], *item.get('variants', {}).values()]


def effective(item, mode):
    return item.get('variants', {}).get(mode, item['manifest'])


def assign(item, incoming, mode, separate, previous=None, pair=None):
    compatible = (previous and previous.get('source_identity') == item.get('source_identity')
                  and previous['manifest']['source'] == incoming['source']
                  and previous['manifest']['shape'] == incoming['shape']
                  and previous['manifest'].get('hdu') == incoming.get('hdu'))
    variants = copy.deepcopy(previous.get('variants', {})) if compatible and separate else {}
    if compatible and separate and not variants:
        variants = {other: copy.deepcopy(previous['manifest']) for other in ('2D', '3D')}
    if pair:
        variants = copy.deepcopy(pair)
    elif separate:
        variants[mode] = copy.deepcopy(incoming)
    else:
        variants = {other: copy.deepcopy(incoming) for other in ('2D', '3D')}
    item['variants'] = variants


def for_mode(items, mode):
    from . import shared_images
    result = copy.deepcopy(items)
    for item in result:
        manifest = effective(item, mode)
        if not all(shared_images.available(p) for paths in manifest['projections'].values() for p in paths):
            raise ValueError('Images for ' + item['name'] + ' are unavailable. Use image recovery in "Project management".')
        item['manifest'] = copy.deepcopy(manifest)
    if result and any(item['manifest']['indices'] != result[0]['manifest']['indices'] for item in result):
        raise ValueError('The selected mode needs matching slice coverage for every volume. Reload with common projection and sampling settings.')
    return result


def request_mode(scene, target):
    """Stage the target association before changing the visible scene."""
    import uuid
    from . import volumes, modes, jobs, progress
    volumes.stash(scene)
    original = volumes.entries(scene)
    if not original or not any(v.get('variants') for v in original):
        return False
    items = for_mode(original, target)
    if all(v['manifest'] == old['manifest'] for v, old in zip(items, original)):
        return False
    token = uuid.uuid4().hex
    jobs.active = dict(scene=scene, operation='assembly', volume_action='mode_switch',
        status_before=scene.frelled.status,
        token=token, mode=target, target_mode=target, slice_frames={},
        process=None, tree=None, log=None, entries=items,
        manifest=items[0]['manifest'], active_volume=scene['frelled_active_volume'],
        builder=volumes.build(scene, items, token, target))
    jobs.suspend_fits(jobs.active)
    progress.status(scene, 'Preparing ' + target + ' images...')
    return True
