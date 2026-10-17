## benchmark: 3D

| Method | Volumes | Cached ready, s | Construction / upload / first views, s | Orbit FPS | Orbit p95, ms | Live range, ms | Palette edit, ms | First / warm playback FPS |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | --- |
| Separate stacks | 1 | 2.38 | 0.43 / 0.26 / 1.69 | 100.6 | 19.7 | 10.1 | 220 | — |
| Interleaved planes | 1 | 2.22 | 0.35 / 0.24 / 1.62 | 102.7 | 19.7 | 9.9 | 216 | — |
| Shared planes | 1 | 2.39 | 0.42 / 0.24 / 1.73 | 99.0 | 21.2 | 10.4 | 241 | — |
| Separate stacks | 2 | 4.64 | 0.82 / 0.46 / 3.35 | 86.4 | 32.2 | 10.1 | 229 | — |
| Interleaved planes | 2 | 4.52 | 0.82 / 0.44 / 3.25 | 83.3 | 32.1 | 10.4 | 227 | — |
| Shared planes | 2 | 4.20 | 0.73 / 0.44 / 3.03 | 102.0 | 23.3 | 9.4 | 481 | — |
| Separate stacks | 4 | 9.46 | 2.38 / 0.96 / 6.12 | 62.5 | 57.5 | 12.1 | 241 | — |
| Interleaved planes | 4 | 9.70 | 2.49 / 0.95 / 6.26 | 56.9 | 60.3 | 13.7 | 256 | — |
| Shared planes | 4 | 8.06 | 1.54 / 0.99 / 5.52 | 84.1 | 32.9 | 10.0 | 880 | — |
| Separate stacks | 8 | 22.76 | 8.78 / 2.07 / 11.91 | 39.5 | 108.9 | 16.0 | 267 | — |
| Interleaved planes | 8 | 22.65 | 8.57 / 1.98 / 12.10 | 35.3 | 114.4 | 20.3 | 281 | — |
| Shared planes | 8 | Failed | Sampler limit 34/32 | Excluded | — | — | — | — |

## benchmark: 2D

| Method | Volumes | Cached ready, s | Construction / upload / first views, s | Orbit FPS | Orbit p95, ms | Live range, ms | Palette edit, ms | First / warm playback FPS |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | --- |
| Separate stacks | 1 | 0.37 | 0.05 / 0.00 / 0.31 | 133.2 | 9.0 | 8.5 | 12 | 80.1 / 89.9 |
| Interleaved planes | 1 | 0.39 | 0.06 / 0.00 / 0.33 | 135.6 | 8.8 | 8.3 | 12 | 82.9 / 91.1 |
| Shared planes | 1 | 0.38 | 0.06 / 0.00 / 0.32 | 132.8 | 9.2 | 8.4 | 12 | 80.3 / 90.4 |
| Separate stacks | 2 | 0.46 | 0.11 / 0.01 / 0.34 | 137.2 | 9.1 | 8.5 | 12 | 58.0 / 67.2 |
| Interleaved planes | 2 | 0.43 | 0.10 / 0.00 / 0.33 | 145.5 | 8.2 | 7.9 | 12 | 61.0 / 68.5 |
| Shared planes | 2 | 0.43 | 0.11 / 0.00 / 0.32 | 146.4 | 8.0 | 8.0 | 15 | 63.5 / 68.1 |
| Separate stacks | 4 | 0.59 | 0.21 / 0.01 / 0.36 | 138.4 | 9.9 | 7.9 | 12 | 40.5 / 46.1 |
| Interleaved planes | 4 | 0.58 | 0.20 / 0.01 / 0.37 | 144.5 | 8.3 | 8.0 | 12 | 42.1 / 47.1 |
| Shared planes | 4 | 0.63 | 0.22 / 0.01 / 0.40 | 146.6 | 8.3 | 7.8 | 18 | 44.3 / 50.9 |
| Separate stacks | 8 | 0.88 | 0.41 / 0.02 / 0.44 | 133.4 | 11.3 | 8.1 | 14 | 24.1 / 27.5 |
| Interleaved planes | 8 | 0.83 | 0.40 / 0.02 / 0.41 | 137.7 | 9.7 | 8.1 | 13 | 24.9 / 27.8 |
| Shared planes | 8 | Failed | Sampler limit 34/32 | Excluded | — | — | — | — |

## m33-benchmark: 3D

| Method | Volumes | Cached ready, s | Construction / upload / first views, s | Orbit FPS | Orbit p95, ms | Live range, ms | Palette edit, ms | First / warm playback FPS |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | --- |
| Separate stacks | 2 | 4.69 | 0.89 / 0.50 / 3.31 | 86.7 | 32.3 | 10.0 | 314 | — |
| Interleaved planes | 2 | 4.49 | 0.83 / 0.47 / 3.19 | 84.4 | 31.7 | 10.2 | 306 | — |
| Shared planes | 2 | 4.21 | 0.74 / 0.46 / 3.00 | 101.9 | 23.2 | 9.2 | 481 | — |

## m33-benchmark: 2D

| Method | Volumes | Cached ready, s | Construction / upload / first views, s | Orbit FPS | Orbit p95, ms | Live range, ms | Palette edit, ms | First / warm playback FPS |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | --- |
| Separate stacks | 2 | 0.44 | 0.10 / 0.01 / 0.33 | 146.5 | 8.1 | 7.6 | 12 | 60.4 / 64.7 |
| Interleaved planes | 2 | 0.44 | 0.10 / 0.01 / 0.34 | 143.3 | 8.3 | 8.0 | 13 | 61.2 / 67.6 |
| Shared planes | 2 | 0.43 | 0.11 / 0.01 / 0.31 | 147.7 | 8.2 | 8.1 | 15 | 63.6 / 71.5 |
