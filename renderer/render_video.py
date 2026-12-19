"""CPU-only, branded Bengali motion cards. No external URLs or shell interpolation."""
from __future__ import annotations
import base64
import io
import json
import math
import os
import re
from functools import lru_cache
from pathlib import Path
import shutil
import subprocess
from typing import Any
from voiceover import make_voiceover
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter, features

ROOT = Path(__file__).resolve().parent
COLORS = {"ink": "#152139", "blue": "#356BFF", "dark": "#111C31",
          "accent": "#7D9FFF", "white": "#FFFFFF", "muted": "#B6C0D3"}
FPS = 30
Image.MAX_IMAGE_PIXELS = 18_000_000

def font_path(bold: bool = False) -> str:
    env = os.getenv("BENGALI_FONT_BOLD" if bold else "BENGALI_FONT_REGULAR")
    if env and Path(env).is_file():
        return env
    name = "NotoSansBengali-Bold.ttf" if bold else "NotoSansBengali-Regular.ttf"
    for root in (Path("/usr/share/fonts/truetype/noto"), Path("/usr/share/fonts/opentype/noto")):
        path = root / name
        if path.is_file():
            return str(path)
    raise RuntimeError("Noto Sans Bengali is missing. Use the supplied Dockerfile; it installs fonts-noto-core.")

@lru_cache(maxsize=160)
def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    if not features.check_feature("raqm"):
        raise RuntimeError("Pillow must support RAQM for properly shaped Bangla. Use the supplied Dockerfile.")
    return ImageFont.truetype(font_path(bold), size, layout_engine=ImageFont.Layout.RAQM)

@lru_cache(maxsize=160)
def latin_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "NotoSans-Bold.ttf" if bold else "NotoSans-Regular.ttf"
    path = Path("/usr/share/fonts/truetype/noto") / name
    if not path.is_file():
        raise RuntimeError("Noto Sans Latin font missing; use the supplied Dockerfile.")
    return ImageFont.truetype(str(path), size, layout_engine=ImageFont.Layout.RAQM)

def runs(text: str, f: ImageFont.FreeTypeFont):
    bold = "Bold" in str(f.path)
    for part in re.findall(r"[\u0964\u0965\u0980-\u09ff\u200c\u200d]+|[^\u0964\u0965\u0980-\u09ff\u200c\u200d]+", text):
        bn = bool(re.search(r"[\u0964\u0965\u0980-\u09ff]", part))
        yield part, f if bn else latin_font(f.size, bold), "bn" if bn else "en"

def measure(text: str, f: ImageFont.FreeTypeFont) -> float:
    return sum(ft.getlength(part, language=lang) for part, ft, lang in runs(text, f))

def draw_text(draw: ImageDraw.ImageDraw, xy, text: str, f: ImageFont.FreeTypeFont, fill):
    pieces = list(runs(text, f))
    if not pieces:
        return
    # One baseline for mixed Bangla + English, retaining Bengali shaping within words.
    ascent = max(-ft.getbbox(part, anchor="ls", language=lang)[1] for part, ft, lang in pieces)
    x, y = xy
    for part, ft, lang in pieces:
        draw.text((x, y+ascent), part, font=ft, fill=fill, anchor="ls", language=lang)
        x += ft.getlength(part, language=lang)

def wrap(text: str, f: ImageFont.FreeTypeFont, width: int) -> list[str]:
    lines: list[str] = []
    for para in text.strip().splitlines():
        line = ""
        for word in para.split():
            if measure(word, f) > width:
                raise ValueError("An on-screen word is too long. Shorten the scene text.")
            trial = f"{line} {word}".strip()
            if measure(trial, f) <= width:
                line = trial
            else:
                lines.append(line)
                line = word
        if line:
            lines.append(line)
    return lines

def text_block(draw: ImageDraw.ImageDraw, text: str, box: tuple[int, int, int, int],
               start: int, minimum: int, color: str, bold: bool = False) -> int:
    x, y, width, height = box
    for size in range(start, minimum - 1, -1):
        f = font(size, bold)
        try:
            lines = wrap(text, f, width)
        except ValueError:
            continue
        line_height = math.ceil(size * 1.42)
        if len(lines) * line_height <= height:
            for i, line in enumerate(lines):
                # 'lt' anchors the visible bounding box, avoiding clipped Bengali marks.
                draw_text(draw, (x, y + i * line_height), line, f, color)
            return len(lines) * line_height
    raise ValueError("Bangla text does not fit the safe area. Regenerate shorter scene text; nothing was cropped.")

