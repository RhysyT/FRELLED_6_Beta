"""Initial planar-map placement and stretch of freely chosen map positions."""
EXCLUDED = {'AXES', 'RENZOGRAM', 'ISOSURFACES', 'SEGMENTATION'}


def planes(scene):
    return [ob for ob in scene.objects if ob.get('frelled_map_plane') and
            ob.get('frelled_mapping_product') not in EXCLUDED]


def initialize(scene):
    groups = {}
    for ob in planes(scene):
        key = ob.get('frelled_mapping_product')
        owner = ob.get('frelled_mapping_region')
        token = (key, str(ob.get('frelled_mapping_variant','')))
        groups.setdefault(owner, {}).setdefault(token, []).append(ob)
    for products in groups.values():
        # Initially place survey planes behind the other planar products.
        ordered = sorted(products, key=lambda token: (token[0] == 'SURVEY', token))
        occupied = [ob.location.y for group in products.values() for ob in group
                    if 'frelled_map_stretch' in ob]
        for offset, token in enumerate(ordered):
            fresh = [ob for ob in products[token] if 'frelled_map_stretch' not in ob]
            if not fresh: continue
            depth = float(fresh[0]['frelled_map_depth'])*scene.frelled.spectral_stretch + offset
            # Reserve a full scene-unit gap. Existing transforms are float32,
            # and stretch can leave layers between the original integer slots.
            for value in sorted(occupied):
                if abs(depth-value) < 1:
                    depth = value+1
            for ob in fresh:
                ob.location.y = depth
                stretch = float(scene.frelled.spectral_stretch)
                ob['frelled_map_stretch'] = stretch
                ob['frelled_map_unstretched_y'] = depth/stretch if stretch else float(ob['frelled_map_depth'])
            occupied.append(fresh[0].location.y)


def adopt_saved(scene):
    """Preserve positions in older saved viewers, without reapplying rear placement."""
    stretch = float(scene.frelled.spectral_stretch)
    for ob in planes(scene):
        if 'frelled_map_stretch' not in ob:
            ob['frelled_map_stretch'] = stretch
            ob['frelled_map_unstretched_y'] = ob.location.y/stretch if stretch else float(ob['frelled_map_depth'])
    apply_stretch(scene)


def apply_stretch(scene):
    stretch = float(scene.frelled.spectral_stretch)
    for ob in planes(scene):
        previous = float(ob.get('frelled_map_stretch', stretch))
        if previous == stretch: continue
        # Use the actual translated position, not its former region boundary.
        if previous:
            depth = ob.location.y/previous
        else:
            depth = float(ob.get('frelled_map_unstretched_y', ob['frelled_map_depth']))
            depth += ob.location.y  # Any displacement made while flattened.
        ob['frelled_map_unstretched_y'] = depth
        ob.location.y = depth*stretch
        ob['frelled_map_stretch'] = stretch
