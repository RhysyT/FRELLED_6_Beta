"""Stage 8 controls for scientific maps and region products."""
import math

import bpy
from bpy.props import (BoolProperty, EnumProperty, FloatProperty,
                       FloatVectorProperty, IntProperty, PointerProperty, StringProperty)

from . import palettes, regions, survey_catalog, operations, project_folder, region_vectors
from .analysis import AnalysisPanel

MAX_PRODUCT_VERTICES = 1_000_000  # Default. Active limits are saved in scene.frelled_safety.


def check_mesh_budget(vertex_counts, scene=None, *, limit_name='mesh_vertices'):
    """Check all member meshes of ONE region product, not each level separately.

    Call incrementally while staging as well as before commit. Generation callers
    retain responsibility for cancellation and cleanup.
    """
    from . import safety_limits
    maximum = safety_limits.limit(scene or bpy.context.scene, limit_name)
    total = 0
    for count in vertex_counts:
        if not isinstance(count, int) or count < 0:
            raise ValueError('Vertex counts must be nonnegative integers.')
        total += count
        if maximum and total > maximum:
            if limit_name == 'point_cloud_voxels':
                raise ValueError(f'Cancelled: this point cloud map exceeds {maximum:,} voxels. '
                                 'This limit can be adjusted in the "Safety limits" panel.')
            raise ValueError(f'Cancelled: this region map exceeds {maximum:,} vertices across all levels/components.')
    return total


def tip(text):
    return text + ' — PLACEHOLDER'


# Stable identifiers also provide a future product registry and visibility order.
PRODUCTS = (
    ('FLUX', 'Integrated flux map', 'map', 'Int. flux', 'Display flux integrated over the region spectral range'),
    ('PEAK', 'Peak flux map', 'map', 'Peak flux', 'Display the maximum flux along each line of sight in the region'),
    ('MOMENT1', 'Flux-weighted velocity (moment 1)', 'map', 'Velocity', 'Display the flux-weighted mean velocity within the region'),
    ('MOMENT2', 'Velocity dispersion (moment 2)', 'map', 'Dispersion', 'Display the velocity dispersion within the region'),
    ('FLUX_CONTOURS', 'Integrated flux contours', 'contour', 'Int. contours', 'Draw contours of the integrated flux within the region'),
    ('PEAK_CONTOURS', 'Peak flux contours', 'contour', 'Peak contours', 'Draw contours of the peak flux within the region'),
    ('RENZOGRAM', 'Renzogram', 'renzogram', 'Renzo', 'Draw one contour level in each spectral channel'),
    ('ISOSURFACES', 'Isosurfaces', 'surface', 'Iso', 'Extract surfaces of equal data value'),
    ('SEGMENTATION', 'Pregenerated segmentation map', 'segmentation', 'Segments', 'Read an external mask FITS file with one object per mask number in each selected region'),
    ('SURVEY', 'Survey image', 'survey', 'Survey', 'Display an external survey cutout aligned with the region sky footprint'),
    ('AXES', 'Axes', 'axes', 'Axes', 'Draw coordinate axes enclosing each selected region using the Analysis conventions'),
    ('VOXELS', 'Flux voxel map', 'points', 'Voxels', 'Generate an editable vertex cloud of voxel centres inside the region and calculate its flux'),
    ('VECTORS', 'Vectors', 'vectors', 'Vectors', 'Read a vector table and show vectors within each selected region'),
)
SPEC = {item[0]: item for item in PRODUCTS}
PRODUCT_ITEMS = []
for index, (key, label, family, short, description) in enumerate(PRODUCTS):
    if index in (4, 8, 10): PRODUCT_ITEMS.append(None)
    PRODUCT_ITEMS.append((key, label, description if key in
                          ('FLUX', 'PEAK', 'MOMENT1', 'MOMENT2', 'FLUX_CONTOURS', 'PEAK_CONTOURS', 'AXES', 'SURVEY', 'RENZOGRAM', 'ISOSURFACES')
                          or key in ('VOXELS', 'SEGMENTATION', 'VECTORS') else tip(description), index))
PALETTE_ITEMS = [(key, label, tip('Colour the map using the "'+label+'" colour scheme'), number)
                 for key, label, _, number in palettes.ITEMS]
PALETTE_ITEMS.append(('SINGLE', 'Single colour', tip('Use one chosen colour for every contour or surface'), len(PALETTE_ITEMS)))
SURVEYS = [('SDSS', 'SDSS'), ('LEGACY', 'Legacy Survey'), ('GALEX', 'GALEX'),
           ('PANSTARRS', 'Pan-STARRS'), ('CUSTOM', 'Custom HiPS'), ('DSS2', 'DSS2'), ('2MASS', '2MASS')]


def options(*items):
    return [(key, label, tip(description)) for key, label, description in items]


def axes_appearance(props, context):
    if context.scene and props == context.scene.frelled_mapping.axes:
        from . import region_axes
        region_axes.appearance(context)


def survey_appearance(props, context):
    from . import surveys
    surveys.appearance(props, context)


def map_appearance(props, context):
    from . import maps
    maps.appearance(props, context)


def survey_changed(props, context):
    props.survey_band = survey_catalog.BAND_ITEMS[props.survey][0][0]


def renzogram_appearance(props, context):
    from . import renzograms
    renzograms.appearance(props, context)
    from . import isosurfaces
    isosurfaces.appearance(props, context)
    from . import segmentation
    segmentation.appearance(props, context)
    from . import flux_contours
    flux_contours.appearance(props, context)
    map_appearance(props, context)


def renzogram_channel_changed(props, context):
    from . import renzograms
    if context.scene and props == context.scene.frelled_mapping.renzogram:
        renzograms.update(context.scene)


def reverse_appearance(props, context):
    renzogram_appearance(props, context)
    survey_appearance(props, context)


