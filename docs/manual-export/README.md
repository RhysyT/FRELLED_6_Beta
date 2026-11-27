# Batch HTML manual export — updated 27 November 2026

The exporter produces a separate HTML manual using Rhys's approved
`FRELLED 6/docs/manual/frelled-manual.css` stylesheet. Markdown files, the
stylesheet and source assets are opened for reading only. Existing Zettlr
profiles and source-directory HTML files are left alone. The current export is
`FRELLED 6/docs/HTML_manual/index.html`.

## Running the exporter

On Windows, double-click the repository's [`Export_Manual.cmd`](../../Export_Manual.cmd).
The console reports the generated entry page and pauses so the result can be
read. Every default run updates `FRELLED 6/docs/HTML_manual/` in place. Existing
generated HTML is overwritten, and files listed by the preceding export that are
no longer generated are removed. Unlisted files are retained. The generated folder
is ignored by Git.

For an explicitly chosen output folder, the command can instead be run
from the repository root:

```powershell
.\Export_Manual.cmd --output "C:\FRELLED exports\Manual-001"
```

The chosen folder may already contain an export. Within the application tree,
only `docs/HTML_manual` is allowed. Source folders and ancestor folders are
refused. Stale-file removal checks that every recorded path stays inside the
selected output folder. No unrelated earlier export folders are cleaned up.

The launcher uses the adjacent development Blender's Python, the Python beside
`FRELLED_BLENDER`, or Python on PATH. Blender itself is not started. The actual
exporter is [`tools/export_manual.py`](../../tools/export_manual.py), which uses
Python's standard library and Pandoc. No additional Python packages are needed.

Pandoc discovery accepts `--pandoc` or `FRELLED_PANDOC`, then checks common
Zettlr locations before PATH. On this machine it finds Zettlr's bundled
`resources/pandoc.exe`, matching the successful single-file export. The portable
[`manual_html.yaml`](../../tools/manual_html.yaml) uses the corresponding HTML
settings, with the current manual CSS supplied for every page. The exporter does
not depend on a machine-specific Zettlr profile path.

On Linux the same Python script can be run with Python 3.9 or newer and Pandoc.
The known Blender executable is
`/home/rhys/Programs/blender-5.2.1-linux-x64/blender`; its bundled Python can also
be used without launching Blender. Native Linux execution of this exporter has
not been checked here.

## Contents and link handling

All `.md` files beneath `docs/guides/`, `docs/help/` and `docs/manual/` are included,
whether linked or not. Markdown outside those three folders is excluded, including
internal reports directly under `docs/`. Links to excluded internal documents are
reported as warnings. Referenced example scripts outside `docs/` remain available
as downloads.

Pandoc parses the Markdown into a document tree. The exporter changes link
targets in that tree, then asks Pandoc to render HTML. Consequently, links in
tables, reference-style links, inline formatting and raw HTML anchors can be
handled without changing `.md` strings in code examples. Local queries,
fragments and encoded spaces are retained. External web links stay unchanged.

The output mirrors the documentation folders:

```text
index.html                 Opens manual/index.html
manual/                    Manual HTML pages
help/                      Help HTML pages
guides/                    All longer guides
_downloads/examples/       Referenced example scripts
_meta/.frelled-html-export.json  Local export report and file inventory
```

Images and CSS are embedded in the HTML. Ordinary links to example scripts copy
those exact files into `_downloads/` and point to the copies. Those examples
retain their normal FRELLED installation requirements. Nothing outside the
application is copied automatically. The local report is not included in its
own `files` inventory, allowing a future release builder to select the actual
manual files without shipping local executable-path diagnostics. The release
builder and delivery checker accept both this nested report and older root-level
reports. Only `index.html` is a file at the top level of a generated manual.

## Current validation — 27 November

The updated checker passed [22 real-Pandoc integration checks](checks-2026-11-27.json).
These cover all three source folders, unlinked guides, internal-document exclusion,
overwriting, stale-file pruning, retained unlisted files, source-folder/traversal
refusal, repeated source-adjacent export, link/anchor rewriting, embedded resources,
source preservation and new/legacy release-input reports. The older checks below
retain their historical scope and counts.

The Windows launcher regenerated the actual manual in its default location:
**54 content pages, 258 checked HTML references, two copied example scripts,
86 unchanged audited source files and zero warnings**.
[Current export report](export-2026-11-27.json). Only `index.html` is a top-level
file. Release-input selection accepts all **57** deliverable files and omits the
diagnostic report. No release package was built.

The first pass identified links still using the animation endpoint reference's
old root-level location. Two links in `guides/ANIMATION_DISPLAY_FILES.md` now point
to `manual/ANIMATION_ENDPOINT_PARAMETERS.md`; that reference's two example-script
links now use its new directory depth. The manual copy supplied by Rhys is included
in this source checkpoint. Other ongoing manual/source edits are left alone.

