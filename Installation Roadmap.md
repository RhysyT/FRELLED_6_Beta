# FRELLED 6 — Installation Roadmap

Last updated: **15 November 2026**.

## Purpose and current position

This is the agent-maintained plan for Phase 6 installation and beta release.
Rhys uses it to see the current position and choose the next bounded assignment.
The agent updates findings, evidence links and recommendations as work proceeds
across conversations. Rhys's [Roadmap.md](Roadmap.md) remains his separate plan
and must not be edited by the agent.

**Current position:** Stage 1 inventory and release-readiness audit complete.
No installable extension or cross-platform implementation has been completed.
**Recommended next assignment:** Stage 2, a bounded Windows extension/dependency
prototype in isolated resources. This roadmap does not authorise implementation
of every stage. See the [Stage 1 report](docs/phase6-installation/stage1/README.md).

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
| 2 | Prove extension packaging and worker dependencies | Not started |
| 3 | Implement portability, launchers and working folders | Not started |
| 4 | Produce repeatable user and developer packages | Not started |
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

**Recommendation:** assign the Stage 2 Windows packaging experiment next. Compare
stock Blender libraries, prove scientific/Qt imports and external-worker library
discovery, and test the reduced Qt dependency root set in isolation. Preserve the
working development environment and accepted scientific behaviour.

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

**Findings:** not started. Bundled wheels are supported by Blender, but FRELLED's
actual installation and worker bootstrap have not been demonstrated as an extension.

**Completion evidence:** a small reproducible packaging experiment with recorded
imports, versions, startup results and remaining integration work.

**Recommendation:** use the Stage 1 inventory to choose this experiment. Revisit
the distribution approach if it exposes a substantial obstacle.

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

**Findings:** not started. Consult the accepted [storage contract](docs/phase5-developer-tools/stage27/README.md) before storage
changes, and [Blender workflow](docs/BLENDER_WORKFLOW.md) before Blender execution.

**Completion evidence:** focused checks of affected behaviour and initial results
on each available platform. Source edits alone do not establish portability.

**Recommendation:** prioritise workers and folder/resource contracts. Apply
scientific regression checks where affected behaviour warrants them.

## 4. Produce repeatable user and developer packages

**Aim:** generate small, identifiable installation candidates from a recorded
source version, with a complete route for contributors.

- Automate platform-specific extension ZIPs and the developer package using
  explicit inclusion rules. Exclude test outputs, personal settings, data and
  development reports from user packages. Include required in-application help.
- Record package versions and hashes. Verify the packaged files, not only the
  development checkout. Establish installation, restart, update and removal checks.
- Confirm the software licence and inherited notices. GPL-3.0-or-later is the
  recommendation for official listing, not a licence already applied. Check
  dependency and bundled-asset requirements, including any splash artwork.
- Give contributors a concise setup entry point and focused evidence links.
  Retain useful development material without requiring wholesale ingestion of
  the historical archive. Record external prerequisites for developer checks.

**Findings:** not started. No release build process, licence decision or final
package inclusion list has been completed.

**Recommendation:** settle naming, versioning and repeatable builds before
distributing candidates to testers.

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
