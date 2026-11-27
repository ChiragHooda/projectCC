# Prompt for GitHub Copilot — build a single-page HTML discussion deck

Paste this into GHCP Chat (or Copilot Edits) in your project, pointing it
at `explanation.md`, `merge_dev_yml.py`, and `azure-pipelines.yml` as
context/attachments.

---

PROMPT START

I need a single, self-contained HTML page (one file: inline CSS and JS,
no external dependencies, no build step) that I will present on my own
laptop screen during a live stakeholder meeting tomorrow to explain an
engineering solution. Audience is mixed: some are deeply technical
(engineers, tech leads), some are not (program/delivery stakeholders).
It needs to work as both a scrollable narrative document and something
I can jump around in live if someone asks a question out of order.

Source material (use these as ground truth for content — don't invent
numbers, step names, or behavior not described in them): `explanation.md`
for the narrative, `merge_dev_yml.py` and `azure-pipelines.yml` for exact
code references.

Structure the page as these sections, each a distinct scrollable block
with a sticky left-hand nav (click to jump) and a progress indicator:

1. **The problem** — one paragraph, plus a simple "before" visual
   showing multiple engineers appending to the same file region and
   git flagging a conflict even though the additions are independent.
2. **Why the naive fix fails** — short, with a two-column comparison:
   "pure text append" vs "key-aware merge," highlighting the edit-vs-
   new-block failure case.
3. **Architecture overview** — a diagram placeholder (see note on
   draw.io below) showing the two-file split: `merge_dev_yml.py` (pure
   logic) feeding into `azure-pipelines.yml` (orchestration), and the
   orchestration's own stages (checkout → merge+retry loop → PR).
4. **Merge algorithm walkthrough** — render the three decision branches
   (new key / identical value / conflicting value) as a small flowchart
   or decision-tree visual, plus 2-3 short real code excerpts from
   `merge_dev_yml.py` in a syntax-highlighted `<pre><code>` block (use a
   minimal inline highlighter or plain styled monospace — no CDN
   dependency).
5. **Pipeline + retry loop walkthrough** — a sequence/flow visual
   showing: push to dev/* → fetch main → merge → race-check →
   (retry up to 3x with backoff, loop back to fetch) → push to feature
   branch → raise PR (auto-complete false). Make the retry loop visually
   obvious as a loop-back arrow, not just a linear list.
6. **Trade-offs considered** — a small comparison table: this approach
   vs gitattributes union merge vs rebase-only, with a one-line verdict
   per row (taken from explanation.md section 6).
7. **Known limitations** — a short honest list (from explanation.md
   section 7), styled distinctly (e.g. a muted "caveats" callout box,
   not hidden, not alarming) so it reads as transparency, not a weakness
   being glossed over.
8. **Live Q&A appendix** — collapsible accordion items, one per
   anticipated question (e.g. "What happens if main updates again mid-
   push?", "What if two people edit the same key?", "Can this ever
   auto-merge without a human?"), collapsed by default, expandable on
   click during the meeting if someone asks.

Design requirements:
- Clean, low-distraction, presentable on a projector: large readable
  type (min 16px body), high contrast, generous whitespace, no
  animation that would be distracting mid-explanation (subtle fade-ins
  on scroll are fine, nothing looping or flashy).
- A light theme by default; a single toggle button for dark theme in
  the top-right, since I don't know the room's projector/lighting.
  Use CSS custom properties for colors so the toggle is a clean
  variable swap, not duplicated styles.
- Print-to-PDF friendly as a fallback (reasonable `@media print` rules)
  in case I need to hand out a copy afterward.
- No external fonts/CDNs/JS libraries — everything inline and working
  completely offline, since I may not have reliable wifi in the
  meeting room.

Diagrams — I have the draw.io (diagrams.net) plugin available, so:
- For sections 3 and 5 (architecture overview, pipeline/retry flow),
  do NOT try to draw the full diagram yourself in raw SVG from
  scratch. Instead, leave a clearly marked placeholder `<div
  class="diagram-placeholder" id="architecture-diagram">` (and
  similarly for the pipeline flow) sized appropriately in the layout,
  with a dashed border and a caption like "Figure 1: Architecture
  overview — replace with draw.io export".
- Immediately above or below each placeholder, include an HTML comment
  that specifies exactly what I should draw in draw.io for that figure:
  the shapes, labels, and arrows needed, in enough detail that I can
  build it in a few minutes (e.g. "Box A: merge_dev_yml.py (labeled
  'pure logic, no git/ADO knowledge') → arrow labeled 'invoked by' →
  Box B: azure-pipelines.yml stages as a horizontal swimlane: Checkout
  → Fetch + Merge (loop icon, '×3 retries') → Push to feature branch →
  Raise PR (dashed box labeled 'human review from here')").
- Make the placeholder `<img>`-ready: once I export a PNG/SVG from
  draw.io, I should be able to just set its `src` in one spot (give it
  a clear filename convention like `figures/architecture-diagram.svg`
  and `figures/pipeline-flow.svg`) and have it drop into place with
  correct sizing, instead of restructuring the layout.

Keep all code excerpts faithful to the actual files — do not
paraphrase function names or behavior. Keep prose concise; this is a
visual aid for a live talk, not a document to be read silently.

PROMPT END
