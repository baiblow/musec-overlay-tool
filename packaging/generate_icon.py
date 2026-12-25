"""Generate GVMTCT software icon assets (web/logo.png and packaging/gvmtct.ico) from the blue play-frame logo."""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw

BRAND_BLUE = (61, 139, 255, 255)  # #3d8bff
WHITE = (255, 255, 255, 255)
ICO_SIZES = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]


def render_logo_rgba(size: int = 1024) -> Image.Image:
    """Render the supersampled GVMTCT blue rounded-square video-play logo as an RGBA image."""
    base = 1024
    img = Image.new("RGBA", (base, base), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Outer blue rounded square
    draw.rounded_rectangle((48, 48, 976, 976), radius=216, fill=BRAND_BLUE)

    # Inner white video monitor frame
    draw.rounded_rectangle((216, 284, 808, 740), radius=72, outline=WHITE, width=58)

    # Centered white play triangle (slightly shifted right for optical balance)
    draw.polygon([(448, 408), (448, 616), (630, 512)], fill=WHITE)

    if size != base:
        return img.resize((size, size), Image.Resampling.LANCZOS)
    return img


def generate_icons(project_root: Path | None = None) -> tuple[Path, Path]:
    """Generate web/logo.png (256x256) and packaging/gvmtct.ico (multi-size Windows icon)."""
    root = project_root or Path(__file__).resolve().parent.parent
    logo_path = root / "web" / "logo.png"
    ico_path = root / "packaging" / "gvmtct.ico"

    logo_path.parent.mkdir(parents=True, exist_ok=True)
    ico_path.parent.mkdir(parents=True, exist_ok=True)

    full = render_logo_rgba(1024)
    full.resize((256, 256), Image.Resampling.LANCZOS).save(logo_path, format="PNG")
    full.save(ico_path, format="ICO", sizes=ICO_SIZES)
    return logo_path, ico_path


if __name__ == "__main__":
    out_png, out_ico = generate_icons()
    print(f"Generated logo PNG: {out_png}")
    print(f"Generated app  ICO: {out_ico}")
