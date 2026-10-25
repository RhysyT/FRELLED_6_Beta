"""Stage 19: one saved vector configuration per region, without a reader/renderer."""
import bpy
from bpy.props import FloatProperty, FloatVectorProperty, PointerProperty, StringProperty
from . import regions


def owner(context):
    selected = regions.selected(context)
    active = context.view_layer.objects.active
    if active in selected:
        return active
    return selected[0] if len(selected) == 1 else None


class FRELLED_VectorSettings(bpy.types.PropertyGroup):
    filepath: StringProperty(name='Vector file',
        description='PLACEHOLDER: Table containing x, y, z, dx, dy, dz. Commented headers are ignored')
    line_colour: FloatVectorProperty(name='Line colour', subtype='COLOR', size=3,
        default=(1, 1, 1), min=0, max=1,
        description='PLACEHOLDER: Set the line colour of every vector in this region')
    arrow_colour: FloatVectorProperty(name='Arrow colour', subtype='COLOR', size=3,
        default=(1, 1, 1), min=0, max=1,
        description='PLACEHOLDER: Set the arrowhead colour of every vector in this region')
    length: FloatProperty(name='Line length', default=1, min=0, soft_max=10, precision=3,
        description='PLACEHOLDER: Multiply the length given by dx, dy, dz for every vector in this region')
    thickness: FloatProperty(name='Line thickness', default=1, min=.001, soft_max=10, precision=3,
        description='PLACEHOLDER: Multiply the line thickness of every vector in this region')
    arrow_size: FloatProperty(name='Arrow size', default=1, min=0, soft_max=10, precision=3,
        description='PLACEHOLDER: Multiply every arrowhead size in this region. Zero hides the arrowheads')


class FRELLED_OT_vector_source(bpy.types.Operator):
    bl_idname = 'frelled.vector_source'
    bl_label = 'Choose vector source'
    bl_description = 'PLACEHOLDER: Choose a vector table for this region. No vectors are loaded yet'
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
        self.report({'INFO'}, 'Vector source selected for GUI preview. Loading is not implemented yet')
        return {'FINISHED'}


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
    row = body.row(align=True)
    for field in ('line_colour', 'arrow_colour'):
        column = row.column(align=True)
        column.label(text=props.bl_rna.properties[field].name)
        column.prop(props, field, text='')
    body.label(text='Size multipliers')
    body.prop(props, 'length')
    body.prop(props, 'thickness')
    body.prop(props, 'arrow_size')
    row = body.row(align=True)
    row.prop(props, 'filepath')
    row.operator('frelled.vector_source', text='', icon='FILE_FOLDER')
    wrapped_label(layout, context, 'PLACEHOLDER: Vector loading is not available yet.')


CLASSES = (FRELLED_VectorSettings, FRELLED_OT_vector_source)


def register():
    bpy.types.Object.frelled_vectors = PointerProperty(type=FRELLED_VectorSettings)


def unregister():
    del bpy.types.Object.frelled_vectors
