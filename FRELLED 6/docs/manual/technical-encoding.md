# Encoding precision and dynamic range

FRELLED normally displays a FITS cube by converting its slices into scalar image files. Each image pixel stores a number representing one FITS value. The shader then turns that number into colour and opacity.

There are two separate opportunities to lose precision: storing the exported image and storing its texture on the graphics card. There are also two separate mappings: the **stored encoding** chosen when exporting, and the **live display mapping** adjusted afterwards. Distinguishing these makes the controls in "Encoding and performance controls" much easier to interpret.

## From FITS values to image values

Let the exported FITS range run from `L` to `H`, and let `x` be a data value within it. Linear encoding stores the normalised value:

```text
s = (x - L) / (H - L)
```

Values at or below `L` become zero, and those at or above `H` become one. Nonfinite values also receive zero. Distinctions outside the export limits are therefore unavailable to the display, even if the original FITS file contains them. In transparent 3D display, encoded zero is invisible.

Logarithmic encoding instead stores:

```text
s = [log10(x + b) - log10(L + b)]
    / [log10(H + b) - log10(L + b)]
```

For a positive lower bound, `b = 0`. Otherwise FRELLED uses `b = abs(L) + 1e-10`, shifting the lower endpoint to a small positive value. The exported lower bound itself is not changed. Very extreme bounds can still make this calculation unrepresentable, in which case the range needs adjusting.

Logarithmic encoding allocates more levels near the lower endpoint and fewer near the upper endpoint. With positive unshifted values, the spacing is approximately uniform in fractional change rather than absolute change. Once a large shift is required, this statement applies to `x + b`, not directly to the original signed values. A logarithmic label does not guarantee that every part of a difficult signed range will be well resolved.

## File precision

| Image format | Stored numbers | Consequence |
| --- | --- | --- |
| 8-bit PNG | 256 integer levels, 0–255 | Compact, but comparatively coarse intensity steps |
| 16-bit PNG | 65,536 integer levels, 0–65,535 | The default, with much finer steps |
| 32-bit float TIFF | Single-precision floating-point values | About seven significant decimal digits for ordinary nonzero values |
| 32-bit float EXR | Single-precision floating-point values | The same numerical precision class as TIFF32, in a different file format |

All four store the normalised scalar, rather than an RGB colour rendering or an unrestricted copy of the original FITS numbers. PNG is lossless with respect to its integer pixels, but converting the FITS values into those pixels is a quantisation step.

For linear integer encoding, the separation between adjacent represented FITS values is:

```text
8-bit PNG:   step = (H - L) / 255
16-bit PNG:  step = (H - L) / 65535
```

Rounding introduces at most approximately half a step within the interval. For an exported range of 0–100, the steps are about **0.39** and **0.0015**, respectively. Two data values closer than a step may receive the same code. Moving the live sliders afterwards cannot separate values which already share one stored number.

For positive logarithmic integer encoding, the ratio between successive represented values is approximately `(H/L)^(1/M)`, where `M` is 255 or 65,535. This can preserve faint structure across a broad positive range much better than linear encoding, at the cost of coarser absolute steps for bright structure.

For example, an unshifted logarithmic export from 0.000001 to 1 spans six decades. Adjacent PNG8 codes then differ by about 5.6% in data value, while adjacent PNG16 codes differ by about 0.021%. A large range can therefore remain distinguishable without having equally fine precision everywhere in absolute units.

Floating point has variable spacing. Near normalised unity, float32 spacing is of order `1e-7`, becoming finer towards zero. This is much finer than PNG16 there, but it still has limits. A huge negative outlier can place all the interesting values very close to unity after normalisation. For example, exporting roughly −10¹² to 100 puts differences of a few units far below float32 spacing near one. Simply selecting a float format cannot rescue that range.

## Graphics-card precision

"Half precision textures" requests reduced-precision storage for the scene's FITS textures. It applies immediately and to later loads. It does not rewrite the image files.

Half-precision floating point has 11 significant binary digits, compared with float32's 24. Near unity, its spacing is roughly `0.0005–0.001`, so nearby exported values can merge even when the image file distinguished them. Half precision has finer absolute spacing at small values, but this does not amount to uniform precision across the full range.

The exact texture allocation depends on the image format and Blender's graphics backend. In the checked implementation, PNG8 remains a normalised byte texture, while the higher-precision formats use floating-point textures. EXR can occupy multiple texture channels despite storing one scalar in the file. File size, GPU memory and numerical precision are therefore related, but they are not interchangeable measurements.

Turning half precision off can recover distinctions lost only during texture upload. It cannot recover distinctions lost during export. It can also change which shader route is used: the current [lookup shader](technical-eevee-lookup.md) is reserved for eligible full-precision PNG displays.

## Stored encoding versus live controls

The "Encoding" choice governs the next manual export. The live "Log" controls govern how the stored values are mapped into the current opacity or colour range. A logarithmically encoded image can be displayed using a linear transfer, and vice versa. The shader decodes the stored representation before applying the requested live mapping.

Changing live ranges is fast because it does not re-export the images. Changing the export range, image format or stored encoding requires a new export. "Separate 2D/3D images" allows the two modes to retain different exported ranges and encodings, rather than requiring one compromise for both.

Automatic "Load data" chooses ranges and encoding according to the data. In particular, suitable near-zero-centred astronomical cubes can use a zero-to-maximum logarithmic 3D export, avoiding a large negative tail. Its near-zero decision uses a robust, Gaussian-equivalent MAD estimate. Manual loading retains explicit choices instead.

Automatic loading checks representative data intervals for complete precision collapse and can offer "Proceed" or "Cancel". This catches catastrophic cases, rather than guaranteeing that every faint feature is adequately sampled. Partial quantisation can remain without a warning.

To preserve a scientifically interesting faint interval, the most effective choices are often to narrow the export range, choose an appropriate stored encoding, and retain sufficient file and texture precision. The original FITS data remain the reference for analysis.

Implementation reference: `viewer/scalar_encoding.py`, `viewer/fits_data.py`, `viewer/transfer.py`, `viewer/shader_transfer.py` and `viewer/encoding_controls.py`.
