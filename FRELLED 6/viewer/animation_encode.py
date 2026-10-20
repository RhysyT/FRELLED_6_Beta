"""Headless native FFmpeg worker. Inputs are already colour-managed PNG frames."""
import json
from pathlib import Path
import os
import sys
import bpy

sys.dont_write_bytecode = True


def main():
    request = Path(sys.argv[sys.argv.index('--')+1])
    assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    bpy.context.preferences.use_preferences_save = False
    p = json.loads(request.read_text(encoding='utf-8'))
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, len(p['frames'])
    scene.render.resolution_x, scene.render.resolution_y = p['width'], p['height']
    scene.render.resolution_percentage = 100
    scene.render.fps, scene.render.fps_base = p['fps'], 1.
    scene.render.use_sequencer = True
    scene.render.use_compositing = False
    # Frames already have the viewer's display transform baked in.
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure, scene.view_settings.gamma = 0., 1.
    scene.sequencer_colorspace_settings.name = 'sRGB'
    strips = scene.sequence_editor_create().strips
    strip = strips.new_image('Camera frames', p['frames'][0], channel=1, frame_start=1)
    for path in p['frames'][1:]:
        strip.elements.append(Path(path).name)
    strip.duration = len(p['frames'])
    strip.colorspace_settings.name = 'sRGB'
    settings = scene.render.image_settings
    settings.media_type, settings.file_format = 'VIDEO', 'FFMPEG'
    settings.color_mode, settings.color_depth = 'RGB', '8'
    scene.render.ffmpeg.format, scene.render.ffmpeg.codec = 'MPEG4', 'H264'
    scene.render.ffmpeg.constant_rate_factor = 'PERC_LOSSLESS'
    scene.render.ffmpeg.ffmpeg_preset = 'BEST'
    scene.render.ffmpeg.audio_codec = 'NONE'
    scene.render.filepath = p['output']
    result = bpy.ops.render.render(animation=True)
    if result != {'FINISHED'} or not Path(p['output']).is_file():
        raise RuntimeError('Blender did not finish encoding the movie.')


if __name__ == '__main__':
    main()
