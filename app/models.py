"""Pure-Python domain data models (decoupled from FastAPI/web layer, Constitution C6)."""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
import math
from pathlib import Path
from threading import Event
from typing import Literal

ScaleMode = Literal["ratio", "width", "height", "box"]
AlignMode = Literal["top_left"]
JobStatus = Literal["queued", "running", "completed", "failed"]
PitchRangePreset = Literal["assets", "high", "mid", "low", "all"]
AccidentalMode = Literal["auto", "sharp", "flat", "natural"]
PitchSensitivity = Literal["standard", "fast", "strict"]
PitchTaskStatus = Literal["queued", "running", "completed", "failed", "cancelled"]


@dataclass(frozen=True)
class TimelineEvent:
    """A single normalized timeline segment (code, start_ms, end_ms).

    end_ms is normally an integer; None may only appear for a trailing
    single-timestamp entry parsed without knowing the source video duration yet,
    and is resolved to video_info.duration_ms before rendering.
    """

    index: int
    start_ms: int
    end_ms: int | None
    code: str
    explicit_end: bool = True


@dataclass(frozen=True)
class SrtParseResult:
    """Result of parsing subtitle timeline data."""

    events: list[TimelineEvent] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    layout_meta: dict[str, int | float | str] | None = None


@dataclass(frozen=True)
class LayoutConfig:
    """Overlay placement and scaling parameters (aligned top-left per Constitution C2)."""

    x: int = 0
    y: int = 0
    scale_mode: ScaleMode = "ratio"
    scale_ratio: float = 1.0
    target_width: int | None = None
    target_height: int | None = None
    align: AlignMode = "top_left"

    def validate(self) -> None:
        """Validate layout parameters before asset preparation."""
        if self.align != "top_left":
            raise ValueError(f"不支持的对齐方式：{self.align}")
        if self.scale_mode == "ratio":
            if not math.isfinite(self.scale_ratio) or self.scale_ratio <= 0:
                raise ValueError("缩放比例必须是大于 0 的有限数字（例如 0.5 或 1.0）。")
        elif self.scale_mode == "width":
            if not self.target_width or self.target_width <= 0:
                raise ValueError("选择「指定目标宽度」时，请填写大于 0 的目标宽度（像素）。")
        elif self.scale_mode == "height":
            if not self.target_height or self.target_height <= 0:
                raise ValueError("选择「指定目标高度」时，请填写大于 0 的目标高度（像素）。")
        elif self.scale_mode == "box":
            if not self.target_width or self.target_width <= 0 or not self.target_height or self.target_height <= 0:
                raise ValueError("选择「等比装入目标框」时，目标宽度和目标高度都必须大于 0（像素）。")
        else:
            raise ValueError(f"不支持的缩放方式：{self.scale_mode}")


@dataclass(frozen=True)
class VideoInfo:
    """Source video metadata probed via ffprobe."""

    width: int
    height: int
    fps: Fraction
    duration_ms: int
    total_frames: int
    has_audio: bool
    audio_codec: str | None = None
    is_vfr: bool = False
    rotation: int = 0
    video_start_offset_sec: float = 0.0
    audio_duration_ms: int | None = None
    video_stream_index: int | None = None


@dataclass(frozen=True)
class CachedAsset:
    """Pre-scaled RGBA byte frames placed on the unified top-left transparent canvas."""

    code: str
    is_animated: bool
    frames: tuple[bytes, ...]
    durations_ms: tuple[int, ...]
    total_duration_ms: int


@dataclass(frozen=True)
class PreparedAssetCache:
    """Memory cache for all referenced assets sharing one fixed local canvas size."""

    canvas_width: int
    canvas_height: int
    empty_frame: bytes
    assets: dict[str, CachedAsset] = field(default_factory=dict)
    missing_codes: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    estimated_bytes: int = 0


@dataclass(frozen=True)
class RenderResult:
    """Output metadata produced by a completed overlay render."""

    output_path: Path
    duration_ms: int
    total_frames: int
    canvas_size: tuple[int, int]
    missing_codes: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class VideoSession:
    """Cached or bookmarked source video reused across asset folder switches and layout tweaks."""

    video_id: str
    filename: str
    path: Path
    info: VideoInfo
    created_at: float
    source_kind: Literal["cached", "external"] = "cached"
    file_size: int | None = None
    file_mtime_ns: int | None = None
    content_hash: str | None = None


