# HTML-to-PDF Export

Convert rich, dark-themed HTML reports into multi-page PDFs suitable for sharing on Slack — with clickable links, proper dark backgrounds, and one page per natural section.

## Quick Start

```bash
# First-time setup (install Puppeteer + pdf-lib)
cd pdf-export && npm install && cd ..

# Convert an HTML file
node pdf-export/html-to-pdf.mjs pdf-export/reports/pain-points-report.html

# Or specify a custom output path
node pdf-export/html-to-pdf.mjs input.html output.pdf
```

## What It Does

1. Opens the HTML file in headless Chromium via Puppeteer
2. Injects CSS page breaks at natural section boundaries (hero, TOC, each theme card, each researcher card, etc.)
3. Fixes `background-clip: text` elements that garble in Chrome's PDF renderer — replaces them with solid turquoise (`#06b6d4`)
4. Fixes `min-height: 100vh` on the hero so it doesn't expand to fill an oversized page
5. Generates a single PDF with Chrome's native renderer (preserving all links)
6. Trims each page to fit its section's content height using pdf-lib

The result is a multi-page PDF where each page is dynamically sized to its content, all external links work, and internal anchor links (e.g., TOC entries) jump to the correct pages.

## Why Not Just Print-to-PDF from the Browser?

Browser print-to-PDF has three problems with dark-themed, single-page-scroll reports:

1. **Strips dark mode** — print stylesheets default to white backgrounds and remove `background-color` unless you check "Background graphics" (and even then, results vary)
2. **Breaks across fixed page sizes** — content gets split mid-section at arbitrary A4/Letter boundaries
3. **Garbles gradient text** — CSS `background-clip: text` (used for colorful headings/numbers) renders as solid colored blocks in many browsers' print paths

## Lessons Learned

- **`background-clip: text` is unreliable in PDF rendering.** Chrome's print/PDF path often renders these elements as opaque colored rectangles instead of clipped gradient text. The fix is to detect all such elements at runtime via `getComputedStyle` and replace with solid colors.
- **`100vh` expands to the PDF page height, not the viewport.** If you set a tall page to accommodate large sections, any `min-height: 100vh` element will fill the entire page. Override it to `0` before rendering.
- **Separate page loads break internal links.** Rendering each section in its own Puppeteer page load produces clean per-section PDFs, but `<a href="#t1">` links become dead because the anchor targets don't exist in the same PDF document. The fix is a single page load with CSS `page-break-before` injected at section boundaries — Chrome then generates cross-page anchor links correctly.
- **`page.pdf()` only supports a single page size**, so all pages come out the same height. To get dynamically-sized pages, generate with a tall-enough page height, then post-process with pdf-lib to crop each page's MediaBox/CropBox to the measured content height.
- **Negative margins are rejected** by Chrome's PDF protocol. You cannot use `margin-top: -Npx` to shift content upward. Use page breaks + post-processing instead.

## Section Map

The script splits the report into 23 pages:

| Pages | Content |
|-------|---------|
| 1 | Hero |
| 2 | Table of Contents |
| 3 | Part 1 intro + stats |
| 4-14 | Themes 1-11 (one per page) |
| 15 | Part 2 intro + stats |
| 16-21 | Researcher cards (one per page) |
| 22 | Blind Spots (Part 3) |
| 23 | Footer |

To change the section boundaries, edit the `SECTIONS` array in `pdf-export/html-to-pdf.mjs`.

## Dependencies

- [Puppeteer](https://purl.org/nickg/puppeteer) — headless Chromium for faithful rendering
- [pdf-lib](https://github.com/Hopding/pdf-lib) — PDF post-processing (page trimming and merging)

Both are installed locally in `pdf-export/node_modules/` and gitignored.