class FRELLED_MappingProductSettings(bpy.types.PropertyGroup):
    scaling: EnumProperty(name='', default='ACTUAL', update=map_appearance, description=tip('Choose "Actual" or "Normalised" data values'),
        items=options(('ACTUAL', 'Actual', 'Enter the true values of the data in the minimum/maximum sliders'), ('NORMALISED', 'Normalised', 'Set the fractional data display range, i.e. 0 gives the lowest finite data value, while 1 gives the finite maximum value')))
    minimum: FloatProperty(name='', default=0, precision=4, update=map_appearance, description=tip('Lowest data value to display in the map'))
    maximum: FloatProperty(name='', default=1, precision=4, update=map_appearance, description=tip('Highest data value to display in the map'))
    level: FloatProperty(name='', default=.1, precision=4, description=tip('The single contour level used in every channel of the renzogram'))
    step: FloatProperty(name='', default=.1, precision=4, description=tip('Linearly increase each successive contour or surface value by this amount'))
    factor: FloatProperty(name='', default=2, precision=3, description=tip('Multiply each successive contour or surface value by this amount'))
    thickness: FloatProperty(name='', default=.1, min=.001, soft_max=2, precision=3, update=renzogram_appearance, description=tip('Set the thickness of the contour lines'))
    spacing: EnumProperty(name='', default='ADD', description=tip('Choose "Linear" or "Multiply" spacing for contour or surface levels'),
        items=options(('ADD', 'Linear', 'Increase each successive value by "Step"'), ('MULTIPLY', 'Multiply', 'Multiply each successive value by "Factor"')))
    stretch: EnumProperty(name='', default='LINEAR', update=map_appearance, description=tip('Set whether the map is shown using a linear or logarithmic transfer function'),
        items=options(('LINEAR', 'Linear', 'Colour transfer scaling\nUsing a linear scale for the colour transfer function'), ('LOG', 'Log', 'Colour transfer scaling\nUsing a logarithmic scale for the colour transfer function')))
    palette: EnumProperty(name='', default='jet', items=PALETTE_ITEMS, update=renzogram_appearance, description=tip('Choose a colour scheme, or "Single colour" for contours and surfaces'))
    image_palette: EnumProperty(name='', default='jet', items=PALETTE_ITEMS[:-1], update=map_appearance, description=tip('Choose the colour scheme for a map or single-band survey image'))
    reverse: BoolProperty(name='Reverse', default=False, update=reverse_appearance, description='Reverse the order of the colour scheme.')
    invert: BoolProperty(name='Invert', default=False, update=survey_appearance, description='Show negative image.')
    colour: FloatVectorProperty(name='', subtype='COLOR', size=3, default=(1,1,1), min=0, max=1, update=renzogram_appearance, description=tip('Choose the single colour for contours, surfaces or axes'))
    axes_colour: FloatVectorProperty(name='', subtype='COLOR', size=3, min=0, max=1,
        get=lambda self: self.colour, set=lambda self, value: setattr(self, 'colour', value),
        update=axes_appearance, description='Choose the colour of region axes and labels')
    colour_by: EnumProperty(name='', default='SPECTRAL', update=renzogram_appearance, description='Colour every contour by the map’s spectral position, or colour successive contours by data level',
        items=options(('SPECTRAL', 'Spectral position', 'Contours will have colours set according to their position along the spectral axis'), ('LEVEL', 'Contour level', 'Contours will have their colours set according to their data level')))
    colour_range: EnumProperty(name='', default='GLOBAL', update=renzogram_appearance, description='Choose the spectral range used to colour contour maps',
        items=options(('GLOBAL', 'Global', 'Use the full cube spectral range'), ('LOCAL', 'Local', 'Use the spectral range of each region independently'), ('SELECTED', 'Selected', 'Use the combined spectral extent of all selected regions')))
    lock_to_channel: BoolProperty(name='Lock to channel', default=False, update=renzogram_channel_changed,
        description='Use the timeline to choose which renzogram channel is shown. Works in "2D" and "3D", including when "Show FITS" is disabled')
    display: EnumProperty(name='', default='OPAQUE', update=renzogram_appearance, description=tip('Choose "Opaque" or "Transparent" display'),
        items=options(('OPAQUE', 'Opaque', 'Show the image as opaque for maximum visibility'), ('TRANSPARENT', 'Transparent', 'Show the image as partially transparent to allow multiple images to be overlaid')))
    opacity: FloatProperty(name='', default=.5, min=0, max=1, subtype='FACTOR', update=renzogram_appearance, description=tip('Set the map opacity from invisible (0) to opaque (1)'))
    brightness: FloatProperty(name='', default=1, min=0, soft_max=3, update=map_appearance, description=tip('Adjust the displayed image brightness'))
    contrast: FloatProperty(name='', default=1, min=0, soft_max=3, update=map_appearance, description=tip('Adjust the displayed image contrast'))
    filepath: StringProperty(name='', subtype='FILE_PATH', description='Choose a 3D segmentation FITS file aligned with the Analysis cube')
    survey: EnumProperty(name='', default='SDSS', items=[(key,label,'Choose '+label+' imagery') for key,label in SURVEYS], update=survey_changed, description='Choose the survey family')
    survey_format: EnumProperty(name='', default='RGB', description='Show a survey RGB composite or colour a single-band image',
        items=[('RGB', 'RGB', 'Show the survey colour composite'), ('BAND', 'Single band', 'Use a colour scheme for one survey band')])
    dataset: StringProperty(name='', description='Custom HiPS dataset identifier or HTTP(S) URL')
    survey_band: EnumProperty(name='', items=survey_catalog.band_items, description='Choose an available survey band. Fields outside its coverage are blank')
    survey_brightness: FloatProperty(name='', min=0, soft_max=3,
        get=lambda self: self.brightness, set=lambda self,v: setattr(self,'brightness',v),
        update=survey_appearance, description='Multiply the brightness of matching survey maps for selected regions')
    survey_contrast: FloatProperty(name='', min=0, soft_max=3,
        get=lambda self: self.contrast, set=lambda self,v: setattr(self,'contrast',v),
        update=survey_appearance, description='Adjust contrast about mid-grey for matching survey maps')
    survey_opacity: FloatProperty(name='', min=0, max=1, subtype='FACTOR',
        get=lambda self: self.opacity, set=lambda self,v: setattr(self,'opacity',v),
        update=survey_appearance, description='Set the opacity of matching survey maps')
    survey_display: EnumProperty(name='', items=[('OPAQUE','Opaque','Show covered pixels as opaque'),('TRANSPARENT','Transparent','Use the chosen opacity')],
        get=lambda self: int(self.display == 'TRANSPARENT'),
        set=lambda self,v: setattr(self,'display',('OPAQUE','TRANSPARENT')[v]), update=survey_appearance)
    survey_palette: EnumProperty(name='', items=[(key,label,'Use the "'+label+'" colour scheme',i) for key,label,_,i in palettes.ITEMS],
        get=lambda self: next(i for key,_,_,i in palettes.ITEMS if key == self.image_palette),
        set=lambda self,v: setattr(self,'image_palette',palettes.ITEMS[v][0]), update=survey_appearance,
        description='Colour matching single-band survey maps for selected regions')
    resolution: IntProperty(name='', default=1024, min=16, max=4096, description=tip('Requested cutout width in pixels, with height set according to the region aspect ratio'))
    label_size: FloatProperty(name='', default=1, min=.01, soft_max=3, update=axes_appearance, description='Set the size of region axes and colour-bar text for the selected regions')
    line_width: FloatProperty(name='', default=.1, min=.001, soft_max=2, update=axes_appearance, description='Set the displayed width of region axis lines')
    coordinate_mode: EnumProperty(name='Coordinates', default='WCS', items=(
        ('WCS', 'WCS', 'Use the Analysis FITS file world coordinates for region axes'),
        ('PHYSICAL', 'Physical', 'Show spatial offsets from the region centre in physical units. The spectral axis uses Analysis FITS file coordinates')),
        description='Choose the spatial coordinates used when generating region axes. Changing any settings here requires regenerating the axes')
    angular_offset: BoolProperty(name='Offset', default=False,
        description='Show angular offsets from the region centre using the Analysis FITS file. Regenerate the axes to apply')
    distance: FloatProperty(name='Distance', default=1., min=0., soft_max=1000., precision=4,
        description='Distance to the region for converting angular offsets into physical offsets')
    distance_unit: EnumProperty(name='Distance unit', default='Mpc', items=[
        (unit, unit, 'Enter the distance in '+label) for unit, label in
        (('pc', 'parsecs'), ('kpc', 'kiloparsecs'), ('Mpc', 'megaparsecs'), ('Gpc', 'gigaparsecs'))],
        description='Units of the entered distance. Offset labels automatically use suitable physical units')
    use_systemic: BoolProperty(name='Systemic', default=False,
        description='Calculate the distance as cz/H0 from the region centre spectral coordinate. Requires a positive redshift. Turn this off to enter a distance')
    hubble: FloatProperty(name='H0', default=71., min=0., soft_max=150., precision=2,
        description='Hubble constant in km/s/Mpc for "Systemic". This uses the low-redshift relation D = cz/H0')
    advanced: BoolProperty(name='', default=False, description=tip('Show optional settings for this map'))


