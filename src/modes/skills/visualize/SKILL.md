---
name: visualize
description: "Optional planning companion. Generate a static, self-contained HTML design doc (architecture, data/control flow, state, or option trade-offs) in the author's own voice and visual language — hand-drawn diagrams, semantic colour, options-as-prose. No server — opens via file://, lives in the memory-bank, versioned by git. Invoke explicitly with /visualize, or offer it during PLAN when options are complex enough that a picture beats prose."
allowed-tools: default
alwaysApply: false
---

# Skill: VISUALIZE

Turn a plan, design, or set of options into a **static HTML** design doc the user
opens in a browser. It is a *derived view*, not a source of truth — the plan
markdown in the memory-bank remains authoritative. This skill never starts a server.

The output is meant to read like the user wrote it, not like a generated document.
Two files carry that: **`templates/voice.md`** (prose) and
**`templates/snippets.md`** (markup and diagrams). Read `voice.md` before writing
any prose — it is the whole point of this skill, not an appendix.

### When to use

- **Explicit:** user runs `/visualize` (or `/modes:visualize`).
- **Offered during PLAN:** when the work involves architecture, multi-step
  data/control flow, a state machine, or 2-3 competing approaches whose trade-offs
  are clearer shown than listed, offer to generate one. Offer — don't impose. Skip
  it entirely for simple, linear work.

It augments PLAN; it does not replace the plan document or gate any transition.

### Cardinal rule: fill content, not chrome

Look, theme, layout, and behaviour live in the shared asset files. You author
**only** the content of `index.html`. Never write `<style>` blocks, never inline
CSS/JS, never regenerate or edit the assets. Keeping chrome out of `index.html` is
what makes each regeneration a clean, content-only git diff.

### Output layout

```
memory-bank/docs/
  _assets/
    v2/                 # shared chrome — identical for every doc that links it
      style.css
      app.js
      mermaid.min.js    # vendored, ~3.3MB — offline, no CDN, no network at view time
  <topic-slug>/
    index.html          # content only; links ../_assets/v2/*
```

The asset directory is **versioned** (`v2`). Older docs link an unversioned
`_assets/` (the 2.1 chrome, different class names) and must keep working, so that
directory is never touched.

### Steps

1. **Scope it.** Confirm what to visualize, pick a short `<topic-slug>`
   (kebab-case, e.g. `order-log-vshards`), pick the register (`voice.md`,
   *Registers*) and a skeleton from below. A request for a design doc gets the
   design-doc register and skeleton 5; anything else (an explanation, options,
   a write-up, a blog post) gets the working-doc register.
2. **Ensure shared assets.** Check `memory-bank/docs/_assets/v2/` — not
   `_assets/` itself, which may exist from an older version and hold a stale
   stylesheet. If `v2/` is missing, or any of its three files differs from this
   skill's `templates/assets/` (`diff -rq`), copy all three over. Never copy assets
   into the topic folder. The version must match the `index.html` links; when the
   chrome changes in a way that breaks existing docs (a class renamed or removed),
   bump to `v3/` in both places rather than overwriting `v2/`.
3. **Read `templates/voice.md`.** Then author the page: copy `templates/index.html`
   to `memory-bank/docs/<topic-slug>/index.html` and fill it in, building sections
   from `templates/snippets.md`.
4. **Open it.** Run `open memory-bank/docs/<topic-slug>/index.html` (macOS;
   `xdg-open` on Linux) and give the user the path. They review in the browser and
   respond in the terminal — there is no click-capture loop.
5. **Iterate.** On feedback, regenerate `index.html` *in place*. Assets never
   change, so the diff shows only what you changed. Write the *corrected*
   design as if it were the first draft — never narrate the correction itself
   ("I had this wrong", "I argued twice", "on reflection"). The doc has no
   memory of this conversation; see `voice.md`'s person rules.
6. **Commit.** Commit `_assets/v2/` (first time or when refreshed) and `index.html`.

---

## Skeletons

Pick one and bend it. None of these are rigid — the source documents flex freely,
drop sections they don't need, and invent one-off headings. What must survive in
every case is the opening (the **unheaded lead-in**, or the **executive summary**
in a design doc), **trade-offs**, and **consequences**.

**1. Options analysis** — the most common working-doc shape.

```
unheaded lead-in (what changed, why now, the numbers)
thesis as a question, bold tail
challenges                       ← bare lowercase cue line or a short heading
Options
  <Option name>                  ← heading repeated as the bold lead-in
    steelman → verdict → lowercase `cons` block
  <Option name>
  …
Consequences
Terminology                      ← last, contested words only
```

