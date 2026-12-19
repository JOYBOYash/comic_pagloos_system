"""Render Pagloo Comic Universe (PCU) 1:1 comic carousel slides via Pillow.

Supports:
  - 5-slide Manga Architecture (`slides[]`): 4 story slides + 1 summary slide.
    Each slide declares a manga `layout` (1 to 6 separated panels):
      1: single
      2: split_v, split_h
      3: manga_3_top, manga_3_bottom, manga_3_left, manga_3_right
      4: grid_2x2, manga_4_top, manga_4_bottom, manga_4_left
      5: manga_5_top, manga_5_bottom, manga_5_hero
      6: manga_6_2x3, manga_6_3x2
  - Emotional Speech Bubbles (`emotion`: normal | angry | shout | panic | whisper | thought | smug)
    plus inline `*word*` red emphasis without overdoing it.
  - Legacy `panels[]` (`4plus1` / `3plus1`) remains backwards-compatible.

Usage: python carousel_render.py <run_dir>
"""
import json
import math
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

import carousel_config as cfg

INK = (20, 20, 20, 255)
WHITE = (255, 255, 255, 255)
RED_EMOTION = (198, 28, 28, 255)
ANGRY_BG = (255, 245, 245, 255)
SMUG_BG = (255, 253, 244, 255)
SMUG_TEXT = (24, 62, 118, 255)
WHISPER_TEXT = (70, 70, 78, 255)
WHISPER_BORDER = (80, 80, 90, 255)
NARRATION_BG = (255, 246, 214, 255)
MUTED_INK = (48, 48, 48, 255)


def _find_font(candidates, size: int) -> ImageFont.FreeTypeFont:
    font_dirs = [
        Path("C:/Windows/Fonts"),
        Path("/usr/share/fonts"),
        Path("/System/Library/Fonts"),
        cfg.ASSETS_DIR / "fonts",
    ]
    for name in candidates:
        p = Path(name)
        if p.exists():
            return ImageFont.truetype(str(p), size=size)
        for d in font_dirs:
            fp = d / name
            if fp.exists():
                return ImageFont.truetype(str(fp), size=size)
    return ImageFont.load_default()


def _comic_font(size: int):
    return _find_font(
        ["comicbd.ttf", "ComicSansMSBold.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"],
        size,
    )


def _title_font(size: int):
    return _comic_font(size)


def _ui_font(size: int):
    return _find_font(
        ["comic.ttf", "comicbd.ttf", "arial.ttf", "DejaVuSans.ttf"],
        size,
    )


def _resolve_art_path(art_ref: str, run_dir: Path) -> Path | None:
    if not art_ref:
        return None
    p = Path(art_ref)
    if p.is_absolute() and p.exists():
        return p
    for base in (run_dir, cfg.REPO_ROOT, cfg.CONTENT_DIR):
        cand = (base / p).resolve()
        if cand.exists():
            return cand
    return None


def _strip_markers(s: str) -> str:
    return re.sub(r"\*([^*]+)\*", r"\1", str(s or ""))


def _tokenize_line(line: str, default_color, accent_color):
    """Split a line into [(segment_text, color), ...], parsing *word* accents."""
    parts = []
    pos = 0
    for m in re.finditer(r"\*([^*]+)\*", line):
        if m.start() > pos:
            parts.append((line[pos:m.start()], default_color))
        parts.append((m.group(1), accent_color))
        pos = m.end()
    if pos < len(line):
        parts.append((line[pos:], default_color))
    return parts or [("", default_color)]


def _expand_word_markers(text: str) -> str:
    """Convert '*multi word*' into '*multi* *word*' so wrapping never leaves stray '*'."""
    def repl(m):
        words = m.group(1).split()
        return " ".join(f"*{w}*" for w in words) if words else ""
    return re.sub(r"\*([^*]+)\*", repl, str(text or ""))


def _wrap_marked_text(draw: ImageDraw.ImageDraw, text: str, font, max_w: int) -> list[str]:
    """Wrap text by visible width while preserving *accent* tokens."""
    paragraphs = _expand_word_markers(text).split("\n")
    lines = []
    for para in paragraphs:
        words = para.strip().split()
        if not words:
            continue
        cur = words[0]
        for w in words[1:]:
            test = f"{cur} {w}"
            bbox = draw.textbbox((0, 0), _strip_markers(test), font=font)
            if (bbox[2] - bbox[0]) <= max_w:
                cur = test
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    return lines or [""]


