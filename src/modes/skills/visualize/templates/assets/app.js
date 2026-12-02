// Visualize runtime — hand-drawn Mermaid + back-to-top. Loaded with `defer`
// after mermaid.min.js, so the `mermaid` global is ready.
//
// `look:'handDrawn'` makes Mermaid render through rough.js: sketchy double
// strokes and hachure fills, i.e. the Excalidraw look, with no extra runtime.
// It applies to flowchart, stateDiagram-v2, erDiagram and classDiagram.
// sequenceDiagram has its own renderer and always draws crisp — that is a
// Mermaid limitation, not a setting, and it matches the source docs anyway
// (a hand-drawn context diagram next to a crisp sequence diagram).
(function () {
  'use strict';

  // Flip to true for handwriting inside diagrams (full whiteboard register).
  // Uses system faces — nothing is downloaded — so it degrades to the body
  // sans on machines without a script face installed.
  var SKETCH_TEXT = false;

  // handDrawnSeed keeps the "randomness" stable, so regenerating a page
  // produces byte-identical SVG and the git diff stays readable.
  var SEED = 42;

  if (SKETCH_TEXT) document.documentElement.classList.add('sketch-text');

  if (window.mermaid) {
    try {
      window.mermaid.initialize({
        startOnLoad: false,
        look: 'handDrawn',
        handDrawnSeed: SEED,
        theme: 'base',
        securityLevel: 'loose',
        fontFamily: 'Figtree,"Avenir Next",-apple-system,"Segoe UI",sans-serif',
        themeVariables: {
          // Node family — the periwinkle/navy pair from the source diagrams.
          primaryColor: '#DEE1EB',
          primaryBorderColor: '#0A0F25',
          primaryTextColor: '#0A0F25',
          secondaryColor: '#EEF0F5',
          tertiaryColor: '#DFE2EB',
          lineColor: '#0A0F25',
          textColor: '#23283c',
          mainBkg: '#DEE1EB',
          nodeBorder: '#0A0F25',
          // Subgraph / cluster = a boundary region, drawn quietly.
          clusterBkg: '#F7F8FB',
          clusterBorder: '#8D919F',
          // Notes carry policy commentary; cream, like the source docs.
          noteBkgColor: '#FFF4CB',
          noteBorderColor: '#E0CE8A',
          noteTextColor: '#5d4d16',
          // Edge labels sit on the line, lowercase verb phrases.
          edgeLabelBackground: '#ffffff',
          // Sequence-diagram specifics (crisp renderer).
          actorBkg: '#DEE1EB',
          actorBorder: '#0A0F25',
          actorTextColor: '#0A0F25',
          actorLineColor: '#8D919F',
          signalColor: '#0A0F25',
          signalTextColor: '#23283c',
          labelBoxBkgColor: '#EEF0F5',
          labelBoxBorderColor: '#8D919F',
          labelTextColor: '#0A0F25',
          loopTextColor: '#23283c',
          activationBkgColor: '#D1D5E2',
          activationBorderColor: '#8D919F',
          sequenceNumberColor: '#ffffff'
        },
        flowchart: { curve: 'basis', useMaxWidth: true, padding: 14 },
        // wrap:false keeps notes on one line. Long notes make the diagram wide,
        // so keep note text short or span two participants: `Note over A,B:`.
        sequence: { useMaxWidth: true, mirrorActors: false, wrap: false, noteAlign: 'left' },
        state: { useMaxWidth: true },
        er: { useMaxWidth: true }
      });
      window.mermaid.run();
    } catch (e) { /* leave the source visible if rendering fails */ }
  }

  // Back-to-top. Replaces the old sticky sidebar/ToC.
  var btn = document.getElementById('totop');
  if (!btn) return;
  btn.addEventListener('click', function () {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });
  function onScroll() {
    btn.classList.toggle('on', (window.scrollY || document.documentElement.scrollTop) > 700);
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
})();
