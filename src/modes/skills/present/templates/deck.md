---
# Deck header. Everything here is optional except title.
title: Brownfield Architecture Transformations
author: Arnon Rotem-Gal-Oz
theme: light            # light | dark
font: Helvetica Neue    # any installed face; Keynote/PowerPoint fall back if missing
# file: brownfield      # pptx file name; defaults to the deck folder name
---

<!--
FORMAT - one slide = a header block between `---` lines, then a body.

Header: `key: value` lines. `\n` in a value is a line break. A key followed by
`- item` lines is a list (bullets only).

  layout   title | section | statement | quote | photo | split | diagram | bullets | code | keep
           (keep: an old slide carried whole - `image: source/slides/NN.png`)
           (geometry lives in scripts/present.py LAYOUTS; what each is for is in slides.md)
  text     the words on the slide - the only words, most of the time
  sub      secondary line (author, attribution, small print)
  image    path relative to this file (images/vasa.jpg)
  brief    what the picture should show - required with image, it becomes the
           placeholder when the image is missing
  search   query the user (or `present.py fetch`) can use to find it
  credit   photo credit; auto-read from <image>.credit when fetched from Commons
  source   short URL / reference shown bottom-left, the way the source decks cite
  pos      photo only: bottom (default) | top - where the caption band sits
  side     split only: left (default) | right - which half holds the picture
  bullets  bullets / split: a `- item` list
  from     updates only: the old slide number(s) this slide replaces or carries
           (`from: 7` or `from: 12, 13`) - drives build/pairs.png

Body: the speaker notes, in markdown (rendered to plain text in the pptx).
A ```mermaid, ```svg or ```html fence in the body is the slide's visual: it is
rendered to PNG at the exact size of the layout's media box. Any other fence
(```scala, ```bash ...) is the code shown on a `code` slide. Fences are not
copied into the notes.

This HTML comment sits in the deck header's body, which is ignored.
-->

---
layout: title
text: Brownfield\nArchitecture Transformations
sub: Arnon Rotem-Gal-Oz
---
[Open with a one-line hook - why this room should care about changing a running system.]

---
layout: bullets
text: Agenda
bullets:
- Preface
- Chapter 1: The switcheroo rescue
- Chapter 2: The switch - IRL
- Chapter 3: The hard parts
- Epilogue
---
Tell them what you're going to tell them. The talk is three real transformations,
each told the same way - so name the frame now and the audience will hold it for you.

→ next: the frame each chapter follows.

---
layout: statement
text: There are no BEST practices
---
The thesis, planted early so the last slide can pay it off. Say it, pause, move on -
don't argue it yet. Everything that follows is evidence.

→ next: chapter 1.

---
layout: section
text: Chapter 1:\nThe Switcheroo Rescue
image: images/switcheroo.jpg
brief: comic-book cover of a dramatic rescue - kids' adventure style
search: vintage comic book cover rescue
---
[your story: the system that needed rescuing - one sentence of stakes.]

---
layout: diagram
text: Before
---
Walk the diagram left to right. Name the pain on the diagram, not in the abstract:
which box hurts, and how much (anchor the number - "3x the cost of the rest of the
pipeline", not "expensive").

```mermaid
flowchart LR
  API[API Gateway] --> S1[Ingest service]
  S1 --> Q[(Queue)]
  Q --> S2[Legacy processor]
  S2 --> DB[(Monolith DB)]
  classDef ours fill:#e7f1fa,stroke:#1971c2,color:#0A0F25
  classDef blocked fill:#fceaea,stroke:#e03131,color:#0A0F25
  classDef store fill:#f5e9f8,stroke:#9c36b5,color:#0A0F25
  class API,S1 ours
  class S2 blocked
  class Q,DB store
```

---
layout: photo
text: The great migration
image: images/migration.jpg
brief: wildebeest herd crossing a river, mid-leap
search: wildebeest migration river crossing
---
The metaphor carries the slide: everyone moves at once, and not everyone makes it
across. Then the technique - writers first, readers later.

→ next: what it cost.

---
layout: split
text: Throwaway prototype
image: images/prototype.jpg
brief: crumpled paper ball in a wastebasket
search: crumpled paper wastebasket
---
Build one to throw away - and actually throw it away. The trap is the prototype
that quietly becomes production.

---
layout: quote
text: A complex system that works is invariably found to have evolved from a simple system that works.
sub: John Gall, Systemantics (1977)
---
Let the quote land; read it once, slowly. Gloss it in one sentence: this is why the
switch was gradual and not a rewrite.

---
layout: code
text: Shadow mode, in one line
---
The whole mechanism is a mirrored request - shown so nobody thinks it's magic.

```yaml
mirror:
  target: new-processor
  percent: 100
  compare: true
```

---
layout: statement
text: There are no best practices\nonly patterns in context
---
Tell them what you told them: the thesis from slide 3, now earned. Three
transformations, three different right answers - because the context differed.
End here. No "Questions?" slide - the thesis stays on screen during Q&A.
