# Developing FRELLED — package entry point

This is the entry point for the developer bundle and the existing checkout.
The setup kit supplies a separate source-development profile. The same-version
user kit and an external Blender 5.2.1 installation are prerequisites.

To start a bounded development task, read the applicable `AGENTS.md`, then
[CURRENT.md](../../CURRENT.md). Before executing Blender code, read
[BLENDER_WORKFLOW.md](../../BLENDER_WORKFLOW.md). Follow the relevant feature
link from [EVIDENCE_INDEX.md](../../EVIDENCE_INDEX.md) when needed. There is no
need to read all the historical evidence before changing one feature.

The maintained implementation is under `FRELLED 6/viewer/` and
`FRELLED 6/frelled_animation/`. The two root helpers inside `FRELLED 6/` handle
isolated startup and installed dependency preflight. External Python source is
authoritative. The development blend is a retained input, not the place to edit
the application code.

Blender is an external prerequisite. The recorded baseline is Blender 5.2.1,
Python 3.13.13, NumPy 2.3.4 and OpenImageIO 3.1.13.1, with the explicit additional
dependencies in [the package contract](PACKAGE_CONTRACT.md). To prepare them,
use "Prepare_Development" from the matching setup kit. This enables a dependency
carrier that registers no viewer. To open editable code, use "Start_Development"
with `--source-root` followed by the full path to the bundle's `FRELLED 6` folder.
The source viewer uses the libraries Blender manages in that separate profile.
"Remove_Development" removes that carrier while retaining working files.

The existing source launchers need those libraries already available through
their selected profile or development installation. They are not installers.

On Linux, the recorded executable is
`/home/rhys/Programs/blender-5.2.1-linux-x64/blender`.
`FRELLED_BLENDER` selects an explicit executable in the source launchers.
`Start_FRELLED` is the opt-in isolated source-profile route. `Open_FRELLED`
retains ordinary source behaviour. Installed extension candidates have a
separate setup/start route specified in the contract.

For a new change, locate the relevant function, preserve its scientific/storage
contract and use a small meaningful check. Existing tools often contain old
paths or expect external FITS fixtures. In order to reuse one, inspect its inputs
and output locations first. Keep installation experiments under the separate
`Beta Release Testing/` folder and use the maintained work-path service for
disposable outputs. Shared cube images and project assets are durable data.

The retained MIRIAD source is reference/provenance material. It is not a runtime
dependency to compile. h5py for the GADGET converter and packages used only by
historical comparisons are optional developer prerequisites, not user-release
dependencies. Some legacy/large evidence remains available from the recorded
Git revision rather than the compact developer bundle.

For documentation, follow the technical-writing guide referenced by the
applicable `AGENTS.md`. The packaged instruction copy and guide must be portable.
The external canonical guide path in Rhys's checkout is not a prerequisite that
other contributors should have to recreate.

Recorded candidate builds require Git and a committed source revision. The ZIP
snapshot can be edited and run directly. To build recorded candidates from it,
initialise a local Git repository and commit the source, or use the full checkout.
`tools/build_release.py` accepts the source revision, a fresh job name, the Blender
executable and `--writing-guide`. In this bundle the guide is
`docs/DEVELOPMENT_WRITING_GUIDE.md`. Its verified input caches and outputs stay in
the separate `Beta Release Testing` folder. `--fetch` obtains missing pinned
inputs. It does not install into system Python or the selected Blender.

Build provenance, hashes and the matching release identify which source belongs
to a user candidate. Developer material is an optional separate download, linked
from that candidate's instructions. Neither installing nor starting the user
package needs to fetch this bundle. The current design and next implementation
assignment are in [PACKAGE_CONTRACT.md](PACKAGE_CONTRACT.md).
