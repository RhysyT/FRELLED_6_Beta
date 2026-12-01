"""Survey source controls in FITS Management."""
import bpy
from bpy.props import BoolProperty, EnumProperty, IntProperty
from .ui import ViewerPanel
from . import survey_sources


class FRELLED_SurveyMirrors(bpy.types.PropertyGroup):
    sdss_release: EnumProperty(name='SDSS release',
        items=[(str(n), 'DR'+str(n), 'Open SDSS DR'+str(n)+' web queries', n) for n in survey_sources.SDSS_RELEASES],
        get=lambda self: survey_sources.sdss_release(),
        set=lambda self, value: survey_sources.set_sdss_release(value),
        description='Choose the SDSS release for online query pages. Direct image retrieval uses its own source')
    catalogue_retries: IntProperty(name='Maximum retries', default=10, min=1, max=1000,
        get=lambda self: survey_sources.wait_retries(),
        set=lambda self, value: survey_sources.set_wait_retries(value),
        description='Maximum number of waiting checks for each catalogue query. If it has not finished, the query stops. Applies to new queries')
    fix_sources: BoolProperty(name='Fix sources', get=lambda self: survey_sources.fixed(),
        set=lambda self, value: survey_sources.set_fixed(value),
        description='Keep your source choices after failures and every tenth opening of FRELLED')
    __annotations__ = dict(__annotations__)


def source_property(key, label, catalogues=False):
    return BoolProperty(name=label,
        get=lambda self: survey_sources.choices(catalogues)[key],
        set=lambda self, value: survey_sources.set_choice(key, value, catalogues),
        description=('Allow VizieR catalogue queries and Sesame name lookup from ' if catalogues else 'Allow survey image requests from ')+label)


for key, label in survey_sources.SOURCES:
    FRELLED_SurveyMirrors.__annotations__[key] = source_property(key, label)
for key, label in survey_sources.CATALOGUE_SOURCES:
    FRELLED_SurveyMirrors.__annotations__[key] = source_property(key, label, True)


class FRELLED_PT_survey_mirrors(ViewerPanel, bpy.types.Panel):
    bl_category = 'FITS Management'
    bl_label = 'Survey mirrors'
    bl_order = 13
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        from . import panel_help
        panel_help.heading(self.layout, 'Choose survey sources', 'survey_mirrors')
        props = context.window_manager.frelled_survey_mirrors
        compact = context.region.width / context.preferences.system.ui_scale < 420
        short = dict(cds_main='CDS main', cds_secondary='CDS secondary', esa='ESA DSS2 HiPS',
            sdss='SDSS SkyServer', stsci='STScI', skyview='NASA SkyView', legacy='Legacy Surveys',
            catalogue_cds='CDS', catalogue_harvard='Harvard', catalogue_idia='South Africa')
        row = self.layout.split(factor=.55)
        images = row.column()
        images.label(text='Images')
        for key, label in survey_sources.SOURCES:
            images.prop(props, key, text=short[key] if compact else label)
        catalogues = row.column()
        catalogues.label(text='Catalogues')
        for key, label in survey_sources.CATALOGUE_SOURCES:
            catalogues.prop(props, key, text=short[key] if compact else label)
        release = catalogues.row(align=True).split(factor=.53, align=True)
        release.label(text='SDSS release')
        release.prop(props, 'sdss_release', text='')
        catalogues.prop(props, 'catalogue_retries')
        self.layout.separator()
        self.layout.prop(props, 'fix_sources')


CLASSES = (FRELLED_SurveyMirrors, FRELLED_PT_survey_mirrors)
