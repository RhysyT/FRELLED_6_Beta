# FRELLED 6 — Installation Roadmap

Last updated: **18 November 2026**.

## Purpose and current position

This is the agent-maintained plan for Phase 6 installation and beta release.
Rhys uses it to see the current position and choose the next bounded assignment.
The agent updates findings, evidence links and recommendations as work proceeds
across conversations. Rhys's [Roadmap.md](Roadmap.md) remains his separate plan
and must not be edited by the agent.

**Current position:** Stages 1 and 2 are complete for their audit/Windows
prototype scopes. Stage 3A–G retain runtime, Windows/Mint lifecycle,
science-worker, experimental Qt, source-viewer and first-run/profile evidence.
Stages 3H–K now also pass native Mint checks: installed registration (61
assertions), installed startup/save/reopen (39), Blender-managed non-Qt
dependencies and removal (137), and update/reinstall preservation (163).
Stage 3L also passes all 143 native dependency-preflight/refusal/recovery assertions.

**Stage 3 is complete for the agreed Windows/Mint scope and ready for Stage 4.**
[Stage 3M's accepted native result](docs/phase6-installation/stage3m/NATIVE_RESULT_2026-11-18.md)
passes all 131 closeout assertions, matching Windows: installed FITS loading,
a numerically checked peak map, supported save/reopen, two actual child-Blender
frames and partial-registration failure recovery. The issued manifest and all
176 checked runtime files match. Images were reviewed. No new runtime fix or
repeat execution was needed after receiving the Mint report.

**Stage 4B is complete for Windows validation and native Mint preparation.**
The [report](docs/phase6-installation/stage4b/README.md) records the actual b10
Windows/Linux setup ZIPs, developer/source downloads and the passing full Windows
exercise. Setup uses stable isolated profiles, verified Blender-managed wheels,
installed-content checks, bounded retries and explicit relocation recovery.
The [Stage 4A contract](docs/phase6-installation/stage4a/PACKAGE_CONTRACT.md)
remains the package design.

GPL-3.0-or-later is applied to the release code/tools, with component notices and
matching source archives. The initial limited-beta candidates use Qt 6.9.3.
Final Qt policy remains deferred to actual beta results on newer Linux. Separate
newer-Qt downloads remain an option. The established development environment
and historical dependency records remain unchanged.

**Next bounded work: assess the native Mint package result.**
`FRELLED_Linux_Stage4B_r1.zip` is self-contained, with one command and an automatic
`Return_Results.zip`. Its native execution is not yet established. Wider GPU,
optional Mac work and OS-native dialogs retain their beta/platform scope.
Publication, pushes and RTD setup remain separate assignments.
See the [current technical handoff](docs/CURRENT.md).

The development checkpoint is `phase-5-complete`, on `phase3-project-assets`.
The active public repository is [FRELLED_6_Beta](https://github.com/RhysyT/FRELLED_6_Beta).
Existing local `main` retains Phase 2. Preserve milestone tags and continue in this
checkout. The compact technical handoff remains [docs/CURRENT.md](docs/CURRENT.md).

## Agreed release approach

- Preserve scientific behaviour and the normal tool workflow. Changes needed for
  installation, portability and resource locations are in scope. Identify any
  unavoidable functional change separately before implementing it.
- Recommend a separate Blender installation for the initial beta. Our dedicated
  launcher must also select separate user resources, including configuration and
  extensions, to avoid sharing the user's normal Blender environment. A separate
  executable directory alone is insufficient.
- Keep installation experiments in the parent project folder's
  `Beta Release Testing/`, separate from the working Blender and FRELLED checkout.
  Stage 2's downloads, clean Blender, profiles, prototype ZIP and work products are
  there. Retain small evidence in Git so later cleanup does not erase the findings.
- Link to the external Blender downloads for the versions we plan to test.
  Supply separate FRELLED installation ZIPs for supported platforms, containing
  the required runtime, resources, dependencies, licences and brief instructions.
- Start with the package versions in the working development installation,
  including required transitive dependencies. Do not resolve to the newest
  versions during a user's installation. Record and test any necessary exception.
- Use Blender's extension format, initially distributed through GitHub Releases.
  Official Extensions platform submission can follow the beta and moderation.
- Provide a separate developer package containing the source and supporting
  development material. A separate branch is not needed solely to exclude that
  material from user downloads. Stable/development branch policy remains open.
- Provide a first-run working-folder choice. The proposed layout is
  `Image Repository/`, `Work/Jobs/` and `Work/Logs/` beneath that folder. Projects
  may live elsewhere. Shared images remain durable assets, outside job cleanup.
- Reuse Markdown help for Read the Docs reference pages, supplemented by an
  overview and short illustrated walkthroughs written by Rhys. Prefer one
  authoritative source for website and in-application reference content.
- Rhys created the public `FRELLED_6_Beta` repository and renamed/archived the old
  private repository as `FRELLED_6_Development_Backup`. Push ongoing development
  to the beta only. When validated, the intended route is to rename the beta to
  `FRELLED--6`, retaining its history and issues. Any eventual backup deletion
  remains Rhys's separate decision.

Blender can select compatible bundled wheels, but we must supply them. Its
extension dependency area is shared, rather than a private Python environment
for each extension. External workers can use Blender's bundled Python, but need
access to the intended packaged libraries. These are packaging constraints, not
reasons to change the scientific algorithms.

## Stages at a glance

| Stage | Scope | Status |
| --- | --- | --- |
| 1 | Inventory dependencies and release constraints | Complete — audit and wheel metadata, not cross-platform execution |
| 2 | Prove extension packaging and worker dependencies | Complete — isolated Windows prototype, not full viewer |
| 3 | Implement portability, launchers and working folders | Complete for agreed Windows/Mint scope, including native 3M closeout |
| 4 | Produce repeatable user and developer packages | Stage 4B Windows package exercise passed. Self-contained Mint package test ready. |
| 5 | Prepare documentation and public release home | In progress — repository setup only |
| 6 | Validate a small beta on independent machines | Not started |
| 7 | Refine and widen the beta, then consider official listing | Not started |

Stages are approximate work areas, not fixed conversation boundaries. Work may
overlap where useful, especially documentation. Failed platform checks may send
us back to an earlier stage without invalidating evidence from other machines.

## 1. Inventory dependencies and release constraints

**Aim:** establish what must ship and what currently prevents installation on
other machines, before changing the application.

- Inventory actual runtime imports and installed versions, including dependencies
  of those libraries. Distinguish Blender-provided libraries, additional required
  packages, optional features and development-only tools.
- Check availability of matching binary wheels for each proposed platform,
  Blender Python version and architecture. Use Blender's supplied NumPy as a
  compatibility baseline. Record missing wheels and proposed exceptions.
- Audit executable discovery, worker containment, resource lookup, settings,
  temporary outputs, startup scripts and hardcoded development paths.
- Propose the exact Blender version, operating-system minimums and architectures
  for the first beta. The working Windows installation is Blender 5.2.1, but
  cross-platform support has not yet been established.

**Findings (15 November):** nine direct distribution roots and a conservative
27-package runtime closure were identified, including NumPy. All 27 have candidate
wheels at the proposed Windows x64, Linux x64/glibc 2.34 and macOS ARM64/macOS 13
targets for CPython 3.13. Windows import/load checks passed for 14 module paths in
standalone Python and background Blender. OpenImageIO 3.1.13.1 is supplied outside
PyPI metadata by the current Blender environment. Qt accounts for much of the
payload, with a smaller Essentials-only candidate to investigate at the same version.

Worker containment, an unguarded Windows multiprocessing import, animation process
identity and executable paths block Linux/Mac execution. Startup/resource lookup,
working/settings folders and saved launchers need release integration. The master
blend retains a development-specific scene path. No runtime code or blend changed.
No packages were installed or downloaded. Actual cross-platform installation and
behaviour remain untested. Intel Mac is outside this Blender baseline because
official Blender 5.2.1 has no Intel Mac build.

**Completion evidence:** [summary and proposed support matrix](docs/phase6-installation/stage1/README.md),
[dependency inventory](docs/phase6-installation/stage1/DEPENDENCIES.md),
and [portability/change list](docs/phase6-installation/stage1/PORTABILITY.md), with
linked raw metadata, source fingerprints and import/template results.

**Recommendation carried forward:** the Stage 2 experiment below now supplies the
Windows packaging evidence. Retain these pins as the baseline and preserve the
working development environment. Linux/Mac execution still requires native checks.

## 2. Prove extension packaging and worker dependencies

**Aim:** demonstrate the proposed installation mechanism with a minimal candidate,
initially on Windows, before completing the full release integration.

- Build an extension with the required manifest and selected pinned wheels.
- Verify installation into isolated user resources, imports inside Blender, and
  library discovery by an external process using Blender's bundled Python.
- Establish how viewer startup, project reopening and extension registration /
  cleanup should fit together. Keep external Python source authoritative.
- Check whether a Blender application template is useful for the dedicated
  interface and splash screen. It is an option, not an agreed requirement.

**Findings (15 November):** a clean, checksum-verified Blender 5.2.1 under
`Beta Release Testing/` confirms stock Python 3.13.13, NumPy 2.3.4 and OpenImageIO
3.1.13.1. A 150.24 MiB prototype uses 24 pinned wheels, stock NumPy and Qt
Essentials/shiboken without the full PySide6 metapackage or Addons. Blender-managed
installation, restarts, three disable/enable cycles, external worker imports/I-O,
the unchanged spectrum window/export, removal and reinstallation passed. A new
empty test project reopened with installed registration and no embedded startup.

The initial normal-path installation failed on deeply nested Qt files. An isolated
Windows extended-path extension root resolved it without registry changes or wheel
modification. The existing runtime, development blend, installation metadata and
normal Blender configuration were unchanged across 293 protected files. No test
processes remained at the check. The full viewer, native OS file chooser and
Linux/Mac behaviour are not established by this prototype. An application template
is optional for branding/UI defaults, not a dependency-installation prerequisite.

**Completion evidence:** [Stage 2 report and retained results](docs/phase6-installation/stage2/README.md),
including the screenshot, wheel receipts and failed/successful installation logs.

**Recommendation carried forward:** Stage 3A below now supplies central runtime
lookup and the child bootstrap through existing Windows workers. Keep POSIX
process, launcher/working-folder and installed-viewer integration as separate batches.

## 3. Implement portability, launchers and working folders

**Aim:** make the existing functionality usable through the recommended setup on
the target systems.

- Replace platform-specific executable assumptions and provide suitable worker
  launching, cancellation, child-process cleanup and shutdown behaviour.
- Provide dedicated launchers that select the intended Blender and isolated user
  resources. Preserve the accepted interaction/keymap behaviour and avoid changing
  normal Blender preferences or system Python.
- Implement the first-run working-folder choice and internal job/log locations.
  Retain project-folder freedom and existing shared-image ownership protections.
- Audit generated launchers/scripts and startup resources as well as source paths.
  Verify fresh-user mirror defaults without shipping development settings.

**Stage 3A findings (15 November):** the shared service discovers bundled Python
from the running prefix, resolves installed/source resources and passes managed
extension dependencies to a private `-I -B` child bootstrap. Scientific worker
launches and remote cleanup use it, including the standalone exporter relaunch.
The bootstrap waits for job assignment before dependency/worker code executes.
Windows Job Object containment is unchanged. Focused isolated checks passed for
two-worker exact-pixel FITS export, particle reads, Blender launch/release, entry
point imports, process limits, cancellation, handle close and abrupt owner death.
Protected-file enumeration/hashes matched across 295 files during testing.
No completed packaging suite was repeated. That batch did not run native Linux/macOS checks.

**Stage 3B findings (16 November):** Linux uses a separate owner-pipe supervisor,
worker groups, descendant identity checks and subreaping. Its process budget is
monitored and aborted on observed excess, rather than Windows' instantaneous
kernel refusal. Windows Job Object code is retained. Guarded spawn now restricts
the console workaround to Windows, with a POSIX resource-tracker budget slot.
Animation identity supports Linux and explicitly detects exited Windows
processes. The self-contained ASCII handoff passed nine local Windows lifecycle
groups. Focused Windows science-worker checks passed with 296 protected files
unchanged during testing. Rhys's returned native Mint report passed all ten
lifecycle groups, including supervisor signal cleanup, with zero failures/skips.
All ten source hashes match the handoff and current code. No fixes or repeat
execution were needed after the native report. The bounded Stage 3B scope is complete.

**Stage 3C findings (16 November):** an 82.89 MiB offline ZIP carries 22 pinned
non-Qt Linux wheels, source snapshots and a one-command runner. It reuses stock
NumPy/OpenImageIO and extracts dependencies into a private test site. Windows
harness checks passed for versions, library I/O, headless plotting, 48 exact
exported maps across four formats, levels and particle reads. The final Linux
archive's CRCs and all 188 file hashes passed. Rhys's native report now matches
that manifest and passes all nine launches, all 22 pins, 48 exact arrays, levels,
particle results and isolation checks. The reported normal preferences and 36
checked stock metadata files were unchanged. No fixes or repeat runs were needed.
The bounded non-Qt Windows/Mint scope is complete. This is not extension-manager
installation or full viewer validation.

**Stage 3D audit/candidate (16 November):** the audited stable 6.8–6.12 lines show
6.9.3 as the newest compatible candidate examined for Python 3.13 and glibc 2.31.
Its Essentials/shiboken wheels target glibc 2.28. The later audited lines require
2.34. The two-wheel handoff reuses the verified Stage 3C base read-only and creates
a fresh private test site. Windows imports, offscreen/native rendering, controls,
PNG/PDF exports and a Qt-managed chooser passed. Screenshots were inspected.
No accepted package pin changed. Mint imports and offscreen checks subsequently
passed. The native X11 plugin aborted before creating a window because
`libxcb-cursor.so.0` is missing. All other reported plugin dependencies resolve.
The [17 November diagnosis](docs/phase6-installation/stage3d/NATIVE_CURSOR_2026-11-17.md)
prepared a 27,686-byte private-library follow-up with no system installation.
The [18 November native result and handoff](docs/phase6-installation/stage3d/NATIVE_RESULT_2026-11-18.md)
confirms a pass: private cursor resolution, no missing dependencies, native xcb,
controls/exports and preservation checks. Rhys reports that the spectrum looked
normal. Stage 3D is complete for this bounded compatibility experiment.

**Stage 3E (18 November):** the returned native report and images establish its
bounded full source-viewer/FITS-to-spectrum scope on Mint as well as Windows.
All 23 assertions pass on each platform, including 80-map M33 preview, a real
3-by-3 FITS average received by native Qt, normal/Blender closure and cancellation
before extraction. Mint uses private cursor lookup with xcb. Spectral rounding
differences are negligible. Spectrum images were reviewed. The Blender image
caught shader compilation, not the completed volume. The probe retained the
template's manual 0–100 range/low opacity, explaining poor contrast. No display
defaults or release pins changed.

**Stage 3F (18 November):** source `.sh` launchers and platform-aware project reopen
files are implemented. Eighteen real-shell checks and 22 isolated Windows Blender
save/reopen assertions pass. Windows output is byte-identical to the accepted
writer. A 751.3 KiB offline Mint ZIP reuses Stage 3E dependencies read-only and
checks the actual Linux source/generated launcher chain. Its returned Mint report
now passes all 22 assertions, including the literal punctuation/Unicode filename,
retained project state/keymap and empty owned trees. This is source portability.

**Stage 3G (18 November):** the opt-in `Start_FRELLED` route selects a separate
source profile before starting Blender, prompts for its first working folder,
and retains it for saved-project reopening. Initial maps, jobs and logs use the
agreed layout. No existing assets are moved/deleted and explicit repository choices
persist. Twenty-one profile and 21 shell checks pass. Windows passed 32 first-run
API, owned-worker path and actual generated-profile launcher assertions. The
layout was reviewed, but Windows mouse capture failed. Mint subsequently passed
all 32 assertions, including its actual button path.
A separate Windows LF-batch defect was reproduced and fixed by using CRLF for
generated `.cmd` files without changing their command text. The native test ZIP
is 758.7 KiB and reuses previous dependencies. No installed-extension claim follows.

**Stages 3H–K (18 November):** installed registration/file loading passed native
Mint (61 assertions), followed by profile startup and generated-launcher reopening
(39). Waiting for queued setup resolved the initial observer timing failure.
Stage 3J combined the viewer with 22 unchanged non-Qt wheels managed by Blender
(137). Stage 3K checked a marked replacement and removal/reinstallation (163).
Four project/profile/workspace files retained identical bytes. These isolated
experiments preserve the established setup. Windows native-wheel cleanup can
require the next fresh Blender process. They do not establish a published
installer or scientific schema-migration policy.

**Stage 3L (18 November):** dependency preflight/refusal/recovery passed 143
assertions on Windows and Mint. Missing SciPy metadata stops the installed launcher
with a readable error and a failed receipt. Restoring the metadata allows the
original project launcher to reopen, with project/workspace bytes retained.

**Stage 3M (18 November):** Windows passes 131 closeout assertions: installed
FITS/map/save/two-frame animation (24), background/GUI registration fault recovery
(44 each), controlled launcher activation refusal (7), and fresh reopening (12).
Animation preparation originally overwrote the installed project launcher with
a source-only launcher. The corrected client/worker keeps installed identity,
private repository-aware preferences and the original launcher. A supported
save and reopen retain the cube and independently verified peak map. Activation
rollback restores the checked resources. Cleanup errors require a Blender restart
before another activation attempt. The launcher reports failure without opening
the project and retains a failed receipt. A fresh launch then reopens normally.
Preferences, 158 checked metadata files and predecessor bundles were unchanged.
Images were reviewed. No test Blender processes remained after the installed run.
A separate source-animation compatibility run passes 11 assertions, including
two frames and preservation of normal preferences/118 established metadata files.

**Stage 3 closeout (18 November):** the returned native Mint Stage 3M report
passes the same 131 assertions as Windows. The issued manifest and 176 runtime
file hashes match. The reopened cube/map and both animation frames were reviewed.
Preferences, 36 checked stock metadata files and predecessor bundles remain
unchanged. The controlled failure and both ordinary owned trees exit empty.
The [native assessment](docs/phase6-installation/stage3m/NATIVE_RESULT_2026-11-18.md)
closes both remaining items. No new runtime edit or repeat run was required.

**Stage 3 is complete for its agreed Windows/Mint scope.** Stage 4 is ready for
the next conversation and has not started. Preserve passing checks without
blanket repeats. Fixed installed launcher locations remain a known packaging
constraint. Qt/native-library policy stays experimental. Wider GPU/Mac/native-dialog
validation remains deferred to beta/platform work. Linux's monitored
limit distinction remains explicit. Licensing, repeatable builds and RTD remain
later stages. The [Stage 4 handoff](docs/phase6-installation/STAGE4_HANDOFF.md)
records the next bounded package-contract assignment and unresolved decisions.

Consult the accepted [storage contract](docs/phase5-developer-tools/stage27/README.md)
before storage changes, and [Blender workflow](docs/BLENDER_WORKFLOW.md) before execution.

**Offline Linux handoff (16 November):** Rhys has Linux Mint with Blender 5.2.1
starting, but no outside network access from that machine. A self-contained
[ASCII probe and instructions](docs/phase6-installation/linux-handoff/README.txt)
successfully returned a [native baseline](docs/phase6-installation/linux-handoff/BASELINE_2026-11-16.md).
Mint 20.2 x86_64 has glibc 2.31. Blender 5.2.1, bundled Python 3.13.13,
NumPy 2.3.4, OpenImageIO 3.1.13.1 and an isolated child passed. Other packages are
absent as expected. The pinned Qt/shiboken 6.11.2 wheels need glibc 2.34, so the
workstation is below the proposed full dependency baseline. Process-lifecycle
checks can proceed using the standard library, with Qt compatibility decided
separately. No pins or support minimums have changed. Later wheel bundles must
be downloaded on the laptop and transferred. Both handoffs reject output inside
the Blender directory. The returned Stage 3B handoff now supplies native lifecycle
evidence. No repeat of the baseline or lifecycle checks is required without a change.

**Evidence so far:** [Stage 3A implementation and focused Windows results](docs/phase6-installation/stage3a/README.md).
[Stage 3B Windows/Mint lifecycle checks and native evidence](docs/phase6-installation/stage3b/README.md).
[Stage 3C Windows/Mint science-worker results and native evidence](docs/phase6-installation/stage3c/README.md).
[Stage 3D Qt audit and passing bounded Windows/Mint compatibility experiment](docs/phase6-installation/stage3d/README.md).
[Stage 3E assessed Windows/Mint full source-viewer and FITS-to-spectrum integration](docs/phase6-installation/stage3e/NATIVE_RESULT_2026-11-18.md).
[Stage 3F source/project launchers and Windows/Mint checks](docs/phase6-installation/stage3f/README.md).
[Stage 3F assessed passing Mint report](docs/phase6-installation/stage3f/NATIVE_RESULT_2026-11-18.md).
[Stage 3G isolated source profile and accepted Mint first-run check](docs/phase6-installation/stage3g/README.md).
[Stage 3M installed-feature/recovery results](docs/phase6-installation/stage3m/README.md).
[Stage 3M accepted native Mint result and Stage 3 closeout](docs/phase6-installation/stage3m/NATIVE_RESULT_2026-11-18.md).
The agreed Stage 3 Windows/Mint scope is complete.

**Recommendation:** continue with the Stage 4 package contract. Reuse accepted
checks and add validation where final packaging changes their assumptions.

## 4. Produce repeatable user and developer packages

**Aim:** generate small, identifiable installation candidates from a recorded
source version, with a complete route for contributors.

- Automate platform-specific extension ZIPs and the developer package using
  explicit inclusion rules. Exclude test outputs, personal settings, data and
  development reports from user packages. Include required in-application help.
- Record package versions and hashes. Verify the packaged files, not only the
  development checkout. Establish installation, restart, update and removal checks.
- Apply the selected GPL-3.0-or-later release licence and preserve inherited
  notices. Complete the bundled-component/source-delivery inventory. Check
  dependency and bundled-asset requirements, including any splash artwork.
- Give contributors a concise setup entry point and focused evidence links.
  Retain useful development material without requiring wholesale ingestion of
  the historical archive. Record external prerequisites for developer checks.

**Findings:** [Stage 4B](docs/phase6-installation/stage4b/README.md) implements the
builder, isolated setup, developer dependency carrier, notices and source delivery.
Windows passes the full finished-package exercise, including science/Qt/animation,
update/remove/reinstall, explicit profile/Blender relocation and editable source.
Archive checks verify 24 wheels per platform, 178 identical runtime code files,
portable developer instructions and 5,498 original notice records. Seven focused
setup checks and both controlled installer-retry cases pass. GPL-3.0-or-later is
applied. Initial beta Qt remains 6.9.3, with final policy deferred to actual testing.

**Recommendation:** assess the self-contained native Mint result next. The final
package has been built and validated, but its native Linux execution is pending.
No blanket Stage 3 repeat is needed. Publication/RTD and broader beta work remain
separate. Mac preparation stays optional.

## 5. Prepare documentation and public release home

**Aim:** make installation and first use clear, while retaining detailed reference
and development evidence for those who need it.

- Use the new public beta repository, preserving source history and milestones.
  Keep the archived private backup unchanged during the transition.
- Configure Read the Docs, navigation and shared reference sources. Rhys supplies
  the overview/walkthrough prose and illustrations. Keep developer reports out
  of the user-facing navigation.
- Document exact Blender downloads, matching FRELLED ZIPs, isolated launch,
  first-run folder setup and troubleshooting. Mark existing-install use as an
  optional route outside the initially validated configuration.
- Provide a short beta exercise and a way to report versions, platform, relevant
  hardware, failures and diagnostic logs without requiring private science data.

**Findings:** repository setup began on 15 November. Rhys created the empty public
beta repository and archived the renamed private backup. This checkout now targets
the beta as `origin`, with the development branch and milestone tags retained.
See the [transition record](docs/LOCAL_GIT.md#phase-6-beta-repository--15-november-2026).
This is a development-source publication, not an installable beta release. Sphinx
with MyST remains the proposed documentation build. No RTD project, installation
ZIPs or cross-machine installation results have been produced.

**Recommendation:** develop this alongside packaging. Verify instructions by
following them on clean setups before publishing them as a proven route.

## 6. Validate a small beta on independent machines

**Aim:** establish which concrete configurations work and resolve installation
problems before inviting a larger audience.

Available testers are Rhys on Windows and Linux, another potential Windows/Linux
tester, and a Mac tester. The Mac architecture and exact platform versions remain
to be recorded. WSL is outside the initial required scope.

For each candidate, record the package/source version, Blender and Python versions,
OS, CPU architecture, GPU and relevant dependency versions. Run the same short
exercise: clean installation, working-folder setup, cube loading, representative
analysis, an external job and cancellation, save/reopen, and Blender restart.
Check retained child processes and isolation from existing Blender settings.
Use supplied modest data and focused regression evidence, not capacity stress tests.

**Findings:** no cross-machine beta results yet. The accepted Phase 5
[regression results](docs/regression-suite/2026-11-13/README.md) are development
baseline evidence, not evidence of successful release installation.

**Completion evidence:** a compact configuration/results matrix linking detailed
reports, with untested configurations and unresolved issues explicitly marked.

**Recommendation:** start with the available machines. Claim support only to the
extent justified by package availability and actual testing.

## 7. Refine and widen the beta

**Aim:** release a documented candidate with known limits and a manageable feedback
process, then decide whether official listing is the next useful step.

- Resolve beta blockers and repeat affected checks. Record any dependency/version
  exceptions and scientific or workflow differences before acceptance.
- Publish tagged candidates, matching documentation and concise known limitations
  when Rhys directs release. Expand hardware/UX feedback and consider the deferred
  typical-use benchmarks where they inform release decisions.
- Consider official Blender Extensions submission after checking current platform
  rules. Moderation approval is a separate outcome, not guaranteed by packaging.
- Rhys decides when the new repository is established enough to retire the old
  private backup. Do not delete it as part of routine release cleanup.

**Findings:** not started.

**Recommendation:** determine the next release scope from Stage 6 evidence rather
than assuming every proposed platform is ready simultaneously.

## Maintenance across conversations

At each meaningful boundary, the agent should:

1. Update the date, current position and relevant stage status.
2. Replace that stage's findings with a short account of what was actually
   implemented or checked, including failures and untested cases. Link detailed
   evidence under `docs/phase6-installation/` when such reports are created.
3. State the recommended next bounded assignment and anything needing Rhys's
   decision or another machine. Revise later stages when evidence changes the plan.
4. Keep [docs/CURRENT.md](docs/CURRENT.md) aligned with the immediate next action.
   Keep low-level logs and chronological detail in reports, not this roadmap.

Use statuses such as **Not started**, **In progress**, **Awaiting external test**
and **Complete**, qualified by platform where necessary. A working Windows result
does not complete a Linux or Mac check. Do not mark a stage complete from edits
alone, and do not automatically start the next stage without Rhys's assignment.

## Packaging references

- [Blender 5.2 extension packaging](https://docs.blender.org/manual/en/5.2/advanced/extensions/getting_started.html)
- [Bundled wheels and separate platform builds](https://docs.blender.org/manual/en/5.2/advanced/extensions/python_wheels.html)
- [Official add-on guidelines](https://developer.blender.org/docs/handbook/extensions/addon_guidelines/)
- [Read the Docs project setup](https://docs.readthedocs.com/platform/stable/intro/add-project.html)
- [Markdown with Sphinx / MyST](https://docs.readthedocs.com/platform/stable/intro/sphinx.html)

These informed the planning discussion. Recheck the relevant current requirements
when implementing packaging or preparing an official submission.
