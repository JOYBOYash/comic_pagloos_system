"""Render Pagloo Comic Universe (PCU) 9:16 vertical comic Reels (ref.mp4 format, SFX + BGM edition).

No TTS/voices — driven by:
  - Alternating real 9:16 vertical gameplay/motion backgrounds in videos/backgrounds/ (bg3.mp4, bg4.mp4)
  - Lowered playful BGM from videos/bgms/ with automatic sidechain-style ducking during SFX punches
  - Context- & emotion-aware comic SFX from videos/sfx/ + crisp typing taps during word-by-word reveals
  - Centered rounded comic card with drop shadow + subtle pop-in zoom & impact shake on boom/panic beats
  - Progressive word-by-word bubble text reveal calibrated to natural reading speed (~0.24s/word)

Usage:
  python carousel/scripts/carousel_reel.py --content carousel/content/doomsday-in-india.json
  python carousel/scripts/carousel_reel.py --content carousel/content/avengers-10k-ticket.json --out carousel/output/batch-01/pcu-avengers-10k-ticket/reel.mp4
"""
import argparse
import hashlib
import json
import math
import random
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import carousel_config as cfg  # noqa: E402
import carousel_render as cr  # noqa: E402

REEL_W = 1080
REEL_H = 1920
FPS = 30
SR = 44100

VIDEOS_DIR = cfg.REPO_ROOT / "videos"
BG_DIR = VIDEOS_DIR / "backgrounds"
BGM_DIR = VIDEOS_DIR / "bgms"
SFX_DIR = VIDEOS_DIR / "sfx"


def _slug_hash(slug: str) -> int:
    return int(hashlib.md5(slug.encode("utf-8")).hexdigest(), 16)


def _pick_background(slug: str, bg_arg: str | None, bg_index: int | None) -> tuple[Path | None, float]:
    if bg_arg and bg_arg != "auto":
        p = Path(bg_arg).resolve()
        return (p if p.exists() else None), float((_slug_hash(slug) % 90) + 6)
    bgs = sorted(BG_DIR.glob("*.mp4")) if BG_DIR.exists() else []
    if not bgs:
        return None, 0.0
    if bg_index is not None:
        idx = bg_index % len(bgs)
    elif "10k" in slug or "batch-01" in slug:
        idx = 0
    elif "doomsday" in slug or "batch-02" in slug:
        idx = 1 % len(bgs)
    else:
        idx = _slug_hash(slug) % len(bgs)
    chosen = bgs[idx]
    offset = float((_slug_hash(slug + chosen.name) % 120) + 4)
    return chosen, offset


def _pick_bgm(slug: str, bgm_arg: str | None) -> Path | None:
    if bgm_arg and bgm_arg != "auto":
        p = Path(bgm_arg).resolve()
        return p if p.exists() else None
    bgms = sorted(BGM_DIR.glob("*.mp3")) + sorted(BGM_DIR.glob("*.wav")) if BGM_DIR.exists() else []
    if not bgms:
        return None
    by_name = {p.stem.lower(): p for p in bgms}
    if "doomsday" in slug and "comic-shenanigans-happening" in by_name:
        return by_name["comic-shenanigans-happening"]
    if "10k" in slug and "funny-piano-vibe" in by_name:
        return by_name["funny-piano-vibe"]
    if ("gpt" in slug or "ai" in slug) and "naughty-comic-kid-running" in by_name:
        return by_name["naughty-comic-kid-running"]
    if "wrapped" in slug and "happy-comic-dancing-music" in by_name:
        return by_name["happy-comic-dancing-music"]
    return bgms[_slug_hash(slug) % len(bgms)]


def _load_sfx_library() -> dict[str, Path]:
    if not SFX_DIR.exists():
        return {}
    out = {}
    for ext in ("*.mp3", "*.wav", "*.ogg", "*.m4a"):
        for p in sorted(SFX_DIR.glob(ext)):
            out[p.stem.lower()] = p
    return out