def map_alias(field):
    """Functional image-map controls sharing the saved shell values."""
    original = FRELLED_MappingProductSettings.__annotations__[field]
    kwargs = original.keywords.copy()
    kwargs.pop('default', None); kwargs.pop('update', None)
    kwargs['description'] = kwargs.get('description', '').replace(' — PLACEHOLDER', '')
    descriptions = {
        'scaling': 'Use physical values or fractions of this generated map’s finite minimum–maximum range',
        'minimum': 'Data value mapped to the bottom of the colour and transparency transfer',
        'maximum': 'Data value mapped to the top of the colour and transparency transfer. Crossing the endpoints reverses it',
        'stretch': 'Use a linear transfer or a logarithmic transfer shifted to support signed data',
        'image_palette': 'Choose the live colour scheme for matching maps in selected regions',
        'brightness': 'Multiply map colours without changing opacity',
        'contrast': 'Adjust map colour contrast about mid-grey without changing opacity',
        'display': 'Choose opaque valid pixels or intensity-dependent transparency',
        'opacity': 'Set the maximum opacity. The image intensity scales opacity from zero to this value',
    }
    kwargs['description'] = descriptions[field]
    if 'items' in kwargs:
        items = [tuple(value.replace(' — PLACEHOLDER', '') if isinstance(value, str) else value
                       for value in item) for item in kwargs['items']]
        if field == 'display':
            items = [('OPAQUE', 'Opaque', 'Show every valid map pixel as opaque'),
                     ('TRANSPARENT', 'Transparent', 'Scale opacity by image intensity up to the chosen maximum')]
        kwargs['items'] = items
        values = {item[0]: item[3] if len(item) == 4 else index for index, item in enumerate(items)}
        inverse = {number: key for key, number in values.items()}
        kwargs['get'] = lambda self: values[getattr(self, field)]
        if field == 'scaling':
            def set_scaling(self, number):
                from . import maps
                maps.set_scaling(self, inverse[number])
            kwargs['set'] = set_scaling
        else:
            kwargs['set'] = lambda self, number: setattr(self, field, inverse[number])
    else:
        kwargs['get'] = lambda self: getattr(self, field)
        kwargs['set'] = lambda self, number: setattr(self, field, number)
    return original.function(**kwargs)


for field in ('scaling', 'minimum', 'maximum', 'stretch', 'image_palette',
              'brightness', 'contrast', 'display', 'opacity'):
    FRELLED_MappingProductSettings.__annotations__['map_'+field] = map_alias(field)


# Functional renzogram aliases preserve saved shell values while other products
# keep their PLACEHOLDER descriptions. Appearance is handled by backing fields.
def renzogram_alias(field):
    original = FRELLED_MappingProductSettings.__annotations__[field]
    kwargs = original.keywords.copy()
    kwargs.pop('default', None); kwargs.pop('update', None)
    kwargs['description'] = kwargs.get('description', '').replace(' — PLACEHOLDER', '')
    if field == 'scaling': kwargs['description'] = 'Set one level across all channels. "Normalised" spans the finite minimum to maximum of the region data'
    if field == 'thickness': kwargs['description'] = 'Set the thickness of existing renzograms for selected regions'
    if field == 'colour_range': kwargs['description'] = 'Choose the spectral range for contour colours. "Selected" uses the regions selected when the maps were generated'
    if 'items' in kwargs:
        items = [tuple(value.replace(' — PLACEHOLDER', '') if isinstance(value, str) else value for value in item) for item in kwargs['items']]
        kwargs['items'] = items
        values = {item[0]: item[3] if len(item) == 4 else i for i,item in enumerate(items)}
        inverse = {v:k for k,v in values.items()}
        kwargs['get'] = lambda self: values[getattr(self, field)]
        if field == 'scaling':
            def set_scaling(self, value):
                from . import renzograms
                renzograms.set_scaling(self, inverse[value])
            kwargs['set'] = set_scaling
        else: kwargs['set'] = lambda self,v: setattr(self, field, inverse[v])
    else:
        kwargs['get'] = lambda self: getattr(self, field)
        kwargs['set'] = lambda self,v: setattr(self, field, v)
    return original.function(**kwargs)


for field in ('scaling', 'level', 'thickness', 'palette', 'colour', 'colour_range'):
    FRELLED_MappingProductSettings.__annotations__['renzo_'+field] = renzogram_alias(field)


def isosurface_alias(field):
    original=FRELLED_MappingProductSettings.__annotations__[field]
    kwargs=original.keywords.copy()
    kwargs.pop('default',None);kwargs.pop('update',None)
    kwargs['description']=kwargs.get('description','').replace(' — PLACEHOLDER','')
    if field=='scaling':kwargs['description']='Choose actual data values or fractions of the finite data range inside each region'
    if field=='palette':kwargs['description']='Choose colours for isosurface levels, or "Single colour" for all levels'
    if field=='opacity':kwargs['description']='Set the highest isosurface opacity in "Transparent" mode. Lower levels grade down to 0.1'
    if field=='display':kwargs['description']='Choose solid "Opaque" surfaces or level-dependent "Transparent" surfaces with enhanced edges'
    if 'items' in kwargs:
        items=[tuple(v.replace(' — PLACEHOLDER','') if isinstance(v,str) else v for v in item) for item in kwargs['items']]
        if field=='display':
            items=[('OPAQUE','Opaque','Show every isosurface fully opaque'),
                   ('TRANSPARENT','Transparent','Grade opacity by level and show more opacity at surface edges')]
        kwargs['items']=items
        values={item[0]:item[3] if len(item)==4 else i for i,item in enumerate(items)}
        inverse={v:k for k,v in values.items()}
        kwargs['get']=lambda self:values[getattr(self,field)]
        kwargs['set']=lambda self,v:setattr(self,field,inverse[v])
    else:
        if field=='opacity':
            # Existing explicit values survive; fresh isosurfaces start with
            # the legacy full-strength upper level instead of the shell's .5.
            kwargs['get']=lambda self:self.opacity if self.is_property_set('opacity') else 1.
        else:kwargs['get']=lambda self:getattr(self,field)
        kwargs['set']=lambda self,v:setattr(self,field,v)
    return original.function(**kwargs)


for field in ('scaling','spacing','palette','colour','display','opacity'):
    FRELLED_MappingProductSettings.__annotations__['iso_'+field]=isosurface_alias(field)


