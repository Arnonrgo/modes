# Snippets

Copy-paste content patterns for `index.html`. Every class comes from
`_assets/v2/style.css` — author **content only**, never a `<style>` block.
Read `voice.md` for the prose rules; this file is the visual vocabulary.

## What to reach for

| Content | Use |
|---|---|
| Architecture, flow, state, entities | Mermaid `<pre class="mermaid">` — renders hand-drawn |
| Sequences / protocols | Mermaid `sequenceDiagram` — renders crisp, by design |
| Competing approaches | **option blocks**, not a comparison table |
| Measurable quality targets | the `.qa` table |
| Measured results (runs, costs, latencies) | the `.data` table |
| Contested vocabulary | `dl.terms`, last section |
| Borrowed numbers | `blockquote.ev` + `<span class="cite">` |
| Bespoke layout Mermaid can't express | hand inline SVG in a `<figure>` |

There are exactly **two** table shapes in this style — the quality attribute
table and the measurement table (`table.data`). Do not build decision matrices
or pro/con grids; options are prose.

---

## Title block

```html
<header class="top">
  <h1 class="doctitle">Order log - VShards<span class="star">&#9733;</span></h1>
  <div class="status done"><b>Note</b> POC is done - the order log is now a running project</div>
  <div class="metastrip">
    <div><div class="k">Creator</div><div class="v">Dana Cohen</div></div>
    <div><div class="k">Created</div><div class="v">Feb 05, 2024</div></div>
    <div><div class="k">Last updated</div><div class="v">Jan 16, 2026</div></div>
  </div>
</header>
```

Status variants: default (in flight) · `.done` · `.dead` (`<b>Note</b> Replaced by v2`).
The `★` and the status banner are both optional.

## Lead-in, thesis, bridge

```html
<div class="preamble">
  <p>Context first, unheaded. We are looking at <span class="metric">500 &times; 1K writes/sec</span>
  and one size does not fit all - a store with large orders behaves nothing like a store
  with many small ones.</p>
</div>

<div class="thesis q">How do we shard the log so a hot store cannot starve its neighbours,
<b>without leaking shard identity outside the order log?</b></div>

<div class="thesis">Assign vshards dynamically and keep the mapping internal to the order log</div>

<p class="bridge">Four options, roughly in the order we considered them.</p>
```

In a design doc the opening is an `<h2>Executive summary</h2>` with plain
paragraphs instead of the `.preamble` (see `voice.md`, *Registers*).

`.thesis.q` = problem as a question, bold tail. `.thesis` = the answer, no
terminal period. `.metric` = sage highlight for a load-bearing number.

## Option block

The heading text repeats verbatim as the bold lead-in. Steelman, then verdict,
then a lowercase point list.

```html
<div class="option">
  <h3>Growing-sharding based on order ID</h3>
  <p><span class="leadin">Growing-sharding based on order ID</span> - orders 0-999 land in
  shard 0, 1000-1999 in shard 1, and so on. While it is tempting to use the timestamp as
  the sort key it isn't a good option, since the sort key is immutable.</p>

  <div class="pointlist cons">
    <div class="lbl">cons</div>
    <ul><li>N is a guess, and re-sharding later means moving every row.</li></ul>
  </div>

  <div class="verdict">The biggest problem, that disqualifies this solution, is the need
  to propagate the numbers everywhere.</div>
</div>
```

Label the list for what it holds: `cons` · `advantages` (`.pointlist.pros`) ·
`challenges` · `differences`. `.verdict.keep` is the green "this is the one" variant.

## Consequences, admitted costs, side notes

```html
<div class="consequences">
  <div class="hd">Consequences</div>
  <p>Elasticity, at the price of a lookup on the read path
  <span class="hedge">- this might not be a real problem as the mapping is cacheable</span>.</p>
</div>

<div class="exceptions">
  <div class="hd">Known exceptions</div>
  For the first release we went with fixed sharding anyway - it was the only thing we
  could ship in the quarter.
</div>

<div class="aside">
  <div class="hd">Side note</div>
  Configurable shard count per tenant is tempting here. It's also the kind of knob
  nobody ever changes from the default once it ships.
</div>
```

## Borrowed evidence

