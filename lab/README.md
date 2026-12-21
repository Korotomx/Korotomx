# Creative visualization lab

Five self-written SVG concepts generated with **GPT-6.3-astra (Codex)**, all driven by the real numbers in [`data.json`](data.json) and animated with CSS/SMIL only (no JS, no external services). Pick the ones to keep — the rest can be pruned.

| # | Concept | Preview | SVG | What it adds |
|---|---|---|---|---|
| 1 | **STD Knowledge Constellation** | ![constellation](constellation/preview.png) | [constellation.svg](constellation/constellation.svg) | A star-map of the private notebook: 8 subject systems sized by note count, orbiting rings, glowing links and twinkling stars. Much more personal than a bar chart. |
| 2 | **Contribution Terrain** | ![contribution](contribution/preview.png) | [contribution.svg](contribution/contribution.svg) | Last 30 days of contributions as a luminous ridgeline terrain with a scan beam, animated growth and a "today" pulse — a more distinctive alternative to the generic snake. |
| 3 | **Learning in Motion** | ![algorithm](algorithm/preview.png) | [algorithm.svg](algorithm/algorithm.svg) | A miniature Sobel edge-detection pipeline: pixel input → 3×3 filter → gradient magnitude, with scanning beam and edge highlights. Fits computer vision + GPU identity best. |
| 4 | **Mission Rail 2026** | ![timeline](timeline/preview.png) | [timeline.svg](timeline/timeline.svg) | A glowing timeline of 2026 milestones (FoundHidden → 6.S191 → CUDA/TensorRT → Backward → Cloudcampus Helper + RL lab → STD notebook), with a pulse travelling along the rail. |
| 5 | **NOW / world.sh** | ![terminal](terminal/preview.png) | [terminal.svg](terminal/terminal.svg) | A terminal HUD with typewriter reveal, blinking cursor and pixel planet; sidebar shows notebook notes, streak and contributions. |

Suggested keepers: **#1 Constellation + #2 Contribution Terrain** as new full-width sections, and **#3 Learning in Motion** as a compact card beside the telemetry. #4 and #5 are strong alternates for a denser "bento" layout.

Source data: `data.json` (contributions from GitHub GraphQL, notebook counts from the private STD tree — aggregate only).
