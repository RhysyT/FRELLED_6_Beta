# Stage 4 handoff — repeatable package contract and build plan

**18 November update:** the [Stage 4A contract](stage4a/PACKAGE_CONTRACT.md) is
prepared for review. Rhys selects GPL-3.0-or-later and Qt 6.9.3 for the first
limited-beta candidates, deferring final Qt policy to actual beta results.
The open-decision descriptions below retain the preceding Stage 3 handoff.
The new contract supersedes them and defines Stage 4B's bounded implementation.

Stage 3 is accepted for the agreed Windows/Mint scope. The
[native Stage 3M assessment](stage3m/NATIVE_RESULT_2026-11-18.md) closes the final
installed science/animation and partial-registration recovery checks. Earlier
lifecycle, scientific parity and Qt evidence remain accepted. No repeat of those
checks is needed merely to begin Stage 4.

## Next bounded assignment: Stage 4A

Define concrete package contents, naming/versioning and a repeatable build plan
for user extension candidates and the developer bundle. The first output should
be a reviewable package contract with explicit inclusion/exclusion lists and
recorded decisions, grounded in the current installed prototype. This is the
boundary for Rhys's next conversation, not authorisation to start every later
release task.

The contract should cover:

- Which runtime modules, script-free viewer template, launchers, in-application
  help and other resources belong in each user candidate. Exclude science data,
  generated jobs, personal settings and development reports.
- What the developer bundle contains and the shortest contributor entry point.
  Retain useful history without requiring it all as startup reading.
- Package identity and version rules, source revision/provenance, platform wheel
  manifests, hashes and verification of the built artifacts.
- How the dedicated launcher prepares isolated user resources, working folders
  and Windows extended-path extraction. Installed project launchers currently
  retain fixed locations. Relocation behaviour must be explicit.
- The smallest package-level install/restart/update/remove exercise. Reuse accepted
  checks and add validation where final packaging changes their assumptions.

## Decisions still open

The release licence and inherited/bundled notices are not settled.
GPL-3.0-or-later remains a recommendation, not a licence already applied to the
application. A prototype manifest's licence identifier is not a release decision.

Qt's release baseline is also open. Accepted pins remain 6.11.2. Native Mint
20.2/glibc 2.31 cannot use those Qt wheels, and the successful 6.9.3 experiment
has not changed the pins or support floor. Stage 4 must make the package/support
choices explicit rather than silently turning the experimental dependency set
into the release baseline. No new pin or licence is chosen by this handoff.

Wider GPU coverage, Mac execution and OS-native dialogs remain deferred to
beta/platform validation. No support claim follows for untested configurations.
Linux's monitored process limits, supervisor and `/proc` requirements remain.
The known native executable is `/home/rhys/Programs/blender-5.2.1-linux-x64/blender`.

## Working boundaries

Continue in this checkout with local commits only. Preserve the established
Blender, normal preferences, retained beta jobs, wheels and reference data.
Installation experiments remain under `../Beta Release Testing/`. Read the
Stage 2 report before resuming packaging execution. New scientific outputs need
short path budgeting and the existing `work_paths`/project storage contracts.

No package publication, repository push, RTD setup or broad beta rollout belongs
to the Stage 3 closeout. These remain separate assignments. A new conversation
can begin by reading `AGENTS.md`, `docs/CURRENT.md`, `Installation Roadmap.md`
and this handoff. Rhys's separate `Roadmap.md` remains untouched.
