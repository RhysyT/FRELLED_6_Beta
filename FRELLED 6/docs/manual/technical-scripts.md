# How Blender finds the FRELLED scripts

Most FRELLED functionality lives in ordinary Python files outside the `.blend` project. The project stores the scene, settings and references to assets. It does not contain a private copy of the complete application. This lets one installed version of FRELLED open many projects without embedding hundreds of scripts in every file.

## Installed beta

The beta installer creates a local Blender extension repository inside the dedicated FRELLED profile. The application is normally located at:

```text
<profile>/resources/extensions/frelled_local/frelled/
```

The profile locations and their separation from ordinary Blender settings are described in [How the launcher configures Blender](technical-launcher.md). The important directories within the application are:

| Location | Contents |
| --- | --- |
| `viewer/` | Interface, display, analysis, project management and worker scripts |
| `frelled_animation/` | Code for preparing and rendering scripted display animations |
| `docs/help/` | Markdown help read by the in-application help windows |
| `native/` | Any platform-specific supporting libraries supplied with the package |

Blender imports the installed extension using the qualified module name `bl_ext.frelled_local.frelled`. Relative imports then find its own `viewer` package, rather than searching for an arbitrary directory called `viewer` elsewhere on the computer.

The launcher first checks the installed scientific dependencies, then enables the extension and opens the requested viewer or project. Registration installs FRELLED's panels, operators, saved-property definitions and callbacks. Some activation is deferred until Blender has left its restricted extension-registration context. Before reading a saved project, a load callback ensures that its property definitions are already registered.

The installed startup template has no automatically executing embedded startup script. Its activation comes from the installed extension and launcher.

## Source/development version

The source layout is slightly different. Its `.blend` template contains a short text block called `FRELLED_startup.py`, copied from `viewer/startup.py`.

This bootstrap looks for `viewer/__init__.py` beside the opened `.blend`, then in its parent directories. A saved project outside the installation can instead use the `frelled_code_root` recorded in its scene. The bootstrap adds that application directory to the current Python process's import path, imports `viewer` and registers it. It does not copy the full application into the project.

Consequently, moving a saved source project and moving its code installation are different operations. A generated launcher retains the installation reference, while project relocation tools deal with supported path recovery. Copying a `.blend` alone does not create another FRELLED installation.

## What runs without pressing a button?

Blender callbacks fall into three useful categories. **Timers** ask Blender to call a function again after a delay. **Handlers** respond to events such as changing frame or saving. **Draw callbacks** add something when Blender redraws a viewport. A timer normally runs through Blender's event loop, rather than continuously occupying its own CPU core.

The principal automatic activities are:

| Script or group | Purpose |
| --- | --- |
| `runtime.setup` and `runtime.tick` | Set up reopened viewers, poll FITS export/import work, update changed appearances, choose the appropriate projection after rotation, and reconcile cursor, clipping and component visibility. The main tick normally requests another call after 0.05 seconds. |
| `diagnostics.redraw` | Check worker diagnostics and refresh the status display when messages change, normally every 0.2 seconds. Console capture can also use supporting threads. |
| `panel_help`, `catalogue_help`, `header_editor` | Maintain the dedicated help/header windows and their titles, normally on half-second timers. |
| `camera_animation`, `particle_runtime`, `modes` | Frame-change callbacks update animated cameras, particles or the displayed 2D slice. These respond to frame events rather than independent clocks. |
| `regions`, `region_selection`, `component_controls`, `flux_sum`, `vector_runtime` | Scene-update and drawing callbacks keep region geometry, selection, visibility, vectors and interactive overlays consistent. |
| `saving`, `project_assets`, `project_folder`, `figure_preview` | Save/load callbacks prepare assets and references, remove temporary preview resources when necessary, and restore the working state. |

These callbacks generally check what has changed before doing expensive work. The "Blender controls" panel can suspend live updates or view updates for diagnosis, although that also suspends the corresponding automatic behaviour.

## Work started by a request

Other timers exist only while an operation is active: spectrum generation, survey downloads, catalogue queries, name lookup, image recovery, repository inspection and animation recording are examples. Small one-shot timers also defer interface changes until Blender has finished handling the current click.

Longer work can run in child processes. For example, `External_RenderImages.py` reads and exports FITS slices, `survey_worker.py` obtains survey maps, and `spectrum_job.py` prepares spectra. Display animation can start a separate Blender renderer. Polling callbacks collect progress and results, then stop when the task finishes or is cancelled.

These workers are launched through `runtime_locations.py` and `worker_bootstrap.py`, using explicit application paths and Blender's Python. Managed dependency directories are passed to the child interpreter. FRELLED does not need to install its modules into system Python or make every script globally importable.
