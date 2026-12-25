"""Unified timeline parser supporting both dual timestamps (.srt) and single timestamps (.lrc/.txt).

Implements Constitution C5/C6 and Spec 003:
- Decode UTF-8 / UTF-8-BOM (utf-8-sig), falling back to GBK / GB18030.
- Dual timestamps (e.g. `00:00:01,000 --> 00:00:02,500`): preserve explicit [start_ms, end_ms].
- Single timestamps (e.g. `.lrc` `[00:01.00]A1`, plain `00:01.500 A1`, or single-ts `.srt` blocks):
  treat as start_ms and seamlessly extend end_ms to the next entry's start_ms.
- Trailing single timestamp extends to `default_end_ms` (source video duration when known),
  or stays `end_ms=None` until the renderer supplies video duration.
- Empty code entries act as manual screen-clear markers: they terminate preceding
  single-timestamp entries / carve out overlapping intervals, then leave clean transparent gaps
  without reporting bogus missing codes.
- Overlapping segments are resolved deterministically: later-starting entries override earlier
  ones during the overlapping window, emitting non-fatal warnings.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import re

from app.models import SrtParseResult, TimelineEvent

_TS_CORE = r"(?:(\d+):)?(\d+):(\d{2})(?:[,.](\d{1,3}))?"
_TS_NON_CAP = r"(?:\d+:)?\d+:\d{2}(?:[,.]\d{1,3})?"
_DUAL_RANGE_RE = re.compile(rf"^\s*{_TS_CORE}\s*-->\s*{_TS_CORE}(?:\s+.*)?$")
_LRC_PREFIX_RE = re.compile(rf"^((?:\s*\[{_TS_NON_CAP}\])+)(.*)$")
_LRC_TAG_RE = re.compile(rf"\[{_TS_CORE}\]")
_LRC_META_RE = re.compile(r"^\s*\[([a-zA-Z][a-zA-Z0-9_-]*):([^\]]*)\]\s*$")
_SINGLE_LINE_RE = re.compile(rf"^\s*{_TS_CORE}(?:[ \t]+(.*))?$")

# Shared clear-screen keywords aligned with frontend web/app.js CLEAR_TOKENS.
CLEAR_SCREEN_TOKENS: frozenset[str] = frozenset({"-", "空", "清屏", "clear", "none", "blank"})
_LAYOUT_META_PREFIX = "[gvmtct-layout:"
_VALID_LAYOUT_MODES = frozenset({"ratio", "width", "height", "box"})


def extract_layout_meta(text: str) -> dict[str, int | float | str] | None:
    """Extract optional `[gvmtct-layout:x=...,y=...,mode=...,ratio=...,w=...,h=...]` header metadata."""
    lines = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    for raw_line in lines[:20]:
        trimmed = raw_line.strip()
        if not (trimmed.startswith(_LAYOUT_META_PREFIX) and trimmed.endswith("]")):
            continue
        inner = trimmed[len(_LAYOUT_META_PREFIX) : -1]
        snap: dict[str, int | float | str] = {}
        for pair in inner.split(","):
            if "=" not in pair:
                continue
            key, val = pair.split("=", 1)
            key = key.strip()
            val = val.strip()
            if key == "mode" and val in _VALID_LAYOUT_MODES:
                snap["mode"] = val
            elif key in ("x", "y", "w", "h"):
                try:
                    num = float(val)
                except ValueError:
                    continue
                if math.isfinite(num):
                    rounded = int(round(num))
                    if key in ("w", "h") and rounded < 1:
                        continue
                    snap[key] = rounded
            elif key == "ratio":
                try:
                    num = float(val)
                except ValueError:
                    continue
                if math.isfinite(num) and num >= 0.05:
                    snap["ratio"] = num
        if snap:
            return snap
    return None


def is_clear_code(code: str) -> bool:
    """Return True if a timeline code represents an empty or explicit screen-clear marker."""
    stripped = code.strip()
    return not stripped or stripped.casefold() in CLEAR_SCREEN_TOKENS


def normalize_timeline_code(code: str) -> str:
    """Normalize explicit clear-screen keywords to empty string; strip regular codes."""
    stripped = code.strip()
    return "" if (not stripped or stripped.casefold() in CLEAR_SCREEN_TOKENS) else stripped


@dataclass
class _RawEntry:
    order: int
    start_ms: int
    end_ms: int | None
    code: str


def _groups_to_ms(hours_s: str | None, minutes_s: str, seconds_s: str, frac_s: str | None) -> int | None:
    hours = int(hours_s) if hours_s is not None else 0
    minutes = int(minutes_s)
    seconds = int(seconds_s)
    if seconds >= 60:
        return None
    if hours_s is not None and minutes >= 60:
        return None
    millis = int(frac_s.ljust(3, "0")[:3]) if frac_s is not None else 0
    return ((hours * 3600 + minutes * 60 + seconds) * 1000) + millis


def _is_any_timestamp_line(line: str) -> bool:
    return bool(
        _LRC_PREFIX_RE.match(line)
        or _DUAL_RANGE_RE.match(line)
        or _SINGLE_LINE_RE.match(line)
    )


def _is_next_non_empty_timestamp(lines: list[str], start_idx: int) -> bool:
    for idx in range(start_idx, len(lines)):
        stripped = lines[idx].strip()
        if not stripped:
            continue
        return _is_any_timestamp_line(stripped)
    return False


def _consume_block_body(lines: list[str], start_idx: int) -> tuple[str, int]:
    """Consume subtitle body lines after a timestamp line until blank/next entry boundary."""
    body: list[str] = []
    idx = start_idx
    total = len(lines)
    while idx < total:
        raw = lines[idx]
        stripped = raw.strip()
        if not stripped:
            break
        if _is_any_timestamp_line(stripped) or _LRC_META_RE.match(stripped):
            break
        # If a pure-digit line sits right before another timestamp line, it's the next SRT index.
        if stripped.isdigit() and idx + 1 < total and _is_any_timestamp_line(lines[idx + 1].strip()):
            break
        body.append(raw)
        idx += 1
    return "\n".join(body).strip(), idx


def _resolve_single_end_times(
    raw_entries: list[_RawEntry],
    default_end_ms: int | None,
) -> tuple[list[TimelineEvent], list[str]]:
    """Fill missing end_ms for single-timestamp entries using next entry's start_ms or video end."""
    if not raw_entries:
        return [], []

    ordered = sorted(raw_entries, key=lambda e: (e.start_ms, e.order))
    resolved: list[TimelineEvent] = []
    warnings: list[str] = []

    count = len(ordered)
    for idx, entry in enumerate(ordered):
        if entry.end_ms is not None:
            resolved.append(
                TimelineEvent(
                    index=idx + 1,
                    start_ms=entry.start_ms,
                    end_ms=entry.end_ms,
                    code=entry.code,
                    explicit_end=True,
                )
            )
            continue

        # Single-timestamp entry: ignore if starting past known video duration.
        if default_end_ms is not None and entry.start_ms >= default_end_ms:
            if entry.code:
                warnings.append(
                    f"单时间戳（{entry.code}，{entry.start_ms}ms）已超出视频总时长"
                    f"（{default_end_ms}ms），已跳过。"
                )
            continue

        # Seamlessly extend until the next entry's start_ms (clamped to video end when known).
        if idx + 1 < count:
            next_start = ordered[idx + 1].start_ms
            if next_start <= entry.start_ms:
                if entry.code:
                    warnings.append(
                        f"时间点 {entry.start_ms}ms 存在重复的单时间戳记录，编码「{entry.code}」被同起点后一条覆盖。"
                    )
                continue
            clamped_end = min(next_start, default_end_ms) if default_end_ms is not None else next_start
            resolved.append(
                TimelineEvent(
                    index=idx + 1,
                    start_ms=entry.start_ms,
                    end_ms=clamped_end,
                    code=entry.code,
                    explicit_end=False,
                )
            )
            continue

        # Last entry is single-timestamp: extend to end of video (default_end_ms) if known.
        # Keep trailing empty clear-screen entries when default_end_ms is None so _resolve_overlaps
        # can still truncate earlier overlapping dual-timestamp segments before stripping empty codes.
        if default_end_ms is not None:
            resolved.append(
                TimelineEvent(
                    index=idx + 1,
                    start_ms=entry.start_ms,
                    end_ms=default_end_ms,
                    code=entry.code,
                    explicit_end=False,
                )
            )
        else:
            resolved.append(
                TimelineEvent(
                    index=idx + 1,
                    start_ms=entry.start_ms,
                    end_ms=None,
                    code=entry.code,
                    explicit_end=False,
                )
            )

    return resolved, warnings