@dataclass(frozen=True)
class AssetFolderSession:
    """Controlled user-selected local asset folder session (desktop picker only)."""

    folder_id: str
    folder_name: str
    root_path: Path
    last_accessed: float
    revision: str = ""
    cached_mapping: dict[str, Path] = field(default_factory=dict)
    cached_scanned: bool = False


@dataclass
class JobRecord:
    """In-memory status record for a background render task."""

    job_id: str
    work_dir: Path
    status: JobStatus = "queued"
    progress: int = 0
    message: str = "等待处理"
    output_path: Path | None = None
    missing_codes: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    error: str | None = None
    video_id: str | None = None
    video_path: Path | None = None


_VALID_PITCH_RANGE_PRESETS = frozenset({"assets", "high", "mid", "low", "all"})
_VALID_ACCIDENTAL_MODES = frozenset({"auto", "sharp", "flat", "natural"})
_VALID_PITCH_SENSITIVITIES = frozenset({"standard", "fast", "strict"})


@dataclass(frozen=True)
class PitchDetectConfig:
    """Configuration for offline monophonic pitch-to-timeline detection (Spec 010)."""

    range_preset: PitchRangePreset = "assets"
    accidental_mode: AccidentalMode = "auto"
    sensitivity: PitchSensitivity = "standard"
    min_note_ms: int | None = None
    min_silence_ms: int = 120
    max_gap_merge_ms: int = 45
    ref_a4_hz: float = 440.0
    split_repeated_notes: bool = False
    known_codes: tuple[str, ...] = ()
    f_min_hz: float | None = None
    f_max_hz: float | None = None
    max_duration_ms: int = 1_800_000

    def validate(self) -> None:
        if self.range_preset not in _VALID_PITCH_RANGE_PRESETS:
            raise ValueError(f"不支持的音域预设：{self.range_preset}")
        if self.accidental_mode not in _VALID_ACCIDENTAL_MODES:
            raise ValueError(f"不支持的半音编码风格：{self.accidental_mode}")
        if self.sensitivity not in _VALID_PITCH_SENSITIVITIES:
            raise ValueError(f"不支持的识别灵敏度：{self.sensitivity}")
        if not math.isfinite(self.ref_a4_hz) or not (400.0 <= self.ref_a4_hz <= 480.0):
            raise ValueError("基准音高 A4 必须位于 400–480 Hz 之间。")
        if self.min_note_ms is not None and not (20 <= self.min_note_ms <= 2000):
            raise ValueError("最短音长必须位于 20–2000 毫秒之间。")
        if not (30 <= self.min_silence_ms <= 5000):
            raise ValueError("静音清屏阈值必须位于 30–5000 毫秒之间。")
        if not (0 <= self.max_gap_merge_ms <= 500):
            raise ValueError("极短气口合并阈值必须位于 0–500 毫秒之间。")
        if self.max_duration_ms <= 0:
            raise ValueError("最大允许识别时长必须大于 0。")
        if self.f_min_hz is not None:
            if not math.isfinite(self.f_min_hz) or not (30.0 <= self.f_min_hz <= 2000.0):
                raise ValueError("最低检测频率必须位于 30–2000 Hz 之间。")
        if self.f_max_hz is not None:
            if not math.isfinite(self.f_max_hz) or not (80.0 <= self.f_max_hz <= 4000.0):
                raise ValueError("最高检测频率必须位于 80–4000 Hz 之间。")
        if self.f_min_hz is not None and self.f_max_hz is not None and self.f_min_hz >= self.f_max_hz:
            raise ValueError("最低检测频率必须小于最高检测频率。")


@dataclass(frozen=True)
class PitchDetectResult:
    """Offline monophonic pitch detection output ready for workbench timeline & .lrc export."""

    events: list[TimelineEvent] = field(default_factory=list)
    lrc_text: str = ""
    warnings: list[str] = field(default_factory=list)
    stats: dict[str, object] = field(default_factory=dict)


@dataclass
class PitchTaskRecord:
    """In-memory status record for an asynchronous offline pitch detection task."""

    task_id: str
    video_id: str
    status: PitchTaskStatus = "queued"
    progress: int = 0
    stage_text: str = "等待开始听音识别…"
    result: PitchDetectResult | None = None
    error: str | None = None
    created_at: float = 0.0
    updated_at: float = 0.0
    cancel_event: Event = field(default_factory=Event)
    active_proc: object | None = None


