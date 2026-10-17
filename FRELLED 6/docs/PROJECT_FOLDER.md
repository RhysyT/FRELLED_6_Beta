# Project folders — 2026-10-14

## Behaviour

The Files panel in FITS Analysis has a saved Project folder setting and a
"Define folder" button on the same row. Its dialog offers "Choose / create folder"
and "Use FITS file location". The latter uses the
Analysis FITS parent directory, falling back to an existing Display FITS when
necessary. The native directory browser can select an existing folder or create
a new one. Selecting a project creates README.txt, without copying FITS files.

Viewing FITS files and creating/manipulating ordinary regions do not require
a project. The first operation that writes project outputs asks for a folder if
none is selected or the selected folder is unavailable. Cancelling stops that
operation before its calculation or file writes. Choosing either route resumes
the original operation in its original view, with its original region selection.
The FITS-location route requires one click. Folder browsing resumes only after
the browser has closed. Scene/file changes during setup require repeating the
operation rather than running it against a different cube.

The directory is saved per scene in the .blend. Saving the viewer inside the
project gives a relative link. README.txt contains a project ID so even the
first Save As can be copied/moved with its project and find the local output
folder when the original folder still exists. Preserve that ID when editing
the README if this relocation behaviour is needed. Saving a blend elsewhere
keeps its link to the chosen project. Missing folders are not silently recreated
or replaced with installation-folder outputs.

## Outputs and README

Existing output organisation is retained beneath the selected root:

```text
My project/
    README.txt
    viewer.blend              (recommended, optional)
    Regions/
    Mbspect/
```

Regions contains default mask/catalogue exports, ASCII flux reports and regional
map/query histories. Mbspect contains the existing per-region Results and
Diagnostics directories. Standalone spectrum plots use the project root.
Explicit export destinations remain selectable. Region imports default to the
project Regions directory after setup. Mbspect renaming uses the current project
and retains its existing overwrite checks.

The generated README records the project name, UTC creation time, FRELLED and
Blender versions, folder purposes and FITS source locations. It provides a notes
area. Selecting another existing Analysis, Display or additional Display FITS
appends a dated entry immediately. Already loaded overlay sources are included
when a project is selected or its README is next updated. Repeated paths are not
duplicated. Existing README bytes, including user notes, are preserved, with
new entries appended through an atomic replacement.

Changing the project affects future outputs. It does not migrate previous
outputs or rewrite old product-path records. Changing FITS files retains the
current project. Existing project/history/output files in the installation are
preserved. Internal viewer-image, survey and catalogue caches retain their
existing infrastructure locations. This change concerns project outputs, not
cache migration or repository cleanup.

## Implementation and validation

`viewer/project_folder.py` owns persistence, README updates, native setup and
deferred operator continuation. Analysis/Display source callbacks maintain the
README. Mapping, region export, flux-text export, Mbspect and regional query
operators share the first-write guard. Region history writers resolve their
root from the supplied scene rather than a module-wide installation path.
Mbspect freezes the resolved output root in its job snapshot.

`tools/check_project_folder.py` passed 25 focused background Blender checks.
They covered no project on file selection/region creation, preventing unconfigured
background writes, new folders, source updates without overwriting notes,
deduplication, region/flux/Mbspect routing, a real Quick Mbspect worker, future
output separation, first-save persistence, relocation with the old project still
present, unavailable folders and unregister cleanup. Small regional operations
used supplied M33 data. These were output-routing checks, not new scientific
benchmarks. The one-channel Quick fixture reports undefined line widths, as
expected for that fixture.

`tools/review_project_folder.py` passed 11 native GUI checks using isolated
preferences and a workspace copy of M33. They included actual button clicks,
cancellation before output, one-click FITS-location setup, automatic calculation
resumption, native folder selection and automatic continuation into the region
export browser with the new default directory. The Files panel and setup/browser
screenshots were visually inspected. Testing caught and corrected operator
identifier conversion and popup-to-browser cancellation/lifecycle handling.

Evidence is under `work/project-folder/`. `latest-run.txt` locates the final
background run. `gui/checks.json` and the adjacent screenshots record UI checks.
The retained `gui/failure_previous_attempt.txt` is historical failed-test evidence,
not the final result. Normal-viewer confirmation by Rhys remains pending.

Help-file writing remains Rhys's task. Cleanup and Git/GitHub work remain deferred
until the help files are written.
