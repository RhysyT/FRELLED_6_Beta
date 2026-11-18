# Stage 3F — assessed Mint source/project launcher result

**18 November 2026: the returned report passes all 22 expected assertions. The
bounded source/project launcher scope now has Windows and native Mint evidence.**

The [original report](evidence/LINUX_STAGE3F_LAUNCH_REPORT.txt) is retained byte for
byte. Its [assessment receipt](evidence/linux-assessment.json) records SHA-256 and
the matching transfer manifest. [The assessor](../../../tools/assess_stage3f_result.py)
parses it as data and checks the expected assertion names, both phase results and
their duplicated summaries. No submitted instructions or code were executed.
No native test was repeated.

The job is `stage3f-v_xsy9te`. Its [structured result](evidence/linux-result.json)
records actual source `.sh` startup, supported project saving and actual generated
`.sh` reopening of `Saved viewer's 50% & sky α.blend`. The saved marker and project
folder survived, the session used Blender's 2.7 keymap, and trusted startup ran
without a blocked-script flag. Both phases exited zero and both owned trees
emptied. Normal preferences, 84 selected stock/private-site metadata files and
verified bundles remained unchanged. The dependency site is the retained passing
Stage 3E site. No screenshots were supplied for this stage, so this assessment
does not add independent visual evidence or a machine-wide process enumeration.

Stage 3F is complete for this **source-launcher** scope. It does not establish
installed extension startup or working-folder selection. Rhys authorised project
continuation, now [Stage 3G isolated source profiles and first-run folders](../stage3g/README.md).
That work also found a separate existing Windows generated-batch issue: LF-only
files failed the punctuation/Unicode fixture under real CMD, while CRLF succeeded.
Stage 3G changes generated Windows serialization to CRLF while retaining command
text and custom-file protection. Stage 3F's earlier byte-identity evidence remains
historical, before that fix. No Linux launcher change was needed for this result.