def _fit_text_in_box(
    draw: ImageDraw.ImageDraw,
    text: str,
    inner_w: int,
    inner_h: int,
    start_size: int,
    min_size: int,
):
    for sz in range(start_size, min_size - 1, -2):
        font = _comic_font(sz)
        lines = _wrap_marked_text(draw, text, font, inner_w)
        line_h = int(sz * 1.22)
        total_h = line_h * len(lines)
        max_line_w = max(
            (draw.textbbox((0, 0), _strip_markers(ln), font=font)[2] for ln in lines),
            default=0,
        )
        if total_h <= inner_h and max_line_w <= inner_w:
            return font, lines, line_h
    font = _comic_font(min_size)
    lines = _wrap_marked_text(draw, text, font, inner_w)
    return font, lines, int(min_size * 1.2)


def _expand_triangle(ax, ay, bx, by, tip_x, tip_y, expand_px: float):
    cx = (ax + bx + tip_x) / 3.0
    cy = (ay + by + tip_y) / 3.0
    pts = []
    for px, py in ((ax, ay), (bx, by), (tip_x, tip_y)):
        vx, vy = px - cx, py - cy
        dist = math.hypot(vx, vy) or 1.0
        pts.append((px + vx / dist * expand_px, py + vy / dist * expand_px))
    return pts


def _jagged_burst_points(x1: int, y1: int, x2: int, y2: int, spikes_x: int = 7, spikes_y: int = 4, amp: int = 10):
    """Build a subtle clean comic shout/angry jagged perimeter around [x1, y1, x2, y2]."""
    pts = []
    w = x2 - x1
    h = y2 - y1
    # Top edge (L -> R)
    for i in range(spikes_x * 2 + 1):
        t = i / (spikes_x * 2)
        px = x1 + w * t
        py = y1 - (amp if i % 2 == 1 else 0)
        pts.append((px, py))
    # Right edge (T -> B)
    for i in range(1, spikes_y * 2 + 1):
        t = i / (spikes_y * 2)
        px = x2 + (amp if i % 2 == 1 else 0)
        py = y1 + h * t
        pts.append((px, py))
    # Bottom edge (R -> L)
    for i in range(1, spikes_x * 2 + 1):
        t = i / (spikes_x * 2)
        px = x2 - w * t
        py = y2 + (amp if i % 2 == 1 else 0)
        pts.append((px, py))
    # Left edge (B -> T)
    for i in range(1, spikes_y * 2):
        t = i / (spikes_y * 2)
        px = x1 - (amp if i % 2 == 1 else 0)
        py = y2 - h * t
        pts.append((px, py))
    return pts


def _draw_dashed_rounded_rect(draw: ImageDraw.ImageDraw, x1: int, y1: int, x2: int, y2: int, r: int, color, width: int):
    """Draw a subtle whisper dashed outline around the full rounded pill box."""
    dash = max(8, width * 3)
    gap = max(6, width * 2)
    for sy in (y1, y2):
        x = x1 + r
        while x < x2 - r:
            draw.line([(x, sy), (min(x + dash, x2 - r), sy)], fill=color, width=width)
            x += dash + gap
    for sx in (x1, x2):
        y = y1 + r
        while y < y2 - r:
            draw.line([(sx, y), (sx, min(y + dash, y2 - r))], fill=color, width=width)
            y += dash + gap
    # Subtle corner arcs so corners connect cleanly
    d = 2 * r
    for bbox, start, end in (
        ([x1, y1, x1 + d, y1 + d], 180, 270),
        ([x2 - d, y1, x2, y1 + d], 270, 360),
        ([x2 - d, y2 - d, x2, y2], 0, 90),
        ([x1, y2 - d, x1 + d, y2], 90, 180),
    ):
        draw.arc(bbox, start=start, end=end, fill=color, width=width)