```html
<blockquote class="ev">
  <p>With an MTU of 1500 bytes, TCP throughput will have an upper bound of about
  6.5 Mbps! With 9000 byte frames, TCP throughput could reach about 40 Mbps.
  <span class="cite">[WareOnEarth]</span></p>
</blockquote>
<p>While the jumbo frame is only 6 times larger, it allows us the same throughput in the
face of 36 times more packet loss.</p>
```

Always gloss the quote in one sentence afterwards. Resolve keys at the end:

```html
<ul class="refs">
  <li><span class="cite">[WareOnEarth]</span> Packet loss and TCP throughput,
  <a href="https://…">wareonearth.com</a></li>
</ul>
```

## Quality attribute table

Two-level taxonomy, scenarios shaped *"Under \<conditions\>, \<stimulus\>
\<measurable response\>"*. Indent by leaving the first cell empty.

```html
<div class="tbl-wrap"><table class="qa">
  <thead><tr><th>Level 1</th><th>Level 2</th><th>Sample scenario</th></tr></thead>
  <tbody>
    <tr><td>Integrity</td><td>Consistency</td>
        <td class="scn">Under normal conditions, a read following a committed write
        returns the new value within 100ms.</td></tr>
    <tr><td></td><td>Predictability</td>
        <td class="scn">Under a single-shard outage, writes to other shards continue
        with no more than 5% added latency.</td></tr>
  </tbody>
</table></div>
```

## Measurement table

For measured results only: latencies, counts, costs, one row per run or
variant. First column names the row, the rest are numbers (`class="num"`,
right-aligned). Say the unit in the header. Always gloss the table in one
sentence afterwards, as with a borrowed quote. Not for comparing options.

```html
<div class="tbl-wrap"><table class="data">
  <thead><tr><th>Run</th><th class="num">p50 (ms)</th><th class="num">p99 (ms)</th></tr></thead>
  <tbody>
    <tr><td>Fixed sharding</td><td class="num">12</td><td class="num">85</td></tr>
    <tr><td>Dynamic vsharding</td><td class="num">14</td><td class="num">61</td></tr>
  </tbody>
</table></div>
<p>Dynamic vsharding costs 2ms at the median and buys 24ms at the tail.</p>
```

## Terminology (last section)

```html
<h2>Terminology</h2>
<dl class="terms">
  <dt>store</dt><dd>the natural unit we shard by. It is easier to reason in terms of
  stores than in a more generic "tenant", even though nothing here is store-specific.</dd>
  <dt>vshard</dt><dd>a virtual shard. vshards aren't leaked to external services, and
  should be treated as an API.</dd>
</dl>
```

---

## Diagrams

### The semantic palette

Colour carries meaning, never decoration. These are Open Color values — the same
ones Excalidraw uses by default — so hand-drawn Mermaid and pasted Excalidraw
exports sit together without clashing. Paste the `classDef` block you need:

```
  classDef ours     fill:#e7f1fa,stroke:#1971c2,color:#0A0F25
  classDef added    fill:#e9f5ec,stroke:#2f9e44,color:#0A0F25
  classDef blocked  fill:#fceaea,stroke:#e03131,color:#0A0F25
  classDef store    fill:#f5e9f8,stroke:#9c36b5,color:#0A0F25
  classDef external fill:#fdede3,stroke:#e8590c,color:#0A0F25
  classDef planned  fill:#f1f2f5,stroke:#8D919F,color:#5b6070,stroke-dasharray:5 4
```

| Class | Means |
|---|---|
| `ours` | our service, internal flow |
| `added` | the path this document is adding |
| `blocked` | blocked, intercepted, or the problem itself |
| `store` | datastore |
| `external` | third party / outside our control |
| `planned` | speculative or out of scope — dashed |

Only add a `.legend` when the colours or line styles carry meaning the labels
don't already:

```html
<div class="legend">
  <span><i class="ours"></i>ours</span>
  <span><i class="added"></i>newly added</span>
  <span><i class="planned"></i>planned</span>
</div>
```

### Architecture / flow

Label nodes `Name (implementation)` with real product names. Keep the source
flush-left inside `<pre>`. **Quote any label containing `/ ( ) [ ] { } : ;`** as
`id["text"]` — unquoted, Mermaid reads it as shape syntax and the diagram fails.

