# Working-folder popup above Preferences — 8 December 2026

Rhys reported that the first working-folder popup appeared behind Preferences
after installing from the ZIP. This is the first of his two final items before
the next beta. The second item has not yet been described.

`FRELLED 6/extension_entry.py` opens first-run setup from a timer. That callback
can inherit the main Blender window while the separate Preferences window remains
in front. The popup consequently belongs to the covered main window.

`show_working_folder` now invokes the existing operator in an open Preferences
window's context when available. The popup belongs to Preferences itself, so
Preferences cannot cover it. Without Preferences, invocation retains its existing
context. First activation, invalid-folder recovery and setup resumed through
"Open FRELLED interface" share the helper. Folder creation, activation and the
manual "Choose working folder" button retain their preceding behaviour.

The [focused native test](../../tools/check_working_folder_popup.py) passes
[15 checks](working-folder-popup/RESULTS.json). It opens a real separate Blender
Preferences window, invokes the installed entry-point code from the main window,
and observes the popup's actual drawing window and area. Checks cover first-run
setup, an unavailable saved folder, setup resumed through the interface command,
manual invocation from Preferences, cancellation and fallback without Preferences.
Cancellation writes no workspace configuration, and the operator unregisters.
The [screenshot](working-folder-popup/preferences-popup.png) was inspected and
shows the chooser above Preferences.

The test imports the entry-point module directly and stubs workspace lookup and
activation-preference saving. It does not install or activate the full extension.
This verifies the popup's native window ownership, rather than a complete ZIP
installation or platform-wide window focus policy. No Linux check was run.

In Windows PowerShell, `./tools/run_working_folder_popup.ps1` repeats the test.
The retained run is `../Beta Release Testing/P66/r1/`, with explicitly isolated
Blender resource directories and preference autosaving disabled. Its longest
expected screenshot path is checked before launch. The test opens factory startup
with scripts disabled and does not load or save a FRELLED project.

This source change is ready for the next beta build. No release ZIP, installed
extension, normal preferences, FITS inputs or remote repository was changed.