_MIN_VIDEO_CLIP_MS = 200
_MAX_VIDEO_CLIPS = 50


@dataclass(frozen=True)
class VideoClipSegment:
    """One kept source-video time range in a non-destructive edit plan (source_ms coords)."""

    clip_id: str
    source_start_ms: int
    source_end_ms: int

    @property
    def duration_ms(self) -> int:
        return max(0, int(self.source_end_ms) - int(self.source_start_ms))


@dataclass(frozen=True)
class VideoEditPlan:
    """Non-destructive single-video EDL + audio gain/fade settings (Spec 011)."""

    clips: tuple[VideoClipSegment, ...] = ()
    audio_volume: float = 1.0
    audio_muted: bool = False
    fade_in_ms: int = 0
    fade_out_ms: int = 0
    seam_declick_ms: int = 8

    @property
    def output_duration_ms(self) -> int:
        return sum(c.duration_ms for c in self.clips)

    def validate(self, source_duration_ms: int | None = None) -> None:
        if not self.clips:
            raise ValueError("剪辑方案至少需要保留 1 段有效视频。")
        if len(self.clips) > _MAX_VIDEO_CLIPS:
            raise ValueError(f"单次剪辑最多支持保留 {_MAX_VIDEO_CLIPS} 段视频片段。")
        if not math.isfinite(self.audio_volume) or not (0.0 <= self.audio_volume <= 2.0):
            raise ValueError("音量增益必须在 0%–200%（0.0–2.0）之间。")
        if not (0 <= self.fade_in_ms <= 3000):
            raise ValueError("片头淡入时长必须在 0–3000 毫秒之间。")
        if not (0 <= self.fade_out_ms <= 3000):
            raise ValueError("片尾淡出时长必须在 0–3000 毫秒之间。")
        if not (0 <= self.seam_declick_ms <= 50):
            raise ValueError("接缝防爆音时长必须在 0–50 毫秒之间。")

        min_clip_ms = (
            _MIN_VIDEO_CLIP_MS
            if (source_duration_ms is None or source_duration_ms >= _MIN_VIDEO_CLIP_MS)
            else max(1, int(source_duration_ms))
        )
        prev_end = -1
        for idx, clip in enumerate(self.clips):
            if clip.source_start_ms < 0 or clip.source_end_ms <= clip.source_start_ms:
                raise ValueError(f"第 {idx + 1} 段剪辑区间无效（起止时间必须合法且结束大于开始）。")
            if prev_end > clip.source_start_ms:
                raise ValueError("剪辑片段必须按源视频时间升序排列且不能重叠。")
            if source_duration_ms is not None and clip.source_end_ms > source_duration_ms + 50:
                raise ValueError("剪辑片段结束时间超出了源视频总时长。")
            if clip.duration_ms < min_clip_ms:
                raise ValueError(f"第 {idx + 1} 段视频过短，每段至少需保留 {min_clip_ms} 毫秒。")
            prev_end = clip.source_end_ms

    def clamp_to_duration(self, source_duration_ms: int) -> VideoEditPlan:
        """Clamp tiny rounding overshoots at the final boundary to exact source_duration_ms."""
        safe_dur = max(1, int(source_duration_ms))
        clamped: list[VideoClipSegment] = []
        for clip in self.clips:
            s0 = max(0, min(safe_dur - 1, int(clip.source_start_ms)))
            s1 = max(s0 + 1, min(safe_dur, int(clip.source_end_ms)))
            clamped.append(VideoClipSegment(clip.clip_id, s0, s1))
        return VideoEditPlan(
            clips=tuple(clamped),
            audio_volume=float(self.audio_volume),
            audio_muted=bool(self.audio_muted),
            fade_in_ms=int(self.fade_in_ms),
            fade_out_ms=int(self.fade_out_ms),
            seam_declick_ms=int(self.seam_declick_ms),
        )

    def has_effective_edits(self, source_duration_ms: int) -> bool:
        """Return True if clips or audio settings differ from the untouched source video."""
        if self.audio_muted or abs(self.audio_volume - 1.0) > 1e-4:
            return True
        if self.fade_in_ms > 0 or self.fade_out_ms > 0:
            return True
        if not self.clips:
            return False
        if len(self.clips) != 1:
            return True
        only = self.clips[0]
        return only.source_start_ms > 0 or only.source_end_ms < max(0, int(source_duration_ms) - 10)
