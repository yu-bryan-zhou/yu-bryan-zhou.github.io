"""Task scoring-hierarchy and blind programmatic judging schematics."""


def levels():
    """Clean 3-level scoring hierarchy (Measurement -> Object -> Scene), legible on both desktop and phone."""
    diagram = """<svg viewBox="0 0 532 110" class="fig lv native-svg" role="img" aria-label="Three-level scoring hierarchy: Pot passes 3 of 3 checks, Bench fails 1 of 3, Railing fails 2 of 4, so Scene scores 0 of 1">
  <rect x="2" y="3" width="528" height="104" rx="10" class="f-scene"/>
  <text x="16" y="23" fill="var(--d-ink)" font-size="13" font-weight="700">Scene: FAIL (0 / 1)</text>
  <text x="152" y="23" fill="var(--d-muted)" font-size="12.5">— requires all objects &amp; relations to pass</text>

  <rect x="16" y="35" width="150" height="60" rx="7" class="f-objok"/>
  <text x="28" y="54" fill="var(--d-ink)" font-size="13" font-weight="600">Pot</text>
  <text x="154" y="54" fill="var(--good)" font-size="12" font-weight="700" text-anchor="end">PASS</text>
  <circle cx="48" cy="76" r="9.5" class="f-mok"/><text x="48" y="80" class="fmark" text-anchor="middle">✓</text>
  <circle cx="82" cy="76" r="9.5" class="f-mok"/><text x="82" y="80" class="fmark" text-anchor="middle">✓</text>
  <circle cx="116" cy="76" r="9.5" class="f-mok"/><text x="116" y="80" class="fmark" text-anchor="middle">✓</text>

  <rect x="178" y="35" width="150" height="60" rx="7" class="f-objbad"/>
  <text x="190" y="54" fill="var(--d-ink)" font-size="13" font-weight="600">Bench</text>
  <text x="316" y="54" fill="var(--bad)" font-size="12" font-weight="700" text-anchor="end">FAIL</text>
  <circle cx="210" cy="76" r="9.5" class="f-mok"/><text x="210" y="80" class="fmark" text-anchor="middle">✓</text>
  <circle cx="244" cy="76" r="9.5" class="f-mbad"/><text x="244" y="80" class="fmark" text-anchor="middle">✗</text>
  <circle cx="278" cy="76" r="9.5" class="f-mok"/><text x="278" y="80" class="fmark" text-anchor="middle">✓</text>

  <rect x="340" y="35" width="176" height="60" rx="7" class="f-objbad"/>
  <text x="352" y="54" fill="var(--d-ink)" font-size="13" font-weight="600">Railing</text>
  <text x="504" y="54" fill="var(--bad)" font-size="12" font-weight="700" text-anchor="end">FAIL</text>
  <circle cx="368" cy="76" r="9.5" class="f-mbad"/><text x="368" y="80" class="fmark" text-anchor="middle">✗</text>
  <circle cx="400" cy="76" r="9.5" class="f-mok"/><text x="400" y="80" class="fmark" text-anchor="middle">✓</text>
  <circle cx="432" cy="76" r="9.5" class="f-mbad"/><text x="432" y="80" class="fmark" text-anchor="middle">✗</text>
  <circle cx="464" cy="76" r="9.5" class="f-mok"/><text x="464" y="80" class="fmark" text-anchor="middle">✓</text>
</svg>"""
    defs = (
        '<div class="lv-defs">'
        "<div><b>Measurement</b> — within ±10% of physical truth (minimum floor on tiny gaps; exact for counts).</div>"
        "<div><b>Object</b> — passes only when every measurement on that object passes.</div>"
        "<div><b>Scene</b> — passes only when every measurement across the scene passes.</div>"
        "</div>"
    )
    return f'<div class="lv-wrap">{diagram}{defs}</div>'


def judging(removed_total, written_total):
    """Responsive 3-stage schematic of blind programmatic judging and dual-judge quality control."""
    return f"""<div class="jflow" role="region" aria-label="Blind programmatic judging and quality-control pipeline">
  <div class="jcard">
    <div class="jtag">1. Blind submission</div>
    <div class="jtitle">One frozen scene, zero query hints</div>
    <p>The solver submits <code>scene.blend/.usd</code>, <code>manifest.json</code>, and <code>camera.json</code> under an identical prompt before any evaluation query is revealed.</p>
  </div>
  <div class="jarr" aria-hidden="true">→</div>
  <div class="jcard jhi">
    <div class="jtag">2. Dual programmatic judge</div>
    <div class="jtitle">Code on scene geometry — never pixel vibes</div>
    <p>An isolated judge queries world-space mesh vertices in Python without seeing the video or reference: <b>126 / 127 (99.2%)</b> match analytic scripts within 0.1%. Queries where two judges disagree (<b>{removed_total} / {written_total}</b>) are dropped.</p>
  </div>
  <div class="jarr" aria-hidden="true">→</div>
  <div class="jcard">
    <div class="jtag">3. Held-out physical truth</div>
    <div class="jtitle">On-site tools (~$10), central server</div>
    <p>Measured directly on site with photographic evidence (uncertainty ≤ ¼ of tolerance). Reference values never leave the evaluation server.</p>
  </div>
</div>"""