def segmentation_alias(field):
    original = FRELLED_MappingProductSettings.__annotations__[field]
    kwargs = original.keywords.copy()
    kwargs.pop('default', None); kwargs.pop('update', None)
    kwargs['description'] = {
        'palette': 'Choose colours for mask IDs, or "Single colour" for every mask',
        'colour': 'Choose the single colour for segmentation masks',
        'display': 'Choose opaque masks or transparent surfaces with enhanced edges',
        'opacity': 'Set mask opacity in "Transparent" mode',
    }[field]
    if 'items' in kwargs:
        kwargs['items'] = [tuple(value.replace(' — PLACEHOLDER', '') if isinstance(value, str) else value
                                for value in item) for item in kwargs['items']]
        if field == 'display':
            kwargs['items'] = [('OPAQUE', 'Opaque', 'Show every mask surface fully opaque'),
                               ('TRANSPARENT', 'Transparent', 'Show transparent surfaces with enhanced edges')]
        values = {item[0]: item[3] if len(item) == 4 else i for i, item in enumerate(kwargs['items'])}
        inverse = {v: k for k, v in values.items()}
        kwargs['get'] = lambda self: values[getattr(self, field)]
        kwargs['set'] = lambda self, value: setattr(self, field, inverse[value])
    else:
        kwargs['get'] = (lambda self: self.opacity if self.is_property_set('opacity') else 1.) if field == 'opacity' else lambda self: getattr(self, field)
        kwargs['set'] = lambda self, value: setattr(self, field, value)
    return original.function(**kwargs)


for field in ('palette', 'colour', 'display', 'opacity'):
    FRELLED_MappingProductSettings.__annotations__['seg_'+field] = segmentation_alias(field)


def contour_alias(field):
    original = FRELLED_MappingProductSettings.__annotations__[field]
    kwargs = original.keywords.copy()
    kwargs.pop('default', None); kwargs.pop('update', None)
    kwargs['description'] = kwargs.get('description', '').replace(' — PLACEHOLDER', '')
    if field == 'scaling':
        kwargs['description'] = 'Choose actual flux values or fractions of the generated map’s finite range'
    if field == 'palette':
        kwargs['description'] = 'Choose contour colours, or "Single colour" for all levels'
    if field == 'colour_range':
        kwargs['description'] = 'Choose the spectral range for contour colours. "Selected" uses the regions selected when the maps were generated'
    if 'items' in kwargs:
        items = [tuple(v.replace(' — PLACEHOLDER', '') if isinstance(v, str) else v for v in item)
                 for item in kwargs['items']]
        kwargs['items'] = items
        values = {item[0]: item[3] if len(item) == 4 else i for i, item in enumerate(items)}
        inverse = {v: k for k, v in values.items()}
        kwargs['get'] = lambda self: values[getattr(self, field)]
        kwargs['set'] = lambda self, value: setattr(self, field, inverse[value])
    else:
        kwargs['get'] = lambda self: getattr(self, field)
        kwargs['set'] = lambda self, value: setattr(self, field, value)
    return original.function(**kwargs)


for field in ('scaling', 'spacing', 'palette', 'colour', 'colour_by', 'colour_range', 'thickness'):
    FRELLED_MappingProductSettings.__annotations__['contour_'+field] = contour_alias(field)


# UI aliases share the original saved values. Separate RNA descriptions give
# context-specific hover text without changing global metadata while drawing.
def field_alias(storage, description, precision=4):
    def get(self): return getattr(self, storage)
    def set(self, value): setattr(self, storage, value)
    return FloatProperty(name='', get=get, set=set, precision=precision,
                         description=description if 'surface' in description or 'contour' in description else tip(description))


for family, noun in (('contour', 'contour'), ('surface', 'surface')):
    for field, description in (
        ('minimum', 'Lowest data value at which to draw a '+noun),
        ('maximum', 'Highest data value at which to draw a '+noun),
        ('step', 'Linearly increase each successive '+noun+' value by this amount'),
        ('factor', 'Multiply each successive '+noun+' value by this amount')):
        FRELLED_MappingProductSettings.__annotations__[field+'_'+family] = field_alias(
            field, description, 3 if field == 'factor' else 4)


def level_field(layout, props, field, family, **kwargs):
    name = ('map_'+field if family == 'map' and field in ('minimum', 'maximum') else
            field+'_'+family if family in ('contour', 'surface') and field in ('minimum', 'maximum', 'step', 'factor') else field)
    if family in ('map', 'contour', 'surface') and field in ('minimum', 'maximum') and props.scaling == 'NORMALISED':
        name += '_normalised'
    layout.prop(props, name, **kwargs)


for _name in ('map_minimum', 'map_maximum', 'minimum_contour', 'maximum_contour', 'minimum_surface', 'maximum_surface'):
    _property = FRELLED_MappingProductSettings.__annotations__[_name]
    FRELLED_MappingProductSettings.__annotations__[_name+'_normalised'] = _property.function(
        **dict(_property.keywords, soft_min=0., soft_max=1., step=.5))


# A distinct RNA type gives isosurfaces their own native default, including
# Blender's "Reset to Default Value", while preserving stored display choices.
class FRELLED_IsosurfaceSettings(bpy.types.PropertyGroup):
    __annotations__ = FRELLED_MappingProductSettings.__annotations__.copy()
    _display = __annotations__['display']
    __annotations__['display'] = _display.function(**dict(_display.keywords, default='TRANSPARENT'))


class FRELLED_MappingSettings(bpy.types.PropertyGroup):
    product: EnumProperty(name='', default='FLUX_CONTOURS', items=PRODUCT_ITEMS, description='Choose the map to generate, select or delete for the selected regions')
    status: StringProperty(default='', options={'SKIP_SAVE'})


# Each choice retains its own settings, including across save/reopen. Drawing
# does not initialise collections, read source files or mutate scientific state.
for key in SPEC:
    FRELLED_MappingSettings.__annotations__[key.lower()] = PointerProperty(
        type=FRELLED_IsosurfaceSettings if key == 'ISOSURFACES' else
             region_vectors.FRELLED_VectorSettings if key == 'VECTORS' else FRELLED_MappingProductSettings)


def current(scene):
    p = scene.frelled_mapping
    return getattr(p, p.product.lower())