Headless Chrome, using an isolated profile under `Beta Release Testing/OS1/mb/`,
opened the root entry and rendered the manual index with its embedded logo and
stylesheet. The [screenshot](index-2026-11-27.png) was inspected. Test artifacts
are under `Beta Release Testing/OS1/man1/` and `mb/`; no normal browser preferences
were used. No Blender run, extension rebuild, push or source-prose review was
performed. The source Markdown remains authoritative; exported HTML is generated.

## Earlier checks and retained result — 23 November

The focused [checker](../../tools/check_manual_export.py) passed **12 integration
checks** using the actual bundled Pandoc. These cover recursive guide discovery,
unlinked help pages, spaces/query strings/fragments, external links, literal code
examples, raw HTML anchors, lists immediately after paragraphs, CSS/image embedding, downloadable scripts, source
hash preservation, local target/anchor validation and refusal to overwrite output
or write inside the source tree. [Results](checks.json).

The real Windows launcher then exported **53 content pages**, changed **78 local
Markdown links**, checked **231 HTML references**, copied **two example scripts**
and verified that all **153 source files** were byte-identical afterwards.
The stylesheet is embedded in every content page. There are no remote image,
stylesheet or script dependencies in this generated manual. [Export report](export.json).

The retained development preview is at `../Beta Release Testing/B6/h5/site/index.html`, outside
Git, and occupies about **5.8 MiB**. An earlier export and the small fixture-check
area remain under `B6/h1/`; intermediate previews and headless browser profiles
remain under `B6/h2/`, `B6/h3/` and `B6/h4/`. The longest planned documentation output path was
115 characters. No Blender run, screen capture, package build, source-document
review or modification, push or cleanup was performed for this task.

The initial export reported one malformed Blender website link. Rhys corrected
that source link himself. The current export has **zero warnings**, and all
local manual/help/guide page links resolve.

## Heading and list follow-up

- `tools/manual_html.yaml` now selects
  `markdown+lists_without_preceding_blankline`. Lists directly after prose are
  parsed as lists, matching the accepted Zettlr preview without inserting blank
  lines into the source Markdown. The same reader option was applied to the
  user's complete Zettlr "FRELLED HTML" profile, with a backup retained. A
  Zettlr restart loads the updated profile if it is already cached.
- `frelled-manual.css` reduces heading bottom margins to `0.25rem` and resets the
  immediately following element's top margin. That rule comes after the list
  rules so both paragraphs and lists retain the intended small gap.
- [Headless Chrome measurements](layout.json) confirm **4-pixel** gaps beneath
  the tested headings (previously 18 pixels before paragraphs and about 9.6
  before the list). "System requirements" has one list item, "Installation"
  has three, and "FITS Display tab" retains eight. The headless checks used
  separate disposable profiles and did not capture the user's screen.

The regenerated 53-page export again verified all 153 source files unchanged
during export. Only the requested stylesheet and reader settings were edited
before conversion. The Markdown files were not edited.

## Image flow follow-up

`frelled-manual.css` now gives images `display: block`. Pandoc can retain an
image and its surrounding text in one paragraph when the Markdown has no blank
lines around the image. The new display rule makes the image occupy its own
line, matching the intended walkthrough layout without modifying that Markdown.
The shared stylesheet applies to both batch and Zettlr single-file exports.

[Headless browser measurements](image-layout.json) checked all **12 images**
across the Figures walkthrough (seven), visual source finding (three) and index
(two). Previously, seven images shared a line with preceding or following text.
After the change, all twelve loaded successfully and had surrounding text above
or below their bounds, with none sharing a line. The Figures walkthrough's
off-screen render was also visually inspected. No capture of the user's screen
was used. The fresh 53-page export has zero link warnings and again verified
all 153 source files unchanged during conversion.

## Accepted export and release delivery

This section records beta.4 delivery. The 27 November export above is the current
preview for the next requested build; the already-built beta.4 artifacts remain
unchanged.

Rhys has accepted the HTML for the initial limited beta. After correcting the
Blender URL and Windows-install Markdown himself, he ran `Export_Manual.cmd` and
confirmed the result. His accepted output is `site/index.html` beneath
`../User Stuff/Testing/Jobs/manual-html/d0e27bc6b4c148dd89362aeb44605b3e/`.
Its completion report records 53 pages, 78 Markdown links converted, 231 HTML
references checked, 153 unchanged source files and zero warnings. This replaces
the B6 previews as the copy to use for release preparation, unless regenerated
from the same or later approved sources.

The [beta.4 delivery](../phase6-installation/beta4/README.md) now includes this
exact export under `HTML_Manual/` in both platform setup folders, inner extensions
and the developer bundle. Local export diagnostics are excluded. The accepted
manual Markdown, images and technical-page edits entered the local source
checkpoint unchanged. The initial tooling checkpoint had left those files
unstaged. Rhys's backup Markdown remains outside the release checkpoint.
