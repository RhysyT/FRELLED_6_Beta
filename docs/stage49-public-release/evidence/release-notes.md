# FRELLED 6.0.0-beta.20261201.2

A beta release for Windows x64 and Linux x64, developed and tested with Blender 5.2.1 LTS.

## Installation and manual

The extension ZIP for your operating system installs through Blender: "Edit" → "Preferences" → "Get Extensions" → top-right menu → "Install from Disk". Keep the ZIP intact. FRELLED activates and asks for a working folder. Blender is a separate download.

- [Windows extension](https://github.com/RhysyT/FRELLED_6_Beta/releases/download/v6.0.0-beta.20261201.2/frelled-6.0.0-beta.20261201.2-windows-x64.zip)
- [Linux extension](https://github.com/RhysyT/FRELLED_6_Beta/releases/download/v6.0.0-beta.20261201.2/frelled-6.0.0-beta.20261201.2-linux-x64.zip)
- [Online manual](https://RhysyT.github.io/FRELLED_6_Beta/)
- [Offline manual ZIP](https://github.com/RhysyT/FRELLED_6_Beta/releases/download/v6.0.0-beta.20261201.2/FRELLED-6.0.0-beta.20261201.2-manual.zip)
- [Optional M33 FITS example](https://github.com/RhysyT/FRELLED_6_Beta/releases/download/v6.0.0-beta.20261201.2/M33.fits)
- [Matching developer/source ZIP](https://github.com/RhysyT/FRELLED_6_Beta/releases/download/v6.0.0-beta.20261201.2/FRELLED-6.0.0-beta.20261201.2-developer.zip)

[Changelog](https://github.com/RhysyT/FRELLED_6_Beta/releases/download/v6.0.0-beta.20261201.2/Changelog.txt) describes the changes in each release.

Each extension includes the offline manual. Blender's "Help" menu opens that installed copy and provides "Report a FRELLED issue", linking to this repository's issues. Standard Blender Help entries remain available. M33 is a separate optional download.

## Included changes

Includes the accepted spectral and catalogue-query feedback corrections, independent spectral FITS selection, SDSS query-release selection and usable partial NED/SIMBAD results during service outages. Eevee remains the default renderer, with Direct GPU available as an option.

## Source and licences

Original FRELLED code is GPL-3.0-or-later. Dependencies retain their original terms and notices. The developer ZIP supplies the matching FRELLED source and build tools. Exact corresponding upstream sources for the bundled Qt libraries are available here:

- [Qt 6.9.3, including module and bundled third-party sources](https://download.qt.io/archive/qt/6.9/6.9.3/single/qt-everywhere-src-6.9.3.tar.xz)
- [PySide6 and shiboken6 6.9.3, including build scripts](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.9.3-src/pyside-setup-everywhere-src-6.9.3.tar.xz)

Verified copies are retained as a fallback if upstream access becomes unavailable. Component versions, source hashes and notices are included in the extension.

SHA256SUMS.txt records hashes for the six downloads above. Source checkpoint: `dd4796e0be38a430c8e385d4ade7bf21924dc6d9`.