def _draw_speech_bubble(
    layer: Image.Image,
    vp_w: int,
    vp_h: int,
    bubble: dict,
    scale: int,
):
    draw = ImageDraw.Draw(layer)
    box = bubble.get("box") or [0.07, 0.05, 0.86, 0.22]
    bx = int(box[0] * vp_w)
    by = int(box[1] * vp_h)
    bw = int(box[2] * vp_w)
    bh = int(box[3] * vp_h)
    x1, y1, x2, y2 = bx, by, bx + bw, by + bh

    emotion = str(bubble.get("emotion") or "normal").lower()
    shape = bubble.get("shape") or ("thought" if emotion == "thought" else "round")

    dim_ratio = min(vp_w, vp_h) / float(992 * scale)
    scale_f = max(0.55, dim_ratio)
    border_w = max(2 * scale, int(round(4 * scale * scale_f)))
    if emotion in ("angry", "shout"):
        border_w = max(border_w, int(round(4.5 * scale * scale_f)))

    radius = min(int(22 * scale * scale_f), bw // 3, bh // 3)

    # Emotion palette presets (subtle, never overdone)
    bg_color = WHITE
    text_color = INK
    accent_color = RED_EMOTION
    border_color = INK
    if emotion == "angry":
        bg_color = ANGRY_BG
        text_color = RED_EMOTION
    elif emotion == "shout":
        bg_color = WHITE
        text_color = INK
    elif emotion == "panic":
        bg_color = WHITE
        text_color = INK
        border_color = RED_EMOTION
    elif emotion == "whisper":
        bg_color = WHITE
        text_color = WHISPER_TEXT
        border_color = WHISPER_BORDER
    elif emotion == "smug":
        bg_color = SMUG_BG
        text_color = SMUG_TEXT

    tail = bubble.get("tail")
    tail_pts_outer = None
    tail_pts_inner = None
    tail_edge_info = None
    if tail and len(tail) == 2 and shape != "thought":
        tx = int(tail[0] * vp_w)
        ty = int(tail[1] * vp_h)
        cx = (x1 + x2) / 2.0
        cy = (y1 + y2) / 2.0
        dx = tx - cx
        dy = ty - cy
        half_base = max(9 * scale, min(20 * scale, bw // 8))
        inset = max(6 * scale, border_w * 2)

        if abs(dy) >= abs(dx) * 0.65:
            anchor_x = max(
                x1 + radius + half_base,
                min(x2 - radius - half_base, tx * 0.45 + cx * 0.55),
            )
            if ty >= cy:
                # Bottom edge: base sits inside the bubble interior so top edge never peeks
                ax, ay = anchor_x - half_base, y2 - inset
                bx_p, by_p = anchor_x + half_base, y2 - inset
                tail_edge_info = ("bottom", anchor_x - half_base, anchor_x + half_base, y2)
            else:
                ax, ay = anchor_x - half_base, y1 + inset
                bx_p, by_p = anchor_x + half_base, y1 + inset
                tail_edge_info = ("top", anchor_x - half_base, anchor_x + half_base, y1)
        else:
            anchor_y = max(
                y1 + radius + half_base,
                min(y2 - radius - half_base, ty * 0.45 + cy * 0.55),
            )
            if tx >= cx:
                ax, ay = x2 - inset, anchor_y - half_base
                bx_p, by_p = x2 - inset, anchor_y + half_base
                tail_edge_info = ("right", anchor_y - half_base, anchor_y + half_base, x2)
            else:
                ax, ay = x1 + inset, anchor_y - half_base
                bx_p, by_p = x1 + inset, anchor_y + half_base
                tail_edge_info = ("left", anchor_y - half_base, anchor_y + half_base, x1)

        tail_pts_inner = [(ax, ay), (bx_p, by_p), (tx, ty)]
        tail_pts_outer = _expand_triangle(ax, ay, bx_p, by_p, tx, ty, border_w * 1.15)

    # Draw bubble shape by emotion (outer outline first, then white/tint interior erasing tail base!)
    if emotion in ("angry", "shout") and shape != "thought":
        amp = max(5 * scale, int(8 * scale * scale_f))
        sx = max(5, min(9, bw // (45 * scale)))
        sy = max(2, min(4, bh // (45 * scale)))
        outer_pts = _jagged_burst_points(
            x1 - border_w, y1 - border_w, x2 + border_w, y2 + border_w, sx, sy, amp
        )
        inner_pts = _jagged_burst_points(x1, y1, x2, y2, sx, sy, max(3, amp - border_w))
        if tail_pts_outer:
            draw.polygon(tail_pts_outer, fill=border_color)
        draw.polygon(outer_pts, fill=border_color)
        draw.polygon(inner_pts, fill=bg_color)
        if tail_pts_inner:
            draw.polygon(tail_pts_inner, fill=bg_color)
    elif emotion == "whisper":
        w_stroke = max(2 * scale, border_w - 1)
        if tail_pts_outer:
            draw.polygon(tail_pts_outer, fill=border_color)
        draw.rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=bg_color)
        _draw_dashed_rounded_rect(draw, x1, y1, x2, y2, radius, border_color, w_stroke)
        if tail_pts_inner and tail_edge_info:
            # Erase dashed segment strictly under the tail opening, then fill clean white tail
            draw.polygon(tail_pts_inner, fill=bg_color)
            side, s0, s1, edge_c = tail_edge_info
            if side in ("top", "bottom"):
                draw.line([(s0, edge_c), (s1, edge_c)], fill=bg_color, width=w_stroke + 4)
            else:
                draw.line([(edge_c, s0), (edge_c, s1)], fill=bg_color, width=w_stroke + 4)
    else:
        if tail_pts_outer:
            draw.polygon(tail_pts_outer, fill=border_color)
        draw.rounded_rectangle(
            [x1 - border_w, y1 - border_w, x2 + border_w, y2 + border_w],
            radius=radius + border_w,
            fill=border_color,
        )
        draw.rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=bg_color)
        if tail_pts_inner:
            draw.polygon(tail_pts_inner, fill=bg_color)

    if shape == "thought" and tail and len(tail) == 2:
        tx, ty = int(tail[0] * vp_w), int(tail[1] * vp_h)
        sx = (x1 + x2) / 2.0
        sy = y2 if ty > y2 else y1
        for frac, r_dot in ((0.28, 9 * scale), (0.58, 6 * scale), (0.85, 4 * scale)):
            dx = sx + (tx - sx) * frac
            dy = sy + (ty - sy) * frac
            draw.ellipse(
                [dx - r_dot - border_w, dy - r_dot - border_w, dx + r_dot + border_w, dy + r_dot + border_w],
                fill=border_color,
            )
            draw.ellipse([dx - r_dot, dy - r_dot, dx + r_dot, dy + r_dot], fill=bg_color)

    raw_text = str(bubble.get("text") or "").strip().replace("→", "->")
    if not bubble.get("preserve_case"):
        raw_text = raw_text.upper()

    pad_x = max(8 * scale, int(15 * scale * scale_f))
    pad_y = max(6 * scale, int(11 * scale * scale_f))
    base_sz = int(bubble.get("font_size", 28 if emotion == "whisper" else 31) * scale_f)
    font, lines, line_h = _fit_text_in_box(
        draw,
        raw_text,
        max(32, bw - 2 * pad_x),
        max(22, bh - 2 * pad_y),
        start_size=base_sz * scale,
        min_size=12 * scale,
    )

    reveal_words = bubble.get("reveal_words")
    words_shown = 0
    total_text_h = line_h * len(lines)
    cur_y = y1 + (bh - total_text_h) // 2 - (2 * scale)
    for ln in lines:
        plain = _strip_markers(ln)
        bbox = draw.textbbox((0, 0), plain, font=font)
        lw = bbox[2] - bbox[0]
        lx = x1 + (bw - lw) // 2
        for seg, col in _tokenize_line(ln, text_color, accent_color):
            if not seg:
                continue
            if reveal_words is None:
                draw.text((lx, cur_y), seg, font=font, fill=col)
                lx += int(round(draw.textlength(seg, font=font)))
                continue
            for tok in re.findall(r"\S+\s*|\s+", seg):
                if words_shown < reveal_words:
                    draw.text((lx, cur_y), tok, font=font, fill=col)
                if tok.strip():
                    words_shown += 1
                lx += int(round(draw.textlength(tok, font=font)))
        cur_y += line_h


def _draw_narration(layer: Image.Image, vp_w: int, vp_h: int, narration, scale: int):
    if not narration:
        return
    if isinstance(narration, str):
        text = narration.strip()
    else:
        text = str(narration.get("text") or "").strip()
    if not text:
        return

    draw = ImageDraw.Draw(layer)
    dim_ratio = min(vp_w, vp_h) / float(992 * scale)
    sz = max(13, int(20 * max(0.62, dim_ratio))) * scale
    font = _comic_font(sz)
    pad_x, pad_y = int(10 * scale), int(7 * scale)
    max_w = int(vp_w * 0.80)
    lines = _wrap_marked_text(draw, text.upper(), font, max_w)
    line_h = int(sz * 1.2)
    text_w = max((draw.textbbox((0, 0), ln, font=font)[2] for ln in lines), default=50)
    box_w = text_w + 2 * pad_x
    box_h = line_h * len(lines) + 2 * pad_y

    margin = 12 * scale
    border = 3 * scale
    x1, y1 = margin, margin
    x2, y2 = x1 + box_w, y1 + box_h
    draw.rectangle([x1 - border, y1 - border, x2 + border, y2 + border], fill=INK)
    draw.rectangle([x1, y1, x2, y2], fill=NARRATION_BG)
    cy = y1 + pad_y - (2 * scale)
    for ln in lines:
        draw.text((x1 + pad_x, cy), ln, font=font, fill=INK)
        cy += line_h


def _draw_signs(layer: Image.Image, vp_w: int, vp_h: int, signs_list, scale: int):
    """Draw crisp prop/brand signage overlays (e.g. 'OVR', '₹800', 'VIP') cleanly on panels."""
    if not signs_list:
        return
    dim_ratio = min(vp_w, vp_h) / float(992 * scale)
    for item in signs_list:
        if isinstance(item, str):
            item = {"text": item}
        text = str(item.get("text") or "").strip()
        if not text:
            continue
        pos = item.get("pos") or [0.5, 0.14]
        angle = float(item.get("angle", 0))
        size = int(item.get("size", 26) * max(0.58, dim_ratio)) * scale
        bg = item.get("bg", "#1A2238")
        fg = item.get("fg", "#F2C14E")
        border = item.get("border", INK)
        bw = max(2, int(item.get("border_width", 3) * max(0.58, dim_ratio))) * scale
        pad_cfg = item.get("pad") or [14, 6]
        pad_x = int(pad_cfg[0] * max(0.65, dim_ratio)) * scale
        pad_y = int(pad_cfg[1] * max(0.65, dim_ratio)) * scale
        radius = int(item.get("radius", 8) * max(0.65, dim_ratio)) * scale

        font = _comic_font(size)
        tmp = Image.new("RGBA", (vp_w, vp_h), (0, 0, 0, 0))
        td = ImageDraw.Draw(tmp)
        bbox = td.textbbox((0, 0), text, font=font)
        tw = (bbox[2] - bbox[0]) + pad_x * 2 + bw * 2
        th = (bbox[3] - bbox[1]) + pad_y * 2 + bw * 2

        badge = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        bd = ImageDraw.Draw(badge)
        bd.rounded_rectangle(
            [bw // 2, bw // 2, tw - 1 - bw // 2, th - 1 - bw // 2],
            radius=radius,
            fill=bg,
            outline=border,
            width=bw,
        )
        bd.text((pad_x + bw - bbox[0], pad_y + bw - bbox[1]), text, font=font, fill=fg)
        if angle:
            badge = badge.rotate(angle, expand=True, resample=Image.Resampling.BICUBIC)
        px = int(pos[0] * vp_w - badge.width / 2)
        py = int(pos[1] * vp_h - badge.height / 2)
        layer.alpha_composite(badge, (px, py))


def _draw_sfx(layer: Image.Image, vp_w: int, vp_h: int, sfx_list, scale: int):
    if not sfx_list:
        return
    dim_ratio = min(vp_w, vp_h) / float(992 * scale)
    for item in sfx_list:
        if isinstance(item, str):
            item = {"text": item}
        text = str(item.get("text") or "").strip()
        if not text:
            continue
        pos = item.get("pos") or [0.74, 0.28]
        angle = float(item.get("angle", -12))
        emotion = str(item.get("emotion") or "").lower()
        size = int(item.get("size", 38) * max(0.58, dim_ratio)) * scale
        default_fill = "#C61C1C" if emotion in ("angry", "shout", "impact") else "#141414"
        fill = item.get("color", default_fill)
        stroke_col = item.get("stroke", "#FFFFFF")
        stroke_w = max(2, int(item.get("stroke_width", 5) * max(0.58, dim_ratio))) * scale

        font = _title_font(size)
        tmp = Image.new("RGBA", (vp_w, vp_h), (0, 0, 0, 0))
        td = ImageDraw.Draw(tmp)
        bbox = td.textbbox((0, 0), text, font=font, stroke_width=stroke_w)
        tw = bbox[2] - bbox[0] + stroke_w * 4
        th = bbox[3] - bbox[1] + stroke_w * 4

        stamp = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        sd = ImageDraw.Draw(stamp)
        sd.text(
            (stroke_w * 2 - bbox[0], stroke_w * 2 - bbox[1]),
            text,
            font=font,
            fill=fill,
            stroke_width=stroke_w,
            stroke_fill=stroke_col,
        )
        rotated = stamp.rotate(angle, expand=True, resample=Image.Resampling.BICUBIC)
        px = int(pos[0] * vp_w - rotated.width / 2)
        py = int(pos[1] * vp_h - rotated.height / 2)
        layer.alpha_composite(rotated, (px, py))


def _render_panel_viewport(
    panel: dict,
    run_dir: Path,
    vp_w: int,
    vp_h: int,
    scale: int,
    border_px: int = 5,
) -> Image.Image:
    art_path = _resolve_art_path(panel.get("art", ""), run_dir)
    if art_path is None:
        raise SystemExit(
            f"Panel art not found: {panel.get('art')!r}. "
            "Generate the panel PNGs first (see .claude/skills/pcu-art-direction/SKILL.md)."
        )

    art = Image.open(art_path).convert("RGBA")
    crop = panel.get("crop")
    if crop and len(crop) == 4:
        aw, ah = art.size
        art = art.crop((int(crop[0] * aw), int(crop[1] * ah), int(crop[2] * aw), int(crop[3] * ah)))
    focus = panel.get("centering") or (0.5, 0.5)
    vp = ImageOps.fit(
        art,
        (vp_w, vp_h),
        method=Image.Resampling.LANCZOS,
        centering=(float(focus[0]), float(focus[1])),
    )

    overlay = Image.new("RGBA", (vp_w, vp_h), (0, 0, 0, 0))
    _draw_signs(overlay, vp_w, vp_h, panel.get("signs") or [], scale)
    _draw_narration(overlay, vp_w, vp_h, panel.get("narration"), scale)
    for bubble in panel.get("bubbles") or []:
        _draw_speech_bubble(overlay, vp_w, vp_h, bubble, scale)
    _draw_sfx(overlay, vp_w, vp_h, panel.get("sfx") or [], scale)

    vp = Image.alpha_composite(vp, overlay)

    bw = border_px * scale
    bd = ImageDraw.Draw(vp)
    for i in range(bw):
        bd.rectangle([i, i, vp_w - 1 - i, vp_h - 1 - i], outline=INK)
    return vp


def _manga_boxes(layout: str, x0: int, y0: int, area_w: int, area_h: int, gutter: int) -> list[tuple[int, int, int, int]]:
    """Compute [x, y, w, h] sub-panel boxes for 1- to 6-panel manga slide architectures."""
    half_w = (area_w - gutter) // 2
    half_h = (area_h - gutter) // 2
    w_right = area_w - half_w - gutter
    h_bot = area_h - half_h - gutter

    third_w = (area_w - 2 * gutter) // 3
    w3_last = area_w - 2 * third_w - 2 * gutter
    third_h = (area_h - 2 * gutter) // 3
    h3_last = area_h - 2 * third_h - 2 * gutter

    if layout == "single":
        return [(x0, y0, area_w, area_h)]
    if layout == "split_v":
        return [(x0, y0, half_w, area_h), (x0 + half_w + gutter, y0, w_right, area_h)]
    if layout == "split_h":
        return [(x0, y0, area_w, half_h), (x0, y0 + half_h + gutter, area_w, h_bot)]
    if layout == "manga_3_top":
        return [
            (x0, y0, half_w, half_h),
            (x0 + half_w + gutter, y0, w_right, half_h),
            (x0, y0 + half_h + gutter, area_w, h_bot),
        ]
    if layout == "manga_3_bottom":
        return [
            (x0, y0, area_w, half_h),
            (x0, y0 + half_h + gutter, half_w, h_bot),
            (x0 + half_w + gutter, y0 + half_h + gutter, w_right, h_bot),
        ]
    if layout == "manga_3_left":
        return [
            (x0, y0, half_w, area_h),
            (x0 + half_w + gutter, y0, w_right, half_h),
            (x0 + half_w + gutter, y0 + half_h + gutter, w_right, h_bot),
        ]
    if layout == "manga_3_right":
        return [
            (x0, y0, half_w, half_h),
            (x0, y0 + half_h + gutter, half_w, h_bot),
            (x0 + half_w + gutter, y0, w_right, area_h),
        ]
    if layout == "grid_2x2":
        return [
            (x0, y0, half_w, half_h),
            (x0 + half_w + gutter, y0, w_right, half_h),
            (x0, y0 + half_h + gutter, half_w, h_bot),
            (x0 + half_w + gutter, y0 + half_h + gutter, w_right, h_bot),
        ]
    if layout == "manga_4_top":
        # 1 wide top + 3 bottom
        return [
            (x0, y0, area_w, half_h),
            (x0, y0 + half_h + gutter, third_w, h_bot),
            (x0 + third_w + gutter, y0 + half_h + gutter, third_w, h_bot),
            (x0 + 2 * (third_w + gutter), y0 + half_h + gutter, w3_last, h_bot),
        ]
    if layout == "manga_4_bottom":
        # 3 top + 1 wide bottom
        return [
            (x0, y0, third_w, half_h),
            (x0 + third_w + gutter, y0, third_w, half_h),
            (x0 + 2 * (third_w + gutter), y0, w3_last, half_h),
            (x0, y0 + half_h + gutter, area_w, h_bot),
        ]
    if layout == "manga_4_left":
        # 1 tall left + 3 stacked right
        return [
            (x0, y0, half_w, area_h),
            (x0 + half_w + gutter, y0, w_right, third_h),
            (x0 + half_w + gutter, y0 + third_h + gutter, w_right, third_h),
            (x0 + half_w + gutter, y0 + 2 * (third_h + gutter), w_right, h3_last),
        ]
    if layout == "manga_5_top":
        # 2 top + 3 bottom
        return [
            (x0, y0, half_w, half_h),
            (x0 + half_w + gutter, y0, w_right, half_h),
            (x0, y0 + half_h + gutter, third_w, h_bot),
            (x0 + third_w + gutter, y0 + half_h + gutter, third_w, h_bot),
            (x0 + 2 * (third_w + gutter), y0 + half_h + gutter, w3_last, h_bot),
        ]
    if layout == "manga_5_bottom":
        # 3 top + 2 bottom
        return [
            (x0, y0, third_w, half_h),
            (x0 + third_w + gutter, y0, third_w, half_h),
            (x0 + 2 * (third_w + gutter), y0, w3_last, half_h),
            (x0, y0 + half_h + gutter, half_w, h_bot),
            (x0 + half_w + gutter, y0 + half_h + gutter, w_right, h_bot),
        ]
    if layout == "manga_5_hero":
        # Top row: 1 big hero left (2/3) + 1 right (1/3); bottom row: 3 equal
        hero_w = area_w - third_w - gutter
        return [
            (x0, y0, hero_w, half_h),
            (x0 + hero_w + gutter, y0, third_w, half_h),
            (x0, y0 + half_h + gutter, third_w, h_bot),
            (x0 + third_w + gutter, y0 + half_h + gutter, third_w, h_bot),
            (x0 + 2 * (third_w + gutter), y0 + half_h + gutter, w3_last, h_bot),
        ]
    if layout == "manga_6_2x3":
        # 2 columns x 3 rows
        return [
            (x0, y0, half_w, third_h),
            (x0 + half_w + gutter, y0, w_right, third_h),
            (x0, y0 + third_h + gutter, half_w, third_h),
            (x0 + half_w + gutter, y0 + third_h + gutter, w_right, third_h),
            (x0, y0 + 2 * (third_h + gutter), half_w, h3_last),
            (x0 + half_w + gutter, y0 + 2 * (third_h + gutter), w_right, h3_last),
        ]
    if layout == "manga_6_3x2":
        # 3 columns x 2 rows
        return [
            (x0, y0, third_w, half_h),
            (x0 + third_w + gutter, y0, third_w, half_h),
            (x0 + 2 * (third_w + gutter), y0, w3_last, half_h),
            (x0, y0 + half_h + gutter, third_w, h_bot),
            (x0 + third_w + gutter, y0 + half_h + gutter, third_w, h_bot),
            (x0 + 2 * (third_w + gutter), y0 + half_h + gutter, w3_last, h_bot),
        ]
    raise SystemExit(f"Unknown manga slide layout: {layout!r}")


def _render_manga_slide(slide_spec: dict, plan: dict, run_dir: Path, canvas_w: int, canvas_h: int, scale: int) -> Image.Image:
    slide = Image.new("RGBA", (canvas_w, canvas_h), WHITE)
    draw = ImageDraw.Draw(slide)

    layout = slide_spec.get("layout", "single")
    cells = slide_spec.get("cells") or []
    title = str(slide_spec.get("title") or "").strip()
    footer = str(slide_spec.get("footer") or "").strip()
    watermark = str(slide_spec.get("watermark") or "").strip()

    top_band = (86 * scale) if title else (44 * scale)
    bottom_band = (54 * scale) if footer else (44 * scale)
    avail_h = canvas_h - top_band - bottom_band
    side_margin = (canvas_w - avail_h) // 2 if (title or footer) else (44 * scale)
    area_w = canvas_w - 2 * side_margin
    gutter = 16 * scale

    if title:
        t_font = _title_font(44 * scale)
        tb = draw.textbbox((0, 0), title.upper(), font=t_font)
        title_y = top_band - (tb[3] - tb[1]) - 18 * scale
        draw.text((side_margin, max(16 * scale, title_y)), title.upper(), font=t_font, fill=INK)

    boxes = _manga_boxes(layout, side_margin, top_band, area_w, avail_h, gutter)
    if len(cells) < len(boxes):
        raise SystemExit(f"Slide layout {layout!r} needs {len(boxes)} cells, got {len(cells)}.")

    border_px = 5 if layout == "single" else 4
    for cell, (cx, cy, cw, ch) in zip(cells, boxes):
        vp = _render_panel_viewport(cell, run_dir, cw, ch, scale, border_px=border_px)
        slide.alpha_composite(vp, (cx, cy))

    if footer:
        h_font = _ui_font(21 * scale)
        hy = top_band + avail_h + 12 * scale
        draw.text((side_margin, hy), footer, font=h_font, fill=MUTED_INK)

    return slide


def _render_standalone_slide(vp: Image.Image, canvas_w: int, canvas_h: int, margin: int) -> Image.Image:
    slide = Image.new("RGBA", (canvas_w, canvas_h), WHITE)
    slide.alpha_composite(vp, (margin, margin))
    return slide


def _render_grid_slide(
    viewports: list[Image.Image],
    plan: dict,
    canvas_w: int,
    canvas_h: int,
    scale: int,
) -> Image.Image:
    slide = Image.new("RGBA", (canvas_w, canvas_h), WHITE)
    draw = ImageDraw.Draw(slide)

    top_band = 88 * scale
    bottom_band = 54 * scale
    gutter = 22 * scale
    avail_h = canvas_h - top_band - bottom_band
    cell = (avail_h - gutter) // 2
    side_margin = (canvas_w - (cell * 2 + gutter)) // 2

    title = str(plan.get("title") or "PAGLOO COMICS").strip().upper()
    t_font = _title_font(44 * scale)
    tb = draw.textbbox((0, 0), title, font=t_font)
    title_y = top_band - (tb[3] - tb[1]) - 20 * scale
    draw.text((side_margin, max(16 * scale, title_y)), title, font=t_font, fill=INK)

    coords = [
        (side_margin, top_band),
        (side_margin + cell + gutter, top_band),
        (side_margin, top_band + cell + gutter),
        (side_margin + cell + gutter, top_band + cell + gutter),
    ]
    for vp, (gx, gy) in zip(viewports[:4], coords):
        mini = vp.resize((cell, cell), resample=Image.Resampling.LANCZOS)
        bd = ImageDraw.Draw(mini)
        for i in range(4 * scale):
            bd.rectangle([i, i, cell - 1 - i, cell - 1 - i], outline=INK)
        slide.alpha_composite(mini, (gx, gy))

    handle = str(plan.get("handle") or cfg.DEFAULT_HANDLE).strip()
    if handle:
        h_font = _ui_font(21 * scale)
        hy = top_band + cell * 2 + gutter + 12 * scale
        draw.text((side_margin, hy), handle, font=h_font, fill=MUTED_INK)

    return slide


def render(run_dir):
    run_dir = Path(run_dir)
    plan = json.loads((run_dir / "plan.json").read_text(encoding="utf-8"))
    out_dir = run_dir / "slides"
    out_dir.mkdir(parents=True, exist_ok=True)

    scale = cfg.SUPERSAMPLE
    w = cfg.CANVAS_W * scale
    h = cfg.CANVAS_H * scale
    out_files = []

    if plan.get("slides"):
        slides_spec = plan["slides"]
        for i, sp in enumerate(slides_spec, 1):
            hi = _render_manga_slide(sp, plan, run_dir, w, h, scale)
            final = hi.resize((cfg.CANVAS_W, cfg.CANVAS_H), resample=Image.Resampling.LANCZOS).convert("RGB")
            out_path = out_dir / f"slide{i:02d}.png"
            final.save(out_path, format="PNG", optimize=True)
            out_files.append(str(out_path))
            print(f"[slide {i}] {sp.get('layout', 'single'):<14} -> {out_path}")
        layout_label = f"manga-{len(slides_spec)}"
    else:
        panels = plan.get("panels") or []
        if len(panels) != 4:
            raise SystemExit(f"PCU comics require exactly 4 panels (got {len(panels)}).")

        margin = 44 * scale
        vp_size = w - 2 * margin
        viewports = [_render_panel_viewport(p, run_dir, vp_size, vp_size, scale) for p in panels]

        layout_label = plan.get("layout", cfg.DEFAULT_LAYOUT)
        standalone_count = 3 if layout_label == "3plus1" else 4

        for i in range(standalone_count):
            hi = _render_standalone_slide(viewports[i], w, h, margin)
            final = hi.resize((cfg.CANVAS_W, cfg.CANVAS_H), resample=Image.Resampling.LANCZOS).convert("RGB")
            out_path = out_dir / f"slide{i + 1:02d}.png"
            final.save(out_path, format="PNG", optimize=True)
            out_files.append(str(out_path))
            print(f"[slide {i + 1}] panel {i + 1:<2} -> {out_path}")

        grid_hi = _render_grid_slide(viewports, plan, w, h, scale)
        grid_final = grid_hi.resize((cfg.CANVAS_W, cfg.CANVAS_H), resample=Image.Resampling.LANCZOS).convert("RGB")
        grid_idx = standalone_count + 1
        grid_path = out_dir / f"slide{grid_idx:02d}.png"
        grid_final.save(grid_path, format="PNG", optimize=True)
        out_files.append(str(grid_path))
        print(f"[slide {grid_idx}] 2x2 grid -> {grid_path}")

    plan["slide_files"] = out_files
    plan["slide_count"] = len(out_files)
    (run_dir / "plan.json").write_text(
        json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"\nRendered {len(out_files)} slide(s) ({cfg.CANVAS_W}x{cfg.CANVAS_H}, {layout_label}) -> {out_dir}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: python carousel_render.py <run_dir>")
        raise SystemExit(1)
    render(sys.argv[1])
