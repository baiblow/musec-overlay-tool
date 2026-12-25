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

test("Spec 011 AC-1: dual-coordinate mapping, split, trim, in/out, and ripple delete", () => {
  // 10s source video -> split at 3s and 6s -> delete middle [3s..6s] -> 7s output
  const init = TC.createDefaultClips(10000);
  assert.equal(TC.getOutputDurationMs(init), 10000);
  assert.equal(TC.isEditPlanModified(init, { volume: 1, muted: false, fadeInMs: 0, fadeOutMs: 0 }, 10000), false);

  const s1 = TC.splitClipAtOutputMs(init, 3000);
  assert.equal(s1.ok, true);
  assert.equal(s1.clips.length, 2);

  // Split too close to edge (<200ms) is rejected
  assert.equal(TC.splitClipAtOutputMs(s1.clips, 3100, 200).ok, false);

  const s2 = TC.splitClipAtOutputMs(s1.clips, 6000);
  assert.equal(s2.ok, true);
  assert.equal(s2.clips.length, 3);

  // Delete middle clip [3000..6000]
  const middleId = s2.clips[1].id;
  const del = TC.deleteClipRipple(s2.clips, middleId);
  assert.equal(del.ok, true);
  assert.equal(del.clips.length, 2);
  assert.equal(TC.getOutputDurationMs(del.clips), 7000);
  assert.equal(TC.isEditPlanModified(del.clips, {}, 10000), true);

  // Dual-coordinate round-trip on kept segments [0..3000] + [6000..10000]
  assert.equal(TC.outputToSourceMs(del.clips, 0).sourceMs, 0);
  assert.equal(TC.outputToSourceMs(del.clips, 2500).sourceMs, 2500);
  assert.equal(TC.outputToSourceMs(del.clips, 3000).sourceMs, 6000);
  assert.equal(TC.outputToSourceMs(del.clips, 5000).sourceMs, 8000);
  assert.equal(TC.outputToSourceMs(del.clips, 7000).sourceMs, 10000);

  assert.equal(TC.sourceToOutputMs(del.clips, 1500), 1500);
  assert.equal(TC.sourceToOutputMs(del.clips, 4500), 3000); // deleted gap snaps to seam
  assert.equal(TC.sourceToOutputMs(del.clips, 8500), 5500);

  // Trim edge: extend first clip end back into deleted gap (+1000ms -> [0..4000]), clamped before nextStart (6000)
  const tr = TC.trimClipEdge(del.clips, del.clips[0].id, "end", 1000, 10000);
  assert.equal(tr.ok, true);
  assert.equal(tr.clips[0].sourceEndMs, 4000);
  const trOver = TC.trimClipEdge(tr.clips, tr.clips[0].id, "end", 5000, 10000);
  assert.equal(trOver.clips[0].sourceEndMs, 6000);

  // Cannot delete when only 1 clip remains
  assert.equal(TC.deleteClipRipple(init, init[0].id).ok, false);

  // Trim In / Out shortcuts at outputMs
  const cutIn = TC.trimToInOutAtOutputMs(del.clips, "in", 1000);
  assert.equal(cutIn.ok, true);
  assert.equal(TC.getOutputDurationMs(cutIn.clips), 6000);
  assert.equal(cutIn.clips[0].sourceStartMs, 1000);

  const cutOut = TC.trimToInOutAtOutputMs(cutIn.clips, "out", 4000);
  assert.equal(cutOut.ok, true);
  assert.equal(TC.getOutputDurationMs(cutOut.clips), 4000);
  assert.equal(cutOut.clips[1].sourceEndMs, 8000);
});

test("Spec 011 AC-1: remapTimelineEventsForEdit removes deleted stickers, trims spanning ones, and shifts tail", () => {
  const oldClips = [
    { id: "c1", sourceStartMs: 0, sourceEndMs: 3000 },
    { id: "c2", sourceStartMs: 3000, sourceEndMs: 6000 },
    { id: "c3", sourceStartMs: 6000, sourceEndMs: 10000 },
  ];
  const newClips = [
    { id: "c1", sourceStartMs: 0, sourceEndMs: 3000 },
    { id: "c3", sourceStartMs: 6000, sourceEndMs: 10000 },
  ];

  // Dual-timestamp events:
  // id 1: [500..2000] fully before -> stays [500..2000]
  // id 2: [2500..4000] crosses cut start -> truncated to [2500..3000]
  // id 3: [3500..5500] completely inside deleted clip -> removed
  // id 4: [5000..7500] crosses cut end -> starts at seam [3000..4500]
  // id 5: [8000..9000] after deleted clip -> shifted -3000ms to [5000..6000]
  const events = [
    { id: 1, startMs: 500, endMs: 2000, code: "A4" },
    { id: 2, startMs: 2500, endMs: 4000, code: "B4" },
    { id: 3, startMs: 3500, endMs: 5500, code: "C5" },
    { id: 4, startMs: 5000, endMs: 7500, code: "D5" },
    { id: 5, startMs: 8000, endMs: 9000, code: "E5" },
  ];

  const remapped = TC.remapTimelineEventsForEdit(events, oldClips, newClips);
  assert.deepEqual(
    remapped.map((e) => [e.code, e.startMs, e.endMs]),
    [
      ["A4", 500, 2000],
      ["B4", 2500, 3000],
      ["D5", 3000, 4500],
      ["E5", 5000, 6000],
    ]
  );

  // Single-timestamp LRC events also ripple cleanly
  const lrc = [
    { id: 10, startMs: 1000, endMs: null, code: "A4" },
    { id: 11, startMs: 4000, endMs: null, code: "C5" },
    { id: 12, startMs: 7000, endMs: null, code: "E5" },
  ];
  const lrcMapped = TC.remapTimelineEventsForEdit(lrc, oldClips, newClips);
  assert.deepEqual(
    lrcMapped.map((e) => [e.code, e.startMs, e.endMs]),
    [
      ["A4", 1000, null],
      ["C5", 3000, null],
      ["E5", 4000, null],
    ]
  );
});