def _end_value(end_ms: int | None) -> float:
    return math.inf if end_ms is None else float(end_ms)


def _resolve_overlaps(
    events: list[TimelineEvent],
    *,
    keep_clear_events: bool = False,
) -> tuple[list[TimelineEvent], list[str]]:
    """Resolve overlapping intervals so later-starting entries win in overlapping ranges.

    Empty-code segments participate in overlap resolution so manual clear-screen entries
    accurately truncate/cut earlier overlapping visuals. By default they are removed before
    return; when keep_clear_events=True (editable table import), they are preserved in place.
    """
    if len(events) <= 1:
        kept = list(events) if keep_clear_events else [e for e in events if e.code]
        return [
            TimelineEvent(
                index=idx,
                start_ms=e.start_ms,
                end_ms=e.end_ms,
                code=e.code,
                explicit_end=e.explicit_end,
            )
            for idx, e in enumerate(kept, start=1)
        ], []

    ordered = sorted(events, key=lambda e: (e.start_ms, e.index))
    resolved: list[TimelineEvent] = []
    warnings: list[str] = []

    for incoming in ordered:
        inc_start = incoming.start_ms
        inc_end = _end_value(incoming.end_ms)
        next_resolved: list[TimelineEvent] = []

        for existing in resolved:
            ex_start = existing.start_ms
            ex_end = _end_value(existing.end_ms)
            if ex_end <= inc_start or ex_start >= inc_end:
                next_resolved.append(existing)
                continue

            if existing.code:
                inc_label = incoming.code if incoming.code else "清屏留白"
                ex_end_text = "片尾" if existing.end_ms is None else f"{existing.end_ms}ms"
                inc_end_text = "片尾" if incoming.end_ms is None else f"{incoming.end_ms}ms"
                warnings.append(
                    f"时间轴重叠：片段 #{incoming.index}（{inc_label}，{inc_start}ms-{inc_end_text}）"
                    f"覆盖了片段 #{existing.index}（{existing.code}，{ex_start}ms-{ex_end_text}）的重叠时段。"
                )

            if ex_start < inc_start:
                next_resolved.append(
                    TimelineEvent(
                        index=existing.index,
                        start_ms=ex_start,
                        end_ms=inc_start,
                        code=existing.code,
                        explicit_end=existing.explicit_end,
                    )
                )
            if incoming.end_ms is not None and ex_end > inc_end:
                next_resolved.append(
                    TimelineEvent(
                        index=existing.index,
                        start_ms=incoming.end_ms,
                        end_ms=existing.end_ms,
                        code=existing.code,
                        explicit_end=existing.explicit_end,
                    )
                )

        next_resolved.append(incoming)
        next_resolved.sort(key=lambda e: (e.start_ms, _end_value(e.end_ms)))
        resolved = next_resolved

    filtered = resolved if keep_clear_events else [ev for ev in resolved if ev.code]
    visible_events = [
        TimelineEvent(
            index=idx,
            start_ms=e.start_ms,
            end_ms=e.end_ms,
            code=e.code,
            explicit_end=e.explicit_end,
        )
        for idx, e in enumerate(filtered, start=1)
    ]
    return visible_events, warnings


