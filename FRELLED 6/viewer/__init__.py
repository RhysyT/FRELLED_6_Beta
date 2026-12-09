"""External authoritative source for the FRELLED development viewer."""
import sys
import bpy
from . import encoding_controls, recreation, survey_mirrors, help_menu
from . import ui, runtime, jobs, saving, modes, analysis, axes, navigation, regions, interactions, mapping, surveys, queries, query_import, catalogue_queries, catalogue_help, fits_export, spectrum_ui, ui_style, view_clipping

_registered = False
_registration_error = None
_keymaps = []
_panel_polls = []
from . import panel_help, header_editor, flux_sum, project_folder, region_selection, project_assets, figures, region_annotations, figure_export, camera_animation, display_animation, particles, safety_limits, project_management, blender_controls, component_controls


def filter_panels():
    # Session-only visibility filtering; other scenes retain original behaviour.
    panels = []
    for name in dir(bpy.types):
        cls = getattr(bpy.types, name)
        if (isinstance(cls, type) and issubclass(cls, bpy.types.Panel)
                and getattr(cls,'bl_space_type',None) == 'VIEW_3D'
                and getattr(cls,'bl_region_type',None) in {'UI', 'TOOLS'}
                and not name.startswith('FRELLED') and cls.is_registered):
            panels.append(cls)
    # Parents must be registered before their children. Re-registration is needed
    # for Blender to install the RNA poll callback on panels which lacked one.
    by_id = {cls.bl_idname if getattr(cls,'bl_idname','') else cls.__name__: cls for cls in panels}
    def depth(cls):
        parent = by_id.get(getattr(cls,'bl_parent_id',''))
        return 1 + depth(parent) if parent else 0
    panels.sort(key=depth)
    originals = [(cls, cls.__dict__.get('poll'), getattr(cls,'poll',None)) for cls in panels]
    _panel_polls.extend((cls, original) for cls, original, bound in originals)
    for cls in reversed(panels):
        bpy.utils.unregister_class(cls)
    for cls, original, bound in originals:
        def make_poll(previous):
            def scoped(klass, context):
                if context.scene and context.scene.get('frelled_viewer'):
                    if getattr(klass, 'bl_category', '') == 'VR' or not blender_controls._applied_standard_tools:
                        return False
                return previous(context) if previous else True
            return scoped
        cls.poll = classmethod(make_poll(bound))
        bpy.utils.register_class(cls)


def register():
    global _registered, _registration_error
    if _registration_error:
        raise RuntimeError('FRELLED activation cleanup was incomplete. Restart Blender before retrying. '
                           + _registration_error)
    if _registered:
        return _register(None)
    # A normal Blender profile may auto-enable the installed extension before
    # the source launcher's trusted startup runs. Hand over the session cleanly
    # instead of replacing its RNA classes and leaving two sets of handlers.
    existing = bpy.types.Operator.bl_rna_get_subclass_py('FRELLED_OT_flight')
    owner = sys.modules.get(existing.__module__.rsplit('.', 1)[0]) if existing else None
    if owner is not None and owner is not sys.modules[__name__] and getattr(owner, '_registered', False):
        if owner.__name__.startswith('bl_ext.'):
            import addon_utils
            addon_utils.disable(owner.__name__.rsplit('.', 1)[0], default_set=False)
        else:
            owner.unregister()
        if owner._registered:
            raise RuntimeError('The other FRELLED session could not be deactivated.')
    from .registration import Transaction
    transaction = Transaction(__name__)
    try:
        _register(transaction)
    except Exception:
        _registered = False
        try:
            errors = transaction.rollback()
        except Exception as exc:
            errors = [type(exc).__name__ + ': ' + str(exc)]
        _keymaps.clear()
        _panel_polls.clear()
        if errors:
            _registration_error = ' | '.join(errors)
            print('FRELLED: activation rollback needs a Blender restart: ' + _registration_error, flush=True)
        raise


def _restore_panels():
    for cls, _ in reversed(_panel_polls):
        if cls.is_registered:
            bpy.utils.unregister_class(cls)
    for cls, original in _panel_polls:
        if original is None:
            if 'poll' in cls.__dict__:
                del cls.poll
        else:
            cls.poll = original
        bpy.utils.register_class(cls)
    _panel_polls.clear()


