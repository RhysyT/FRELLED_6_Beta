"""Cancellable frame capture and isolated native Blender movie encoding."""
from contextlib import ExitStack
import atexit
import json
import os
from pathlib import Path
import subprocess
import tempfile
from time import perf_counter, sleep

import bpy
from bpy.app.handlers import persistent

active = None
last_result = None


def redraw(scene):
    for window in bpy.context.window_manager.windows:
        if window.scene == scene:
            for area in window.screen.areas:
                area.tag_redraw()


class Recording:
    def __init__(self, context, cam):
        from . import camera_animation as animation, figure_export as figures, figure_preview, modes, work_paths
        if active is not None or animation._recording is not None:
            raise ValueError('An animation is already being recorded.')
        if context.area is None or context.area.type != 'VIEW_3D':
            raise ValueError('Use "Render camera animation" from the 3D view.')
        p = cam.data.frelled_animation
        if p.end < p.start:
            raise ValueError('"End" must be at least "Start".')
        if modes.active_build:
            raise ValueError('Wait for view preparation to finish before recording.')
        image = cam.data.frelled_image
        if p.format == 'MP4' and (image.width % 2 or image.height % 2):
            raise ValueError('MP4 requires even X/px and Y/px dimensions in "Figure setup".')
        self.scene, self.cam = context.scene, cam
        self.window, self.area = context.window, context.area
        self.region = next(r for r in self.area.regions if r.type == 'WINDOW')
        self.path = animation.output_path(self.scene, cam)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.start, self.end, self.frame = p.start, p.end, p.start
        self.format, self.fps = p.format, p.fps
        self.width, self.height = image.width, image.height
        self.old_frame, self.old_subframe = self.scene.frame_current, self.scene.frame_subframe
        self.old_projection = self.scene.get('frelled_projection')
        self.old_negative = self.scene.get('frelled_negative', False)
        self.old_range = {k: getattr(self.scene, k) for k in ('frame_start', 'frame_end', 'frame_step')}
        self.stack = ExitStack()
        self.process = self.log = None
        self.frames, self.timings = [], []
        self.started = perf_counter()
        self.status, self.done, self.cancelled, self.error = 'Preparing animation', False, False, ''
        self.timer = None
        self.in_step = False
        self.temp = tempfile.TemporaryDirectory(prefix='recording-', dir=work_paths.directory('Animation jobs'))
        self.folder = Path(self.temp.name)
        animation._recording = cam
        try:
            with context.temp_override(window=self.window, area=self.area, region=self.region):
                self.stack.enter_context(figure_preview.suspended(self.scene))
                self.stack.enter_context(figures.capture_state(bpy.context, cam, animation=True, live_preview=True))
                settings = self.scene.render.image_settings
                settings.media_type = 'IMAGE'
                settings.file_format = 'JPEG' if self.format == 'JPEG' else 'PNG'
                settings.color_mode, settings.color_depth = 'RGB', '8'
            self.setup_time = perf_counter()-self.started
            print(f'FRELLED: Animation setup: {self.setup_time:.3f} s. '
                  f'{self.end-self.start+1} frames at {self.scene.eevee.taa_render_samples} samples.', flush=True)
        except Exception:
            self.finish(error='Could not prepare animation')
            raise

    def step(self):
        if self.done:
            return
        self.in_step = True
        try:
            if self.cancelled:
                self.finish()
            elif self.process is not None:
                self.poll_encoder()
            elif self.frame <= self.end:
                self.capture_frame()
            elif self.format == 'MP4':
                self.start_encoder()
            else:
                self.finish()
        except Exception as exc:
            self.finish(error=str(exc))
        finally:
            self.in_step = False

    def capture_frame(self):
        from . import camera_animation as animation, figure_export as figures
        from . import particle_animation
        started = perf_counter()
        with bpy.context.temp_override(window=self.window, area=self.area, region=self.region):
            self.scene.frame_set(self.frame)
            animation.prepare_view(self.scene, self.cam)
            bpy.context.view_layer.update()
            figures.clipping(self.cam)
            prepared = perf_counter()
            image = particle_animation.capture(bpy.context, self.cam)
            owned_image = image is not None
            if image is None:
                result = bpy.ops.render.opengl(write_still=False, view_context=True)
                if result != {'FINISHED'}:
                    raise RuntimeError('Blender could not capture the animation frame.')
                image = bpy.data.images.get('Render Result')
                if image is None:
                    raise RuntimeError('Blender did not return an animation frame.')
            drawn = perf_counter()
            if self.format == 'MP4':
                path = self.folder/f'frame_{self.frame:06d}.png'
            else:
                path = self.path.with_name(self.path.stem+f'_{self.frame:04d}'+self.path.suffix)
            try:
                image.save_render(str(path), scene=self.scene)
            finally:
                if owned_image:
                    bpy.data.images.remove(image)
        saved = perf_counter()
        timing = dict(frame=self.frame, prepare=prepared-started, draw=drawn-prepared,
                      write=saved-drawn, total=saved-started)
        self.timings.append(timing)
        self.frames.append(str(path))
        count = self.frame-self.start+1
        self.status = f'Rendering frame {count}/{self.end-self.start+1}'
        print(f'FRELLED: {path}: {timing["total"]:.3f} s', flush=True)
        self.frame += 1
        redraw(self.scene)

    def start_encoder(self):
        request = dict(frames=self.frames, output=str(self.folder/'movie.mp4'),
                       width=self.width, height=self.height, fps=self.fps)
        config = self.folder/'encode.json'
        config.write_text(json.dumps(request), encoding='utf-8')
        isolated = self.folder/'config'
        isolated.mkdir()
        environment = os.environ.copy()
        environment['BLENDER_USER_CONFIG'] = str(isolated)
        environment['TEMP'] = environment['TMP'] = str(self.folder)
        self.log = (self.folder/'encode.log').open('w', encoding='utf-8')
        self.encoding_started = perf_counter()
        self.process = subprocess.Popen([bpy.app.binary_path, '--background', '--factory-startup',
            '--disable-autoexec', '--python-exit-code', '1', '--python',
            str(Path(__file__).with_name('animation_encode.py')), '--', str(config)],
            stdout=self.log, stderr=subprocess.STDOUT, env=environment,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        self.status = 'Encoding MP4'
        print('FRELLED: Encoding MP4 (H.264, Perceptually Lossless, Slowest)', flush=True)
        redraw(self.scene)

    def poll_encoder(self):
        code = self.process.poll()
        if code is None:
            self.status = f'Encoding MP4 ({perf_counter()-self.encoding_started:.1f} s)'
            redraw(self.scene)
            return
        self.log.close()
        self.log = None
        if code != 0 or not (self.folder/'movie.mp4').is_file():
            detail = (self.folder/'encode.log').read_text(encoding='utf-8', errors='replace')
            raise RuntimeError('Movie encoding failed. '+detail[-2000:])
        os.replace(self.folder/'movie.mp4', self.path)
        print(f'FRELLED: MP4 encoding and process startup: {perf_counter()-self.encoding_started:.3f} s', flush=True)
        self.finish()

    def finish(self, error=''):
        global active, last_result
        if self.done:
            return
        from . import camera_animation as animation, geometry, modes
        self.error = error
        self.done = True
        try:
            if self.process is not None and self.process.poll() is None:
                self.process.terminate()
                try:
                    self.process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait(timeout=2)
            if self.log is not None:
                self.log.close()
            with bpy.context.temp_override(window=self.window, area=self.area, region=self.region):
                self.stack.close()
                animation._recording = None
                self.scene.frame_set(self.old_frame, subframe=self.old_subframe)
                for key, value in self.old_range.items():
                    setattr(self.scene, key, value)
                if self.old_projection and self.scene.get('frelled_dataset') and modes.current(self.scene) != '2D':
                    geometry.apply_projection(self.scene, self.old_projection, self.old_negative)
        finally:
            animation._recording = None
            active = None
            self.temp.cleanup()
            if self.timer and not self.in_step and bpy.app.timers.is_registered(self.timer):
                bpy.app.timers.unregister(self.timer)
            elapsed = perf_counter()-self.started
            status = 'Failed' if error else 'Cancelled' if self.cancelled else 'Saved'
            last_result = dict(status=status, error=error, path=str(self.path),
                               elapsed=elapsed, setup=getattr(self, 'setup_time', 0.),
                               frames=len(self.frames), timings=self.timings)
            print(f'FRELLED: Animation {status.lower()}: {len(self.frames)} frames, '
                  f'{elapsed:.3f} s elapsed. '+(error or str(self.path)), flush=True)
            redraw(self.scene)


def start(context, cam, *, asynchronous=True):
    global active
    job = Recording(context, cam)
    active = job
    if asynchronous:
        def tick():
            if job.done:
                return None
            job.step()
            return None if job.done else .05 if job.process is not None else .001
        job.timer = tick
        bpy.app.timers.register(tick, first_interval=.05)
        redraw(job.scene)
        return job
    while not job.done:
        job.step()
        if job.process is not None and not job.done:
            sleep(.02)
    if job.error:
        raise RuntimeError(job.error)
    return job.path


def cancel():
    if active is not None:
        active.cancelled = True
        if not active.in_step:
            active.finish()


@persistent
def before_load_or_save(_):
    cancel()


def stop_worker():
    if active is not None and active.process is not None and active.process.poll() is None:
        active.process.terminate()


atexit.register(stop_worker)
