# Gallifrey check and closing warnings — 9 December 2026

Rhys reports successful native Linux testing on Gallifrey: upgrading an existing
installation and a fresh installation, working-folder popup ownership, all new
intensity shaders, the GPU default, 2D/3D switching, manual renderer changes,
save/reopen and turntable animations. Neither reported closing message appeared
to affect functionality. This is Rhys's manual confirmation, separate from the
Windows-generated archive and regression receipts.

Rhys subsequently confirmed that the supplied synthetic FITS-sequence animation
executed entirely as expected on Gallifrey. Offline manual/Help checks were not
included in his report. [Candidate patch follow-up](../patch/README.md).

## Reported messages and bounded repair

[Original warning text](REPORTED.txt) records both messages. The first traceback
ends in `viewer.unregister`, while restoring Blender's native panel classes.
A tracked panel no longer has registered RNA. Attempting to unregister it again
raises the reported missing-`bl_rna` exception and interrupts the remaining cleanup.

The repair records which tracked panels are still registered at that point.
It unregisters/re-registers only those panels, restores the original Python poll
callbacks and leaves already removed classes unregistered. Ordinary disabling
still restores the native panels. Activation rollback is unchanged.

The existing maintained `advanced_edges` check now retires a real native panel
before viewer cleanup, verifies cleanup without recreating that class, checks
native callback restoration and exercises another enable/disable cycle.

- The [negative control](NEGATIVE_CONTROL.json) reproduces the exact exception
  against the preceding production code. [Log](NEGATIVE_CONTROL.log).
- An initial verification assertion incorrectly expected FRELLED-owned VR panels
  to remain registered after disabling FRELLED. It was corrected to check panels
  present before activation. [Retained attempt](FIRST_CHECK.json).
- The final fresh run, `P69/Runs/1df05a7f797d/`, passes **42 assertions**, including
  the preceding scientific/import checks and seven new teardown assertions.
  [Aggregate](RESULTS.json), [checks](CHECKS.json), [log](CHECKS.log).
- The [static audit](AUDIT.json) passes 664 tools and the unchanged 191-entry
  maintained selection. [Source hashes](SOURCE_HASHES.json) identify the two
  changed files. [Before](BEFORE.json)/[after](AFTER.json) hashes preserve the
  unrelated user edits, manual backup and supplied warning file.

This verifies the controlled cleanup condition in Windows Blender 5.2.1, not a
native Linux rerun of the repaired code. It should prevent the first reported
exception. No scientific calculation, renderer or keymap behaviour was changed.

The second message is Blender's informational registration notice for its
`Blender` keymap preferences class. The existing extension cleanup restores the
original keymap by loading its bundled preset, which replaces that preferences
class. This is not a traceback or a failed save. The normal session-recovery
save message is also retained. Neither message was suppressed or altered.

## Optional sequence and release status

A **3,533-byte** test-data ZIP is available at
`../Beta Release Testing/P69/animation-sequence/FRELLED-test-sequence.zip`
(relative to the checkout). It contains three unchanged synthetic FITS cubes
from the passing Stage 16 fixture, plus a short README. The source stays fixed
while brightness increases by factors 1, 2 and 3. Each cube has 6 × 10 × 12 voxels
and identical WCS. These are artificial test data, not observations. Its members,
CRC, shapes and exact amplitude scaling were checked.
[Fixture receipt](SEQUENCE_FIXTURE.json).

The original candidate ZIPs remain preserved. The guard has now been applied to
a new delivery set by [archive patch](../patch/README.md), without a full rebuild.
Rhys confirms that his changelog is final, and it remains unchanged. New archive
inventories and checksums identify the patched set. No push, tag, publication or
installed-extension change was performed during these follow-ups.
