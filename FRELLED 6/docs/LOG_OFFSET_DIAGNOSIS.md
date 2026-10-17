# Export-dependent logarithmic display — diagnosis, 2026-09-14

Rhys accepts Auto import and Quick preview but keeps Stage 4 open. His M33 screenshots compare the same positive logarithmic live range (0.0001–100) with export ranges 0–100 and −1–100; the latter is much dimmer. Linear comparisons do not show the same issue. He requests explanation/discussion before deciding the change; any data tests are restricted to M33.

## Confirmed mathematical cause

`viewer/transfer.py::coordinates`, `log_span` and `convert`, and `shader_transfer.py::configure` retain the export-derived log offset. If the export minimum is a <= 0, k = abs(a) + 1e-10; otherwise k = 0. Ignoring encoding precision and clipping, the live logarithmic transfer is:

`T(x) = (ln(x+k) - ln(L+k)) / (ln(H+k) - ln(L+k))`

L/H are the live display limits. Although the export normalisation cancels, k remains. With positive live limits, exporting from −1 computes log(x+1), whereas exporting from zero computes approximately log(x). This alters curve shape, not just normalisation. A common additive offset cancels in a linear transfer, explaining the different linear result.

Read-only standalone mathematical check (no quantisation), live range 0.0001–100:

| Data value | Export minimum 0 | Export minimum −1 |
| --- | ---: | ---: |
| 0.001 | 0.1666666 | 0.000194908 |
| 0.01 | 0.3333333 | 0.002134408 |
| 0.1 | 0.5000000 | 0.020630501 |
| 1 | 0.6666666 | 0.150172070 |

M33 alone was read from the supplied reference FITS, without writing it. Among 2,605,690 finite voxels within 0.0001–100, the median value is 0.0007073356; the above transfer changes from 0.1416042 to 0.0001315467. Its 95th-percentile value 0.0188972563 changes from 0.3793997 to 0.00403485. These are transfer factors before global opacity, brightness/contrast and compositing, not rendered pixel measurements. No Blender render, new export, benchmark or other dataset was used.

This is the earlier retained fixed-offset limitation recorded in COLOUR_IMAGE_REUSE.md. It now conflicts with the user's explicitly clarified requirement that a display interval within the stored range should determine the display independently of export bounds. The description-only scientific references in earlier checks verified that old rule; they did not establish export-independent negative-log semantics.

## Proposed change, not implemented

Separate decoding from display: decode the cached scalar with its original export encoding/offset, then compute opacity/colour logs from their own live bounds. Positive live ranges use ordinary log(x). Recommendation for zero/negative live ranges: retain the shifted-log convention but choose its offset from the numerically lower live endpoint, not the export minimum. Reversed ranges and independent colour/opacity ranges need separate handling and validation. User confirmation of this nonpositive-range policy is the next step.

The major discrepancy exists without quantisation. Remaining clipping/encoded-zero masking, 16-bit precision and stable shader arithmetic must still be considered when implementing the new decoding/display split; arbitrary extreme dynamic ranges cannot be promised identical. No rendering/source code was changed in this diagnosis.
