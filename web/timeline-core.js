/* Pure, DOM-free timeline math helpers shared by web/app.js and Node unit tests. */
(function (root) {
  "use strict";

  const TL_MIN_PX_PER_SEC = 20;
  const TL_MAX_PX_PER_SEC = 400;
  const TL_RIGHT_PAD_PX = 44;
  const MIN_MAJOR_PX = 58;

  const RULER_STEPS = [
    { major: 0.5, minor: 0.1 },
    { major: 1, minor: 0.2 },
    { major: 2, minor: 0.5 },
    { major: 5, minor: 1 },
    { major: 10, minor: 2 },
    { major: 30, minor: 5 },
    { major: 60, minor: 10 },
    { major: 120, minor: 30 },
    { major: 300, minor: 60 },
    { major: 600, minor: 120 },
    { major: 1800, minor: 300 },
    { major: 3600, minor: 600 },
  ];

  function resolveTimeline(timeline, totalDurMs) {
    const list = Array.isArray(timeline) ? timeline : [];
    const sorted = [...list].sort((a, b) => a.startMs - b.startMs || a.id - b.id);
    const hasDur = typeof totalDurMs === "number" && Number.isFinite(totalDurMs) && totalDurMs > 0;
    return sorted.map((item, idx) => {
      let computedEndMs = item.endMs;
      if (computedEndMs == null) {
        if (idx + 1 < sorted.length) {
          computedEndMs = sorted[idx + 1].startMs;
        } else {
          computedEndMs = hasDur ? totalDurMs : null;
        }
      }
      return { ...item, computedEndMs };
    });
  }

  function getTrackTotalDurationMs(resolved, videoDurationMs) {
    const list = Array.isArray(resolved) ? resolved : [];
    const vidDur = typeof videoDurationMs === "number" && Number.isFinite(videoDurationMs) && videoDurationMs > 0
      ? videoDurationMs
      : 0;
    let maxEntryEnd = 0;
    for (const ev of list) {
      const candidateEnd = ev.computedEndMs != null ? ev.computedEndMs : ev.startMs + 1000;
      if (candidateEnd > maxEntryEnd) maxEntryEnd = candidateEnd;
      if (ev.startMs + 500 > maxEntryEnd) maxEntryEnd = ev.startMs + 500;
    }
    if (vidDur > 0) {
      return Math.max(1000, vidDur, maxEntryEnd);
    }
    if (list.length > 0) {
      return Math.max(2000, maxEntryEnd + 2000);
    }
    return 10000;
  }

  function getFitPxPerSec(totalMs, scrollClientWidth) {
    const scrollW = Number(scrollClientWidth) || 640;
    const usableW = Math.max(240, scrollW - TL_RIGHT_PAD_PX);
    const totalSec = Math.max(1, (Number(totalMs) || 10000) / 1000);
    return usableW / totalSec;
  }

  function getZoomBounds(totalMs, scrollClientWidth) {
    const rawFit = getFitPxPerSec(totalMs, scrollClientWidth);
    const fit = Math.max(0.005, Math.min(TL_MAX_PX_PER_SEC, rawFit));
    return {
      fit,
      min: Math.min(TL_MIN_PX_PER_SEC, fit),
      max: TL_MAX_PX_PER_SEC,
    };
  }

  function getEffectivePxPerSec(statePxPerSec, totalMs, scrollClientWidth) {
    const { fit, min, max } = getZoomBounds(totalMs, scrollClientWidth);
    if (statePxPerSec > 0) {
      return Math.max(min, Math.min(max, statePxPerSec));
    }
    return fit;
  }

  function computeNextZoomPxPerSec(statePxPerSec, factor, totalMs, scrollClientWidth) {
    const { fit, min, max } = getZoomBounds(totalMs, scrollClientWidth);
    const prevPps = statePxPerSec > 0 ? Math.max(min, Math.min(max, statePxPerSec)) : fit;
    const nextPps = Math.max(min, Math.min(max, prevPps * factor));
    if (factor < 1 && nextPps <= fit * 1.001) {
      return { statePxPerSec: 0, effectivePps: fit, prevPps };
    }
    return { statePxPerSec: nextPps, effectivePps: nextPps, prevPps };
  }

  function pickRulerStep(pps) {
    const safePps = Math.max(1e-6, Number(pps) || 1);
    for (const s of RULER_STEPS) {
      if (s.major * safePps >= MIN_MAJOR_PX) {
        return s;
      }
    }
    const major = Math.ceil(MIN_MAJOR_PX / safePps / 3600) * 3600;
    return { major, minor: major / 6 };
  }

  function formatRulerTime(sec, showTenths) {
    const safe = Math.max(0, Number(sec) || 0);
    if (safe >= 3600) {
      const wholeH = Math.round(safe);
      const h = Math.floor(wholeH / 3600);
      const m = Math.floor((wholeH % 3600) / 60);
      const s = wholeH % 60;
      return `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
    }
    const m = Math.floor(safe / 60);
    const rem = safe - m * 60;
    if (showTenths && Math.abs(rem - Math.round(rem)) > 0.01) {
      const sInt = Math.floor(rem);
      const tenths = Math.round((rem - sInt) * 10);
      return `${String(m).padStart(2, "0")}:${String(sInt).padStart(2, "0")}.${tenths}`;
    }
    const whole = Math.round(safe);
    if (whole >= 3600) {
      const h = Math.floor(whole / 3600);
      const rm = Math.floor((whole % 3600) / 60);
      const rs = whole % 60;
      return `${h}:${String(rm).padStart(2, "0")}:${String(rs).padStart(2, "0")}`;
    }
    const wm = Math.floor(whole / 60);
    const ws = whole % 60;
    return `${String(wm).padStart(2, "0")}:${String(ws).padStart(2, "0")}`;
  }

  function computeVisibleTickRange(totalMs, pps, minorStep, scrollLeft, viewportWidth) {
    const safePps = Math.max(1e-6, Number(pps) || 1);
    const safeMinor = Math.max(1e-3, Number(minorStep) || 1);
    const totalSec = Math.max(0, (Number(totalMs) || 0) / 1000);
    const totalTicks = Math.floor(totalSec / safeMinor + 1e-6);
    const vw = Math.max(1, Number(viewportWidth) || 640);
    const sl = Math.max(0, Number(scrollLeft) || 0);
    const buf = Math.max(600, vw);
    const windowMinPx = Math.max(0, sl - buf);
    const windowMaxPx = Math.min(totalSec * safePps + 1, sl + vw + buf);
    const startTick = Math.max(0, Math.floor(windowMinPx / safePps / safeMinor));
    const endTick = Math.min(totalTicks, Math.ceil(windowMaxPx / safePps / safeMinor));
    return { startTick, endTick, totalTicks, windowMinPx, windowMaxPx };
  }

  function mergeIntervals(intervals) {
    if (!Array.isArray(intervals) || intervals.length === 0) return [];
    const sorted = intervals
      .filter((iv) => iv[1] > iv[0])
      .sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    if (sorted.length === 0) return [];
    const merged = [[sorted[0][0], sorted[0][1]]];
    for (let i = 1; i < sorted.length; i++) {
      const prev = merged[merged.length - 1];
      if (sorted[i][0] <= prev[1]) {
        if (sorted[i][1] > prev[1]) prev[1] = sorted[i][1];
      } else {
        merged.push([sorted[i][0], sorted[i][1]]);
      }
    }
    return merged;
  }

  function subtractIntervals(sourceList, blockers) {
    if (!Array.isArray(sourceList) || sourceList.length === 0 || !Array.isArray(blockers) || blockers.length === 0) {
      return Array.isArray(sourceList) ? sourceList : [];
    }
    const result = [];
    for (const [s0, e0] of sourceList) {
      let cursor = s0;
      for (const [b0, b1] of blockers) {
        if (b1 <= cursor) continue;
        if (b0 >= e0) break;
        if (b0 > cursor) result.push([cursor, b0]);
        cursor = Math.max(cursor, b1);
        if (cursor >= e0) break;
      }
      if (cursor < e0) result.push([cursor, e0]);
    }
    return result;
  }

  function resolveEffectiveTimeline(resolved, totalMs) {
    const list = Array.isArray(resolved) ? resolved : [];
    if (list.length === 0) return [];
    const hasTotal = typeof totalMs === "number" && Number.isFinite(totalMs) && totalMs > 0;
    const endVal = (v) => (v == null ? Infinity : v);
    let effective = [];

    for (const raw of list) {
      const incStart = Math.max(0, Number(raw.startMs) || 0);
      const incEnd = raw.computedEndMs != null ? Number(raw.computedEndMs) : hasTotal ? totalMs : null;
      const incEndNum = endVal(incEnd);
      if (incEndNum <= incStart) continue;

      const nextList = [];
      for (const ex of effective) {
        const exStart = ex.startMs;
        const exEndNum = endVal(ex.computedEndMs);
        if (exEndNum <= incStart || exStart >= incEndNum) {
          nextList.push(ex);
          continue;
        }
        if (exStart < incStart) {
          nextList.push({
            ...ex,
            startMs: exStart,
            computedEndMs: incStart,
            endMs: ex.endMs != null ? Math.min(ex.endMs, incStart) : ex.endMs,
          });
        }
        if (incEnd != null && exEndNum > incEndNum) {
          nextList.push({
            ...ex,
            startMs: incEnd,
            computedEndMs: ex.computedEndMs,
          });
        }
      }
      nextList.push({
        ...raw,
        startMs: incStart,
        computedEndMs: incEnd,
      });
      nextList.sort((a, b) => a.startMs - b.startMs || endVal(a.computedEndMs) - endVal(b.computedEndMs));
      effective = nextList;
    }

    return effective;
  }

  function computeGapIntervals(resolved, totalMs) {
    const effective = resolveEffectiveTimeline(resolved, totalMs);
    if (effective.length === 0) return [];
    const clipIntervals = [];
    const rawGapIntervals = [];

    for (const ev of effective) {
      const endMs = ev.computedEndMs != null ? ev.computedEndMs : totalMs;
      if (ev.code) {
        clipIntervals.push([ev.startMs, Math.max(ev.startMs, endMs)]);
      } else if (endMs > ev.startMs) {
        rawGapIntervals.push([ev.startMs, endMs]);
      }
    }

    const mergedClips = mergeIntervals(clipIntervals);
    for (let i = 0; i + 1 < mergedClips.length; i++) {
      if (mergedClips[i + 1][0] > mergedClips[i][1]) {
        rawGapIntervals.push([mergedClips[i][1], mergedClips[i + 1][0]]);
      }
    }
    const lastClipEnd = mergedClips.length > 0 ? mergedClips[mergedClips.length - 1][1] : null;
    if (lastClipEnd != null && lastClipEnd < totalMs) {
      rawGapIntervals.push([lastClipEnd, totalMs]);
    }

    return subtractIntervals(mergeIntervals(rawGapIntervals), mergedClips);
  }

  function clipColorIndex(code, paletteLen) {
    const len = Math.max(1, Number(paletteLen) || 8);
    const key = String(code || "").trim().toLowerCase();
    let hash = 2166136261;
    for (let i = 0; i < key.length; i++) {
      hash ^= key.charCodeAt(i);
      hash = Math.imul(hash, 16777619);
    }
    return Math.abs(hash) % len;
  }

  const api = {
    TL_MIN_PX_PER_SEC,
    TL_MAX_PX_PER_SEC,
    TL_RIGHT_PAD_PX,
    MIN_MAJOR_PX,
    RULER_STEPS,
    resolveTimeline,
    getTrackTotalDurationMs,
    getFitPxPerSec,
    getZoomBounds,
    getEffectivePxPerSec,
    computeNextZoomPxPerSec,
    pickRulerStep,
    formatRulerTime,
    computeVisibleTickRange,
    mergeIntervals,
    subtractIntervals,
    resolveEffectiveTimeline,
    computeGapIntervals,
    clipColorIndex,
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  } else {
    root.MusecTimelineCore = api;
  }
})(typeof window !== "undefined" ? window : globalThis);
