# Slides and speaker notes

The story is in `story.md`; the file format is in `deck.md`. This file is the
craft of a single slide and the notes behind it.

## The screen holds almost nothing

- **One idea per slide.** If the notes say "and also", that's the next slide.
- **Few words.** Most slides carry 1-8 words: a phrase, a question, a name.
  `present.py build` warns above 12 on any layout except quote, code and
  bullets. The words are a headline the speaker talks *over*, never the script.
- **Bullets are rare and terse.** When they appear, they are a list of names
  or adjectives, not sentences (`Distributed · Declarative · Lazy · Quite
  complex`), at most 6 items.
- **Sentence case, no terminal period**, except quotes. Questions keep their
  `?` - and `??!` is allowed once a deck (`Data warehouse ? Data lake ?
  Lakehouse??!` / `Oh my`).
- **Cite on the slide, small.** A paper, a figure, or a borrowed diagram gets
  its source in `source:` (bottom-left), the way the corpus prints a short URL
  under the picture.

## Layouts

Geometry lives in `scripts/present.py` (`LAYOUTS`). Choose by what the beat is:

| layout | for |
|---|---|
| `title` | the opening; an `image:` or visual turns it full-bleed with the title over it, otherwise it sits on the accent colour |
| `section` | chapter dividers (`Chapter 3:\nThe hard parts`), usually with a picture that sells the title's pun; accent background without one |
| `statement` | the thesis, a question, a punchline - one line, big, centred |
| `quote` | laws and quotes; `sub:` is the attribution with the year |
| `photo` | full-bleed metaphor photo with a short caption on a band (`pos: top` to move it) |
| `split` | picture on one half, the phrase on the other (`side: right` to flip); good for a named thing + its image (`Law of Demeter` + a statue) |
| `diagram` | a title plus a mermaid/svg visual or a picture filling the slide |
| `bullets` | the rare list (agenda, "what we get", "lots of things out of the box"); the title sits on an accent panel to the left, so keep it to 2-4 words |
| `code` | a short listing, or the "Let's play" commands - the font shrinks to fit |
| `keep` | an old slide carried over whole when updating a deck (see below) |

Most decks are mostly `photo`, `statement` and `diagram`.

## Visuals

In order of preference, per slide:

1. **A real photo of a real thing** - the Vasa, a wildebeest crossing, a
   Hercules painting, a strangler fig. Use `present.py fetch` (Wikimedia
   Commons: freely licensed, credit filled in for you). Look at the candidates
   before choosing; pick the one that reads at a glance from the back of the
   room, at least ~1300px wide for full-bleed.
2. **A diagram** for anything structural - architecture, flows, before/after.
   Write it as a ` ```mermaid ` fence in the slide body. It renders in
   visualize's hand-drawn style; use its semantic `classDef` palette from
   `../visualize/templates/snippets.md` (`ours`, `added`, `blocked`, `store`,
   `external`, `planned`) so colour means the same thing on every slide. On a
   slide, keep it to ~7 nodes and labels of 1-3 words - the detail belongs in
   the notes. For progressive diagrams, repeat the same source and change one
   class or one edge per slide.
3. **A drawn illustration** (` ```svg ` fence, its `viewBox` in the slide's
   proportions) when the idea is a simple shape - a curve, a timeline, two
   boxes with an arrow, a "mental model of the problem" chart. Flat, few
   strokes, the visualize palette.
4. **A generated image** - only if this session has an image-generation tool -
   for a metaphor scene that has no real-world photo. Never for real people,
   logos, or memes.
5. **A placeholder** for everything else, memes included: `brief:` names the
   exact image (`Buzz & Woody meme: "YAML, YAML everywhere"`) and `search:`
   gives the phrase to find it. The user fills these in their own tool.

A visual is the default, not a rule. Statements, questions and quotes work
bare - the corpus does it constantly - and sometimes a header with a few terse
bullets is simply the clearest slide. What's never fine is a wall of text.

Every `brief:` also becomes the picture's alt text in the pptx, so write it as
a description of what's shown.

## Updating a deck

An existing deck is a set of assets, not a draft to rewrite. `present.py
import` puts every old slide's render in `source/slides/`, its pictures in
`images/old/`, and its text in `source/old.md`. For each old slide, take the
first of these that holds:

1. **keep** - still true and reads well: `layout: keep` with `image:
   source/slides/NN.png`, new notes. Screenshots of real artefacts (traces,
   benchmark charts, model-checker output, a formula from the paper) are
   kept for as long as they are accurate - they can't be redrawn honestly.
2. **keep the asset** - the picture is right, the slide around it changes:
   `image: images/old/sNN-k.png` in a new layout.
3. **redraw** - the content changed. Look at the old picture first and keep
   its structure; change what is wrong, not what is old.
4. **drop** - say why in the report.

Redrawing a correct slide in the new style is not an improvement. Every slide
that comes from an old one says so in `from:`; old slides that nothing points
to are listed by `build` as dropped, so check that list is what you meant.

## Speaker notes carry the talk

The notes are the content. Someone reading only the notes should get the
whole argument; someone seeing only the slides should get the shape of it.

Per slide:

- **What to say**, in spoken register, 40-150 words: short paragraphs or a
  few bullets the speaker can glance at. Use contractions and rhetorical
  questions; talk to the room ("you"), not about it.
- **The fact that earns the slide** - the number, the date, the name, with
  its anchor ("for reference 4M auths/sec is Netflix scale").
- **The gloss** for a quote, law or diagram: one sentence on why it matters
  *here*.
- **The bridge**, as the last line: `→ next: <what the next slide is for>`.
  This is what makes 40 slides one story instead of 40 slides.

For the sentence-level voice - steelman before rejecting, spaced-hyphen
pivots, `Well,`, bold the payload word, numbers anchored to something
relatable, admit the cost - follow `../visualize/templates/voice.md`. Its
"Do not imitate" list applies here too. The one difference is person: notes
are spoken, so `I` is fine - but see `story.md` on invented history.

Never put stage directions for the build tool or comments about the
drafting session in the notes; they are read aloud from the presenter view.