def validation(key, p):
    family = SPEC[key][2]
    if family in ('map', 'contour', 'surface') and not all(math.isfinite(v) for v in (p.minimum, p.maximum)):
        return 'Enter finite minimum and maximum values.'
    if family == 'map':
        if p.minimum == p.maximum: return 'Map Minimum and Maximum must differ.'
        if p.scaling == 'NORMALISED' and not all(0 <= value <= 1 for value in (p.minimum, p.maximum)):
            return 'Normalised map values must lie between 0 and 1.'
    if family == 'renzogram' and not math.isfinite(p.level):
        return 'Enter a finite renzogram level.'
    if family in ('contour', 'surface'):
        if family == 'contour' and p.scaling == 'NORMALISED' and not all(0 <= value <= 1 for value in (p.minimum, p.maximum)):
            return 'Normalised contour levels must lie between 0 and 1.'
        descending = family == 'contour' and p.spacing == 'MULTIPLY' and p.minimum > p.maximum
        if p.maximum < p.minimum and not descending: return 'Maximum must be at least Minimum for generated levels.'
        if p.maximum != p.minimum:
            if p.spacing == 'ADD' and (not math.isfinite(p.step) or p.step <= 0):
                return 'Linear spacing needs a finite Step greater than zero.'
            if p.spacing == 'MULTIPLY':
                if descending:
                    if not math.isfinite(p.factor) or not 0 < p.factor < 1: return 'Descending contours need a finite Factor between 0 and 1.'
                    if p.maximum <= 0: return 'Descending contours need a positive Maximum. Multiplication cannot reach zero.'
                elif not math.isfinite(p.factor) or p.factor <= 1: return 'Multiply needs a finite Factor greater than 1.'
                if p.minimum <= 0: return 'Multiply needs a positive Minimum. Zero cannot advance.'
    return ''


ACTION_HELP = {
    'GENERATE': 'Create the map !',
    'CANCEL': 'Cancel the survey download and retain previous maps',
    'CLEAR_SURVEYS': 'Delete all external survey images for the selected object',
    'SELECT': 'Select the specified map corresponding to the selected region(s)',
    'DELETE': 'Delete the specified map for the currently-selected region(s)',
    'CUBES': 'Sum Analysis voxel centres within the axis-aligned bounding box of selected regions. Use FITS beam and spectral metadata for normalisation',
    'ARBITRARY': 'Sum Analysis flux and create editable voxel maps. For a selected isosurface, use values above its level within its parent region bounding box. For other regions, find voxel centres inside the mesh using the legacy three-axis majority rule. Open meshes can give ambiguous volumes.',
    'RECALCULATE': 'Sum the current vertices of selected voxel maps, or maps belonging to selected regions. Use the current Analysis FITS header and count each voxel once',
    'VISIBILITY': 'Show or hide this map for selected regions. Mixed visibility will show all matching maps',
}