```html
<figure>
  <pre class="mermaid">
flowchart LR
  CO["Checkout (caller)"] --> W["Order log writer"]
  W --> DDB[("DynamoDB")]
  W -.-> FF["Feature flags?"]
  DDB --> CDC["DynamoDB stream CDC"]
  CDC --> K["Kafka (CDC topic)"]
  classDef ours fill:#e7f1fa,stroke:#1971c2,color:#0A0F25
  classDef added fill:#e9f5ec,stroke:#2f9e44,color:#0A0F25
  classDef store fill:#f5e9f8,stroke:#9c36b5,color:#0A0F25
  classDef external fill:#fdede3,stroke:#e8590c,color:#0A0F25
  classDef planned fill:#f1f2f5,stroke:#8D919F,color:#5b6070,stroke-dasharray:5 4
  class CO,W ours
  class CDC added
  class DDB store
  class K external
  class FF planned
</pre>
  <figcaption>The write path. The stream CDC is what feeds Kafka, so a CDC failure
  delays propagation but never fails the write.</figcaption>
</figure>
```

Conventions worth keeping:

- **Mind the width.** Diagrams scale to the ~760px column, so a `flowchart LR`
  more than about five nodes across shrinks its labels to unreadable (~7px). Use
  `TB` for long chains, split one wide picture into two figures, or group detail
  into a `subgraph`. If you have to squint at the render, it is too wide.
- **Edge labels are lowercase verb phrases** — `-->|mirrored request|`,
  `-->|has 1 or more|`, `-.->|response|`.
- **Solid = forward/request, dotted = response or speculative.**
- **Boundaries are `subgraph`s** — production vs shadow, on-prem vs cloud.
- **Self-loops encode recursion:** `RA -->|can contain| RA`.

```
flowchart TB
  subgraph prod["Production"]
    S1["Service (current)"]
  end
  subgraph shadow["Shadow environment"]
    S2["Service (new version)"]
  end
  S1 -->|mirrored request| S2
```

### Sequence

Renders crisp — Mermaid's sequence renderer has no hand-drawn mode. That's fine;
it matches the source docs, which pair a sketchy context diagram with a clean
sequence diagram. Notes carry *policy*, not narration.

```html
<figure class="plain">
  <pre class="mermaid">
sequenceDiagram
  participant Checkout
  participant Log as DynamoDB_OrderLog
  Checkout->>Log: get previous version of row
  Log-->>Checkout: old+new values
  Note over Log: retry or notify user, depending on product def
  rect rgb(238,240,245)
  Checkout->>Log: insert/update row if not stale
  end
</pre>
</figure>
```

Keep note text short — notes don't wrap, so a long one stretches the diagram.
`Note over A,B:` spans two participants for more room. Nested `rect` bands mark
scope (`Async`, `Failure/Integrity`); shade them `#EEF0F5` → `#DFE2EB` → `#D1D5E2`
as they nest.

### State and entities

Both render hand-drawn.

```
stateDiagram-v2
  [*] --> Pending
  Pending --> Reserved: reserve
  Reserved --> Committed: confirm
  Reserved --> [*]: timeout
```

```
erDiagram
  ACCOUNT ||--o{ STORE : has
  STORE ||--o{ ORDER : contains
```

### Hand inline SVG

Only when Mermaid can't express the layout. Use `<figure class="plain">` and the
semantic palette above.

```html
<figure class="plain">
  <svg viewBox="0 0 900 280" role="img" aria-label="Describe the diagram">
    <defs>
      <marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7"
              markerHeight="7" orient="auto-start-reverse">
        <path d="M0 0 L10 5 L0 10 z" fill="#0A0F25"/>
      </marker>
    </defs>
    <rect x="40" y="40" width="230" height="86" rx="10" fill="#e7f1fa" stroke="#1971c2"/>
    <text x="155" y="88" text-anchor="middle"
          style="font-size:13px;font-weight:600;fill:#0A0F25">Service (current)</text>
    <path d="M270 83 H360" stroke="#0A0F25" stroke-width="1.6" fill="none"
          marker-end="url(#ah)"/>
  </svg>
  <figcaption>Caption explains what to notice.</figcaption>
</figure>
```

---

## Handwriting toggle

`SKETCH_TEXT` at the top of `_assets/v2/app.js` is `false`. Flip it to `true` for
full-whiteboard register — diagram labels render in a system script face. It uses
installed fonts only, nothing is downloaded, so it degrades to the body sans.
Leave it off for anything semi-formal.