def parse_srt_text(
    text: str,
    *,
    default_end_ms: int | None = None,
    keep_clear_events: bool = False,
) -> SrtParseResult:
    """Parse dual-timestamp (.srt) and/or single-timestamp (.lrc / plain text) timeline text."""
    normalized = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    layout_meta = extract_layout_meta(normalized)
    if not normalized.strip():
        return SrtParseResult(
            events=[],
            warnings=["时间轴文件为空，将导出不叠加贴图的原视频。"],
            layout_meta=layout_meta,
        )

    lines = normalized.split("\n")
    raw_entries: list[_RawEntry] = []
    warnings: list[str] = []
    order = 0

    idx = 0
    total = len(lines)
    while idx < total:
        stripped = lines[idx].strip()
        if not stripped:
            idx += 1
            continue

        # 1. LRC bracketed single-timestamp tags (supports multiple tags on one line).
        lrc_match = _LRC_PREFIX_RE.match(lines[idx])
        if lrc_match:
            prefix, rest = lrc_match.group(1), normalize_timeline_code(lrc_match.group(2))
            tag_times: list[int] = []
            invalid_tag = False
            for tag in _LRC_TAG_RE.finditer(prefix):
                ms = _groups_to_ms(tag.group(1), tag.group(2), tag.group(3), tag.group(4))
                if ms is None:
                    invalid_tag = True
                    warnings.append(f"第 {idx + 1} 行时间戳超出合法范围，已跳过：{tag.group(0)}")
                else:
                    tag_times.append(ms)
            for ms in tag_times:
                order += 1
                raw_entries.append(_RawEntry(order=order, start_ms=ms, end_ms=None, code=rest))
            if not tag_times and not invalid_tag:
                warnings.append(f"第 {idx + 1} 行时间标签无法识别，已跳过。")
            idx += 1
            continue

        # 2. LRC metadata headers like [ti:...], [ar:...], [al:...], [by:...], [offset:...].
        meta_match = _LRC_META_RE.match(lines[idx])
        if meta_match:
            key = meta_match.group(1).lower()
            value = meta_match.group(2).strip()
            if key == "offset" and value not in ("", "0", "+0", "-0"):
                warnings.append(f"检测到 LRC 全局偏移标签 [offset:{value}]，当前暂不自动偏移时间点。")
            idx += 1
            continue

        # 3. Dual-timestamp range line (standard .srt: start --> end).
        dual_match = _DUAL_RANGE_RE.match(lines[idx])
        if dual_match:
            start_ms = _groups_to_ms(
                dual_match.group(1), dual_match.group(2), dual_match.group(3), dual_match.group(4)
            )
            end_ms = _groups_to_ms(
                dual_match.group(5), dual_match.group(6), dual_match.group(7), dual_match.group(8)
            )
            code, next_idx = _consume_block_body(lines, idx + 1)
            if start_ms is None or end_ms is None:
                warnings.append(f"第 {idx + 1} 行双时间戳超出合法范围，已跳过。")
            elif end_ms <= start_ms:
                warnings.append(
                    f"第 {idx + 1} 行结束时间不晚于开始时间（{start_ms}ms -> {end_ms}ms），已跳过。"
                )
            else:
                order += 1
                # Empty / clear-screen code is preserved so dual-timestamp blocks can act as clear-screen intervals.
                raw_entries.append(
                    _RawEntry(order=order, start_ms=start_ms, end_ms=end_ms, code=normalize_timeline_code(code))
                )
            idx = next_idx
            continue

        # 4. Single-timestamp line (plain `00:00:01,500 A1`, `00:01.50 A1`, bare clear-screen, or SRT single-ts block).
        single_match = _SINGLE_LINE_RE.match(lines[idx])
        if single_match:
            start_ms = _groups_to_ms(
                single_match.group(1), single_match.group(2), single_match.group(3), single_match.group(4)
            )
            inline_code = (single_match.group(5) or "").strip()
            if start_ms is None:
                warnings.append(f"第 {idx + 1} 行时间戳超出合法范围，已跳过。")
                idx += 1
                continue

            if inline_code:
                order += 1
                raw_entries.append(
                    _RawEntry(
                        order=order,
                        start_ms=start_ms,
                        end_ms=None,
                        code=normalize_timeline_code(inline_code),
                    )
                )
                idx += 1
            else:
                body_code, next_idx = _consume_block_body(lines, idx + 1)
                order += 1
                raw_entries.append(
                    _RawEntry(
                        order=order,
                        start_ms=start_ms,
                        end_ms=None,
                        code=normalize_timeline_code(body_code),
                    )
                )
                idx = next_idx
            continue

        # 5. Pure-digit SRT sequence number right before a timestamp line.
        if stripped.isdigit() and _is_next_non_empty_timestamp(lines, idx + 1):
            idx += 1
            continue

        warnings.append(f"第 {idx + 1} 行格式无法识别，已跳过：{stripped}")
        idx += 1

    filled, single_warnings = _resolve_single_end_times(raw_entries, default_end_ms=default_end_ms)
    resolved, overlap_warnings = _resolve_overlaps(filled, keep_clear_events=keep_clear_events)
    warnings.extend(single_warnings)
    warnings.extend(overlap_warnings)
    return SrtParseResult(events=resolved, warnings=warnings, layout_meta=layout_meta)