def load_art(image_base64: str) -> Image.Image | None:
    if not image_base64:
        return None
    if len(image_base64) > 14_000_000:
        raise ValueError("Background image is too large.")
    raw = base64.b64decode(image_base64, validate=True)
    if len(raw) > 10_000_000:
        raise ValueError("Background image exceeds 10 MB.")
    with Image.open(io.BytesIO(raw)) as im:
        if im.format not in ("JPEG", "PNG", "WEBP"):
            raise ValueError("Use a JPEG, PNG, or WebP background.")
        if im.width * im.height > 18_000_000:
            raise ValueError("Background image dimensions exceed the safety limit.")
        return ImageOps.exif_transpose(im).convert("RGB")

def make_background(width: int, height: int, art: Image.Image | None) -> Image.Image:
    """Graphic background; original image is treated as conceptual art, not evidence."""
    im = Image.new("RGB", (width, height), COLORS["dark"])
    d = ImageDraw.Draw(im)
    s = width / 720
    for y in range(height):
        q = y / height
        d.line((0, y, width, y), fill=(17 + int(3*q), 28 + int(10*q), 49 + int(22*q)))
    for x in range(0, width, max(1, int(56*s))):
        d.line((x, 0, x, height), fill="#1B2B48", width=1)
    for y in range(0, height, max(1, int(56*s))):
        d.line((0, y, width, y), fill="#1B2B48", width=1)
    if art is not None:
        crop = ImageOps.fit(art, (width, int(620*s)), method=Image.Resampling.LANCZOS)
        crop = Image.blend(crop, Image.new("RGB", crop.size, COLORS["dark"]), .25)
        im.paste(crop, (0, int(660*s)))
    else:
        # Abstract workflow diagram, deliberately not a fabricated product screenshot.
        d = ImageDraw.Draw(im)
        for k, (x, y) in enumerate(((120, 825), (340, 920), (570, 800))):
            r = int(44*s)
            if k:
                px, py = ((120, 825), (340, 920))[k-1]
                d.line((int(px*s), int(py*s), int(x*s), int(y*s)), fill=COLORS["blue"], width=int(5*s))
            d.rounded_rectangle((int(x*s)-r, int(y*s)-r, int(x*s)+r, int(y*s)+r), radius=int(17*s), fill=COLORS["ink"], outline=COLORS["accent"], width=int(3*s))
            d.ellipse((int(x*s)-8, int(y*s)-8, int(x*s)+8, int(y*s)+8), fill=COLORS["accent"])
    return im

def make_overlay(payload: dict[str, Any], scene: dict[str, str], index: int,
                 width: int, height: int) -> Image.Image:
    s = width / 720
    q = lambda x: int(round(x*s))
    im = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Stable, opaque editorial panel keeps type readable while the background moves.
    d.rectangle((0, 0, width, q(747)), fill=COLORS["dark"])
    d.rectangle((0, q(1070), width, height), fill=COLORS["dark"])
    logo = Image.open(ROOT / "assets" / "logo-dark.png").convert("RGBA")
    target_width = q(326)
    logo = logo.resize((target_width, round(logo.height*target_width/logo.width)), Image.Resampling.LANCZOS)
    im.alpha_composite(logo, (q(48), q(139)))
    # Avoid the top and lower regions where Reels UI commonly sits.
    pill = str(payload.get("category_label", "ডেভ টিপস"))
    f = font(q(21), True)
    pw = min(q(500), int(measure(pill, f)) + q(36))
    d.rounded_rectangle((q(59), q(251), q(59)+pw, q(292)), radius=q(20), fill=COLORS["blue"])
    draw_text(d, (q(77), q(259)), pill, f, COLORS["white"])
    draw_text(d, (q(568), q(262)), f"0{index+1} / 05", font(q(19)), COLORS["muted"])
    for i in range(5):
        x = q(60 + i*119)
        d.rounded_rectangle((x, q(317), x+q(107), q(321)), radius=q(2), fill=COLORS["accent"] if i <= index else "#2A3C5C")
    title_height = text_block(d, scene["heading"], (q(58), q(354), q(575), q(237)), q(54), q(36), COLORS["white"], True)
    body_y = max(554, 354 + title_height/s + 28)
    text_block(d, scene["body"], (q(62), q(body_y), q(570), q(714-body_y)), q(30), q(24), COLORS["muted"])
    d.rectangle((q(60), q(737), q(150), q(744)), fill=COLORS["blue"])
    # Source footer has an opaque backing, never AI-generated words.
    d.rounded_rectangle((q(44), q(970), q(658), q(1081)), radius=q(18), fill=(17, 28, 49, 242), outline="#355077", width=q(1))
    source = str(payload.get("source_name") or "ডেভ টিপস · খবর নয়")
    if payload.get("source_name"):
        source = "সূত্র: " + source
    text_block(d, source, (q(64), q(988), q(570), q(35)), q(20), q(17), COLORS["white"])
    sub = ("প্রকাশিত: " + str(payload.get("source_published_at", ""))[:10]) if payload.get("source_name") else "AI · TECH · WEB DEV · AUTOMATION"
    text_block(d, sub, (q(64), q(1031), q(570), q(30)), q(17), q(15), COLORS["muted"])
    return im

