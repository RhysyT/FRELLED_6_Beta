# Stage 4A — Qt baseline and licensing assessment

18 November 2026. Evidence review and package decisions only. No dependency was
installed, upgraded or removed, and no production pin or prototype was rewritten.

## Qt's role

`FRELLED 6/viewer/spectrum_plot_window.py` imports PySide6 QtCore, QtGui and
QtWidgets and Matplotlib's QtAgg canvas/toolbar. Qt supplies the separate
interactive spectrum window, its controls and file dialogs. Spectral extraction
and measurements are separate scientific code. Replacing Qt is not necessary
to preserve the tested plotting feature and is outside this assignment.

## Evidence and recommendation

| Option | Actual evidence / consequence |
| --- | --- |
| Essentials + shiboken 6.9.3 | Passing native Windows and Mint Qt controls/export tests in Stage 3D. Real FITS-to-spectrum integration passed in Stage 3E. Linux x64 wheels target glibc 2.28, compatible with the tested host's 2.31 at that layer. |
| Essentials + shiboken 6.11.2 | Established development/Windows evidence. Audited Linux wheels require glibc 2.34, so they cannot serve the existing Mint host without a different dependency build or OS. |
| Two Linux Qt variants | Possible later response to demonstrated beta failures. Adds wheel locks, downloads, diagnosis and GUI validation for a second configuration. No evidence currently requires this complexity. |
| Change toolkit or build Qt ourselves | Larger development/maintenance scope without a demonstrated need. Not proposed for initial packaging. |

Retain the [Stage 3D native assessment](../stage3d/NATIVE_RESULT_2026-11-18.md)
and [Stage 3E integration](../stage3e/NATIVE_RESULT_2026-11-18.md) as evidence,
without repeating those experiments. Use the two unchanged wheels, not the full
PySide6 metapackage/Addons. Exact dependency and native-library records are
collected in [candidate-dependencies.json](candidate-dependencies.json).

The publisher's version-specific metadata requires matching shiboken 6.9.3 and
Python `>=3.9,<3.14`, covering Blender's Python 3.13.13. The selected Linux
wheels are `manylinux_2_28_x86_64`. See
[Essentials metadata](https://pypi.org/pypi/PySide6-Essentials/6.9.3/json) and
[shiboken metadata](https://pypi.org/pypi/shiboken6/6.9.3/json).

Rhys's expectation about newer Linux systems is reasonable at the glibc layer:
the [manylinux specification](https://peps.python.org/pep-0600/#core-definition)
defines the tag for matching mainstream architectures with that glibc version
or later. **This is an expectation, not a new FRELLED execution result.**
Qt desktop plugins still depend on native display, keyboard, font and other
libraries. Mint needed the tested private cursor library. The
[Qt 6.9 platform matrix](https://doc.qt.io/archives/qt-6.9/supported-platforms.html)
includes Ubuntu 22.04 and 24.04. That upstream matrix does not establish that
our wheel combination or Blender package works on those machines. Test native
Qt windows on newer Linux during the limited beta, including the actual display
backend. Do not silently equate offscreen success with desktop operation.

The maintenance qualification is real: the current official
[Qt release table](https://doc.qt.io/qt-6/qt-releases.html) lists Qt 6.9's standard
support as ended, with extended support available. It is not a currently
maintained public baseline merely because it works. A frozen older wheel does
not automatically receive later fixes. No commercial support entitlement is
assumed and no complete vulnerability assessment was performed here.

**Recorded decision:** use matched 6.9.3 for the first limited-beta candidates,
retaining Mint compatibility. Defer the final Qt policy to actual limited-beta
results. If newer Linux users encounter Qt-specific problems, evaluate a separate
newer-Qt candidate for those systems while keeping the older-system download.
Choose exact versions and run focused native plotting/ownership checks then.
There is no present authorisation or need for OS-based automatic selection,
uncontrolled upgrades or changing Rhys's established Linux installation.

## Licence selection

**Rhys accepts GPL-3.0-or-later for FRELLED's release code.** Blender's official
[Extensions terms](https://extensions.blender.org/terms-of-service/) require
uploaded add-ons to comply with GPL version 3 or later. Its
[licensing explanation](https://www.blender.org/about/license/) also treats
published scripts using Blender's Python API as requiring GPL-compliant
licensing, independently of the download host. Thus GitHub-first distribution
is not a reason to assume unrestricted proprietary licensing for this add-on.

The practical release work is familiar: provide the licence, preserve credits
and notices, and provide the required corresponding source with the rights to
use, modify and redistribute it. Hosting publicly does not by itself complete
every binary dependency's source-delivery obligations. The exact delivery route
must be recorded before external distribution. No unusual personal obligation
or transfer of the author's copyright is proposed by this choice.

This selects the release policy. It does not pretend a prototype manifest's
SPDX line has already applied a complete licence/notice scheme to the repository.
Package implementation should add the licence with an explicit scope, rather
than blanket-relicensing protected historical or third-party material.

## Concrete notice/source work for the builder

- **MIRIAD-derived code:** spectrum modules already identify GPL-2.0-or-later
  algorithms. Preserve those statements, upstream credits and the existing
  `FRELLED 6/work/miriad-reference/upstream/LICENSE`. The retained upstream source
  is pinned to CSIRO revision `1ef2e6e1cd56cfdbac23d8bf4c7162c1e673a73d`.
  Package a clear release notice/provenance route rather than leaving the only
  notice in an excluded work folder. Keep the original reference tree unchanged.
- **Qt/PySide/shiboken:** retain the actual wheel licence files and third-party
  notices. The published [Qt for Python licensing overview](https://doc.qt.io/qtforpython-6/commercial/index.html)
  describes its open-source LGPLv3/GPLv3 and commercial distributions. Inventory
  the shipped modules/binaries and corresponding-source requirements. A package's
  top-level licence label is not a substitute for its component notices.
- **Other wheels and fonts:** inventory all 24 exact wheels, bundled native
  libraries and data/font notices. Preserve original wheel bytes. Do not assume
  every component becomes GPL simply because FRELLED uses that licence.
- **Private cursor library:** retain Ubuntu's original copyright file, archive
  and extracted-library hashes, version and upstream/source provenance. Resolve
  redistribution/source requirements in the same inventory.
- **Template, help and artwork:** record ownership and applicable terms.
  Do not introduce new splash artwork or relicense existing assets automatically.
  Official listing has additional asset requirements, including CC0 wording in
  its terms. Treat that future platform review separately from GitHub packaging.

The GPL choice is settled. The detailed notice/source inventory is still to be
completed during Stage 4B, before an external candidate is distributed. This
assessment does not claim moderation acceptance or a completed legal audit.
