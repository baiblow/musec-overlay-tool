"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const TC = require("../../web/timeline-core.js");

test("B1: 300s video zoom-out never jumps up to 20px/s and snaps cleanly back to fit", () => {
  const totalMs = 300000;
  const viewportW = 1200;
  const { fit, min, max } = TC.getZoomBounds(totalMs, viewportW);
  assert.ok(fit > 3.8 && fit < 3.9, `expected fit ~3.853, got ${fit}`);
  assert.equal(min, fit);
  assert.equal(max, 400);

  let statePps = 0;
  let prevEff = TC.getEffectivePxPerSec(statePps, totalMs, viewportW);
  for (let i = 0; i < 5; i++) {
    const res = TC.computeNextZoomPxPerSec(statePps, 1 / 1.3, totalMs, viewportW);
    assert.ok(
      res.effectivePps <= prevEff + 1e-9,
      `zoom out step ${i} increased pps: ${prevEff} -> ${res.effectivePps}`
    );
    statePps = res.statePxPerSec;
    prevEff = res.effectivePps;
  }
  assert.equal(statePps, 0);

  // Zoom in 4 steps, then zoom back out past 20px/s all the way to fit
  for (let i = 0; i < 4; i++) {
    const res = TC.computeNextZoomPxPerSec(statePps, 1.3, totalMs, viewportW);
    statePps = res.statePxPerSec;
    prevEff = res.effectivePps;
  }
  assert.ok(prevEff > fit);
  for (let i = 0; i < 8; i++) {
    const res = TC.computeNextZoomPxPerSec(statePps, 1 / 1.3, totalMs, viewportW);
    assert.ok(res.effectivePps <= prevEff + 1e-9);
    statePps = res.statePxPerSec;
    prevEff = res.effectivePps;
  }
  assert.equal(statePps, 0);
  assert.ok(Math.abs(prevEff - fit) < 1e-9);
});

test("B2: 1h and 2h videos pick non-overlapping ruler steps and format h:mm:ss", () => {
  for (const durSec of [3600, 7200, 18000]) {
    const pps = TC.getEffectivePxPerSec(0, durSec * 1000, 1200);
    const step = TC.pickRulerStep(pps);
    assert.ok(
      step.major * pps >= TC.MIN_MAJOR_PX,
      `dur=${durSec}s: major=${step.major} * pps=${pps} < ${TC.MIN_MAJOR_PX}`
    );
  }
  assert.equal(TC.formatRulerTime(3665, false), "1:01:05");
  assert.equal(TC.formatRulerTime(3600, false), "1:00:00");
  assert.equal(TC.formatRulerTime(125.4, true), "02:05.4");
  assert.equal(TC.formatRulerTime(65, false), "01:05");
});

test("P1-3: tick range virtualization stays bounded on 10-minute video at 400px/s", () => {
  const totalMs = 600000;
  const pps = 400;
  const step = TC.pickRulerStep(pps);
  const vw = 1200;

  for (const scrollLeft of [0, 120000, 238800]) {
    const range = TC.computeVisibleTickRange(totalMs, pps, step.minor, scrollLeft, vw);
    assert.ok(range.totalTicks >= 5999);
    const renderedCount = range.endTick - range.startTick + 1;
    assert.ok(
      renderedCount < 250,
      `scrollLeft=${scrollLeft} rendered ${renderedCount} ticks (expected < 250)`
    );
  }
});

test("SRT demo gaps, LRC clear-screen gap, and overlapping clip exclusion", () => {
  const srtEntries = [
    { id: 1, startMs: 400, endMs: 1600, code: "A1" },
    { id: 2, startMs: 1900, endMs: 3100, code: "PULSE" },
    { id: 3, startMs: 3400, endMs: 4300, code: "B2" },
    { id: 4, startMs: 4500, endMs: 5200, code: "PULSE" },
    { id: 5, startMs: 5300, endMs: 5800, code: "MISSING_DEMO" },
  ];
  const srtResolved = TC.resolveTimeline(srtEntries, 6000);
  assert.deepEqual(TC.computeGapIntervals(srtResolved, 6000), [
    [1600, 1900],
    [3100, 3400],
    [4300, 4500],
    [5200, 5300],
    [5800, 6000],
  ]);

  const lrcEntries = [
    { id: 1, startMs: 400, endMs: null, code: "A1" },
    { id: 2, startMs: 1600, endMs: null, code: "PULSE" },
    { id: 3, startMs: 3000, endMs: null, code: "" },
    { id: 4, startMs: 3600, endMs: null, code: "B2" },
    { id: 5, startMs: 4500, endMs: null, code: "PULSE" },
  ];
  const lrcResolved = TC.resolveTimeline(lrcEntries, 6000);
  assert.deepEqual(TC.computeGapIntervals(lrcResolved, 6000), [[3000, 3600]]);

  // Overlapping clips: no false gap inside [1000, 4000]
  const overlapEntries = [
    { id: 1, startMs: 1000, endMs: 4000, code: "A1" },
    { id: 2, startMs: 2000, endMs: 3000, code: "B2" },
  ];
  const overlapResolved = TC.resolveTimeline(overlapEntries, 6000);
  assert.deepEqual(TC.computeGapIntervals(overlapResolved, 6000), [[4000, 6000]]);

  // Unsorted input resolves deterministically by (startMs, id)
  const unsorted = [
    { id: 2, startMs: 2000, endMs: null, code: "B2" },
    { id: 1, startMs: 500, endMs: null, code: "A1" },
  ];
  const res = TC.resolveTimeline(unsorted, 4000);
  assert.equal(res[0].code, "A1");
  assert.equal(res[0].computedEndMs, 2000);
  assert.equal(res[1].computedEndMs, 4000);
});

test("G2-06: resolveEffectiveTimeline matches backend overlap/clear precedence", () => {
  // Dual-timestamp clip cut in the middle by a later clear-screen marker
  const cutByClear = TC.resolveTimeline(
    [
      { id: 1, startMs: 0, endMs: 10000, code: "A1" },
      { id: 2, startMs: 3000, endMs: null, code: "" },
    ],
    10000
  );
  const effClear = TC.resolveEffectiveTimeline(cutByClear, 10000);
  assert.deepEqual(
    effClear.map((e) => [e.id, e.startMs, e.computedEndMs, e.code]),
    [
      [1, 0, 3000, "A1"],
      [2, 3000, 10000, ""],
    ]
  );
  assert.deepEqual(TC.computeGapIntervals(cutByClear, 10000), [[3000, 10000]]);

  // Nested overlap splits outer clip into before + inner + after segments
  const nested = TC.resolveTimeline(
    [
      { id: 1, startMs: 1000, endMs: 6000, code: "A1" },
      { id: 2, startMs: 2500, endMs: 4000, code: "B2" },
    ],
    8000
  );
  const effNested = TC.resolveEffectiveTimeline(nested, 8000);
  assert.deepEqual(
    effNested.map((e) => [e.id, e.startMs, e.computedEndMs, e.code]),
    [
      [1, 1000, 2500, "A1"],
      [2, 2500, 4000, "B2"],
      [1, 4000, 6000, "A1"],
    ]
  );
  assert.deepEqual(TC.computeGapIntervals(nested, 8000), [[6000, 8000]]);
});
