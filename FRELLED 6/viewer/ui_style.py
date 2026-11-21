"""Native draw styles. Operator callbacks, properties and tooltips are unchanged."""
from functools import wraps
from types import MethodType
import bpy

_draws = []
PRIMARY = {
    ('frelled.job', 'load data'), ('frelled.job', 'reload selected'),
    ('frelled.load_volume', 'load selected file'),
    ('frelled.redraw_axes', 'redraw'),
    ('frelled.navigate', 'resolve source'), ('frelled.navigate', 'where am i ?'),
    ('frelled.navigate', 'take me there !'),
    ('frelled.region', 'add'), ('frelled.mapping_placeholder', 'generate'),
    ('frelled.annotation', 'add'),
    ('frelled.figure_camera', 'image edit'),
    ('frelled.figure_image', 'save image'),
    ('frelled.spectrum_run', 'full'),
    ('frelled.open_management', 'open project management'),
}


def role(operator, kwargs):
    if 'depress' in kwargs:
        return 'STATE'
    if (operator == 'frelled.placeholder'
            or operator.startswith('frelled.catalogue_help')
            or operator.startswith('frelled.panel_help')
            or kwargs.get('icon') in {'QUESTION', 'HELP', 'INFO'}):
        return 'NEUTRAL'
    text = kwargs.get('text')
    if text is None:
        namespace, name = operator.split('.')
        text = getattr(getattr(bpy.ops, namespace), name).get_rna_type().name
    return 'PRIMARY' if (operator, ' '.join(text.lower().split())) in PRIMARY else 'ACTION'


def unwrap(value):
    return value._native if isinstance(value, (Layout, Owner)) else value


def wrap(value, neutral, busy=False):
    if isinstance(value, bpy.types.UILayout):
        return Layout(value, neutral, busy)
    if isinstance(value, tuple):
        return tuple(wrap(item, neutral, busy) for item in value)
    return value


class Layout:
    def __init__(self, native, neutral=False, busy=False):
        object.__setattr__(self, '_native', native)
        object.__setattr__(self, '_neutral', neutral)
        object.__setattr__(self, '_busy', busy)

    def controls(self):
        if not self._busy: return self._native
        row = self._native.row(align=True)
        row.enabled = False
        return row

    def __setattr__(self, name, value):
        setattr(self._native, name, unwrap(value))

    def __getattr__(self, name):
        attribute = getattr(self._native, name)
        if not callable(attribute):
            return attribute
        def method(*args, **kwargs):
            native = self.controls() if name.startswith(('prop', 'template_', 'operator_')) else self._native
            return wrap(getattr(native, name)(*(unwrap(a) for a in args),
                                  **{k: unwrap(v) for k, v in kwargs.items()}), self._neutral, self._busy)
        return method

    def operator(self, operator, **kwargs):
        from .operations import cancellation
        if self._busy and not cancellation(operator, kwargs):
            return Layout(self.controls(), self._neutral).operator(operator, **kwargs)
        kind = 'NEUTRAL' if self._neutral else role(operator, kwargs)
        if kind == 'PRIMARY':
            kwargs['depress'] = True  # Draw emphasis only. Does not change operator state.
        saved = self._native.emboss
        if kind in {'STATE', 'NEUTRAL'}:
            self._native.emboss = 'PULLDOWN_MENU'  # Native grey/blue, independent of action theme.
        try:
            return self._native.operator(operator, **kwargs)
        finally:
            self._native.emboss = saved

    def _neutral_template(self, name, *args, **kwargs):
        saved = self._native.emboss
        self._native.emboss = 'PULLDOWN_MENU'
        try:
            return getattr(self._native, name)(*(unwrap(a) for a in args),
                                               **{k: unwrap(v) for k, v in kwargs.items()})
        finally:
            self._native.emboss = saved

    def template_ID(self, *args, **kwargs):
        if self._busy: return Layout(self.controls(), self._neutral).template_ID(*args, **kwargs)
        if self._neutral:
            return self._neutral_template('template_ID', *args, **kwargs)
        return self._native.template_ID(*args, **kwargs)

    def template_search(self, *args, **kwargs):
        if self._busy: return Layout(self.controls(), self._neutral).template_search(*args, **kwargs)
        if self._neutral:
            return self._neutral_template('template_search', *args, **kwargs)
        return self._native.template_search(*args, **kwargs)

    def template_popup_confirm(self, *args, **kwargs):
        operator = args[0] if args else kwargs.get('operator', '')
        if operator and role(operator, kwargs) == 'PRIMARY':
            saved = self._native.emboss
            self._native.emboss = 'NORMAL'
            try:
                return self._native.template_popup_confirm(*args, **kwargs)
            finally:
                self._native.emboss = saved
        return self._neutral_template('template_popup_confirm', *args, **kwargs)


class Owner:
    def __init__(self, native, neutral, busy=False):
        object.__setattr__(self, '_native', native)
        object.__setattr__(self, '_neutral', neutral)
        object.__setattr__(self, '_busy', busy)

    def __getattr__(self, name):
        if name == 'layout':
            return Layout(self._native.layout, self._neutral, self._busy)
        attribute = getattr(self._native, name)
        if isinstance(attribute, MethodType) and attribute.__self__ is self._native:
            return MethodType(attribute.__func__, self)
        return attribute

    def __setattr__(self, name, value):
        setattr(self._native, name, unwrap(value))


def install(classes):
    def install_draw(cls, name, original, neutral=False):
        @wraps(original)
        def styled(self, context):
            if neutral and not (context.scene and context.scene.get('frelled_viewer')):
                return original(self, context)
            if name == 'draw' and issubclass(cls, bpy.types.Panel):
                from . import recreation
                if recreation.compact_panel(cls, context):
                    return
            from . import operations
            busy = issubclass(cls, bpy.types.Panel) and operations.busy()
            result = original(Owner(self, neutral, busy), context)
            if busy and operations.message and cls.__name__ in {'FRELLED_PT_main', 'FRELLED_PT_analysis_files'}:
                self.layout.label(text=operations.message)
            return result
        _draws.append((cls, name, original))
        setattr(cls, name, styled)
    for cls in classes:
        for name in ('draw', 'draw_header', 'draw_header_preset'):
            original = cls.__dict__.get(name)
            if original:
                install_draw(cls, name, original)
    from bl_ui.space_topbar import TOPBAR_HT_upper_bar
    from bl_ui.space_dopesheet import DOPESHEET_HT_header, DOPESHEET_HT_playback_controls
    from bl_ui.space_filebrowser import FILEBROWSER_HT_header
    for cls in (TOPBAR_HT_upper_bar, DOPESHEET_HT_header, DOPESHEET_HT_playback_controls, FILEBROWSER_HT_header):
        install_draw(cls, 'draw', cls.draw, neutral=True)


def uninstall():
    for cls, name, original in reversed(_draws):
        setattr(cls, name, original)
    _draws.clear()