class FRELLED_OT_mapping_placeholder(bpy.types.Operator):
    bl_idname = 'frelled.mapping_placeholder'
    bl_options = {'UNDO'}
    bl_label = ''
    action: EnumProperty(items=[(key,key,tip(value)) for key,value in ACTION_HELP.items()])
    target: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    product_key: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    confirm_large_masks: BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})
    object_mode: EnumProperty(items=[('AUTO', 'Automatic', 'Use the safety limit'), ('COMBINED', 'One object', 'Combine the masks in each region'), ('SEPARATE', 'Separate objects', 'Create one object per mask')], default='AUTO', options={'SKIP_SAVE'})
    confirm_particles: BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})
    approved_particle_files: StringProperty(default='[]', options={'HIDDEN', 'SKIP_SAVE'})
    proposed_masks: IntProperty(default=0, options={'HIDDEN', 'SKIP_SAVE'})

    def invoke(self, context, event):
        if self.action == 'GENERATE' and context.scene.frelled_mapping.product == 'SEGMENTATION':
            from . import segmentation
            try:
                self.proposed_masks = segmentation.preview(context)
            except Exception as exc:
                context.scene.frelled_mapping.status = 'Segmentation: '+str(exc)
                self.report({'ERROR'}, context.scene.frelled_mapping.status)
                return {'CANCELLED'}
            from . import safety_limits
            maximum = safety_limits.limit(context.scene, 'segmentation_objects')
            if maximum and self.proposed_masks > maximum:
                self.object_mode = 'COMBINED'
                return context.window_manager.invoke_props_dialog(self, width=360)
        return self.execute(context)

    def draw(self, context):
        self.layout.label(text=f'Import {self.proposed_masks:,} segmentation masks?')
        row = self.layout.row()
        row.prop_enum(self, 'object_mode', 'COMBINED')
        row.prop_enum(self, 'object_mode', 'SEPARATE')

    @classmethod
    def description(cls, context, properties):
        text = ACTION_HELP.get(properties.action, 'Preview a mapping action')
        if properties.action == 'VISIBILITY' and getattr(properties, 'target', ''):
            text = properties.target + ': ' + text
        functional = (properties.action in ('GENERATE', 'SELECT', 'DELETE') and context.scene.frelled_mapping.product == 'AXES') or (properties.action == 'VISIBILITY' and properties.target == 'Axes')
        functional |= properties.action in ('CANCEL','CLEAR_SURVEYS') or (properties.action == 'VISIBILITY' and properties.product_key == 'SURVEY') or (properties.action in ('GENERATE','SELECT','DELETE') and context.scene.frelled_mapping.product == 'SURVEY')
        functional |= (properties.action == 'VISIBILITY' and properties.product_key == 'RENZOGRAM') or (properties.action in ('GENERATE','SELECT','DELETE') and context.scene.frelled_mapping.product == 'RENZOGRAM')
        functional |= (properties.action == 'VISIBILITY' and properties.product_key == 'ISOSURFACES') or (properties.action in ('GENERATE','SELECT','DELETE') and context.scene.frelled_mapping.product == 'ISOSURFACES')
        functional |= (properties.action == 'VISIBILITY' and properties.product_key == 'SEGMENTATION') or (properties.action in ('GENERATE','SELECT','DELETE') and context.scene.frelled_mapping.product == 'SEGMENTATION')
        functional |= (properties.action == 'VISIBILITY' and properties.product_key in ('FLUX','PEAK','MOMENT1','MOMENT2','FLUX_CONTOURS','PEAK_CONTOURS')) or (properties.action in ('GENERATE','SELECT','DELETE') and context.scene.frelled_mapping.product in ('FLUX','PEAK','MOMENT1','MOMENT2','FLUX_CONTOURS','PEAK_CONTOURS'))
        functional |= properties.action in ('CUBES', 'ARBITRARY', 'RECALCULATE') or properties.product_key == 'VOXELS' or context.scene.frelled_mapping.product == 'VOXELS'
        functional |= properties.product_key == 'VECTORS' or context.scene.frelled_mapping.product == 'VECTORS'
        return text if functional else tip(text)

    @project_folder.output_operation(when=lambda self, context: self.action == 'GENERATE' and
                                    context.scene.frelled_mapping.product == 'SURVEY')
    def execute(self, context):
        result = self._execute(context)
        flux_calculated = self.action in ('CUBES', 'ARBITRARY', 'RECALCULATE') or (
            self.action == 'GENERATE' and context.scene.frelled_mapping.product == 'VOXELS')
        # Open after the blocking wrapper restores the normal UI state.
        if result == {'FINISHED'} and flux_calculated and not bpy.app.background and context.window:
            try:
                bpy.ops.frelled.flux_results('INVOKE_DEFAULT', regions_only=self.action != 'RECALCULATE',
                    include_isosurfaces=self.action == 'ARBITRARY' or (
                        self.action == 'GENERATE' and context.scene.frelled_mapping.product == 'VOXELS'))
            except RuntimeError as exc:
                self.report({'WARNING'}, 'Flux calculated. Could not open "Flux results": '+str(exc))
        return result

    @operations.blocking('Calculating maps or regional flux…', when=lambda self, context: self.action in {'CUBES', 'ARBITRARY', 'RECALCULATE'} or
                         (self.action == 'GENERATE' and context.scene.frelled_mapping.product not in {'AXES', 'SURVEY'}))
    def _execute(self, context):
        p = context.scene.frelled_mapping
        map_key = self.product_key if self.action == 'VISIBILITY' else p.product
        if map_key == 'VECTORS' and self.action in {'GENERATE', 'SELECT', 'DELETE', 'VISIBILITY'}:
            from . import vector_runtime
            try:
                try:
                    count = vector_runtime.action(context, self.action, self.confirm_particles, self.approved_particle_files)
                except Exception as exc:
                    from .safety_policy import CountLimit
                    from . import safety_limits
                    if not isinstance(exc, CountLimit):
                        raise
                    import json
                    from .safety_policy import identity
                    approved = json.loads(self.approved_particle_files) + [identity(exc.path)]
                    if safety_limits.choose(context.scene, str(exc),
                            lambda _: bpy.ops.frelled.mapping_placeholder(action='GENERATE',
                                approved_particle_files=json.dumps(approved))):
                        return {'FINISHED'}
                    raise
                if self.action != 'GENERATE':
                    p.status = f'Vectors: {self.action.title()} for {count} map(s).'
                self.report({'INFO'}, p.status)
                return {'FINISHED'}
            except Exception as exc:
                p.status = 'Vectors: '+str(exc)
                self.report({'ERROR'}, p.status)
                return {'CANCELLED'}
        if self.action in ('CUBES', 'ARBITRARY', 'RECALCULATE') or (map_key == 'VOXELS' and self.action in ('GENERATE', 'SELECT', 'DELETE', 'VISIBILITY')):
            from . import flux_sum
            try:
                count = flux_sum.action(context, self.action)
                if self.action in ('SELECT', 'DELETE', 'VISIBILITY'):
                    p.status = f'Flux voxel map: {self.action.title()} for {count} map(s).'
                self.report({'INFO'}, p.status)
                return {'FINISHED'}
            except Exception as exc:
                p.status = 'Sum flux: '+str(exc)
                self.report({'ERROR'}, p.status)
                return {'CANCELLED'}
        if map_key in ('FLUX','PEAK','MOMENT1','MOMENT2'):
            from . import maps
            try:
                problem = validation(map_key, getattr(p, map_key.lower()))
                if problem: raise ValueError(problem)
                count = maps.action(context, self.action, map_key)
                if self.action != 'GENERATE': p.status = f'{SPEC[map_key][1]}: {self.action.title()} for {count} map(s).'
                return {'FINISHED'}
            except Exception as exc:
                p.status = SPEC[map_key][1]+': '+str(exc); self.report({'ERROR'}, p.status)
                return {'CANCELLED'}
        if map_key in ('FLUX_CONTOURS', 'PEAK_CONTOURS'):
            from . import flux_contours
            try:
                problem = validation(map_key, getattr(p, map_key.lower()))
                if problem: raise ValueError(problem)
                count = flux_contours.action(context, self.action, map_key)
                if self.action != 'GENERATE': p.status = f'{SPEC[map_key][1]}: {self.action.title()} for {count} map(s).'
                return {'FINISHED'}
            except Exception as exc:
                p.status = SPEC[map_key][1]+': '+str(exc); self.report({'ERROR'}, p.status)
                return {'CANCELLED'}
        is_isosurface = (self.action == 'VISIBILITY' and self.product_key == 'ISOSURFACES') or (self.action in ('GENERATE','SELECT','DELETE') and p.product == 'ISOSURFACES')
        if is_isosurface:
            from . import isosurfaces
            try:
                count=isosurfaces.action(context,self.action)
                if self.action!='GENERATE':p.status=f'Isosurfaces: {self.action.title()} for {count} surface(s).'
                return {'FINISHED'}
            except Exception as exc:
                p.status='Isosurfaces: '+str(exc);self.report({'ERROR'},p.status)
                return {'CANCELLED'}
        is_segmentation = (self.action == 'VISIBILITY' and self.product_key == 'SEGMENTATION') or (self.action in ('GENERATE','SELECT','DELETE') and p.product == 'SEGMENTATION')
        if is_segmentation:
            from . import segmentation
            try:
                count = segmentation.action(context, self.action, self.confirm_large_masks,
                    None if self.object_mode == 'AUTO' else self.object_mode)
                if self.action != 'GENERATE': p.status = f'Segmentation: {self.action.title()} for {count} mask(s).'
                return {'FINISHED'}
            except Exception as exc:
                p.status = 'Segmentation: '+str(exc); self.report({'ERROR'}, p.status)
                return {'CANCELLED'}
        is_renzogram = (self.action == 'VISIBILITY' and self.product_key == 'RENZOGRAM') or (self.action in ('GENERATE','SELECT','DELETE') and p.product == 'RENZOGRAM')
        if is_renzogram:
            from . import renzograms
            try:
                count = renzograms.action(context, self.action)
                if self.action != 'GENERATE': p.status = f'Renzogram: {self.action.title()} for {count} channel map(s).'
                return {'FINISHED'}
            except Exception as exc:
                p.status = 'Renzogram: '+str(exc); self.report({'ERROR'}, p.status)
                return {'CANCELLED'}
        is_survey = self.action in ('CANCEL','CLEAR_SURVEYS') or (self.action == 'VISIBILITY' and self.product_key == 'SURVEY') or (self.action in ('GENERATE','SELECT','DELETE') and p.product == 'SURVEY')
        if is_survey:
            from . import surveys
            try:
                count = surveys.action(context,self.action,self.target if self.action == 'VISIBILITY' else '')
                if count is not None and self.action != 'CANCEL': p.status = f'Survey: {self.action.title()} for {count} map(s).'
                return {'FINISHED'}
            except Exception as exc:
                p.status = 'Survey: '+str(exc); self.report({'ERROR'},p.status)
                return {'CANCELLED'}
        functional = (self.action in ('GENERATE', 'SELECT', 'DELETE') and p.product == 'AXES') or (self.action == 'VISIBILITY' and self.target == 'Axes')
        if functional:
            from . import region_axes
            try:
                count = region_axes.action(context, self.action)
                p.status = f'Axes: {self.action.title()} for {count} region(s).'
                self.report({'INFO'}, p.status)
                return {'FINISHED'}
            except Exception as exc:
                p.status = 'Axes: '+str(exc)
                self.report({'ERROR'}, p.status)
                return {'CANCELLED'}
        count = len(regions.selected(context))
        label = self.target or SPEC[p.product][1]
        action = self.action.title()
        if self.action in ('CUBES', 'ARBITRARY', 'RECALCULATE'):
            label = {'CUBES':'cuboid regions', 'ARBITRARY':'arbitrary-shaped regions',
                     'RECALCULATE':'existing regional flux results'}[self.action]
            action = 'Sum flux' if self.action != 'RECALCULATE' else 'Recalculate'
        p.status = f'PLACEHOLDER: {action} — {label}; {count} selected region(s).'
        self.report({'INFO'}, p.status)
        return {'FINISHED'}


