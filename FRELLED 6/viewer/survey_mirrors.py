"""Survey source controls in FITS Management."""
import bpy
from bpy.props import BoolProperty
from .ui import ViewerPanel
from . import survey_sources


class FRELLED_SurveyMirrors(bpy.types.PropertyGroup):
    fix_sources: BoolProperty(name='Fix sources', get=lambda self: survey_sources.fixed(),
        set=lambda self, value: survey_sources.set_fixed(value),
        description='Keep your source choices after failures and every tenth opening of FRELLED')
    __annotations__ = dict(__annotations__)


def source_property(key, label):
    return BoolProperty(name=label,
        get=lambda self: survey_sources.choices()[key],
        set=lambda self, value: survey_sources.set_choice(key, value),
        description='Allow survey image requests from '+label)


for key, label in survey_sources.SOURCES:
    FRELLED_SurveyMirrors.__annotations__[key] = source_property(key, label)


class FRELLED_PT_survey_mirrors(ViewerPanel, bpy.types.Panel):
    bl_category = 'FITS Management'
    bl_label = 'Survey mirrors'
    bl_order = 13
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        from . import panel_help
        panel_help.heading(self.layout, 'Choose survey image sources', 'survey_mirrors')
        props = context.window_manager.frelled_survey_mirrors
        for key, _ in survey_sources.SOURCES:
            self.layout.prop(props, key)
        self.layout.separator()
        self.layout.prop(props, 'fix_sources')


CLASSES = (FRELLED_SurveyMirrors, FRELLED_PT_survey_mirrors)
