# Local FRELLED Help menu — 2 December 2026

Rhys has sent the published beta to the limited testing group. This local-only
refinement prepares the source viewer for the next feature-development session.
No package, online manual, GitHub release, tag or remote branch is changed.

## Implementation

`viewer/help_menu.py` adds the Help group to ordinary source startup through the
viewer's registration transaction and removes it during teardown. Installed
viewer namespaces skip this source hook because `extension_entry.py` already
owns their menu before first-run setup. Both local routes now show:

1. "FRELLED manual", with "Access the complete FRELLED menu."
2. "Report a FRELLED issue", with "Report possible bugs and request new features here. General venting also accepted."
3. "Open FRELLED interface", with "Open the FRELLED layout for exploring astronomical FITS cubes (useful in invoking FRELLED in standard Blender windows)."

Dedicated URL operators supply the requested tooltips. The source route uses the
generated `docs/HTML_manual/index.html`, falling back to the public manual URL.
The issue target remains the FRELLED repository. Blender's standard Help group
remains below the FRELLED entries.

In an existing FRELLED scene, the source interface action refreshes its layout
without replacing scene data. From an ordinary Blender scene it requests native
file opening of this checkout's trusted template, suppressing the file chooser
while retaining Blender's unsaved-work confirmation.

## Checks and limits

`tools/check_local_help_menu.py --job c` passes **20 native assertions** in
`../Beta Release Testing/H1/c/`. They cover source registration, order, exact RNA
tooltips, offline/online URL routing, scene retention, native confirmation and
cancellation, repeated cleanup/registration, installed-namespace duplicate
prevention and the updated local extension classes. Six protected files,
including normal preferences and the source template, remain unchanged.
[Receipt](evidence/result.json), [menu](evidence/help-menu.png),
[unsaved-work dialog](evidence/open-confirmation.png). Both screenshots were
visually inspected. A separate background check successfully reopened the source
template and retained viewer/Help registration. No science regression was run.

The preliminary `H1/a` check passed its narrower 15 assertions but showed the
first-run setup popup. `H1/b` exposed the wrong startup-file route and was closed
by Rhys when its callback was lost during file replacement. The maintained action
now uses `open_mainfile` with the chooser disabled. The checker prepares isolated
preferences first and retains a bounded watchdog across file loads. The final
`H1/c` window closed normally, with no task-owned Blender process remaining.

The maintained installed-package probe also accepts the new dedicated operators
while preserving its ability to check the previously published URL-button version.
No installed ZIP was rebuilt or tested in this local-only refinement. The running
development viewer needs a restart to import the new source module.