**2. Architecture overview** — the CyberEye shape, compressed.

```
unheaded lead-in
Scope        (and "Out of scope?" — the question mark is deliberate)
Constraints
Service view (whitebox / blackbox)
Main flows   (one sub-head per flow, each: short prose + points to note + diagram)
Deployment
Main challenges & solutions
Todo         ← a raw list of known debt is a legitimate closing section
               (not in a design doc unless asked)
```

**3. Pattern write-up** — loose, not the strict *SOA Patterns* schema.

```
unheaded lead-in, ending in a setup ("Easy, right?")
The problem   → closes on the block-indented question with the bold tail
The solution  → opens with the block-indented statement, no terminal period
Technology mapping   (real product names)
Quality attributes   (optional — include only when it frames the solution)
```

**4. Problem / anti-pattern** — good for postmortems and "why is this painful".

```
narrative lead (present tense: "Everything starts oh so well.")
Consequences      ← what it costs us today
Causes            ← including the forces that make it tempting
Refactoring       ← the way out
Known exceptions  ← when shipping it anyway was right, including by you
```

**5. Design doc** — when the user asks for a design doc. Design-doc register.

```
Executive summary     ← first, headed: problem, the design in one or two
                        sentences, what it costs, what it needs from the reader
Context and scope     (and out of scope)
Target design         ← the body: the design as it will be, not the path to it
  Architecture        (diagram + components and their responsibilities)
  Main flows          (one sub-head per flow)
  Data and interfaces (contracts, schemas, ownership)
  Failure and operations
Alternatives considered  ← each steelmanned, with the reason it lost; shorter
                           than the target design
Consequences          ← costs, risks, what it constrains later
Terminology           ← last, contested words only
```

No todo, next-steps or rollout-plan section unless the user asks for one; the
plan in the memory-bank holds the work.

### What must be present regardless of skeleton

- **Trade-offs, whenever a choice is being made.** Symmetrical, in one sentence:
  *"The downside of running on failure is a delay… the up-side is less resources."*
- **Consequences of the decision**, including its price. A document that only
  lists upside is not in this style.
- **Steelman before rejection.** Concede what's attractive about an option first.
- **No MUST/SHALL, no requirement IDs, no comparison matrices, no KPI tiles.**

Quality attributes are **optional** — a framing device when the targets are
contested or the design turns on them, not a mandatory section.

---

## Diagrams

`_assets/v2/app.js` sets Mermaid to `look: 'handDrawn'`, so **flowchart,
stateDiagram-v2, erDiagram and classDiagram render sketchy** — rough.js strokes and
hachure fills, the Excalidraw look, with no extra runtime and no network.
**`sequenceDiagram` always renders crisp**: it has its own renderer with no
hand-drawn mode. This is a Mermaid limitation, but it matches the source documents,
which pair a hand-drawn context diagram with a clean sequence diagram — so present
it as intentional, not as a shortfall.

Colour is **semantic** — `ours` / `added` / `blocked` / `store` / `external` /
`planned`, using Open Color values so hand-drawn Mermaid and pasted Excalidraw
exports match. The `classDef` block to paste is in `snippets.md`.

Diagrams are **not numbered and not labelled `Figure N`**. Refer to them as "in the
diagram below"; captions are explanatory sentences and are optional. If the user
wants the older formal register (numbered figures, a List of Figures), that's a
deliberate departure — ask before switching.

`SKETCH_TEXT` in `app.js` (default `false`) switches diagram labels to a system
handwriting face for a full-whiteboard feel. Nothing is downloaded; it degrades to
the body sans if no script face is installed.

### Notes

- **Offline & portable within the repo.** No external requests; Mermaid renders
  from the vendored runtime and the fonts are a system stack, so the `docs/` tree
  works from any checkout.
- **Stable output.** `handDrawnSeed` is fixed, so regenerating an unchanged diagram
  produces identical SVG and the git diff stays readable.
- **Versioning.** Default is git-native (regenerate in place, commit). If the user
  wants prior renders openable side-by-side, snapshot into
  `memory-bank/docs/<topic-slug>/versions/<n>/index.html` instead.
- **Token discipline.** Authoring HTML is the cost; that's why this skill is opt-in
  and why chrome is never regenerated. Scale the page to the question.
- `mermaid.min.js` is large; if the repo prefers not to commit it, add
  `memory-bank/docs/_assets/v2/mermaid.min.js` to `.gitignore` and re-copy on fresh
  checkouts.