def _register(transaction):
    global _registered
    if _registered:
        if bpy.app.background:
            runtime.setup()
        elif not bpy.app.timers.is_registered(runtime.setup):
            # Trusted startup can run while Blender is replacing its windows.
            bpy.app.timers.register(runtime.setup, first_interval=.5)
        return
    transaction.undos.append(ui_style.uninstall)
    ui_style.install((*survey_mirrors.CLASSES, *encoding_controls.CLASSES, *panel_help.CLASSES, *project_folder.CLASSES, *ui.CLASSES, *analysis.CLASSES, *navigation.CLASSES, *regions.CLASSES,
                      *mapping.CLASSES, *surveys.CLASSES, *queries.CLASSES, *query_import.CLASSES,
                      *catalogue_queries.CLASSES, *catalogue_help.CLASSES, *fits_export.CLASSES,
                      *spectrum_ui.CLASSES, *figures.CLASSES, *region_annotations.CLASSES, *figure_export.CLASSES, *camera_animation.CLASSES, *display_animation.CLASSES, *particles.CLASSES, *safety_limits.CLASSES, *project_management.CLASSES, *blender_controls.CLASSES, *component_controls.CLASSES, *recreation.CLASSES))
    for cls in recreation.CLASSES:
        bpy.utils.register_class(cls)
    transaction.module(recreation)
    for cls in panel_help.CLASSES:
        bpy.utils.register_class(cls)
    for cls in (*ui.CLASSES, *analysis.CLASSES, *navigation.CLASSES, *regions.CLASSES, *mapping.CLASSES, *surveys.CLASSES, *queries.CLASSES, *query_import.CLASSES, *catalogue_queries.CLASSES, *catalogue_help.CLASSES, *fits_export.CLASSES, *spectrum_ui.CLASSES, *figures.CLASSES, *region_annotations.CLASSES, *figure_export.CLASSES, *camera_animation.CLASSES, *display_animation.CLASSES):
        bpy.utils.register_class(cls)
    bpy.types.Scene.frelled = bpy.props.PointerProperty(type=ui.FRELLED_Settings)
    bpy.types.Scene.frelled_analysis = bpy.props.PointerProperty(type=analysis.FRELLED_AnalysisSettings)
    bpy.types.Scene.frelled_navigation = bpy.props.PointerProperty(type=navigation.FRELLED_NavigationSettings)
    bpy.types.Scene.frelled_regions = bpy.props.PointerProperty(type=regions.FRELLED_RegionSettings)
    bpy.types.Scene.frelled_mapping = bpy.props.PointerProperty(type=mapping.FRELLED_MappingSettings)
    bpy.types.Scene.frelled_queries = bpy.props.PointerProperty(type=queries.FRELLED_QuerySettings)
    bpy.types.Scene.frelled_catalogues = bpy.props.PointerProperty(type=catalogue_queries.FRELLED_CatalogueSettings)
    bpy.types.Scene.frelled_figures = bpy.props.PointerProperty(type=figures.FRELLED_FigureSettings)
    bpy.types.Scene.frelled_annotations = bpy.props.PointerProperty(type=region_annotations.FRELLED_AnnotationSettings)
    bpy.types.Scene.frelled_image = bpy.props.PointerProperty(type=figure_export.FRELLED_ImageSettings)
    bpy.types.Camera.frelled_image = bpy.props.PointerProperty(type=figure_export.FRELLED_ImageSettings)
    bpy.types.Camera.frelled_animation = bpy.props.PointerProperty(type=camera_animation.FRELLED_AnimationSettings)
    bpy.types.Scene.frelled_display_animation = bpy.props.PointerProperty(type=display_animation.FRELLED_DisplayAnimationSettings)
    for cls in project_management.CLASSES:
        bpy.utils.register_class(cls)
    transaction.module(project_management)
    for cls in blender_controls.CLASSES:
        bpy.utils.register_class(cls)
    transaction.module(blender_controls)
    for cls in component_controls.CLASSES:
        bpy.utils.register_class(cls)
    transaction.module(component_controls)
    for cls in encoding_controls.CLASSES:
        bpy.utils.register_class(cls)
    transaction.module(encoding_controls)
    for cls in safety_limits.CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.frelled_safety = bpy.props.PointerProperty(type=safety_limits.FRELLED_SafetySettings)
    for cls in survey_mirrors.CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.WindowManager.frelled_survey_mirrors = bpy.props.PointerProperty(type=survey_mirrors.FRELLED_SurveyMirrors)
    for cls in particles.CLASSES:
        bpy.utils.register_class(cls)
    transaction.module(particles)
    bpy.app.handlers.load_pre.append(safety_limits.before_load)
    transaction.module(mapping.region_vectors)
    transaction.module(camera_animation)
    transaction.step(filter_panels, _restore_panels)
    transaction.module(catalogue_help)
    transaction.module(panel_help)
    transaction.module(header_editor)
    transaction.module(help_menu)
    transaction.module(project_folder)
    transaction.module(flux_sum)
    transaction.module(region_selection)
    transaction.module(spectrum_ui)
    transaction.module(saving)
    transaction.module(modes)
    transaction.module(interactions)
    transaction.module(view_clipping)
    from . import figure_preview
    transaction.module(figure_preview)
    from . import direct_gpu
    transaction.module(direct_gpu)
    transaction.module(project_assets)
    bpy.app.handlers.depsgraph_update_post.append(regions.geometry_changed)
    bpy.app.handlers.depsgraph_update_post.append(figures.new_text)
    config = bpy.context.window_manager.keyconfigs.addon
    if config:
        km = config.keymaps.new(name='3D View Generic', space_type='VIEW_3D')
        item = km.keymap_items.new('frelled.toggle_panel','T','PRESS',head=True)
        _keymaps.append((km,item))
        item = km.keymap_items.new('frelled.toggle_navigation','N','PRESS',head=True)
        _keymaps.append((km,item))
    bpy.app.handlers.load_pre.append(runtime.before_load)
    bpy.app.handlers.load_pre.append(display_animation.before_load)
    bpy.app.handlers.load_post.append(runtime.after_load)
    _registered = True
    blender_controls.activate()
    if not bpy.app.background:
        bpy.app.timers.register(runtime.setup,first_interval=.5)


