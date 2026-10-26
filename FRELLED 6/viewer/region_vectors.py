"""One vector source and live appearance configuration per region."""
import bpy
from bpy.props import FloatProperty, FloatVectorProperty, PointerProperty, StringProperty
from . import regions


def appearance_changed(self, context):
    from . import vector_runtime
    vector_runtime.redraw()


def owner(context):
    selected = regions.selected(context)
    active = context.view_layer.objects.active
    if active in selected:
        return active
    return selected[0] if len(selected) == 1 else None


class FRELLED_VectorSettings(bpy.types.PropertyGroup):
    filepath: StringProperty(name='Vector file',
        description='Table containing x, y, z, dx, dy, dz in its first six columns. Comment headers with #. Press "Generate" to load vectors with anchors inside the selected regions')
    line_colour: FloatVectorProperty(name='Line colour', subtype='COLOR', size=3,
        default=(1, 1, 1), min=0, max=1,
        update=appearance_changed, description='Set the line colour of every vector in this region')
    arrow_colour: FloatVectorProperty(name='Arrow colour', subtype='COLOR', size=3,
        default=(1, 1, 1), min=0, max=1,
        update=appearance_changed, description='Set the arrowhead colour of every vector in this region')
    length: FloatProperty(name='Line length', default=1, min=0, soft_max=10, precision=3,
        update=appearance_changed, description='Multiply the line length (determined from dx, dy, dz) by this value, for every vector in this region.')
    thickness: FloatProperty(name='Line thickness', default=1, min=.001, soft_max=10, precision=3,
        update=appearance_changed, description='Multiply the line thickness of every vector in this region')
    arrow_size: FloatProperty(name='Arrow size', default=1, min=0, soft_max=10, precision=3,
        update=appearance_changed, description='Multiply every arrowhead size in this region, independently of line thickness. Zero hides the arrowheads')


class FRELLED_OT_vector_source(bpy.types.Operator):
    bl_idname = 'frelled.vector_source'
    bl_label = 'Choose vector source'
    bl_description = 'Choose a vector table for this region. Press "Generate" to load it'
    bl_options = {'REGISTER', 'UNDO'}
    filepath: StringProperty(subtype='FILE_PATH')
    filter_glob: StringProperty(default='*.txt;*.csv;*.dat;*.tsv;*.asc;*.fits;*.fit;*.fts', options={'HIDDEN'})
    target_uid: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})

    @classmethod
    def poll(cls, context):
        return bool(context.scene and owner(context))

    def invoke(self, context, event):
        target = owner(context)
        self.target_uid = str(target.session_uid)
        self.filepath = target.frelled_vectors.filepath
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        target = (next((ob for ob in context.scene.objects if str(ob.session_uid) == self.target_uid), None)
                  if self.target_uid else owner(context))
        if (not self.filepath or target is None or not target.get('frelled_region')
                or target.name not in context.scene.objects):
            return {'CANCELLED'}
        target.frelled_vectors.filepath = self.filepath
        self.report({'INFO'}, 'Vector source selected. Press "Generate" to load it')
        return {'FINISHED'}


def draw_appearance(layout, props):
    for fields in (('line_colour', 'arrow_colour'), ('length', 'thickness', 'arrow_size')):
        row = layout.row(align=True)
        for field in fields:
            column = row.column(align=True)
            column.label(text=props.bl_rna.properties[field].name)
            column.prop(props, field, text='')


def draw(layout, context, defaults):
    from .ui import wrapped_label
    target = owner(context)
    props = target.frelled_vectors if target else defaults
    if target:
        wrapped_label(layout, context, 'Vector settings: '+target.name)
        if len(regions.selected(context)) > 1:
            wrapped_label(layout, context, 'Editing the active region only.')
    else:
        wrapped_label(layout, context, 'Select a region to set its vector appearance and source file.')
    body = layout.column()
    body.enabled = target is not None
    draw_appearance(body, props)
    row = body.row(align=True)
    row.prop(props, 'filepath')
    row.operator('frelled.vector_source', text='', icon='FILE_FOLDER')
    wrapped_label(layout, context, '"Generate" includes anchors inside the region. Regenerate after editing the region or source file.')


CLASSES = (FRELLED_VectorSettings, FRELLED_OT_vector_source)


def register():
    bpy.types.Object.frelled_vectors = PointerProperty(type=FRELLED_VectorSettings)
    from . import vector_runtime
    vector_runtime.register()


def unregister():
    from . import vector_runtime
    vector_runtime.unregister()
    del bpy.types.Object.frelled_vectors
