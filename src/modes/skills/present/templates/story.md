# Story

Read this before writing a single slide. It is derived from the author's own
decks: *Software Design, Architecture and the secrets of the universe*,
*Brownfield Architecture Transformations*, *Apache Spark*, *Docker and
Kubernetes (an intro)* and *Taking ML to production - A journey*.

The decks are not documents split into pages. Each one is a **story told out
loud**: the slide is the beat, the speaker notes are the telling. Build the
story first, in notes, and only then decide what goes on the screen.

---

## Tell 'em three times

Every deck in the corpus does all three, and none does it with a slide titled
"Summary of key points".

**1. Tell them what you're going to tell them** - in the first 2-4 slides, set
up a device the audience can hold:

- a **book**: `Agenda - Preface / Chapter 1: The switcheroo rescue / … / Epilog`
- a **frame** every chapter will follow, stated once up front:
  `Before - Motivation - After - Learnings/techniques - Why`
- a **map** of the territory, shown as a diagram (the Architecture 101
  stakeholders → principles → attributes → design map)
- a **count**: `Challenge 1 … Challenge 12`, so progress is audible
- a **thesis**, planted and left unargued: `There are no BEST practices`

**2. Tell them** - the body runs on that device. The repetition *is* the
structure: each Brownfield chapter replays `Before / Motivation / After / Why
was it possible?` with the same slide titles, so the audience knows where they
are without an agenda slide.

**3. Tell them what you told them** - close by returning to the opening device,
changed by what came between:

- the map again, titled `Where are we at?`
- the chapters collapsed into an acronym (`Stakeholders, Principles,
  Attributes, Modeling, Mapping, Evaluation, Deployment` - SPAMMED, next to a
  SPAM mascot)
- the count paid off with a reframe (twelve challenges → `12 Labours of
  Hercules explained`)
- the thesis, now earned: `There are no best practices only patterns in context`
- the opening quote, repeated (Heraclitus opens and closes Chapter 4 and the
  Epilogue)

There is no "Thank you" and no "Questions?" slide in the corpus. The last slide
is the thesis, and it stays up during Q&A.

## Arcs

Pick one and bend it - the corpus mixes freely.

**Journey of challenges** (*Taking ML to production*)
```
title over a "journey" photo
the concrete problem, drawn (the alert timeline: admission → alert → intubation)
Challenge 1 … N      ← each one: metaphor photo + "Challenge k - <name>" caption
"Moving to production…" ← a turn, mid-way
payoff that reframes the count
```

**Book with chapters** (*Brownfield*)
```
title · agenda as a table of contents · the frame · the thesis
Chapter k: <punny title>  ← section slide with a picture that sells the pun
  Before · Motivation · After       ← the same diagram, evolving
  technique slides (one per technique: Shadow mode, Feature flags …)
  Why was it possible?
  the price ("Increased cost and complexity during transition period")
Epilogue · the thesis, earned
```

**Concept build-up** (*Architecture 101*)
```
a hook story (the Vasa - a ship that sank on its maiden voyage because of
  decisions made in its design)
questions as slides ("What is software design?" / "What is software architecture?")
the definition, then the twist on it
the map → walk it, one stop per section → "Where are we at?" → acronym recap
the complication ("Can Agile and Architecture work together?")
the way through (Walking Skeleton → Evolve: Leap / Parallel / Simplification /
  Stepping Stone)
```

**Technology intro** (*Spark*, *Docker & Kubernetes*)
```
title · one bullets slide of what it is, in adjectives (Distributed, Declarative,
  Lazy, … Quite complex)
lineage: where it came from (2004 MapReduce paper → DryadLINQ → AMPLab)
the core abstractions, one per slide, each with its diagram
the honest part: "Caveat emptor" · "The fine print" · "Bugs.." · the scars meme
"Let's play" - a hands-on slide with the exact commands and data links
summary + "there's a lot more" / extensibility
```

## Moves that recur

- **Open on a story or a picture, never a definition.** The Vasa. A Dilbert
  strip ("Solved all your problems. You're welcome."). A drawn timeline of the
  actual problem.
- **Ask, then answer.** A slide that is only a question (`Why was it
  possible?`, `How much design we need?`, `What's isolated?`) buys a pause; the
  answer comes on the next slide or in the speaker's mouth.
- **Lineage.** Technology is introduced through where it came from - papers
  with year and authors, the predecessor and what it got wrong.
- **Laws and quotes as load-bearing slides.** Amdahl, Gall, Conway, Demeter,
  Heraclitus, Frost - attributed with name and year, and glossed in the notes.
- **Steelman, then the price.** The same habit as the written voice: concede
  what's attractive, then name the cost on its own slide
  (`Increased complexity (sometimes cost) during transition period`). Every deck
  has its "fine print" moment.
- **Visual metaphor for every abstract idea.** Constraints → hands tied with
  rope. Trade-off → a juggler. Building in small iterations → the Winchester
  Mystery House (stairs to nowhere). Evolve → a leap between cliffs, a road
  under construction, a tangle of wires, stepping stones.
- **Puns in the titles, earned by the picture.** `The Switcheroo Rescue`
  (comic cover), `The switch - IRL edition` (a Nintendo Switch in a toaster),
  `Carpe Diem`, `Sort is shuffle`.
- **Humour at the pain points**, 1-3 memes per deck, never in a row: the scars
  ("You wanna know how I got these scars?") on the bugs section, `YAML,
  YAML everywhere`, `Versions, versions everywhere`, "Works on my machine…" over
  the disaster girl.
- **Progressive diagrams.** One architecture diagram, repeated with one change
  per slide - `Writers/Readers` → `Shadow mode` → `Feature flags / Gradual
  release` - so the audience watches the system move.
- **Hands-on with the real commands** when the talk is a technology intro.

## Sizing

Slides are cheap and fast: the corpus runs 20-58 slides, with many beats under
half a minute (a question, a quote, a photo with three words). Budget about
**one slide per minute on average**, and expect a third of them to be quick
beats. Ask for the talk length before outlining; a 45-minute talk is roughly
35-50 slides.

## Person and invented history

The speaker notes are what the user will say, so first person is natural there
("I", "we") - but **you don't have the user's war stories**. Never invent one.
Where a personal anecdote belongs, leave a slot:

```
[your story: a migration that ran writers-first for months]
```

The same goes for numbers you can't source: write the claim and tag it
`[check]`. A deck with three honest slots is better than one with a fabricated
anecdote the speaker has to disown on stage.
