import puppeteer from "puppeteer";
import { PDFDocument } from "pdf-lib";
import { resolve } from "path";
import { writeFile } from "fs/promises";

const input = resolve(process.argv[2] || "pain-points-report.html");
const output = process.argv[3] || input.replace(/\.html$/, ".pdf");
const PAGE_WIDTH = 1280;
const PAD = 48;

// Section groups: each group = one PDF page.
// First selector in each group is where the page break goes.
// All selectors in a group contribute to that page's measured height.
const SECTIONS = [
  { label: "Hero",           sels: ["section.hero"] },
  { label: "TOC",            sels: ["section.toc-section"] },
  { label: "Part 1 Intro",  sels: ["@divider:0", "@stat-row:0"] },
  { label: "Theme 1",       sels: ["#t1"] },
  { label: "Theme 2",       sels: ["#t2"] },
  { label: "Theme 3",       sels: ["#t3"] },
  { label: "Theme 4",       sels: ["#t4"] },
  { label: "Theme 5",       sels: ["#t5"] },
  { label: "Theme 6",       sels: ["#t6"] },
  { label: "Theme 7",       sels: ["#t7"] },
  { label: "Theme 8",       sels: ["#t8"] },
  { label: "Theme 9",       sels: ["#t9"] },
  { label: "Theme 10",      sels: ["#t10"] },
  { label: "Theme 11",      sels: ["#t11"] },
  { label: "Part 2 Intro",  sels: ["@divider:1", "@stat-row:1"] },
  { label: "Saul",          sels: ["#r-saul"] },
  { label: "Alex",          sels: ["#r-alex"] },
  { label: "Phong",         sels: ["#r-phong"] },
  { label: "David",         sels: ["#r-david"] },
  { label: "Ashmal",        sels: ["#r-ashmal"] },
  { label: "Trung",         sels: ["#r-trung"] },
  { label: "Blind Spots",   sels: ["@divider:2", "#gaps", ".gap-list", "#extras", "@additional-items", "#verify", ".verify-list"] },
  { label: "Footer",        sels: [".footer"] },
];

const browser = await puppeteer.launch();
const page = await browser.newPage();
await page.setViewport({ width: PAGE_WIDTH, height: 800 });
await page.goto(`file://${input}`, { waitUntil: "networkidle0" });

// Step 1: Measure section heights and inject page breaks + print fixes.
// We use page.evaluate to do everything in the browser context, using
// querySelectorAll with index-based lookups for non-unique elements.
const sectionHeights = await page.evaluate((sections, PAD) => {
  const dividers = [...document.querySelectorAll(".container > .section-divider")];
  const statRows = [...document.querySelectorAll(".container > .stat-row")];
  const additionalItems = [...document.querySelectorAll(".container > .additional-item")];

  // Resolve our custom "@" selectors into real elements
  function resolveSelector(sel) {
    if (sel.startsWith("@divider:")) return [dividers[+sel.split(":")[1]]];
    if (sel.startsWith("@stat-row:")) return [statRows[+sel.split(":")[1]]];
    if (sel === "@additional-items") return additionalItems;
    return [...document.querySelectorAll(sel)];
  }

  // Measure each section and inject page-break on its first element
  const heights = [];
  for (let i = 0; i < sections.length; i++) {
    const els = sections[i].sels.flatMap(s => resolveSelector(s)).filter(Boolean);
    if (els.length === 0) { heights.push(0); continue; }

    // Page break before first element (skip section 0 = hero)
    if (i > 0) {
      els[0].style.pageBreakBefore = "always";
    }

    // Measure bounding box
    let top = Infinity, bottom = -Infinity;
    for (const el of els) {
      const r = el.getBoundingClientRect();
      if (r.top < top) top = r.top;
      if (r.bottom > bottom) bottom = r.bottom;
    }
    heights.push(bottom - top);
  }

  // --- Print fixes ---

  // Fix hero expanding to 100vh of (very tall) page
  document.querySelector(".hero").style.minHeight = "0";

  // Fix background-clip: text garbling in Chrome print.
  // Scan ALL elements — any using background-clip: text gets replaced
  // with a solid turquoise (#06b6d4) to match the working Theme 2 style.
  const TURQUOISE = "#06b6d4";
  for (const el of document.querySelectorAll("*")) {
    const cs = getComputedStyle(el);
    if (cs.webkitBackgroundClip === "text" || cs.backgroundClip === "text") {
      el.style.webkitBackgroundClip = "initial";
      el.style.backgroundClip = "initial";
      el.style.webkitTextFillColor = "initial";
      el.style.background = "none";
      el.style.color = TURQUOISE;
    }
  }

  // Prevent Chrome from splitting any section across pages
  const noSplit = document.querySelectorAll(
    ".theme-card, .researcher-card, .toc, .section-divider, .stat-row, .footer, .gap-list, .verify-list"
  );
  for (const el of noSplit) {
    el.style.pageBreakInside = "avoid";
  }

  return heights;
}, SECTIONS, PAD);

// Step 2: Generate PDF with a page tall enough for the largest section
const maxHeight = Math.max(...sectionHeights);
const pageHeight = maxHeight + PAD * 2 + 100; // generous safety margin

console.log("Section heights:", sectionHeights.map(h => Math.round(h)));
console.log(`Page size: ${PAGE_WIDTH} x ${Math.round(pageHeight)}px\n`);

const pdfBytes = await page.pdf({
  width: `${PAGE_WIDTH}px`,
  height: `${pageHeight}px`,
  printBackground: true,
  preferCSSPageSize: false,
  margin: { top: `${PAD}px`, right: "0px", bottom: `${PAD}px`, left: "0px" },
});

await browser.close();

// Step 3: Trim each page to its section's actual content height
console.log("Trimming pages...");
const doc = await PDFDocument.load(pdfBytes);
const pageCount = doc.getPageCount();
console.log(`Chrome generated ${pageCount} pages (expected ${SECTIONS.length})\n`);

for (let i = 0; i < pageCount && i < sectionHeights.length; i++) {
  const pg = doc.getPage(i);
  const { width, height } = pg.getSize();
  const trimmedHeight = sectionHeights[i] + PAD * 2;

  if (trimmedHeight < height) {
    // PDF y=0 is bottom. Content starts at top. Crop away empty bottom space.
    pg.setMediaBox(0, height - trimmedHeight, width, trimmedHeight);
    pg.setCropBox(0, height - trimmedHeight, width, trimmedHeight);
    console.log(`  ${SECTIONS[i].label}: ${Math.round(height)} → ${Math.round(trimmedHeight)}px`);
  } else {
    console.log(`  ${SECTIONS[i].label}: ${Math.round(height)}px (no trim)`);
  }
}

const finalBytes = await doc.save();
await writeFile(output, finalBytes);

const sizeMB = (finalBytes.length / 1024 / 1024).toFixed(1);
console.log(`\nDone! ${output} — ${pageCount} pages, ${sizeMB} MB`);
