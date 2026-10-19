"""Shared region-axis text sizing and measured colour-bar title spacing."""
from . import axes, regions


def modules():
    from . import map_legend, renzogram_legend, isosurface_legend
    return (map_legend, renzogram_legend, isosurface_legend)


def size(scene, coll):
    owner = coll.get('frelled_mapping_region')
    if owner is None:
        return scene.frelled_mapping.axes.label_size
    if 'frelled_axes_label_size' not in owner:
        # Adopt existing region axes when opening an older project. A region
        # with just a colour bar uses the same Text size default as new axes.
        from . import region_axes
        existing = next((c for c in region_axes.collections(scene)
                         if c.get('frelled_mapping_region') == owner), None)
        owner['frelled_axes_label_size'] = (existing['frelled_axes_appearance'][0]
            if existing and 'frelled_axes_appearance' in existing else scene.frelled_mapping.axes.label_size)
    return float(owner['frelled_axes_label_size'])


def signature(scene, coll):
    p = scene.frelled_image
    return (size(scene, coll), p.title_size, p.title_gap)


def place_titles(scene, coll, base):
    labels = [ob for ob in coll.objects if 'frelled_legend_label' in ob and ob.data.body]
    titles = [ob for ob in labels if ob.get('frelled_legend_is_title')]
    numbers = [ob for ob in labels if not ob.get('frelled_legend_is_title')]
    if not numbers or not titles:
        return
    for ob in titles:
        ob.data.size *= scene.frelled_image.title_size
    for layer in scene.view_layers:
        layer.update()
    right = max(ob.location.x + max(v.x for v in axes.text_offsets(ob)) for ob in numbers)
    # Same physical default gap as the region-axis renderer: half a tick length.
    gap = base * (.015/.024) * .5 * scene.frelled_image.title_gap
    for ob in titles:
        ob.location.x = right + gap - min(v.x for v in axes.text_offsets(ob))


def update(scene, owners=None):
    for module in modules():
        for coll in module.collections(scene):
            if owners is None or coll.get('frelled_mapping_region') in owners:
                module.draw(scene, coll, force=True)


def appearance(context):
    owners = set(regions.selected(context))
    for owner in owners:
        owner['frelled_axes_label_size'] = context.scene.frelled_mapping.axes.label_size
    update(context.scene, owners)