def run_command(args: list[str], timeout: int = 900) -> None:
    result = subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)
    if result.returncode:
        raise RuntimeError("Video encoder failed: " + result.stderr[-1800:])

def render(payload: dict[str, Any], workdir: Path) -> dict[str, Any]:
    """Render five scenes sequentially to limit RAM on a small free instance."""
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise RuntimeError("FFmpeg/ffprobe not installed. Use the supplied Dockerfile.")
    duration = payload["duration_seconds"]
    width = payload.get("width", 720)
    if isinstance(duration, bool) or not isinstance(duration, int) or not 15 <= duration <= 60:
        raise ValueError("This short-Reels renderer accepts 15–60 seconds, not long-form videos.")
    if width not in (720, 1080):
        raise ValueError("Width must be 720 or 1080.")
    if len(payload.get("scenes", [])) != 5:
        raise ValueError("Exactly five scenes are required.")
    height = width * 16 // 9
    workdir.mkdir(parents=True, exist_ok=True)
    art = load_art(payload.get("image_base64", ""))
    bg = make_background(width, height, art)
    bg.save(workdir / "background.png")
    frame_count = duration * FPS // 5
    scene_seconds = frame_count / FPS
    narration, provider = make_voiceover(payload["scenes"], scene_seconds, workdir)
    for i, scene in enumerate(payload["scenes"]):
        fg = make_overlay(payload, scene, i, width, height)
        fg_path = workdir / f"foreground-{i}.png"
        fg.save(fg_path)
        if i == 0:
            preview = bg.convert("RGBA")
            preview.alpha_composite(fg)
            preview.convert("RGB").save(workdir / "cover.jpg", quality=94)
        # Motion stays in the background; the Bangla type itself is not distorted.
        direction = f"1+0.055*on/{frame_count}" if i % 2 == 0 else f"1.055-0.055*on/{frame_count}"
        filters = (
            f"[0:v]zoompan=z='{direction}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frame_count}:s={width}x{height}:fps={FPS},format=yuv420p[bg];"
            "[1:v]format=rgba,fade=t=in:st=0:d=0.22:alpha=1[fg];"
            f"[bg][fg]overlay=x=0:y='18*max(0,1-t/0.35)':shortest=1,fade=t=out:st={scene_seconds-0.18}:d=0.18:color=0x111C31,format=yuv420p[v]"
        )
        args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-threads", "1", "-filter_complex_threads", "1",
                "-i", str(workdir/"background.png"), "-loop", "1", "-framerate", str(FPS), "-i", str(fg_path),
                "-filter_complex", filters, "-map", "[v]", "-frames:v", str(frame_count), "-an",
                "-c:v", "libx264", "-threads", "1", "-preset", "ultrafast", "-crf", "23", "-pix_fmt", "yuv420p",
                "-r", str(FPS), "-g", str(FPS*2), "-movflags", "+faststart", str(workdir/f"scene-{i}.mp4")]
        run_command(args)
    (workdir / "concat.txt").write_text("".join(f"file 'scene-{i}.mp4'\n" for i in range(5)))
    output = workdir / "reel.mp4"
    # Attach scene-aligned narration.
    run_command(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "1", "-i", str(workdir/"concat.txt"),
                 "-i", str(narration), "-map", "0:v:0", "-map", "1:a:0",
                 "-c:v", "copy", "-c:a", "aac", "-b:a", "96k", "-t", str(duration), "-shortest", "-movflags", "+faststart", str(output)])
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size:stream=codec_name,width,height,pix_fmt,r_frame_rate", "-of", "json", str(output)], capture_output=True, text=True, check=True)
    metadata = json.loads(probe.stdout)
    actual = float(metadata["format"]["duration"])
    if abs(actual-duration) > .15 or actual > 60.2:
        raise RuntimeError("Rendered duration failed validation.")
    metadata.update({"duration_seconds": actual, "file_size": output.stat().st_size, "width": width, "height": height, "audio": "voiceover", "tts_provider": provider})
    (workdir / "metadata.json").write_text(json.dumps(metadata, indent=2))
    # Keep only final deliverables; no long-lived copies of base64/image inputs.
    for p in workdir.glob("foreground-*.png"): p.unlink()
    for p in workdir.glob("scene-*.mp4"): p.unlink()
    (workdir/"background.png").unlink()
    (workdir/"concat.txt").unlink()
    narration.unlink()
    return metadata

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("payload", type=Path)
    ap.add_argument("output_directory", type=Path)
    ns = ap.parse_args()
    print(json.dumps(render(json.loads(ns.payload.read_text()), ns.output_directory), indent=2))
