_Note that this document describes the display when using Eevee or the "Standard accumulation" intensity shader when using the Direct GPU renderer. The latter also allows other intensity shaders such as maximum, minimum, mean and median, but honestly those are self-explanatory._


# How opacity accumulates
The "Opacity" control sets the maximum opacity of an individual displayed FITS slice. It does not set a maximum for the entire cube. When many partly transparent slices overlap, the stack can become almost opaque even though every slice is individually quite transparent.

The reason is that **transmissions multiply**, rather than adding opacities. 

## Combining slices
Consider a slice with opacity `a`, between zero and one. It transmits the fraction `1 - a` of whatever is behind it. If another slice lies in front, only its transmitted fraction gets through as well.

For two slices:
```text
Transmission = (1 - a1) × (1 - a2)
Combined opacity = 1 - Transmission
```
Two slices with 50% opacity therefore transmit `0.5 × 0.5 = 0.25` of the background. Their combined opacity is **75%**, not 100%.

For any number of slices intersecting the same line of sight:
```text
A = 1 - product(1 - ai)
```
Here `ai` is the opacity of each contributing slice, and `A` is the combined opacity of the data stack. If all `N` slices have the same opacity `a`, this becomes:
```text
A = 1 - (1 - a)^N
```
For slices which are each 10% opaque:
| Number of overlapping slices | Combined opacity |
| ---: | ---: |
| 1 | 10% |
| 2 | 19% |
| 5 | 41% |
| 10 | 65% |
| 20 | 88% |
| 50 | 99.5% |

This also explains why adding individual opacities can be a useful approximation for a very faint stack. When the total remains small, the products of the small opacity terms contribute relatively little. The approximation becomes increasingly poor as the stack becomes opaque.

## Where each slice's opacity comes from
Each displayed pixel first passes through the chosen opacity range and its linear or logarithmic mapping. This gives a value between zero and one, which is multiplied by the "Opacity" setting. With neutral brightness/contrast, a pixel halfway through a linear opacity range and "Opacity" set to 0.1 has opacity 0.05.

"Different" allows the colour mapping to be chosen independently. "Affect transparency" determines whether brightness and contrast also modify the opacity mapping. Encoded zero is masked out in transparent FITS display. Finally, "Clip alpha" removes samples whose individual opacity falls below the cutoff. These samples do not get a chance to become visible by accumulating through a long stack.

Thus the number of slices alone is insufficient to predict the result. Their actual data values and display settings determine the `ai` values in the equation.

## Opacity is not the same as brightness
For one layer, ordinary alpha blending combines its colour `C` with a background colour `B` as:
```text
Displayed colour = a × C + (1 - a) × B
```
Colours here are considered in the renderer's working colour space, before the final display transform. With many layers, each layer contributes its own colour, attenuated by the layers in front of it. Although the combined opacity is independent of layer order, the resulting colour generally is not.

A bright foreground feature can hide emission behind it. A dark opaque feature can also hide what is behind it without appearing bright. Changing a black background to white can greatly change the appearance of the same partly transparent stack. The opaque "blackground" plane used for Print figures supplies a black backing, while leaving the data's own slice opacities separate from that backing.

## Interpreting the cube
FRELLED's FITS display uses transparent and emission shaders to show structure. It is not a radiative-transfer calculation, and its brightness should not be read as an integrated flux map. Flux measurements and moment maps use the scientific data through their own analysis operations.

Sparse sampling changes which planes are present, so it can also change how strongly opacity accumulates. Changing projection or viewing direction changes which samples overlap. A display which looks suitably transparent in one configuration may need a different "Opacity" setting in another.

The equations describe the intended alpha-compositing model. Rasterisation, filtering, finite sampling and numerical precision can introduce small differences in individual rendered pixels.

Implementation reference: the transparent/emission mixture in `viewer/geometry.py` and the equivalent precomputed alpha in `viewer/lookup_transfer.py`. See also [Eevee lookup shader details](technical-eevee-lookup.md).
