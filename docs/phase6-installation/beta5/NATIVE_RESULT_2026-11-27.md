# Gallifrey acceptance — 27 November 2026

Rhys reports that the beta.5 revisions worked flawlessly in his native Gallifrey
testing. This is his practical acceptance report, not an additional automated run.
The delivered build remains source `ebf8836e44f31ed7ec48e449a712d6af5b648ed7`.

The following checks were explicitly confirmed:

- Loading a cube and then creating a project folder produces no image-placement prompt.
- Internal help files show no sidebar.
- Flux-map placement does not conflict with other maps.
- Navigation's "Auto" control is fully visible.
- Clip Alpha slider behaviour is improved.
- Perspective-mode 3D cursor positioning works.
- Renzogram "Lock to channel" works.
- With FITS hidden in 2D, the cursor does not lock to the channel.
- Flux maps fit their regions correctly.
- "Resolve source" output wraps to the Navigation panel width.
- A different Blender version is not refused automatically by the installer.
- M33 is included.
- The README describes the PowerShell procedure.

Rhys also performed **limited testing with Blender 5.3.0**, confirming that the
basics work. He explicitly did **not** run a full test suite on that version.
This does not establish complete Blender 5.3 compatibility, and the version of
the main checklist run was not separately specified. The existing tested build
baseline and fixed dependency versions are retained.

The [build/package verification](README.md) retains its original scope. No
extension rebuild, runtime change, automated retest, upload, push or cleanup was
performed in response to this acceptance. The diagnosed remote NED asynchronous
queue limitation is not superseded by these checks.

Rhys plans to distribute the beta to testers and begin a new conversation to
resume feature development. The next feature's scope is for him to choose.