def visibility_products(context):
    """Group generated maps by direct owner pointers and stable product/variant keys."""
    owners = set(regions.selected(context))
    owners.update(ob.get('frelled_mapping_region') for ob in context.selected_objects if ob.get('frelled_flux_cloud'))
    groups = {}
    for ob in context.scene.objects:
        # Colour bars have product/owner pointers for lifecycle and selection,
        # but their priority-based hiding is not the map's visibility state.
        if 'frelled_legend_part' in ob or 'frelled_legend_label' in ob:
            continue
        owner = ob.get('frelled_mapping_region')
        key = ob.get('frelled_mapping_product')
        if owner not in owners or key not in SPEC: continue
        variant = str(ob.get('frelled_mapping_variant', ''))
        token = (key, variant)
        groups.setdefault(token, []).append(ob)
    order = list(SPEC)
    return [(key, variant, members) for (key, variant), members in
            sorted(groups.items(), key=lambda item: (order.index(item[0][0]), item[0][1]))]


def draw_visibility(layout, context):
    layout.label(text='Visibility — selected regions')
    products = visibility_products(context)
    if not products:
        layout.label(text='No generated maps.', icon='INFO')
        return
    cells = []
    for index, (key, variant, objects) in enumerate(products):
        if index % 4 == 0: cells = fixed_cells(layout, 4)
        label = variant or SPEC[key][3]
        if key == 'SURVEY' and context.region.width < 390 * context.preferences.system.ui_scale:
            label = label.replace(' RGB','').replace('Pan-STARRS','PS1').replace('Legacy','LS')
            label = label.replace('DSS2 Near-infrared','DSS IR').replace('DSS2 Blue','DSS B').replace('DSS2 Red','DSS R')
            label = label.replace('GALEX ','UV ').replace('2MASS ','2M ').replace('SDSS ','SDSS')
        visible = sum(not ob.hide_get() for ob in objects)
        if key == 'AXES':
            # Intrinsically hidden depth labels at zero stretch are not a mixed
            # product visibility state.
            visible = sum(any(c.get('frelled_region_axes') and not c.get('frelled_mapping_hidden', False)
                              for c in ob.users_collection) for ob in objects)
        icon = 'REMOVE' if 0 < visible < len(objects) else 'HIDE_OFF' if visible else 'HIDE_ON'
        op = cells[index % 4].operator('frelled.mapping_placeholder', text=label, icon=icon, depress=visible == len(objects))
        op.action = 'VISIBILITY'; op.target = variant or SPEC[key][1]; op.product_key = key
    for cell in cells[len(products) % 4:] if len(products) % 4 else []:
        cell.label(text='')
    if sum(len(members) for key,variant,members in products if key == 'SURVEY') > 1:
        op = layout.operator('frelled.mapping_placeholder', text='Clear all surveys')
        op.action = 'CLEAR_SURVEYS'; op.product_key = ''; op.target = ''


def fixed_cells(layout, count):
    """Explicit equal-width cells; grid_flow may rebalance a partial final row."""
    rest = layout.row(align=True); cells = []
    for left in range(count, 1, -1):
        split = rest.split(factor=1 / left, align=True)
        cells.append(split.column(align=True)); rest = split.column(align=True)
    return cells + [rest]


def toggle_pair(layout, props, name):
    # Explicit labels avoid blank expanded-enum captions with empty RNA titles.
    for item in props.bl_rna.properties[name].enum_items:
        layout.prop_enum(props, name, item.identifier, text=item.name)




