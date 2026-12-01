# FRELLED 6

Explore and analyse astronomical FITS cubes in Blender, with interactive volume display, regions, maps, catalogues and spectra.

This is a beta release for **Windows x64 and Linux x64**, developed and tested with **Blender 5.2.1 LTS**. Blender is a separate download.

## Downloads and manual

- [Read the manual online](https://RhysyT.github.io/FRELLED_6_Beta/)
- [Windows extension ZIP](https://github.com/RhysyT/FRELLED_6_Beta/releases/download/v6.0.0-beta.20261201.2/frelled-6.0.0-beta.20261201.2-windows-x64.zip)
- [Linux extension ZIP](https://github.com/RhysyT/FRELLED_6_Beta/releases/download/v6.0.0-beta.20261201.2/frelled-6.0.0-beta.20261201.2-linux-x64.zip)
- [Optional M33 example FITS cube](https://github.com/RhysyT/FRELLED_6_Beta/releases/download/v6.0.0-beta.20261201.2/M33.fits)
- [Developer ZIP](https://github.com/RhysyT/FRELLED_6_Beta/releases/download/v6.0.0-beta.20261201.2/FRELLED-6.0.0-beta.20261201.2-developer.zip)
- [Offline manual ZIP](https://github.com/RhysyT/FRELLED_6_Beta/releases/download/v6.0.0-beta.20261201.2/FRELLED-6.0.0-beta.20261201.2-manual.zip)
- [Changelog](https://github.com/RhysyT/FRELLED_6_Beta/releases/download/v6.0.0-beta.20261201.2/Changelog.txt)
- [Release notes and checksums](https://github.com/RhysyT/FRELLED_6_Beta/releases/tag/v6.0.0-beta.20261201.2)

## Installation

1. Download and unpack [Blender 5.2.1](https://download.blender.org/release/Blender5.2/) for your operating system.
2. Download the matching FRELLED extension ZIP. **Keep this ZIP intact.**
3. In Blender, open "Edit" → "Preferences" → "Get Extensions". The top-right menu's "Install from Disk" accepts the FRELLED ZIP.
4. FRELLED activates and asks for a working folder. The [illustrated installation guide](https://RhysyT.github.io/FRELLED_6_Beta/manual/install-general.html) describes setup, disabling and removal.

Blender's "Help" menu opens the installed offline FRELLED manual and provides a link to [report an issue](https://github.com/RhysyT/FRELLED_6_Beta/issues). The M33 example is an optional online download, separate from the extension.

## Source and licences

Original FRELLED 6 code is [GPL-3.0-or-later](LICENSE). Third-party components retain their own licences and notices. The developer ZIP supplies the matching FRELLED source and build tools. Corresponding upstream sources for the bundled Qt libraries are available here:

- [Qt 6.9.3 source](https://download.qt.io/archive/qt/6.9/6.9.3/single/qt-everywhere-src-6.9.3.tar.xz)
- [PySide6 and shiboken6 6.9.3 source](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.9.3-src/pyside-setup-everywhere-src-6.9.3.tar.xz)

The extension includes component notices, source links and recorded hashes. [Licensing and source availability](LICENSING.md).

For development, [the current handoff](docs/CURRENT.md), [Blender workflow](docs/BLENDER_WORKFLOW.md) and [evidence index](docs/EVIDENCE_INDEX.md) describe the maintained checkout. The default development branch is `phase3-project-assets`; `main` retains the historical Phase 2 version.