def _resolve_sfx(lib: dict[str, Path], *candidates: str) -> Path | None:
    for c in candidates:
        key = Path(c).stem.lower()
        if key in lib:
            return lib[key]
        for k, path in lib.items():
            if key in k:
                return path
    return None


def _decode_audio_f32(ffmpeg: str, audio_path: Path, max_sec: float | None = None) -> np.ndarray:
    cmd = [ffmpeg, "-v", "error"]
    if max_sec is not None:
        cmd += ["-t", f"{max_sec:.3f}"]
    cmd += ["-i", str(audio_path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "pipe:1"]
    res = subprocess.run(cmd, capture_output=True, check=True)
    return np.frombuffer(res.stdout, dtype=np.float32).copy()


def _trim_fade(wave_arr: np.ndarray, max_sec: float, fade_out: float = 0.08) -> np.ndarray:
    max_n = min(len(wave_arr), int(max_sec * SR))
    if max_n <= 0:
        return np.zeros(0, dtype=np.float32)
    out = wave_arr[:max_n].copy()
    fn = min(max_n, int(fade_out * SR))
    if fn > 0:
        out[-fn:] *= np.linspace(1.0, 0.0, fn, dtype=np.float32)
    return out


def _normalize_rms(wave_arr: np.ndarray, target_peak: float = 0.78) -> np.ndarray:
    pk = float(np.max(np.abs(wave_arr))) if len(wave_arr) else 0.0
    if pk < 1e-5:
        return wave_arr
    return wave_arr * (target_peak / pk)


def _select_cell_sfx(
    cell: dict,
    bubble: dict | None,
    cell_idx: int,
    total_cells: int,
    lib: dict[str, Path],
    rng: random.Random,
) -> tuple[str | None, float, bool]:
    """Choose an expressive meme SFX file stem, max duration, and whether card shakes."""
    explicit = (bubble or {}).get("reel_sfx") or cell.get("reel_sfx")
    if explicit:
        return str(explicit), 1.4, False

    txt = cr._strip_markers((bubble or {}).get("text") or "").upper()
    emo = str((bubble or {}).get("emotion") or "normal").lower()
    sfx_texts = " ".join(
        (s.get("text", "") if isinstance(s, dict) else str(s)).upper()
        for s in (cell.get("sfx") or [])
    )
    all_txt = f"{txt} {sfx_texts}"

    if cell_idx == total_cells - 1:
        if any(k in all_txt for k in ("CHAI", "SPLIT", "KEYCHAIN", "O.T.T", "KHA LE")):
            return "failure-trumpet-sfx", 1.8, False
        return "thudd-sfx", 1.1, True

    if any(k in all_txt for k in ("CALL", "WORK FROM", "ZOOM", "AUDIO")):
        return "discord-calling-sfx", 1.0, False
    if any(k in all_txt for k in ("PEEP", "PUTT-PUTT", "HONK")):
        return "duck-quack-sfx", 0.7, False
    if any(k in all_txt for k in ("BUZZZ", "FLY")):
        return "glitch-effect-sfx", 0.75, False
    if any(k in all_txt for k in ("₹25K", "₹800", "₹10K", "₹500")):
        if emo in ("angry", "panic"):
            return "funny-vine-boom-sfx", 1.2, True
        return "error-sfx", 0.9, True

    if emo == "angry":
        pick = rng.choice(["funny-vine-boom-sfx", "cartoon-boom-sfx", "funny-punch-impact-hit"])
        return pick, 1.2, True
    if emo == "shout":
        return rng.choice(["funny-scream-sfx", "funny-vine-boom-sfx"]), 1.1, True
    if emo == "panic":
        return rng.choice(["funny-faah-sfx", "error-sfx", "glitch-effect-sfx"]), 1.1, True
    if emo == "smug":
        return rng.choice(["sus-sfx", "sus2-sfx", "funny-sarcastic-evil-laugh-sfx"]), 1.3, False
    if emo == "whisper":
        return "thud2-sfx", 0.9, False
    if cell_idx == 0:
        return "dramatic-title-hit-cinematic-sfx", 1.2, True
    return rng.choice(["soft-tap-sfx", "click-sfx", "sub-title-transition"]), 0.7, False


def _make_fallback_bg_tile() -> Image.Image:
    tile = Image.new("RGB", (REEL_W, REEL_H))
    d = ImageDraw.Draw(tile)
    colors = [(78, 162, 245), (105, 186, 252), (98, 179, 86), (168, 121, 78), (232, 164, 72)]
    bs = 90
    rng = np.random.default_rng(42)
    for gy in range(0, REEL_H, bs):
        for gx in range(0, REEL_W, bs):
            c = tuple(int(v) for v in np.clip(np.array(colors[(gy // 240 + gx // 360) % len(colors)]) + rng.integers(-16, 17, 3), 20, 250))
            d.rectangle([gx, gy, gx + bs - 1, gy + bs - 1], fill=c)
    return tile.filter(ImageFilter.GaussianBlur(radius=6))


def _open_bg_stream(bg_video: Path | None, offset_sec: float, ffmpeg: str) -> subprocess.Popen | None:
    if not bg_video or not bg_video.exists():
        return None
    cmd = [
        ffmpeg, "-v", "error",
        "-ss", f"{offset_sec:.2f}",
        "-stream_loop", "-1", "-i", str(bg_video),
        "-vf", f"fps={FPS},scale={REEL_W}:{REEL_H}:force_original_aspect_ratio=increase,crop={REEL_W}:{REEL_H},gblur=sigma=1.6",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1",
    ]
    return subprocess.Popen(cmd, stdout=subprocess.PIPE)


def _rounded_card_and_shadow(panel_img: Image.Image, radius: int = 38):
    cw, ch = panel_img.size
    mask = Image.new("L", (cw, ch), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=radius, fill=255)
    card = panel_img.convert("RGBA")
    card.putalpha(mask)

    bd = ImageDraw.Draw(card)
    bd.rounded_rectangle([2, 2, cw - 3, ch - 3], radius=radius, outline=cr.INK, width=7)

    shad = Image.new("RGBA", (cw + 60, ch + 60), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shad)
    sd.rounded_rectangle([30, 38, cw + 30, ch + 38], radius=radius + 4, fill=(0, 0, 0, 150))
    shad = shad.filter(ImageFilter.GaussianBlur(radius=18))
    return card, shad


def _card_size_for_cell(cell: dict, run_dir: Path) -> tuple[int, int]:
    art_path = cr._resolve_art_path(cell.get("art", ""), run_dir)
    if not art_path:
        return 900, 900
    with Image.open(art_path) as im:
        aw, ah = im.size
    crop = cell.get("crop")
    if crop and len(crop) == 4:
        cw_f = max(0.15, (crop[2] - crop[0]) * aw)
        ch_f = max(0.15, (crop[3] - crop[1]) * ah)
    else:
        cw_f, ch_f = float(aw), float(ah)
    ratio = ch_f / cw_f
    card_w = 900
    card_h = int(np.clip(card_w * ratio, 580, 1140))
    card_h += card_h % 2
    return card_w, card_h


def _compose_reel_frame(
    bg_arr: np.ndarray,
    card_rgba: Image.Image,
    shadow_rgba: Image.Image,
    title: str,
    handle: str,
    zoom: float = 1.0,
    shake_xy: tuple[int, int] = (0, 0),
) -> np.ndarray:
    canvas = Image.fromarray(bg_arr).convert("RGBA")
    draw = ImageDraw.Draw(canvas)

    cw, ch = card_rgba.size
    if abs(zoom - 1.0) > 1e-3:
        zw, zh = max(64, int(cw * zoom)), max(64, int(ch * zoom))
        card = card_rgba.resize((zw, zh), resample=Image.Resampling.BILINEAR)
        shad = shadow_rgba.resize((zw + 60, zh + 60), resample=Image.Resampling.BILINEAR)
    else:
        zw, zh = cw, ch
        card = card_rgba
        shad = shadow_rgba

    cx = (REEL_W - zw) // 2 + shake_xy[0]
    cy = (REEL_H - zh) // 2 + 12 + shake_xy[1]
    canvas.alpha_composite(shad, (cx - 30, cy - 22))
    canvas.alpha_composite(card, (cx, cy))

    if title:
        t_font = cr._title_font(44)
        tb = draw.textbbox((0, 0), title, font=t_font)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        px, py = 26, 12
        bx1 = (REEL_W - tw) // 2 - px
        by1 = max(145, ((REEL_H - ch) // 2) - th - 58)
        draw.rounded_rectangle(
            [bx1, by1, bx1 + tw + 2 * px, by1 + th + 2 * py],
            radius=22,
            fill=(255, 255, 255, 245),
            outline=cr.INK,
            width=4,
        )
        draw.text((bx1 + px - tb[0], by1 + py - tb[1]), title, font=t_font, fill=cr.INK)

    if handle:
        h_font = cr._ui_font(28)
        hb = draw.textbbox((0, 0), handle, font=h_font)
        hw, hh = hb[2] - hb[0], hb[3] - hb[1]
        hx1 = (REEL_W - hw) // 2 - 20
        hy1 = min(REEL_H - 220, ((REEL_H + ch) // 2) + 46)
        draw.rounded_rectangle(
            [hx1, hy1, hx1 + hw + 40, hy1 + hh + 18],
            radius=18,
            fill=(20, 20, 20, 220),
        )
        draw.text((hx1 + 20 - hb[0], hy1 + 9 - hb[1]), handle, font=h_font, fill=cr.WHITE)

    return np.asarray(canvas.convert("RGB"), dtype=np.uint8)


def build_reel(
    content_path: Path,
    out_mp4: Path,
    bg_arg: str | None = "auto",
    bg_index: int | None = None,
    bgm_arg: str | None = "auto",
    bgm_volume: float = 0.16,
):
    content = json.loads(content_path.read_text(encoding="utf-8"))
    slug = str(content.get("slug") or content_path.stem)
    title = str(content.get("title") or "PAGLOO COMICS").strip().upper()
    handle = str(content.get("handle") or cfg.DEFAULT_HANDLE).strip()
    slides = content.get("slides") or []
    if not slides:
        raise SystemExit("Content JSON must define `slides[]` to build a reel.")

    story_slides = slides[:-1] if len(slides) > 1 and slides[-1].get("layout") == "grid_2x2" else slides
    cells = [cell for sp in story_slides for cell in (sp.get("cells") or [])]

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    sfx_lib = _load_sfx_library()
    sfx_cache: dict[str, np.ndarray] = {}
    rng = random.Random(_slug_hash(slug))

    def get_sfx(stem: str, max_sec: float = 1.4) -> np.ndarray:
        cache_k = f"{stem}:{max_sec:.2f}"
        if cache_k not in sfx_cache:
            p = _resolve_sfx(sfx_lib, stem)
            if p is None:
                sfx_cache[cache_k] = np.zeros(0, dtype=np.float32)
            else:
                arr = _decode_audio_f32(ffmpeg, p, max_sec=max_sec + 0.1)
                sfx_cache[cache_k] = _normalize_rms(_trim_fade(arr, max_sec), target_peak=0.82)
        return sfx_cache[cache_k]

    # 1. Build visual timeline & SFX triggers (zero TTS; reading-paced progressive word reveal!)
    timeline = []
    audio_events: list[tuple[float, np.ndarray, float]] = []  # (start_t, wave, gain)
    duck_windows: list[tuple[float, float]] = []
    cursor_t = 0.20

    # Opening impact hit
    intro_wav = get_sfx("title-impact", max_sec=1.15)
    if len(intro_wav) == 0:
        intro_wav = get_sfx("dramatic-title-hit-cinematic-sfx", max_sec=1.15)
    if len(intro_wav):
        audio_events.append((0.05, intro_wav, 0.72))
        duck_windows.append((0.05, 0.90))

    tap_a = get_sfx("soft-tap-sfx", max_sec=0.07)
    tap_b = get_sfx("soft-tap-sfx-2", max_sec=0.07)
    tap_c = get_sfx("click-sfx", max_sec=0.07)
    taps = [w for w in (tap_a, tap_b, tap_c) if len(w)]

    whoosh_a = get_sfx("whoosh-sfx", max_sec=0.45)
    whoosh_b = get_sfx("whoosh2-sfx", max_sec=0.45)
    whooshes = [w for w in (whoosh_a, whoosh_b) if len(w)]

    for ci, cell in enumerate(cells):
        card_w, card_h = _card_size_for_cell(cell, cfg.REPO_ROOT)
        card_start = cursor_t
        if ci > 0 and whooshes:
            w_sfx = whooshes[ci % len(whooshes)]
            audio_events.append((max(0.0, card_start - 0.06), w_sfx, 0.52))

        bubbles = cell.get("bubbles") or []
        bubble_timings = []
        shake_t = None

        if not bubbles:
            # Visual-only / SFX card (e.g. PUTT-PUTT! auto or BUZZZ... fly)
            dur = 2.0
            stem, max_s, do_shake = _select_cell_sfx(cell, None, ci, len(cells), sfx_lib, rng)
            if stem:
                sw = get_sfx(stem, max_sec=max_s)
                if len(sw):
                    sfx_at = card_start + 0.25
                    audio_events.append((sfx_at, sw, 0.85))
                    duck_windows.append((sfx_at, sfx_at + min(1.0, max_s)))
                    if do_shake:
                        shake_t = sfx_at
            bubble_timings.append((card_start, card_start + dur, 0, []))
            cursor_t += dur + 0.14
        else:
            for bi, b in enumerate(bubbles):
                words = cr._strip_markers(b.get("text") or "").split()
                nw = max(1, len(words))
                # Comfortable reading speed: 0.23s/word + 0.70s beat pause to absorb punchline
                type_dur = max(0.75, nw * 0.23)
                hold_dur = 0.72 if len(bubbles) == 1 else 0.55
                b_start = cursor_t + 0.10
                w_times = [b_start + (i * (type_dur / nw)) for i in range(nw)]

                # Soft subtle typing ticks across word reveals (every 2nd word so it stays crisp, non-annoying)
                if taps:
                    for wi, wt in enumerate(w_times):
                        if wi % 2 == 0:
                            audio_events.append((wt, taps[wi % len(taps)], 0.24))

                # Trigger comic punch SFX right on bubble finish (when the punch word lands!) or entry
                stem, max_s, do_shake = _select_cell_sfx(cell, b, ci, len(cells), sfx_lib, rng)
                if stem:
                    sw = get_sfx(stem, max_sec=max_s)
                    if len(sw):
                        emo = str(b.get("emotion") or "normal").lower()
                        sfx_at = (b_start + 0.08) if emo in ("shout", "panic") else (b_start + type_dur * 0.72)
                        audio_events.append((sfx_at, sw, 0.82))
                        duck_windows.append((sfx_at, sfx_at + min(1.1, max_s)))
                        if do_shake and shake_t is None:
                            shake_t = sfx_at

                b_end = b_start + type_dur + hold_dur
                bubble_timings.append((b_start, b_end, nw, w_times))
                cursor_t = b_end

            cursor_t += 0.14

        timeline.append({
            "cell": cell,
            "w": card_w,
            "h": card_h,
            "t0": card_start,
            "t1": cursor_t,
            "bubble_timings": bubble_timings,
            "shake_t": shake_t,
        })

    total_dur = cursor_t + 0.55
    total_frames = int(math.ceil(total_dur * FPS))

    # 2. Mix BGM (lowered + auto-ducked) + SFX master WAV
    n_samples = int(math.ceil(total_dur * SR))
    mix = np.zeros(n_samples, dtype=np.float32)

    bgm_path = _pick_bgm(slug, bgm_arg)
    if bgm_path and bgm_volume > 0:
        bgm_raw = _decode_audio_f32(ffmpeg, bgm_path)
        if len(bgm_raw) > 0:
            reps = int(math.ceil(n_samples / len(bgm_raw))) + 1
            bgm_loop = np.tile(bgm_raw, reps)[:n_samples]
            bgm_loop = _normalize_rms(bgm_loop, target_peak=1.0)
            # Smooth ducking envelope whenever SFX punch plays
            env = np.full(n_samples, bgm_volume, dtype=np.float32)
            for d0, d1 in duck_windows:
                s0 = max(0, int(d0 * SR))
                s1 = min(n_samples, int(d1 * SR))
                if s1 > s0:
                    env[s0:s1] = np.minimum(env[s0:s1], bgm_volume * 0.42)
            # Fade in/out BGM cleanly
            fi_n = min(n_samples, int(0.45 * SR))
            fo_n = min(n_samples, int(0.85 * SR))
            env[:fi_n] *= np.linspace(0.0, 1.0, fi_n, dtype=np.float32)
            env[-fo_n:] *= np.linspace(1.0, 0.0, fo_n, dtype=np.float32)
            mix += bgm_loop * env

    for start_t, w_arr, gain in audio_events:
        i0 = int(start_t * SR)
        if i0 >= n_samples or len(w_arr) == 0:
            continue
        i1 = min(n_samples, i0 + len(w_arr))
        mix[i0:i1] += w_arr[: i1 - i0] * gain

    peak = float(np.max(np.abs(mix))) if len(mix) else 1.0
    if peak > 0.92:
        mix = mix * (0.92 / peak)
    pcm16 = (np.clip(mix, -1.0, 1.0) * 32767.0).astype(np.int16)

    tmp_dir = Path(tempfile.mkdtemp(prefix="pcu_reel_"))
    try:
        wav_path = tmp_dir / "master.wav"
        with wave.open(str(wav_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(pcm16.tobytes())

        bg_path, bg_offset = _pick_background(slug, bg_arg, bg_index)
        bg_proc = _open_bg_stream(bg_path, bg_offset, ffmpeg)
        bg_tile = np.asarray(_make_fallback_bg_tile(), dtype=np.uint8)
        frame_bytes = REEL_W * REEL_H * 3
        last_bg = None

        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        ff_cmd = [
            ffmpeg, "-y", "-v", "error",
            "-f", "rawvideo", "-vcodec", "rawvideo", "-s", f"{REEL_W}x{REEL_H}",
            "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "pipe:0",
            "-i", str(wav_path),
            "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest",
            str(out_mp4),
        ]
        proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)

        cache_key = None
        cached_card = None
        cached_shadow = None
        seg_idx = 0
        shake_offsets = [(9, -6), (-9, 6), (7, 5), (-6, -4), (4, 2)]

        try:
            for fi in range(total_frames):
                t = fi / float(FPS)
                while seg_idx < len(timeline) - 1 and t >= timeline[seg_idx]["t1"]:
                    seg_idx += 1
                seg = timeline[seg_idx]

                rev_counts = []
                for b_start, b_end, nw, w_times in seg["bubble_timings"]:
                    if not (seg["cell"].get("bubbles") or []):
                        continue
                    if t < b_start:
                        rev_counts.append(0)
                    elif not w_times:
                        rev_counts.append(nw)
                    else:
                        rev_counts.append(sum(1 for wt in w_times if t >= wt))

                cur_key = (seg_idx, tuple(rev_counts))
                if cur_key != cache_key:
                    mod_cell = dict(seg["cell"])
                    if mod_cell.get("bubbles"):
                        new_bubbles = []
                        for bi, b in enumerate(mod_cell["bubbles"]):
                            nb = dict(b)
                            nb["reveal_words"] = rev_counts[bi] if bi < len(rev_counts) else None
                            new_bubbles.append(nb)
                        mod_cell["bubbles"] = new_bubbles
                    vp = cr._render_panel_viewport(
                        mod_cell, cfg.REPO_ROOT, seg["w"], seg["h"], scale=1, border_px=0
                    )
                    cached_card, cached_shadow = _rounded_card_and_shadow(vp, radius=38)
                    cache_key = cur_key

                dt_card = max(0.0, t - seg["t0"])
                zoom = 0.94 + 0.06 * min(1.0, dt_card / 0.14)

                shake_xy = (0, 0)
                st = seg["shake_t"]
                if st is not None and 0.0 <= (t - st) <= 0.18:
                    si = int((t - st) * FPS) % len(shake_offsets)
                    shake_xy = shake_offsets[si]

                if bg_proc is not None:
                    raw_bg = bg_proc.stdout.read(frame_bytes)
                    if len(raw_bg) == frame_bytes:
                        bg_arr = np.frombuffer(raw_bg, dtype=np.uint8).reshape((REEL_H, REEL_W, 3))
                        last_bg = bg_arr
                    else:
                        bg_arr = last_bg if last_bg is not None else np.roll(np.roll(bg_tile, int(fi * 3) % REEL_H, axis=0), int(fi * 2) % REEL_W, axis=1)
                else:
                    bg_arr = np.roll(np.roll(bg_tile, int(fi * 3) % REEL_H, axis=0), int(fi * 2) % REEL_W, axis=1)

                frame_rgb = _compose_reel_frame(bg_arr, cached_card, cached_shadow, title, handle, zoom=zoom, shake_xy=shake_xy)
                proc.stdin.write(frame_rgb.tobytes())
        finally:
            if bg_proc is not None:
                bg_proc.stdout.close()
                bg_proc.terminate()
                bg_proc.wait()

        proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise SystemExit(f"ffmpeg exited with status {ret}")

        bg_label = bg_path.name if bg_path else "procedural"
        bgm_label = bgm_path.name if (bgm_path and bgm_volume > 0) else "none"
        print(f"Rendered PCU Reel ({REEL_W}x{REEL_H}, {total_dur:.1f}s, bg={bg_label}, bgm={bgm_label}) -> {out_mp4}")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def main():
    p = argparse.ArgumentParser(description="Build 9:16 PCU comic Reel (alternating BG + SFX + lowered BGM)")
    p.add_argument("--content", required=True, help="Path to PCU comic content JSON")
    p.add_argument("--out", help="Output MP4 path (defaults to carousel/test-output/<slug>-reel.mp4)")
    p.add_argument("--bg", default="auto", help="Background MP4 path or 'auto'")
    p.add_argument("--bg-index", type=int, default=None, help="Explicit index into videos/backgrounds/*.mp4")
    p.add_argument("--bgm", default="auto", help="BGM audio path or 'auto'")
    p.add_argument("--bgm-volume", type=float, default=0.16, help="BGM volume (0.0 disables BGM)")
    args = p.parse_args()

    cpath = Path(args.content).resolve()
    content = json.loads(cpath.read_text(encoding="utf-8"))
    slug = content.get("slug") or cpath.stem
    out_mp4 = Path(args.out).resolve() if args.out else (cfg.TEST_DIR / f"{slug}-reel.mp4")
    build_reel(cpath, out_mp4, bg_arg=args.bg, bg_index=args.bg_index, bgm_arg=args.bgm, bgm_volume=args.bgm_volume)


if __name__ == "__main__":
    main()
