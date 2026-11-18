# Developing FRELLED — package entry point

This is the entry-point content for the planned developer bundle. The bundle
and its release setup tools have not yet been built. Existing source development
continues in this checkout.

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
dependencies in [the package contract](PACKAGE_CONTRACT.md). Source launchers
need those libraries available through the intended development setup. They
are not installers. The future candidate builder must provide a repeatable
developer setup route rather than depend on this workstation's installed wheels.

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

Build provenance, hashes and the matching release identify which source belongs
to a user candidate. Developer material is an optional separate download, linked
from that candidate's instructions. Neither installing nor starting the user
package needs to fetch this bundle. The current design and next implementation
assignment are in [PACKAGE_CONTRACT.md](PACKAGE_CONTRACT.md).