class FRELLED_PT_mapping(AnalysisPanel, bpy.types.Panel):
    bl_label = 'Region mapping'
    bl_order = 4

    def draw(self, context):
        from .ui import wrapped_label
        scene = context.scene; settings = scene.frelled_mapping
        key = settings.product; family = SPEC[key][2]; p = current(scene)
        layout = self.layout
        narrow = context.region.width < 390 * context.preferences.system.ui_scale
        row = layout.row(align=True)
        wrapped_label(row.column(), context, 'Maps and contours within selected regions', margin=95)
        from . import panel_help
        panel_help.button(row, 'mapping')
        if family == 'axes':
            split = layout.row(align=True).split(factor=2/3, align=True)
            dropdown = split.column(align=True).row(align=True)
            dropdown.prop(settings, 'product', text='')
            dropdown.separator(factor=.3)
            split.column(align=True).prop(scene.frelled_figures, 'selectable', toggle=True)
        elif family == 'survey':
            split = layout.row(align=True).split(factor=.75, align=True)
            split.prop(settings, 'product', text='')
            split.prop(p, 'invert', text='Invert')
        else:
            layout.prop(settings, 'product', text='')
        if family == 'vectors':
            region_vectors.draw(layout, context, p)
        if family in ('map', 'contour', 'renzogram', 'surface'):
            row = layout.row(align=True)
            toggle_pair(row, p, 'map_scaling' if family == 'map' else 'renzo_scaling' if family == 'renzogram' else 'iso_scaling' if family == 'surface' else 'contour_scaling')
            if family == 'map': row.prop(p, 'map_stretch', text='')
            elif family in ('contour', 'surface'): row.prop(p, 'iso_spacing' if family == 'surface' else 'contour_spacing', text='')
            # Four fields remain on one row at normal width; narrow panels wrap
            # into two columns to retain both labels and editable values.
            if family in ('contour', 'surface') and not narrow:
                fields = [('minimum', 'Min'),
                          ('step' if p.spacing == 'ADD' else 'factor', 'Step' if p.spacing == 'ADD' else 'Factor'),
                          ('maximum', 'Max')]
                if family == 'contour': fields.append(('thickness', 'Thickness'))
                for cell, (prop, label) in zip(fixed_cells(layout, len(fields)), fields):
                    cell.label(text=label)
                    entry = cell.row(align=True)
                    entry.enabled = prop not in ('step', 'factor') or p.minimum != p.maximum
                    if family == 'contour' and prop == 'thickness':
                        entry.prop(p, 'contour_thickness', text='')
                    else:
                        level_field(entry, p, prop, family, text='')
            elif family == 'renzogram':
                row = layout.row(align=True)
                row.prop(p, 'renzo_level', text='Level')
                row.prop(p, 'renzo_thickness', text='Width' if narrow else 'Thickness')
            else:
                row = layout.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
                level_field(row, p, 'minimum', family, text='Min')
                if family in ('contour', 'surface'):
                    sub = row.row(); sub.enabled = p.minimum != p.maximum
                    level_field(sub, p, 'step' if p.spacing == 'ADD' else 'factor', family, text='Step' if p.spacing == 'ADD' else 'Factor')
                level_field(row, p, 'maximum', family, text='Max')
                if family == 'contour': row.prop(p, 'contour_thickness', text='Width' if narrow else 'Thickness')
        if family == 'segmentation': layout.prop(p, 'filepath', text='File')
        if family == 'survey':
            row = layout.row(align=True)
            row.prop(p, 'survey', text=''); row.prop(p, 'survey_format', text='')
            if p.survey == 'CUSTOM': layout.prop(p, 'dataset', text='HiPS ID')
            elif p.survey_format == 'BAND': layout.prop(p, 'survey_band', text='Band')
        if family == 'axes':
            toggle_pair(layout.row(align=True), p, 'coordinate_mode')
            if p.coordinate_mode == 'PHYSICAL':
                distance, systemic = fixed_cells(layout, 2)
                row = distance.row(align=True)
                row.enabled = not p.use_systemic
                split = row.split(factor=.75, align=True)
                split.prop(p, 'distance')
                split.prop(p, 'distance_unit', text='')
                row = systemic.row(align=True)
                row.prop(p, 'use_systemic')
                field = row.row(align=True)
                field.enabled = p.use_systemic
                field.prop(p, 'hubble')
            else:
                layout.prop(p, 'angular_offset')
            size, width, colour = fixed_cells(layout, 3)
            size.prop(p, 'label_size', text='Text size')
            width.prop(p, 'line_width', text='Line width')
            colour.prop(p, 'axes_colour', text='')
        elif family not in ('points', 'vectors') and (family != 'survey' or p.survey_format == 'BAND'):
            # Single colour is meaningful only for geometric products.
            if family == 'map' or family == 'survey':
                if narrow: layout.label(text='Colour scheme')
                split = layout.row(align=True).split(factor=.68 if narrow else .75, align=True)
                scheme = split.row(align=True)
                if not narrow: scheme.label(text='Colour scheme')
                scheme.prop(p, 'survey_palette' if family == 'survey' else 'map_image_palette', text='')
                split.prop(p, 'reverse', text='Reverse')
            else:
                row = layout.row(align=True)
                if p.palette == 'SINGLE':
                    row.label(text='Colour scheme')
                    row.prop(p, 'renzo_palette' if family == 'renzogram' else 'iso_palette' if family == 'surface' else 'seg_palette' if family == 'segmentation' else 'contour_palette', text='')
                    swatch = row.row(align=True); swatch.ui_units_x = 2
                    swatch.prop(p, 'renzo_colour' if family == 'renzogram' else 'iso_colour' if family == 'surface' else 'seg_colour' if family == 'segmentation' else 'contour_colour', text='')
                elif family in ('contour', 'surface'):
                    if narrow:
                        row.label(text='Colour scheme')
                        row = layout.row(align=True)
                    split = row.split(factor=.68 if narrow else .75, align=True)
                    scheme = split.row(align=True)
                    if not narrow: scheme.label(text='Colour scheme')
                    scheme.prop(p, 'iso_palette' if family == 'surface' else 'contour_palette', text='')
                    split.prop(p, 'reverse', text='Reverse')
                else: row.prop(p, 'renzo_palette' if family == 'renzogram' else 'seg_palette', text='Colour scheme')
                if p.palette != 'SINGLE' and family in ('contour', 'renzogram'):
                    row = layout.row(align=True)
                    if family == 'contour': row.prop(p, 'contour_colour_by', text='')
                    else: row.label(text='Spectral colour range')
                    if family == 'renzogram' or p.colour_by == 'SPECTRAL': row.prop(p, 'renzo_colour_range' if family == 'renzogram' else 'contour_colour_range', text='')
        if family == 'renzogram':
            row = layout.split(factor=.5, align=True)
            row.label(text='')
            row.prop(p, 'lock_to_channel')
        if family in ('map', 'survey'):
            if family == 'survey' and narrow:
                for cell,field,label in zip(fixed_cells(layout,2),('survey_brightness','survey_contrast'),('Brightness','Contrast')):
                    cell.label(text=label); cell.prop(p,field,text='')
            else:
                row = layout.row(align=True)
                row.prop(p, 'survey_brightness' if family == 'survey' else 'map_brightness', text='Brightness'); row.prop(p, 'survey_contrast' if family == 'survey' else 'map_contrast', text='Contrast')
        if family not in ('axes', 'contour', 'renzogram', 'points', 'vectors'):
            row = layout.row(align=True); toggle_pair(row, p, 'survey_display' if family == 'survey' else 'iso_display' if family == 'surface' else 'seg_display' if family == 'segmentation' else 'map_display' if family == 'map' else 'display')
            if p.display == 'TRANSPARENT': layout.prop(p, 'survey_opacity' if family == 'survey' else 'iso_opacity' if family == 'surface' else 'seg_opacity' if family == 'segmentation' else 'map_opacity' if family == 'map' else 'opacity', text='Opacity', slider=True)
        if family == 'survey':
            from . import safety_limits
            maximum = safety_limits.limit(context.scene, 'survey_pixels')
            wrapped_label(layout, context, f'Native sampling. Maximum side: {maximum:,}.' if maximum else 'Native sampling. No pixel dimension limit.', margin=80)
            from . import surveys
            if surveys.active:
                layout.operator('frelled.mapping_placeholder', text='Cancel download', icon='CANCEL').action = 'CANCEL'
        problem = validation(key, p)
        if problem:
            row = layout.column(); row.alert = True
            wrapped_label(row, context, problem)
        if family == 'axes':
            cells = fixed_cells(layout, 3)
        else:
            row = layout.row(align=True)
            cells = [row] * 3
        for cell, action in zip(cells, ('GENERATE', 'SELECT', 'DELETE')):
            if family == 'vectors':
                cell = cell.row(align=True)
                cell.enabled = bool(regions.selected(context))
            op = cell.operator('frelled.mapping_placeholder', text=action.title())
            op.action = action; op.product_key = ''; op.target = ''
        layout.separator()
        draw_visibility(layout, context)
        if narrow: layout.label(text='Sum flux:')
        row = layout.row(align=True)
        if not narrow: row.label(text='Sum flux:')
        for action in ('CUBES', 'ARBITRARY', 'RECALCULATE'):
            op = row.operator('frelled.mapping_placeholder', text=action.title())
            op.action = action; op.product_key = ''; op.target = ''
        result_objects = list(context.selected_objects)
        row = layout.row()
        row.enabled = any(ob.get('frelled_flux_result') for ob in result_objects)
        row.operator('frelled.flux_results', text='Flux results')
        targets = regions.selected(context)
        active = context.view_layer.objects.active
        footer = f'{len(targets)} selected region(s)'
        if active in targets: footer += ' | '+active.name
        wrapped_label(layout, context, footer)
        if family == 'renzogram':
            from . import renzograms
            for text in renzograms.statistics(context): wrapped_label(layout, context, text)
        elif family == 'surface':
            from . import isosurfaces
            for text in isosurfaces.statistics(context): wrapped_label(layout, context, text)
        elif family == 'map':
            from . import maps
            for text in maps.statistics(context, key): wrapped_label(layout, context, text)
        elif family == 'contour':
            from . import flux_contours
            for text in flux_contours.statistics(context, key): wrapped_label(layout, context, text)
        elif family in ('map', 'contour', 'surface') and p.scaling == 'NORMALISED':
            wrapped_label(layout, context, 'Actual range: available after generation.')
        if settings.status: wrapped_label(layout, context, settings.status)


CLASSES = (*region_vectors.CLASSES, FRELLED_MappingProductSettings, FRELLED_IsosurfaceSettings, FRELLED_MappingSettings,
           FRELLED_OT_mapping_placeholder, FRELLED_PT_mapping)
