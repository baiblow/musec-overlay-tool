"""Folder-based asset pack manager for one-click skin switching (decoupled from FastAPI, C6).

Each pack is a direct subdirectory under `packs_dir` (e.g. `packs/几何配色A/`).
Uses `AssetCatalog.from_directory` from `app.assets` so format priority (GIF > PNG > WebP > JPG)
and stem-based matching remain 100% consistent with rendering.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
from io import BytesIO
from pathlib import Path
import re

from PIL import Image, UnidentifiedImageError

from app.assets import SUPPORTED_ASSET_EXTENSIONS, AssetCatalog, normalize_asset_code

_WINDOWS_RESERVED_NAMES = frozenset(
    {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        *(f"COM{i}" for i in range(1, 10)),
        *(f"LPT{i}" for i in range(1, 10)),
    }
)
_INVALID_NAME_CHARS_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


@dataclass(frozen=True)
class PackInfo:
    """Metadata and available asset index for one local sticker pack folder."""

    name: str
    path: Path
    asset_count: int
    codes: list[str] = field(default_factory=list)
    code_to_filename: dict[str, str] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    revision: str = ""


def is_safe_pack_name(pack_name: str) -> bool:
    """Validate that pack_name is a single safe directory name without path traversal."""
    stripped = pack_name.strip()
    if not stripped or stripped in (".", ".."):
        return False
    if ".." in stripped or stripped.startswith(".") or stripped.endswith("."):
        return False
    if _INVALID_NAME_CHARS_RE.search(stripped):
        return False
    base_name = stripped.split(".", 1)[0].upper()
    if base_name in _WINDOWS_RESERVED_NAMES:
        return False
    return True


def _validate_image_bytes(filename: str, content: bytes) -> None:
    """Verify uploaded bytes decode as a real, non-corrupted image via Pillow."""
    try:
        with Image.open(BytesIO(content)) as im:
            im.verify()
        with Image.open(BytesIO(content)) as im:
            im.load()
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
        raise ValueError(f"素材文件「{filename}」不是有效的图片或已损坏，请检查后再上传。") from exc


def _compute_pack_revision(asset_paths: list[Path]) -> str:
    """Compute a deterministic content revision digest for cache-busting preview URLs."""
    digest = hashlib.sha256()
    for path in sorted(asset_paths, key=lambda p: p.name.casefold()):
        digest.update(path.name.encode("utf-8"))
        digest.update(b"\x00")
        try:
            digest.update(path.read_bytes())
        except OSError:
            try:
                st = path.stat()
                digest.update(f"{st.st_size}:{st.st_mtime_ns}".encode("ascii"))
            except OSError:
                pass
        digest.update(b"\x00")
    return digest.hexdigest()[:16]


def _sanitize_asset_filename(filename: str) -> str | None:
    cleaned = Path(filename.replace("\\", "/")).name.strip()
    if not cleaned or cleaned in (".", ".."):
        return None
    if _INVALID_NAME_CHARS_RE.search(cleaned):
        return None
    if Path(cleaned).suffix.lower() not in SUPPORTED_ASSET_EXTENSIONS:
        return None
    return cleaned


class PackManager:
    """Discovers, validates, previews, and creates named sticker pack folders."""

    def __init__(self, packs_dir: Path) -> None:
        self.packs_dir = packs_dir
        self.packs_dir.mkdir(parents=True, exist_ok=True)

    def _resolve_pack_dir_unchecked(self, pack_name: str) -> Path:
        if not is_safe_pack_name(pack_name):
            raise ValueError(f"素材包名称不合法：{pack_name!r}（不能包含斜杠、冒号或 .. 等特殊符号）")
        target = (self.packs_dir / pack_name.strip()).resolve()
        root = self.packs_dir.resolve()
        if target.parent != root:
            raise ValueError(f"素材包路径越界：{pack_name!r}")
        return target

    def get_pack_dir(self, pack_name: str) -> Path:
        """Return verified existing pack directory or raise FileNotFoundError/ValueError."""
        target = self._resolve_pack_dir_unchecked(pack_name)
        if not target.is_dir():
            raise FileNotFoundError(f"未找到素材包文件夹：{pack_name}")
        return target

    def _inspect_pack_dir(self, directory: Path) -> PackInfo:
        catalog = AssetCatalog.from_directory(directory)
        # Preserve readable original filename stems sorted alphabetically.
        items = sorted(catalog.mapping.items(), key=lambda kv: kv[1].stem.casefold())
        codes = [path.stem for _norm, path in items]
        code_to_filename = {path.stem: path.name for _norm, path in items}
        revision = _compute_pack_revision([path for _norm, path in items])
        return PackInfo(
            name=directory.name,
            path=directory,
            asset_count=len(codes),
            codes=codes,
            code_to_filename=code_to_filename,
            warnings=list(catalog.warnings),
            revision=revision,
        )

    def list_packs(self) -> list[PackInfo]:
        """List all visible sticker pack folders under packs_dir."""
        if not self.packs_dir.is_dir():
            return []
        packs: list[PackInfo] = []
        for child in sorted(self.packs_dir.iterdir(), key=lambda p: p.name.casefold()):
            if not child.is_dir() or child.name.startswith("."):
                continue
            if not is_safe_pack_name(child.name):
                continue
            packs.append(self._inspect_pack_dir(child))
        return packs

    def get_pack_info(self, pack_name: str) -> PackInfo | None:
        """Inspect one specific pack by name, returning None if absent."""
        try:
            pack_dir = self.get_pack_dir(pack_name)
        except (ValueError, FileNotFoundError):
            return None
        return self._inspect_pack_dir(pack_dir)

    def resolve_preview_file(self, pack_name: str, code: str) -> Path | None:
        """Safely resolve the underlying asset image path for previewing a code inside a pack."""
        pack_dir = self.get_pack_dir(pack_name)
        catalog = AssetCatalog.from_directory(pack_dir)
        return catalog.resolve(code)

    def create_or_update_pack(self, pack_name: str, files: list[tuple[str, bytes]]) -> PackInfo:
        """Create or update a named pack directory with validated image/GIF files.

        Per DEC-2: validates every image via Pillow before writing, preserves unrelated
        existing assets, and removes stale same-stem files with older extensions so newly
        uploaded replacements (e.g. PNG replacing GIF) take effect immediately.
        """
        target_dir = self._resolve_pack_dir_unchecked(pack_name)
        valid_files: list[tuple[str, bytes]] = []
        for raw_name, content in files:
            safe_name = _sanitize_asset_filename(raw_name)
            if safe_name is None or not content:
                continue
            _validate_image_bytes(safe_name, content)
            valid_files.append((safe_name, content))

        if not valid_files:
            raise ValueError("请至少上传 1 张有效图片或 GIF 素材（支持 PNG / JPG / WebP / GIF）。")

        uploaded_names_by_stem: dict[str, set[str]] = {}
        for safe_name, _content in valid_files:
            stem_key = normalize_asset_code(Path(safe_name).stem)
            uploaded_names_by_stem.setdefault(stem_key, set()).add(safe_name.casefold())

        target_dir.mkdir(parents=True, exist_ok=True)
        for existing in list(target_dir.iterdir()):
            if not existing.is_file() or existing.suffix.lower() not in SUPPORTED_ASSET_EXTENSIONS:
                continue
            existing_stem = normalize_asset_code(existing.stem)
            keep_names = uploaded_names_by_stem.get(existing_stem)
            if keep_names is not None and existing.name.casefold() not in keep_names:
                existing.unlink(missing_ok=True)

        for safe_name, content in valid_files:
            (target_dir / safe_name).write_bytes(content)

        return self._inspect_pack_dir(target_dir)
