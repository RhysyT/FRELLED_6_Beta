# Stage 4B handoff — native Mint package test ready

18 November 2026. Stage 4B is complete for Windows validation and native Mint
preparation. The [report](stage4b/README.md) contains implementation paths,
actual checks, artifact hashes, screenshots and remaining limits.
The [Stage 4A contract](stage4a/PACKAGE_CONTRACT.md) retains the package design.

## Next bounded action

Assess the returned native Mint result for the self-contained
`../Beta Release Testing/Packages/FRELLED_Linux_Stage4B_r1.zip`.
The bundle contains the final b10 Linux setup/developer ZIPs and exact checked
observers. It requires no preceding stage bundle, external FITS or network.

To run it after extracting into a local folder outside Blender:

```sh
python3 RUN_PACKAGE_TEST.py --blender /home/rhys/Programs/blender-5.2.1-linux-x64/blender
```

The runner opens/closes its own windows and writes `Return_Results.zip` in the
printed job folder. The [instructions](stage4b/INSTRUCTIONS.txt),
[manifest](stage4b/evidence/linux-handoff.json) and
[receipt](stage4b/evidence/linux-handoff-receipt.json) are retained.
Linux build/archive validation is not evidence of native package execution.

## Accepted implementation and policy

The complete Windows exercise passes, including science/save/reopen, native Qt,
owned cancellation, actual animation, updates/removal/reinstall, explicit profile
and Blender-location recovery, and editable-source startup. All 45 enumerated
normal-preference/stock-metadata files match. Owned trees exit. Seven focused
setup checks and two controlled installer-retry cases pass.

GPL-3.0-or-later is applied to original release code/tools. Component notices and
matching Qt/PySide sources accompany the local candidate set. Initial limited-beta
Qt is 6.9.3. Final Qt policy is deferred to actual newer-Linux beta results.
No automatic Qt selection or second variant is implemented.

## Working boundaries

Continue in this checkout, with local commits only. No publication or push is
authorised. Preserve established installations/preferences, retained jobs,
reference inputs and shared image assets. Experiments remain under the separate
`Beta Release Testing` folder. The [Stage 2 report](stage2/README.md) retains
resource isolation and Windows extended-path requirements.

Do not repeat settled Stage 3 or full science checks without a relevant failure
or changed assumption. RTD/publication, broader GPU/native dialogs and optional
Mac work remain separate assignments. Mac worker ownership still needs native
implementation. Rhys's separate `Roadmap.md` remains untouched.