def unregister():
    global _registered
    if not _registered:
        return
    ui._clip_alpha_ui.clear()
    from . import direct_gpu
    direct_gpu.unregister()
    encoding_controls.unregister()
    for cls in reversed(encoding_controls.CLASSES):
        bpy.utils.unregister_class(cls)
    from . import animation_recording
    display_animation.cancel()
    animation_recording.cancel()
    surveys.cancel()
    queries.cancel_web()
    project_assets.unregister()
    query_import.cancel()
    catalogue_queries.cancel()
    header_editor.unregister()
    help_menu.unregister()
    project_folder.unregister()
    flux_sum.unregister()
    region_selection.unregister()
    panel_help.unregister()
    catalogue_help.unregister()
    spectrum_ui.unregister()
    jobs.cancel_job()
    navigation.clear()
    modes.unregister()
    interactions.unregister()
    view_clipping.unregister()
    from . import figure_preview
    figure_preview.unregister()
    if regions.geometry_changed in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.remove(regions.geometry_changed)
    if figures.new_text in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.remove(figures.new_text)
    figures.clear()
    figure_export.clear()
    camera_animation.unregister()
    particles.unregister()
    project_management.unregister()
    component_controls.unregister()
    for cls in reversed(component_controls.CLASSES):
        bpy.utils.unregister_class(cls)
    blender_controls.unregister()
    for cls in reversed(blender_controls.CLASSES):
        bpy.utils.unregister_class(cls)
    for cls in reversed(project_management.CLASSES):
        bpy.utils.unregister_class(cls)
    safety_limits.pending.clear()
    if safety_limits.before_load in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(safety_limits.before_load)
    del bpy.types.Scene.frelled_safety
    del bpy.types.WindowManager.frelled_survey_mirrors
    for cls in reversed(survey_mirrors.CLASSES):
        bpy.utils.unregister_class(cls)
    for cls in reversed(safety_limits.CLASSES):
        bpy.utils.unregister_class(cls)
    mapping.region_vectors.unregister()
    for cls in reversed(particles.CLASSES):
        bpy.utils.unregister_class(cls)
    axes.clear()
    saving.unregister()
    for callback in (runtime.setup, runtime.tick):
        if bpy.app.timers.is_registered(callback):
            bpy.app.timers.unregister(callback)
    for handlers, callback in ((bpy.app.handlers.load_pre,runtime.before_load),
                               (bpy.app.handlers.load_pre,display_animation.before_load),
                               (bpy.app.handlers.load_post,runtime.after_load)):
        if callback in handlers:
            handlers.remove(callback)
    for km,item in _keymaps:
        km.keymap_items.remove(item)
    _keymaps.clear()
    runtime.restore_cursor()
    runtime.restore_navigation()
    runtime.restore_action_colours()
    # Blender may remove native panels before disabling extensions on exit.
    # Restore their Python callbacks without recreating those departed classes.
    registered_panels = {cls for cls, _ in _panel_polls if cls.is_registered}
    for cls, _ in reversed(_panel_polls):
        if cls in registered_panels:
            bpy.utils.unregister_class(cls)
    for cls, original in _panel_polls:
        if original is None:
            if 'poll' in cls.__dict__:
                del cls.poll
        else:
            cls.poll = original
        if cls in registered_panels:
            bpy.utils.register_class(cls)
    _panel_polls.clear()
    recreation.unregister()
    for cls in reversed(recreation.CLASSES):
        bpy.utils.unregister_class(cls)
    del bpy.types.Scene.frelled
    del bpy.types.Scene.frelled_analysis
    del bpy.types.Scene.frelled_navigation
    del bpy.types.Scene.frelled_regions
    del bpy.types.Scene.frelled_mapping
    del bpy.types.Scene.frelled_queries
    del bpy.types.Scene.frelled_catalogues
    del bpy.types.Scene.frelled_figures
    del bpy.types.Scene.frelled_annotations
    del bpy.types.Scene.frelled_image
    del bpy.types.Camera.frelled_image
    del bpy.types.Camera.frelled_animation
    del bpy.types.Scene.frelled_display_animation
    for cls in reversed((*ui.CLASSES, *analysis.CLASSES, *navigation.CLASSES, *regions.CLASSES, *mapping.CLASSES, *surveys.CLASSES, *queries.CLASSES, *query_import.CLASSES, *catalogue_queries.CLASSES, *catalogue_help.CLASSES, *fits_export.CLASSES, *spectrum_ui.CLASSES, *figures.CLASSES, *region_annotations.CLASSES, *figure_export.CLASSES, *camera_animation.CLASSES, *display_animation.CLASSES)):
        bpy.utils.unregister_class(cls)
    ui_style.uninstall()
    for cls in reversed(panel_help.CLASSES):
        bpy.utils.unregister_class(cls)
    _registered = False
