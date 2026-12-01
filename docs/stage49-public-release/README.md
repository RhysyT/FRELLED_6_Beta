# Public beta release preparation — 1 December 2026

Rhys accepts Linux direct installation and requests a tagged GitHub release after
resolving manual hosting, download links, optional M33 delivery and Blender Help
integration. The candidate version is **6.0.0-beta.20261201.2**.

The repository README provides versioned Windows/Linux extension links, the online
manual, optional M33 download, matching developer ZIP, standalone manual ZIP and
exact upstream Qt and PySide/shiboken 6.9.3 source links. Verified third-party
archives remain cached as a fallback under the existing source-delivery policy.
The full source companion ZIP is still built but is not a required new public
upload for each FRELLED version.

Both extensions include the same exported HTML manual. The extension's addition
to Blender's Help menu opens that installed copy, falling back to the public manual
URL when no local copy exists. Its separate "Report a FRELLED issue" entry links
to this repository's issues. Standard Blender Help entries remain available.

M33 is a separate release asset. Absolute versioned links from the manual work
online and offline, with a connection needed only to download the FITS file. A
relative FITS link beneath the manual source would cause the exporter to copy it
into the offline extension, so the existing FITS fixture is retained outside Git.

Rhys's new installation guide and screenshots are included. Old Windows/Linux
guides now point to it, and the macOS page states that no extension is available
in this beta. Rhys accepts this temporary treatment and will archive those pages
himself for a future release. One malformed link to the Main data controls panel
in the performance guide was corrected while preparing the export.

`tools/prepare_public_release.py` prepares the selected public assets, a checksum
list, release notes and a static manual tree. It does not publish. The maintained
builder constructs and validates both extensions from a recorded Git checkpoint,
using existing verified dependency caches. Tests and final publication results
will be recorded here after they complete.

The maintained `../User Stuff/Notes/Changelog.txt` is an explicit build input.
It is copied verbatim into both extensions, the developer bundle and a separate
public `Changelog.txt` download linked from the README and release notes. The
original remains authoritative and is not edited by packaging.
