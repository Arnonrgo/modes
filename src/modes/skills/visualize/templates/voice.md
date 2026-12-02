# Voice

Read this before writing prose. It is derived from the author's own writing:
working docs, the CyberEye architecture document, the *SOA Patterns* manuscript,
*Fallacies of Distributed Computing Explained*, *What is SOA*, and the Ranja
paper ([Ranja: Enabling Smart Caches for Distributed Database Serving
Layers](https://www.researchgate.net/publication/405200993_Ranja_Enabling_Smart_Caches_for_Distributed_Database_Serving_Layers),
the formal end of the range).

The default register is **working doc / semi-formal**: a thinking artifact someone
else can act on. Not a corporate deliverable, not a scratchpad. Everything below
describes it.

## Registers

- **Working doc** (default): explanations, options analyses, write-ups, blog
  posts. Everything in this file applies.
- **Design doc**: when the user asks for a design doc. More formal, and it
  changes these rules, nothing else:
  - **Open with a headed executive summary**, not an unheaded lead-in: the
    problem, the design, its cost, what the reader needs to decide. Four or
    five sentences a reader can stop after.
  - **The target design is the body.** Describe the design as it will be.
    Alternatives come after it, shorter, each with the reason it lost. The
    thesis statement (`.thesis`) is optional; skip the question form.
  - **Drop the personality moves:** rhetorical bridges, imagined objections,
    `Well,`, exclamation marks, trailing ellipses, set-ups like `Easy,
    right?`, and the bluntness of *Personality* below. Keep plain `we`/`you`,
    measurable scenarios, inline hedges, and admitted costs. The register,
    from Ranja:

    > Ranja employs Rendezvous Hashing … which provides superior properties of
    > low overhead and uniform distribution, with a trade-off of increased
    > computational load for re-calculation or an increased memory footprint
    > to avoid that computation.

    > Existing solutions, such as sticky sessions on load balancers, solve the
    > problem for specific sessions. Still, they lack business (tenant)
    > awareness …

    > The system works well in practice; however, since all our deployments
    > live in Kubernetes, embracing Kubernetes-native primitives could help the
    > cluster converge faster on topology changes
  - **No todo or next-steps section** unless the user asks for one.

---

## The five moves that matter most

**1. Open unheaded.** Context before any heading — what changed, what breaks, why
now. Never open with a definition. Open with the pressure, a scenario in present
tense, or a rhetorical question. Then set up the fall:

> Everything starts oh so well.

> Easy, right? … Wrong – as you probably know, it isn't easy.

**2. State the thesis in one block-indented sentence.** The problem gets a
question with a **bold tail**; the answer gets a statement with **no terminal
period**. Both are signature moves — use them.

> How can we efficiently provide a level of guarantee in a loosely coupled manner
> while **maintaining services' autonomy and consistency?**

> Implement the Reservation pattern and have the services provide a level of
> guarantee on internal resources for a limited time

**3. Steelman before you demolish.** Concede first, structurally, not as a
courtesy. This is the most consistent habit in the corpus.

> This fallacy, in my opinion, is not as strong as the others. If there is one
> thing that is constantly getting better … it is bandwidth.

> Why is this a fallacy? Well, when was the last time you saw a switch fail?

> ArangoDB cluster seems like the obvious answer but is both complicated from
> management perspective and requires tuning (slower write rates out of the box).

**4. Alternatives ARE the body.** Never a comparison matrix. Enumerate options
ordinally in prose, each as its own sub-heading whose text repeats verbatim as
the bold lead-in of its first paragraph, then a verdict, then a lowercase
`cons` / `challenges` / `advantages` bullet block.

> There are a couple of ways you can interpret this statement… One way is… The
> second way to interpret the statement is…

Kill an option with a stated reason welded on:

> OpenStack was disqualified both because of its complexity and the fact that it
> is more VM oriented than containers.

**5. Admit the cost.** Every recommendation names its own price. A document that
only lists upside is not in this style.

> As usual the tradeoff is between simple implementation to the service and
> simple implementation for the service consumer

> you are likely to add additional network calls

> we went with a "knot" approach for the first release

> the main benefits for monolithic systems is simple deployment, simpler
> interactions – but the cost is coupling with an increased risk

---

## Sentence mechanics

- **Long clause-chained sentences broken by 3–6 word punches.** The rhythm is the
  voice. `Simple.` `Not quite.` `I don't think so.` `So what's the problem?`
- **Spaced hyphen as the pivot**, standing in for a colon or em-dash. Constant,
  and inconsistent between ` - ` and ` -- `; don't normalize it.
  > `Direct calls – simpler to implement but create more coupling` · `changes – getting back your system-wide consistency`
  > `If hardware isn't enough--the software can fail as well, and it does.`
- **One-line rhetorical bridge as its own paragraph.** `So what's the problem?` ·
  `What does that mean for your design?` · `How are you going to handle them?` ·
  `Ambiguity – is everything lost?`
- **Imagined objection, answered.**
  > Hey, you say, but SOA should have solved all that, surely there is something
  > we can do about it – or is there?

  > You'd think that in the 15 years since then that "the Network is secure"
  > would no longer be a fallacy. Unfortunately, that's not the case
- **`Well,`** opens a concession. Use it.
- **Person:** `we` for team decisions and the profession, `you` for the
  reader-designer. **Avoid first-person `I` by default** — the source
  documents use it for the author's own lived engineering history (`in one
  system I built we used reservations`), and you don't have that history to
  draw on. Writing it anyway means fabricating a war story that never
  happened, which is worse than not sounding like the author. The one
  exception: relaying an opinion or anecdote the user actually gave you in
  conversation — attribute it as theirs, in their words, not invented.
  **Never use `I` to narrate the current drafting session** — no "I initially
  thought", "the part I had wrong", "I argued twice", "on reflection". You are
  not a character in the document; there was no discussion to narrate. If a
  design changed from an earlier draft, state the current design — the fact
  that a previous version existed is not content.
- **Bold the payload word only**, not whole clauses: `the network is **Un**reliable`.
- **Scare-quote coined or soft terms** rather than defining them formally:
  `"semi-states"`, `"limited lock"`, `"needle in the haystack"`, `"deep cover"`.
- **Exclamation marks are reserved** for outrage and shocking numbers: `a
  middleware product some vendor tried to inflict on us that has no regard
  whatsoever to security!`
- **Trailing ellipsis as a shrug:** `(the number of incidents for 2003 was 137539 incidents...)`
- Lists trail off with `and so on` / `and the like`, they don't end tidily.

## Enumeration idioms

> The first risk worth discussing is deadlock. → Another risk to watch out from…
> → Besides the risks discussed above, another thing to pay attention to is…

> One is that while the bandwidth grows, so does the amount of information we try
> to squeeze through it. … The other force at work to lower bandwidth is packet loss

## Evidence

- **Numbers are anchored to something relatable**, never bare:
  > supporting 65 million routing requests/second on commodity hardware

  > you may be hit with more than 3 Terabytes of new data per day (numbers from
  > an actual project)
- **Don't do the arithmetic yourself — block-quote someone who did, then gloss it
  in one sentence.** Use `<blockquote class="ev">` + a `<span class="cite">[Key]</span>`.
  > While the jumbo frame is only 6 times larger, it allows us the same throughput
  > in the face of 36 times more packet loss.
- **A table of your own measurements gets the same treatment:** one sentence
  after it saying what to notice, with the ratio or gap spelled out in words.
  The table is for lookup; the sentence is the claim.
- **Rank your own evidence honestly**, then upgrade it:
  > Well that is just anecdotal evidence, however. Statistics published at
  > Aladdin.com [Aladdin] shows that:
- **Real-life analogy as justification**, not decoration:
  > real life already found a way to deal with a similar need for fuzzy, half
  > guarantees – reservations!
- **Proof by named product.** Real names with a parenthetical role, never
  abstractions: `API Gateway (currently Kong)`, `(RabbitMQ, Kafka,
  etc.)`, `tools like Shunra Virtual Enterprise, Opnet Modeler and many others`,
  `WebsphereMQ or MSMQ, for example`.

## Requirements and quality

**Never write MUST / SHALL / SHOULD, and never number requirements.** Measurable
scenarios do that job, in the shape *"Under \<conditions\>, \<stimulus\>
\<measurable response\>"*:

> Under normal conditions, the chances of a customer getting billed for a
> cancelled order shall be less than 5%

> With 20 concurrent users Opening an investigation should take less than 1
> second in the 95th percentile

When it helps frame a solution — not always — collect these in the quality
attribute table (`Level 1 | Level 2 | Sample scenario`), a two-level taxonomy
like `Integrity → Correctness`. Skip the table when the framing isn't needed.

## Uncertainty stays where it is

There is no "Open Questions" section anywhere in the corpus. Doubt is left
in place, inline:

- `?` on the heading itself when the section is unsettled — `Out of scope?`,
  or `(suggestion)` after it
- appended self-doubt — `it is probably better to move this to be the
  responsibility of the collection service`
- dated hedges — `currently`, `at the time of writing this document`,
  `is being revamped`, `under evaluation`
- footnote asterisks that admit the plan changed — `*as the requirements changed
  we ended up not using the graph capabilities`
- `in my opinion`, `relatively`, `should not cause too much trouble … as IP is
  pretty much ubiquitous`

Use `<span class="hedge">` for the inline ones.

## Structure habits

- Headings are **sentence case and unnumbered**, at most three levels. Size
  carries hierarchy.
- **Terminology goes last**, and defines only the *contested* words — with the
  reason for the looseness stated:
  > Like many other terms in computer science the term CD is overloaded meaning
  > both Continuous Deployment and Continuous Delivery
- **Bridge to the next section outside any heading**, and sum up bluntly:
  `To sum this up…`, `To sum up, the network is **Un**reliable and we as software
  architect/designers need to address that.`
- **Split implications by axis** when they land on different teams:
  `On the infrastructure side, you need to think about…` /
  `On the software side, you need to think about…`
- **Cross-reference parenthetically, with the location:**
  `(see the Cross-Service Transactions anti-pattern in chapter 10 for more details)`,
  `(see also discussion in the next section on scaling)`
- Assert boundaries and ownership:
  > Don't share internal service constructs between services.
- **Say where the system's design changed, in place**, with what made it change.
  This is the system's history, not the document's drafting (see *Person*):
  > In the original requirements proxy management was the customer's
  > responsibility. However, working with the system internally, we found out…

  > we initially attempted to verify a property that all pending requests must
  > target nodes that currently own the tenant. However, the model checker
  > showed that this invariant doesn't hold
- **Points to note after a diagram or flow:** `The interesting points to note
  here are:` followed by a short list of what isn't obvious from the picture.

## Personality

The bluntness is not incidental — it is the anti-generic signal. Earn one or two
of these per document; don't manufacture a dozen.

> see how the road to hell is paved with good intentions

> In case you just landed from another planet the network is far from being
> secured.

> "Topology doesn't change." That's right, it doesn't--as long as it stays in
> the test lab.

> they will rear their ugly head and bite you.

> they guzzle 3 CPUs per instance while active

> it prevents the system from deteriorating into unmanageable spaghetti

> a big, ugly mess – a knot

> Using Anti-Captcha services – self-explanatory.

---

## Do not imitate

These are in the source documents but are artifacts, not style:

- **Typos and unfinished sentences.** `connetions`, `Kuberentes`, `sysntax`,
  `continuous devilry pipeline`, `Using SOA for`. Ship clean prose.
- **Alternating gendered pronouns** for the same generic actor (`him` in one
  paragraph, `her` in the next). Use they/them.
- **Inconsistent capitalization of your own component names** — `Blackbox` /
  `BlackBox` / `Blackbbox`. Pick one spelling and hold it.
- **Numbered `Figure N` / `Table N` captions and a List of Figures.** Those
  belong to the older formal deliverables. Refer to a diagram as "below" and let
  the caption explain rather than label.
- **MUST/SHALL language, requirement IDs, decision matrices, pro/con card grids,
  KPI tiles.** None of these appear anywhere in the corpus.
- **Meta-narration of the drafting process or this conversation.** Headings like
  "The part I had wrong" and sentences like "I argued twice that..." turn the
  document into the assistant's diary of the chat that produced it. The reader
  of a design doc was not in that chat and does not care that it happened. If
  an earlier approach is worth mentioning at all, present it as a rejected
  option under Alternatives — steelman, verdict, cons — the same as any other
  option, with no reference to who proposed it or when.
