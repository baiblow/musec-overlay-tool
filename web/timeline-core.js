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

  // === Non-destructive single-video EDL dual-coordinate & ripple helpers (Spec 011) ===
  const MIN_VIDEO_CLIP_MS = 200;
  const MAX_VIDEO_CLIPS = 50;

  function createDefaultClips(sourceDurationMs) {
    const dur = Math.round(Number(sourceDurationMs) || 0);
    if (!Number.isFinite(dur) || dur <= 0) return [];
    return [{ id: "clip_1", sourceStartMs: 0, sourceEndMs: dur }];
  }

  function getClipOutputRanges(clips) {
    const list = Array.isArray(clips) ? clips : [];
    const ranges = [];
    let cursor = 0;
    for (let i = 0; i < list.length; i++) {
      const c = list[i];
      const s0 = Math.max(0, Math.round(Number(c.sourceStartMs) || 0));
      const s1 = Math.max(s0, Math.round(Number(c.sourceEndMs) || 0));
      const dur = s1 - s0;
      if (dur <= 0) continue;
      ranges.push({
        id: String(c.id || `clip_${i + 1}`),
        sourceStartMs: s0,
        sourceEndMs: s1,
        outputStartMs: cursor,
        outputEndMs: cursor + dur,
        durationMs: dur,
      });
      cursor += dur;
    }
    return ranges;
  }

  function getOutputDurationMs(clips, fallbackMs = 0) {
    const ranges = getClipOutputRanges(clips);
    if (ranges.length === 0) {
      return Math.max(0, Math.round(Number(fallbackMs) || 0));
    }
    return ranges[ranges.length - 1].outputEndMs;
  }

  function isEditPlanModified(clips, audioOpts, sourceDurationMs) {
    const opts = audioOpts || {};
    if (opts.muted) return true;
    const vol = typeof opts.volume === "number" && Number.isFinite(opts.volume) ? opts.volume : 1.0;
    if (Math.abs(vol - 1.0) > 1e-4) return true;
    if ((Number(opts.fadeInMs) || 0) > 0) return true;
    if ((Number(opts.fadeOutMs) || 0) > 0) return true;

    const srcDur = Math.round(Number(sourceDurationMs) || 0);
    const ranges = getClipOutputRanges(clips);
    if (srcDur <= 0 || ranges.length === 0) return false;
    if (ranges.length !== 1) return true;
    return ranges[0].sourceStartMs > 0 || ranges[0].sourceEndMs < srcDur;
  }

  function outputToSourceMs(clips, outMs) {
    const ranges = getClipOutputRanges(clips);
    if (ranges.length === 0) return null;
    const total = ranges[ranges.length - 1].outputEndMs;
    const clamped = Math.max(0, Math.min(total, Math.round(Number(outMs) || 0)));
    for (let i = 0; i < ranges.length; i++) {
      const r = ranges[i];
      if (clamped < r.outputEndMs || i === ranges.length - 1) {
        const localOffset = Math.max(0, Math.min(r.durationMs, clamped - r.outputStartMs));
        return {
          sourceMs: r.sourceStartMs + localOffset,
          clipIndex: i,
          clip: r,
        };
      }
    }
    const last = ranges[ranges.length - 1];
    return { sourceMs: last.sourceEndMs, clipIndex: ranges.length - 1, clip: last };
  }

  function mapSourcePointToOutput(clips, srcMs) {
    const ranges = getClipOutputRanges(clips);
    if (ranges.length === 0) {
      return { outputMs: Math.max(0, Math.round(Number(srcMs) || 0)), inKept: true, clipIndex: -1 };
    }
    const target = Math.max(0, Math.round(Number(srcMs) || 0));
    for (let i = 0; i < ranges.length; i++) {
      const r = ranges[i];
      if (target < r.sourceStartMs) {
        return { outputMs: r.outputStartMs, inKept: false, clipIndex: i };
      }
      if (target <= r.sourceEndMs) {
        return {
          outputMs: r.outputStartMs + (target - r.sourceStartMs),
          inKept: true,
          clipIndex: i,
        };
      }
    }
    const last = ranges[ranges.length - 1];
    return { outputMs: last.outputEndMs, inKept: false, clipIndex: ranges.length - 1 };
  }

  function sourceToOutputMs(clips, srcMs) {
    return mapSourcePointToOutput(clips, srcMs).outputMs;
  }

  function _makeUniqueClipId(existingClips, prefix = "clip_") {
    const used = new Set((existingClips || []).map((c) => String(c.id || "")));
    let n = existingClips ? existingClips.length + 1 : 1;
    while (used.has(`${prefix}${n}`)) n += 1;
    return `${prefix}${n}`;
  }

  function splitClipAtOutputMs(clips, outMs, minClipMs = MIN_VIDEO_CLIP_MS) {
    const ranges = getClipOutputRanges(clips);
    if (ranges.length === 0) {
      return { ok: false, clips: [], reason: "请先加载源视频。" };
    }
    if (ranges.length >= MAX_VIDEO_CLIPS) {
      return { ok: false, clips: clips.map((c) => ({ ...c })), reason: `最多支持保留 ${MAX_VIDEO_CLIPS} 段视频片段。` };
    }
    const minLen = Math.max(50, Math.round(Number(minClipMs) || MIN_VIDEO_CLIP_MS));
    const cut = Math.round(Number(outMs) || 0);
    for (let i = 0; i < ranges.length; i++) {
      const r = ranges[i];
      if (cut > r.outputStartMs && cut < r.outputEndMs) {
        const leftDur = cut - r.outputStartMs;
        const rightDur = r.outputEndMs - cut;
        if (leftDur < minLen || rightDur < minLen) {
          return {
            ok: false,
            clips: clips.map((c) => ({ ...c })),
            reason: `切点太靠近片段边缘（每段至少保留 ${(minLen / 1000).toFixed(2)} 秒）。`,
          };
        }
        const splitSrc = r.sourceStartMs + leftDur;
        const rightId = _makeUniqueClipId(ranges);
        const next = [];
        for (let j = 0; j < ranges.length; j++) {
          const item = ranges[j];
          if (j === i) {
            next.push({ id: item.id, sourceStartMs: item.sourceStartMs, sourceEndMs: splitSrc });
            next.push({ id: rightId, sourceStartMs: splitSrc, sourceEndMs: item.sourceEndMs });
          } else {
            next.push({ id: item.id, sourceStartMs: item.sourceStartMs, sourceEndMs: item.sourceEndMs });
          }
        }
        return { ok: true, clips: next, leftId: r.id, rightId };
      }
    }
    return { ok: false, clips: clips.map((c) => ({ ...c })), reason: "请将播放头移到视频片段内部再分割。" };
  }

  function deleteClipRipple(clips, clipId) {
    const ranges = getClipOutputRanges(clips);
    if (ranges.length <= 1) {
      return { ok: false, clips: clips.map((c) => ({ ...c })), reason: "至少保留 1 段有效视频。" };
    }
    const idx = ranges.findIndex((r) => r.id === String(clipId));
    if (idx < 0) {
      return { ok: false, clips: clips.map((c) => ({ ...c })), reason: "请先在视频轨选中要删除的片段。" };
    }
    const next = ranges
      .filter((_, i) => i !== idx)
      .map((r) => ({ id: r.id, sourceStartMs: r.sourceStartMs, sourceEndMs: r.sourceEndMs }));
    return { ok: true, clips: next, deletedIndex: idx };
  }

  function trimClipEdge(clips, clipId, edge, deltaMs, sourceDurationMs, minClipMs = MIN_VIDEO_CLIP_MS) {
    const ranges = getClipOutputRanges(clips);
    const idx = ranges.findIndex((r) => r.id === String(clipId));
    if (idx < 0) {
      return { ok: false, clips: clips.map((c) => ({ ...c })), reason: "未找到要裁剪的视频片段。" };
    }
    const srcDur = Math.max(0, Math.round(Number(sourceDurationMs) || 0));
    const cur = ranges[idx];
    const effectiveMin = Math.min(Math.max(50, Math.round(Number(minClipMs) || MIN_VIDEO_CLIP_MS)), cur.durationMs);
    const delta = Math.round(Number(deltaMs) || 0);
    const prevEnd = idx > 0 ? ranges[idx - 1].sourceEndMs : 0;
    const nextStart = idx + 1 < ranges.length ? ranges[idx + 1].sourceStartMs : Math.max(srcDur, cur.sourceEndMs);

    let newStart = cur.sourceStartMs;
    let newEnd = cur.sourceEndMs;
    if (edge === "start") {
      newStart = Math.max(prevEnd, Math.min(cur.sourceEndMs - effectiveMin, cur.sourceStartMs + delta));
    } else if (edge === "end") {
      newEnd = Math.min(nextStart, Math.max(cur.sourceStartMs + effectiveMin, cur.sourceEndMs + delta));
    } else {
      return { ok: false, clips: clips.map((c) => ({ ...c })), reason: "无效裁剪边。" };
    }

    if (newStart === cur.sourceStartMs && newEnd === cur.sourceEndMs) {
      return { ok: false, clips: ranges.map((r) => ({ id: r.id, sourceStartMs: r.sourceStartMs, sourceEndMs: r.sourceEndMs })), changed: false };
    }
    const next = ranges.map((r, i) =>
      i === idx
        ? { id: r.id, sourceStartMs: newStart, sourceEndMs: newEnd }
        : { id: r.id, sourceStartMs: r.sourceStartMs, sourceEndMs: r.sourceEndMs }
    );
    return { ok: true, clips: next, changed: true };
  }

  function trimToInOutAtOutputMs(clips, edge, outMs, minClipMs = MIN_VIDEO_CLIP_MS) {
    const ranges = getClipOutputRanges(clips);
    if (ranges.length === 0) {
      return { ok: false, clips: [], reason: "请先加载源视频。" };
    }
    const total = ranges[ranges.length - 1].outputEndMs;
    const minLen = Math.min(Math.max(50, Math.round(Number(minClipMs) || MIN_VIDEO_CLIP_MS)), total);
    const cut = Math.max(0, Math.min(total, Math.round(Number(outMs) || 0)));

    if (edge === "in") {
      if (cut <= 0) return { ok: false, clips: clips.map((c) => ({ ...c })), reason: "播放头已在片头位置。" };
      if (total - cut < minLen) {
        return { ok: false, clips: clips.map((c) => ({ ...c })), reason: `至少保留 ${(minLen / 1000).toFixed(2)} 秒有效视频。` };
      }
      const next = [];
      for (const r of ranges) {
        if (r.outputEndMs <= cut) continue;
        if (r.outputStartMs < cut && cut < r.outputEndMs) {
          const trimSrc = r.sourceStartMs + (cut - r.outputStartMs);
          if (r.sourceEndMs - trimSrc >= minLen || ranges[ranges.length - 1].id !== r.id) {
            if (r.sourceEndMs > trimSrc) {
              next.push({ id: r.id, sourceStartMs: trimSrc, sourceEndMs: r.sourceEndMs });
            }
          }
        } else {
          next.push({ id: r.id, sourceStartMs: r.sourceStartMs, sourceEndMs: r.sourceEndMs });
        }
      }
      if (next.length === 0 || getOutputDurationMs(next) < minLen) {
        return { ok: false, clips: clips.map((c) => ({ ...c })), reason: "至少保留 1 段有效视频。" };
      }
      return { ok: true, clips: next };
    }

    if (edge === "out") {
      if (cut >= total) return { ok: false, clips: clips.map((c) => ({ ...c })), reason: "播放头已在片尾位置。" };
      if (cut < minLen) {
        return { ok: false, clips: clips.map((c) => ({ ...c })), reason: `至少保留 ${(minLen / 1000).toFixed(2)} 秒有效视频。` };
      }
      const next = [];
      for (const r of ranges) {
        if (r.outputStartMs >= cut) break;
        if (r.outputStartMs < cut && cut < r.outputEndMs) {
          const trimSrc = r.sourceStartMs + (cut - r.outputStartMs);
          if (trimSrc > r.sourceStartMs) {
            next.push({ id: r.id, sourceStartMs: r.sourceStartMs, sourceEndMs: trimSrc });
          }
        } else {
          next.push({ id: r.id, sourceStartMs: r.sourceStartMs, sourceEndMs: r.sourceEndMs });
        }
      }
      if (next.length === 0 || getOutputDurationMs(next) < minLen) {
        return { ok: false, clips: clips.map((c) => ({ ...c })), reason: "至少保留 1 段有效视频。" };
      }
      return { ok: true, clips: next };
    }

    return { ok: false, clips: clips.map((c) => ({ ...c })), reason: "无效入出点方向。" };
  }

  function remapTimelineEventsForEdit(events, oldClips, newClips) {
    const list = Array.isArray(events) ? events : [];
    if (list.length === 0) return [];
    const oldRanges = getClipOutputRanges(oldClips);
    const newRanges = getClipOutputRanges(newClips);
    if (oldRanges.length === 0 || newRanges.length === 0) {
      return list.map((e) => ({ ...e }));
    }

    const oldTotalMs = oldRanges[oldRanges.length - 1].outputEndMs;
    const resolved = resolveTimeline(list, oldTotalMs);
    let maxId = 0;
    for (const ev of list) {
      if (typeof ev.id === "number" && ev.id > maxId) maxId = ev.id;
    }

    const mapped = [];
    for (const ev of resolved) {
      const evStart = Math.max(0, Math.round(Number(ev.startMs) || 0));
      const evEndRaw = ev.computedEndMs != null ? Math.round(Number(ev.computedEndMs)) : oldTotalMs;
      const evEnd = Math.max(evStart, Math.min(oldTotalMs, evEndRaw));
      if (evEnd <= evStart) continue;

      // Project [evStart, evEnd] from old output space -> source space sub-intervals
      const srcPieces = [];
      for (const r of oldRanges) {
        if (r.outputEndMs <= evStart) continue;
        if (r.outputStartMs >= evEnd) break;
        const ovStart = Math.max(evStart, r.outputStartMs);
        const ovEnd = Math.min(evEnd, r.outputEndMs);
        if (ovEnd > ovStart) {
          srcPieces.push([
            r.sourceStartMs + (ovStart - r.outputStartMs),
            r.sourceStartMs + (ovEnd - r.outputStartMs),
          ]);
        }
      }
      if (srcPieces.length === 0) continue;

      // Intersect source sub-intervals with newClips -> new output space intervals
      const newOutPieces = [];
      for (const [sp0, sp1] of srcPieces) {
        for (const nr of newRanges) {
          if (nr.sourceEndMs <= sp0) continue;
          if (nr.sourceStartMs >= sp1) break;
          const is0 = Math.max(sp0, nr.sourceStartMs);
          const is1 = Math.min(sp1, nr.sourceEndMs);
          if (is1 > is0) {
            newOutPieces.push([
              nr.outputStartMs + (is0 - nr.sourceStartMs),
              nr.outputStartMs + (is1 - nr.sourceStartMs),
            ]);
          }
        }
      }
      if (newOutPieces.length === 0) continue;

      const mergedOut = mergeIntervals(newOutPieces);
      for (let pIdx = 0; pIdx < mergedOut.length; pIdx++) {
        const [ns, ne] = mergedOut[pIdx];
        if (ne <= ns) continue;
        const keepOriginalId = pIdx === 0;
        const pieceId = keepOriginalId ? ev.id : ++maxId;
        mapped.push({
          ...ev,
          id: pieceId,
          startMs: ns,
          endMs: ev.endMs == null ? null : ne,
          _mappedEndMs: ne,
        });
      }
    }

    mapped.sort((a, b) => a.startMs - b.startMs || a.id - b.id);

    // For single-timestamp entries (endMs === null), if a following entry was deleted leaving a true gap
    // before the next surviving entry (or before end), ensure explicit endMs only if there was a clear gap.
    const out = [];
    for (let i = 0; i < mapped.length; i++) {
      const cur = mapped[i];
      // Deduplicate consecutive empty clear markers at the exact same timestamp
      if (
        cur.code === "" &&
        out.length > 0 &&
        out[out.length - 1].code === "" &&
        out[out.length - 1].startMs === cur.startMs
      ) {
        continue;
      }
      const clean = {
        id: cur.id,
        startMs: cur.startMs,
        endMs: cur.endMs,
        code: cur.code,
        fromQueue: Boolean(cur.fromQueue),
      };
      out.push(clean);
    }
    return out;
  }

  const api = {
    TL_MIN_PX_PER_SEC,
    TL_MAX_PX_PER_SEC,
    TL_RIGHT_PAD_PX,
    MIN_MAJOR_PX,
    RULER_STEPS,
    MIN_VIDEO_CLIP_MS,
    MAX_VIDEO_CLIPS,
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
    createDefaultClips,
    getClipOutputRanges,
    getOutputDurationMs,
    isEditPlanModified,
    outputToSourceMs,
    mapSourcePointToOutput,
    sourceToOutputMs,
    splitClipAtOutputMs,
    deleteClipRipple,
    trimClipEdge,
    trimToInOutAtOutputMs,
    remapTimelineEventsForEdit,
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  } else {
    root.MusecTimelineCore = api;
  }
})(typeof window !== "undefined" ? window : globalThis);
