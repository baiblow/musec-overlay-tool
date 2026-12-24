"""Asset catalog, safe stem matching, top-left RGBA canvas caching, and GIF decoding.

Implements Constitution C2, C3, C5, C6 and Spec 001:
- AssetSource abstraction allows switching between Demo upload dirs and Phase-2 local packs.
- Safe stem matching (ignoring file extension, forbidding path traversal, GIF > PNG > WebP > JPG).
- Aspect-ratio-preserving LANCZOS scaling in full RGBA mode.
- Unified bounding box (canvas_w, canvas_h) with every asset pasted at top-left (0, 0).
- GIF multi-frame extraction with proper disposal/canvas preservation and 100ms duration fallback.
- Pre-allocation memory guardrail to prevent OOM on oversized/long GIFs.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Protocol

from PIL import Image, ImageOps, UnidentifiedImageError

from app.models import CachedAsset, LayoutConfig, PreparedAssetCache

SUPPORTED_STATIC_EXTENSIONS = frozenset({".png", ".jpg", ".jpeg", ".webp"})
SUPPORTED_ANIMATED_EXTENSIONS = frozenset({".gif"})
SUPPORTED_ASSET_EXTENSIONS = SUPPORTED_STATIC_EXTENSIONS | SUPPORTED_ANIMATED_EXTENSIONS

_EXTENSION_PRIORITY: dict[str, int] = {
    ".gif": 0,
    ".png": 1,
    ".webp": 2,
    ".jpg": 3,
    ".jpeg": 4,
}

DEFAULT_GIF_FRAME_DURATION_MS = 100


class MemoryLimitError(ValueError):
    """Raised when pre-cached RGBA asset frames would exceed the configured memory budget."""


class AssetSource(Protocol):
    """Abstract provider of named overlay assets (upload dir today, pack folder in Phase 2)."""

    def list_files(self) -> list[Path]:
        """Return candidate asset file paths available in this source."""
        ...


class DirectoryAssetSource:
    """Reads flat asset files from a local directory."""

    def __init__(self, directory: Path) -> None:
        self.directory = directory

    def list_files(self) -> list[Path]:
        if not self.directory.is_dir():
            return []
        return sorted(
            p
            for p in self.directory.iterdir()
            if p.is_file() and p.suffix.lower() in SUPPORTED_ASSET_EXTENSIONS
        )


def normalize_asset_code(code: str) -> str:
    """Normalize an asset lookup code (case-insensitive stem match)."""
    return code.strip().casefold()


def is_safe_asset_code(code: str) -> bool:
    """Reject traversal-like or malformed asset codes before lookup."""
    stripped = code.strip()
    if not stripped:
        return False
    if ".." in stripped or "/" in stripped or "\\" in stripped or ":" in stripped or "\x00" in stripped:
        return False
    return True


class AssetCatalog:
    """Indexed mapping from normalized asset code to verified safe file path."""

    def __init__(self, mapping: dict[str, Path], warnings: list[str] | None = None) -> None:
        self.mapping = mapping
        self.warnings = warnings or []

    def resolve(self, code: str) -> Path | None:
        """Look up a safe file path for an asset code without touching the filesystem."""
        if not is_safe_asset_code(code):
            return None
        return self.mapping.get(normalize_asset_code(code))

    @classmethod
    def from_source(cls, source: AssetSource) -> AssetCatalog:
        """Build a safe stem-indexed catalog with deterministic extension priority."""
        mapping: dict[str, Path] = {}
        warnings: list[str] = []

        for file_path in source.list_files():
            ext = file_path.suffix.lower()
            if ext not in SUPPORTED_ASSET_EXTENSIONS:
                continue
            key = normalize_asset_code(file_path.stem)
            if not key:
                continue

            existing = mapping.get(key)
            if existing is None:
                mapping[key] = file_path
                continue

            new_prio = _EXTENSION_PRIORITY.get(ext, 99)
            old_prio = _EXTENSION_PRIORITY.get(existing.suffix.lower(), 99)
            if new_prio < old_prio:
                warnings.append(
                    f"素材编码「{file_path.stem}」存在多个同名文件（{existing.name} 与 {file_path.name}），"
                    f"已优先采用 {file_path.name}。"
                )
                mapping[key] = file_path
            else:
                warnings.append(
                    f"素材编码「{existing.stem}」存在多个同名文件（{existing.name} 与 {file_path.name}），"
                    f"已优先采用 {existing.name}。"
                )

        return cls(mapping=mapping, warnings=warnings)

    @classmethod
    def from_directory(cls, directory: Path) -> AssetCatalog:
        """Convenience constructor for a directory of assets."""
        return cls.from_source(DirectoryAssetSource(directory))


def compute_scaled_size(orig_w: int, orig_h: int, layout: LayoutConfig) -> tuple[int, int]:
    """Compute aspect-ratio-preserving target dimensions for a source image."""
    if orig_w <= 0 or orig_h <= 0:
        raise ValueError(f"Invalid source image dimensions: {orig_w}x{orig_h}")

    if layout.scale_mode == "ratio":
        scaled_w = max(1, round(orig_w * layout.scale_ratio))
        scaled_h = max(1, round(orig_h * layout.scale_ratio))
        return scaled_w, scaled_h

    if layout.scale_mode == "width":
        assert layout.target_width is not None
        scaled_w = layout.target_width
        scaled_h = max(1, round(orig_h * (scaled_w / orig_w)))
        return scaled_w, scaled_h

    if layout.scale_mode == "height":
        assert layout.target_height is not None
        scaled_h = layout.target_height
        scaled_w = max(1, round(orig_w * (scaled_h / orig_h)))
        return scaled_w, scaled_h

    if layout.scale_mode == "box":
        assert layout.target_width is not None and layout.target_height is not None
        factor = min(layout.target_width / orig_w, layout.target_height / orig_h)
        scaled_w = max(1, round(orig_w * factor))
        scaled_h = max(1, round(orig_h * factor))
        return scaled_w, scaled_h

    raise ValueError(f"Unsupported scale_mode: {layout.scale_mode}")


def _place_top_left(img_rgba: Image.Image, target_w: int, target_h: int, canvas_w: int, canvas_h: int) -> bytes:
    """Scale RGBA image cleanly and place at top-left (0, 0) on the unified transparent canvas."""
    if img_rgba.size != (target_w, target_h):
        resized = img_rgba.resize((target_w, target_h), Image.Resampling.LANCZOS)
    else:
        resized = img_rgba

    if (target_w, target_h) == (canvas_w, canvas_h):
        return resized.tobytes()

    canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    canvas.paste(resized, (0, 0))
    return canvas.tobytes()


def _open_image_safe(path: Path) -> Image.Image:
    try:
        return Image.open(path)
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError(f"素材文件「{path.name}」无法打开或已损坏，请检查图片格式是否正常。") from exc


def _inspect_image_meta(path: Path) -> tuple[int, int, int]:
    """Return upright (width, height, frame_count) honoring EXIF orientation for static images."""
    ext = path.suffix.lower()
    with _open_image_safe(path) as im:
        n_frames = int(getattr(im, "n_frames", 1) or 1)
        if ext == ".gif" and n_frames > 1:
            return im.size[0], im.size[1], n_frames

        orig_w, orig_h = im.size
        orientation = im.getexif().get(274) if hasattr(im, "getexif") else None
        if orientation in (5, 6, 7, 8):
            orig_w, orig_h = orig_h, orig_w
        return orig_w, orig_h, 1


def _decode_asset_frames(
    path: Path,
    target_w: int,
    target_h: int,
    canvas_w: int,
    canvas_h: int,
    warnings: list[str],
) -> CachedAsset:
    """Decode static image or animated GIF into pre-aligned RGBA byte frames."""
    ext = path.suffix.lower()
    try:
        with _open_image_safe(path) as im:
            n_frames = int(getattr(im, "n_frames", 1) or 1)
            if ext == ".gif" and n_frames > 1:
                frames: list[bytes] = []
                durations: list[int] = []
                for frame_idx in range(n_frames):
                    im.seek(frame_idx)
                    raw_duration = im.info.get("duration", 0)
                    try:
                        duration_ms = int(raw_duration)
                    except (TypeError, ValueError):
                        duration_ms = 0
                    if duration_ms <= 0:
                        duration_ms = DEFAULT_GIF_FRAME_DURATION_MS

                    frame_rgba = im.convert("RGBA")
                    frames.append(_place_top_left(frame_rgba, target_w, target_h, canvas_w, canvas_h))
                    durations.append(duration_ms)

                total_duration = sum(durations)
                return CachedAsset(
                    code=path.stem,
                    is_animated=True,
                    frames=tuple(frames),
                    durations_ms=tuple(durations),
                    total_duration_ms=total_duration,
                )

            if ext == ".webp" and n_frames > 1:
                warnings.append(f"素材「{path.name}」是动图 WebP，当前 Demo 阶段按首帧静态图处理。")

            im.seek(0)
            upright = ImageOps.exif_transpose(im)
            static_rgba = upright.convert("RGBA")
            frame_bytes = _place_top_left(static_rgba, target_w, target_h, canvas_w, canvas_h)
            return CachedAsset(
                code=path.stem,
                is_animated=False,
                frames=(frame_bytes,),
                durations_ms=(0,),
                total_duration_ms=0,
            )
    except ValueError:
        raise
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError(f"解码素材「{path.name}」时失败，文件可能已损坏。") from exc


def prepare_asset_cache(
    catalog: AssetCatalog,
    referenced_codes: Iterable[str],
    layout: LayoutConfig,
    *,
    max_memory_mb: int = 512,
) -> PreparedAssetCache:
    """Load, scale, and top-left align all referenced assets into unified RGBA byte frames."""
    layout.validate()

    warnings: list[str] = list(catalog.warnings)
    missing_codes: list[str] = []
    seen_norm: set[str] = set()
    # (norm_key, display_code, path, target_w, target_h, frame_count)
    planned: list[tuple[str, str, Path, int, int, int]] = []

    for raw_code in referenced_codes:
        display_code = raw_code.strip()
        if not display_code:
            continue
        norm = normalize_asset_code(display_code)
        if norm in seen_norm:
            continue
        seen_norm.add(norm)

        if not is_safe_asset_code(display_code):
            missing_codes.append(display_code)
            warnings.append(f"素材编码「{display_code}」包含非法路径字符，已忽略并输出透明空帧。")
            continue

        matched_path = catalog.resolve(display_code)
        if matched_path is None:
            missing_codes.append(display_code)
            continue

        orig_w, orig_h, frame_count = _inspect_image_meta(matched_path)
        target_w, target_h = compute_scaled_size(orig_w, orig_h, layout)
        planned.append((norm, display_code, matched_path, target_w, target_h, frame_count))

    if not planned:
        # No assets matched: use minimal 2x2 transparent canvas so rendering still completes cleanly.
        canvas_w, canvas_h = 2, 2
        empty_frame = bytes(canvas_w * canvas_h * 4)
        return PreparedAssetCache(
            canvas_width=canvas_w,
            canvas_height=canvas_h,
            empty_frame=empty_frame,
            assets={},
            missing_codes=missing_codes,
            warnings=warnings,
            estimated_bytes=len(empty_frame),
        )

    canvas_w = max(item[3] for item in planned)
    canvas_h = max(item[4] for item in planned)
    bytes_per_frame = canvas_w * canvas_h * 4
    total_cached_frames = sum(item[5] for item in planned) + 1
    estimated_bytes = total_cached_frames * bytes_per_frame
    max_bytes = max_memory_mb * 1024 * 1024

    if estimated_bytes > max_bytes:
        est_mb = estimated_bytes / (1024 * 1024)
        raise MemoryLimitError(
            f"本次贴图解码后的画面缓存预计需要约 {est_mb:.1f} MB，已超过安全上限（{max_memory_mb} MB）。"
            "请调小贴图缩放尺寸，或压缩/缩短超长 GIF 动图后再试。"
        )

    empty_frame = bytes(bytes_per_frame)
    assets: dict[str, CachedAsset] = {}
    for norm, _display_code, matched_path, target_w, target_h, _frame_count in planned:
        assets[norm] = _decode_asset_frames(
            matched_path,
            target_w=target_w,
            target_h=target_h,
            canvas_w=canvas_w,
            canvas_h=canvas_h,
            warnings=warnings,
        )

    return PreparedAssetCache(
        canvas_width=canvas_w,
        canvas_height=canvas_h,
        empty_frame=empty_frame,
        assets=assets,
        missing_codes=missing_codes,
        warnings=warnings,
        estimated_bytes=estimated_bytes,
    )
