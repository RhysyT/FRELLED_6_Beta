# How the launcher configures Blender

FRELLED uses Blender as its display and interaction engine, but changes quite a few of its usual settings. These changes are applied in three places: the launcher prepares a separate environment, the starting `.blend` file supplies a layout and scene defaults, and the viewer scripts configure the running interface. This distinction matters because some settings belong to Blender's preferences, while others belong to the particular file you save.

## A separate Blender profile

The limited-beta `Start_FRELLED` launcher uses a dedicated profile. With the default installation, its location is:

| System | Default profile |
| --- | --- |
| Windows | `%LOCALAPPDATA%/FRELLED6/profiles/beta-5.2/` |
| Linux | `$XDG_CONFIG_HOME/FRELLED6/profiles/beta-5.2/`, or `~/.config/FRELLED6/profiles/beta-5.2/` when that variable is unset |

An explicitly chosen installation profile can be elsewhere. Within it, `resources/config/` holds FRELLED's Blender preferences, while separate `scripts/`, `datafiles/` and `extensions/` directories sit beneath `resources/`. The launcher creates these directories and tells Blender to use them through its `BLENDER_USER_*` environment variables.

FRELLED also disables automatic preference saving before applying its session settings. The initial profile preparation does save a preference file, but checks that it is writing inside this dedicated profile. Your ordinary Blender preference file is therefore separate from both that initial setup and subsequent FRELLED sessions.

The launcher also redirects configuration, caches and temporary files used by supporting libraries into the profile. Examples include Astropy, Matplotlib and the application-data directories used by other libraries. It removes inherited Python, Blender and Qt environment overrides before constructing this environment. These changes apply to the launched processes, rather than rewriting the computer's permanent environment or changing the system Python installation.

The working folder chosen on first launch is separate again. It holds the image repository and disposable working files. It is not the Blender profile or the FRELLED installation, and saved scientific projects can have their own locations.

## Interface and navigation

The launcher selects Blender's bundled **Blender 2.7 keymap**, preserving familiar controls such as right-click selection and left-click placement of the 3D cursor. It sets the numerical-keypad rotation step to **5 degrees**, rather than Blender's usual 15 degrees.

The viewer then arranges the FRELLED panels on the left and the navigation controls on the right. It hides most ordinary modelling panels in FRELLED scenes, disables viewport gizmos, and keeps selection outlines and the cursor visible. The timeline is kept large enough to use for slice selection. "Standard Blender tools" can restore the normal tool headers when required.

Other session settings include the green action-button colours, object-coloured wire outlines, status-bar statistics and a cursor which does not automatically snap to the depth of a visible surface. Texture timeout is disabled so Blender does not routinely discard textures which FRELLED may need again.

## Display settings and supporting programs

The starting viewer uses Eevee and Material Preview, with scientific maps drawn using emission materials. Its construction defaults disable shadows and temporal reprojection, use unlimited interactive viewport samples, one render sample and no anisotropic filtering. "Standard" is the starting colour-management view transform. These are **starting scene settings**, not a promise that reopening a saved project resets every rendering option. Figure capture temporarily increases sampling and restores the previous values afterwards. "Viewport pixel size" remains an adjustable Blender setting.

For supporting programs, Matplotlib defaults to its noninteractive `Agg` backend. Interactive spectrum windows are run separately using PySide6, with Qt configuration prepared for that child process. Scientific workers use the Python supplied with the selected Blender installation and the dependencies installed in FRELLED's profile.

The launcher enables automatic execution for FRELLED's trusted startup files. It does not switch on Blender's global script-trust preference.

## Saved projects and source installations

A generated project launcher remembers the relevant Blender executable, installation and isolated profile. Opening it therefore returns to the same FRELLED environment. Simply double-clicking a `.blend` file can instead use the operating system's usual Blender association.

For developers, the source `Start_FRELLED` route also uses isolation, with a source-specific default profile. The older source `Open_FRELLED` route can use ordinary Blender resources while keeping its preference changes unsaved. The isolation described above refers to the supported beta launcher.

Implementation reference: `launch_profile.py`, `viewer/profile_bootstrap.py`, `viewer/launch_keymap.py`, `viewer/runtime.py` and `viewer/project_launchers.py`. Script registration is described in [How Blender finds the FRELLED scripts](technical-scripts.md).
