# Stage 3H — assessed Linux Mint result

The supplied report passes **61 assertions** across setup, template preparation,
background lifecycle, visible lifecycle, deferred activation, the revised chooser
and removal. Its manifest matches the retained Linux package. The assertion sets
match the corresponding passing Windows checks. Normal preferences, 84 checked
dependency metadata files and earlier bundles were unchanged.

The [original report](evidence/linux/LINUX_STAGE3H_INSTALLED_REPORT.txt),
[assessment receipt](evidence/linux/assessment.json) and
[assessment script](../../../tools/assess_stage3h_result.py) retain the evidence.
The report was read as data. None of its contents were treated as new instructions.

The [chooser screenshot](evidence/linux/chooser.png) visibly fits the requested
sentence and has no “This creates…” line. The
[installed viewer](evidence/linux/installed-viewer.png) shows the expected FITS
panels, controls and navigation. Shader compilation is still visible. This empty
viewer does not establish data rendering, GPU coverage or animation behaviour.

Stage 3H's native installed-registration and file-load experiment is accepted
as passing. It still supplies scientific dependencies through test preparation.
Qt remains experimental with no pin changes. The next bounded step is
[Stage 3I installed startup and project reopening](../stage3i/README.md).