def parse_srt_bytes(
    raw: bytes,
    *,
    default_end_ms: int | None = None,
    keep_clear_events: bool = False,
) -> SrtParseResult:
    """Decode raw timeline file bytes (UTF-8-SIG / UTF-16 / GBK / GB18030 fallback) and parse events."""
    decode_warnings: list[str] = []
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw.decode("utf-16")
    elif raw.startswith(b"\xef\xbb\xbf"):
        text = raw.decode("utf-8-sig")
    else:
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            try:
                text = raw.decode("gbk")
                decode_warnings.append("检测到时间轴文件为 GBK 编码，已自动转换读取。")
            except UnicodeDecodeError:
                text = raw.decode("gb18030", errors="replace")
                decode_warnings.append("检测到时间轴文件存在异常字符，已按兼容模式读取。")

    result = parse_srt_text(text, default_end_ms=default_end_ms, keep_clear_events=keep_clear_events)
    if decode_warnings:
        return SrtParseResult(
            events=result.events,
            warnings=[*decode_warnings, *result.warnings],
            layout_meta=result.layout_meta,
        )
    return result


def parse_srt_file(
    path: Path,
    *,
    default_end_ms: int | None = None,
    keep_clear_events: bool = False,
) -> SrtParseResult:
    """Read a timeline file (.srt / .lrc / .txt) from disk and parse its events."""
    return parse_srt_bytes(path.read_bytes(), default_end_ms=default_end_ms, keep_clear_events=keep_clear_events)
