"""Generate PCU character sheets and 4-panel comic art via Gemini Interactions API.

Uses `gemini-nano-banana-2.1` (default) with multi-image reference fusion
(style references + PCU character sheets + prior panels for continuity).

Auth:
  Reads GEMINI_API_KEY from environment or `<repo_root>/.env`.

Usage:
  python carousel/scripts/pcu_art_gen.py --content carousel/content/avengers-10k-ticket.json
  python carousel/scripts/pcu_art_gen.py --characters
  python carousel/scripts/pcu_art_gen.py --content carousel/content/avengers-10k-ticket.json --dry-run
"""
import base64
import io
import json
import mimetypes
import os
import re
import sys
from pathlib import Path

from PIL import Image

import carousel_config as cfg

DEFAULT_MODEL = "gemini-nano-banana-2.1"
STYLE_SUFFIX = (
    "1:1 square 2D cartoon comic panel illustration strictly matching the exact "
    "squishy squircle (chunky rounded-square/loaf, NOT purely round circle) shape language, "
    "thick clean #141414 black ink outlines, flat cel colors, 1-2 glossy oval highlight blobs, "
    "tiny stubby limbs, and muted cozy matte palette of the attached style reference images "
    "and character sheets. NO speech bubbles, NO floating text, NO watermarks."
)

CORE_CHARACTER_PROMPTS = {
    "pappu-ji": (
        'Character portrait for "Pappu Ji", an original grumpy Indian uncle tortoise (kachhua). '
        "Round, chunky dome-shelled olive-moss tortoise (#6D824E skin, #8D6E48 rounded shell with "
        "simple cel highlight blobs), wearing thick rectangular black uncle-spectacles over heavy "
        "furrowed brows, a tiny maroon knitted sweater-vest collar, unimpressed grumpy mouth, holding "
        "a smartphone in one stubby flipper-hand. Solid muted sage-cream pastel background, tiny flat "
        "oval shadow beneath stubby feet. NO text, NO labels, NO speech bubbles."
    ),
    "chinki": (
        'Character portrait for "Chinki", an original Bengaluru hustle-bro startup frog (mendhak). '
        "Squishy wide-bottomed mint-leaf green frog (#6EC282) with a pale lime belly oval (#C6ECC4), "
        "huge bulging frog eyes set high on his round head with tiny manic hyped pupils, wide rubbery "
        "grin, wearing sleek round tech-bro glasses and a tiny wireless earbud, holding an iced coffee "
        "cup with a green straw in one stubby hand. Solid muted powder-sky-blue pastel background, "
        "tiny flat oval shadow. NO text, NO labels, NO speech bubbles."
    ),
}


def _load_env_key() -> str:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if key:
        return key
    env_file = cfg.REPO_ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == "GEMINI_API_KEY":
                return v.strip().strip('"').strip("'")
    return ""


def _image_part(path: Path) -> dict:
    mime, _ = mimetypes.guess_type(str(path))
    mime = mime or "image/png"
    b64 = base64.b64encode(path.read_bytes()).decode("utf-8")
    return {"type": "image", "data": b64, "mime_type": mime}


def _save_b64_as_png(b64_data: str, out_path: Path):
    raw = base64.b64decode(b64_data)
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)


def _call_gemini_image(api_key: str, model: str, prompt: str, ref_paths: list[Path]) -> str:
    # Keep total reference images <= 14 (Nano Banana limit)
    refs = [p for p in ref_paths if p.exists()][:14]
    content_parts = [{"type": "text", "text": prompt}] + [_image_part(p) for p in refs]

    try:
        from google import genai  # type: ignore

        client = genai.Client(api_key=api_key)
        interaction = client.interactions.create(
            model=model,
            input=content_parts,
            response_format={
                "type": "image",
                "aspect_ratio": "1:1",
                "image_size": "1K",
            },
        )
        if getattr(interaction, "output_image", None) and interaction.output_image.data:
            return interaction.output_image.data
        raise RuntimeError(f"No image returned by SDK for model {model}.")
    except ImportError:
        import requests

        resp = requests.post(
            "https://generativelanguage.googleapis.com/v1beta/interactions",
            headers={
                "x-goog-api-key": api_key,
                "Content-Type": "application/json",
                "Api-Revision": "2026-05-20",
            },
            json={
                "model": model,
                "input": content_parts,
                "response_format": {
                    "type": "image",
                    "aspect_ratio": "1:1",
                    "image_size": "1K",
                },
            },
            timeout=120,
        )
        if not resp.ok:
            raise SystemExit(f"Gemini API error ({resp.status_code}): {resp.text}")
        payload = resp.json()
        for out in payload.get("outputs") or []:
            if out.get("type") == "image" and out.get("data"):
                return out["data"]
        raise SystemExit(f"No image found in Gemini API response: {list(payload.keys())}")


def _parse_art_briefs(briefs_path: Path) -> dict[int, str]:
    if not briefs_path.exists():
        return {}
    text = briefs_path.read_text(encoding="utf-8")
    sections = re.split(r"^##\s+Panel\s+(\d+).*$", text, flags=re.M)
    briefs = {}
    for i in range(1, len(sections), 2):
        num = int(sections[i])
        body = sections[i + 1].strip()
        briefs[num] = body
    return briefs


def _style_refs(limit: int = 4) -> list[Path]:
    if not cfg.STYLE_REFS_DIR.exists():
        return []
    return sorted(cfg.STYLE_REFS_DIR.glob("*.*"))[:limit]


def _char_refs(names: list[str]) -> list[Path]:
    refs = []
    for name in names:
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        for ext in (".png", ".jpg", ".jpeg", ".webp"):
            p = cfg.CHARACTERS_DIR / f"{slug}{ext}"
            if p.exists():
                refs.append(p)
                break
    return refs


def generate_missing_characters(api_key: str, model: str, force: bool, dry_run: bool):
    anchors = _style_refs(6) + sorted(cfg.CHARACTERS_DIR.glob("*.png"))[:2]
    for slug, desc in CORE_CHARACTER_PROMPTS.items():
        out_path = cfg.CHARACTERS_DIR / f"{slug}.png"
        if out_path.exists() and not force:
            print(f"[skip] {out_path} already exists")
            continue
        prompt = f"{STYLE_SUFFIX}\n\n{desc}"
        print(f"[char] {slug} -> {out_path} (refs: {len(anchors[:14])})")
        if dry_run:
            continue
        b64 = _call_gemini_image(api_key, model, prompt, anchors)
        _save_b64_as_png(b64, out_path)
        print(f"  saved -> {out_path}")


def generate_comic_panels(content_path: Path, api_key: str, model: str, force: bool, dry_run: bool):
    content = json.loads(content_path.read_text(encoding="utf-8"))
    slug = content.get("slug") or "comic"
    art_dir = cfg.CONTENT_DIR / "art" / slug
    briefs = _parse_art_briefs(art_dir / "ART_BRIEFS.md")
    char_refs = _char_refs(content.get("characters") or [])
    style_refs = _style_refs(4)

    prior_panels: list[Path] = []
    for idx, panel in enumerate(content.get("panels") or [], 1):
        art_rel = panel.get("art") or f"carousel/content/art/{slug}/panel-{idx:02d}.png"
        out_path = (cfg.REPO_ROOT / art_rel).resolve()
        if out_path.exists() and not force:
            print(f"[skip] panel {idx} already exists -> {out_path}")
            prior_panels.append(out_path)
            continue

        brief = panel.get("art_prompt") or briefs.get(idx) or ""
        if not brief:
            raise SystemExit(
                f"Missing art brief for Panel {idx}. Add `art_prompt` in JSON or "
                f"`## Panel {idx}` in {art_dir / 'ART_BRIEFS.md'}."
            )

        refs = style_refs + char_refs + prior_panels[-2:]
        prompt = (
            f"{STYLE_SUFFIX}\n\n"
            f"Panel {idx} of 4 for comic '{content.get('title', slug)}':\n{brief}"
        )
        print(f"[gen ] panel {idx} -> {out_path} (refs: {[p.name for p in refs]})")
        if dry_run:
            continue

        b64 = _call_gemini_image(api_key, model, prompt, refs)
        _save_b64_as_png(b64, out_path)
        prior_panels.append(out_path)
        print(f"  saved -> {out_path}")


def main(argv):
    args = {"model": DEFAULT_MODEL, "force": False, "dry_run": False, "characters": False}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--content" and i + 1 < len(argv):
            args["content"] = argv[i + 1]
            i += 2
        elif a == "--model" and i + 1 < len(argv):
            args["model"] = argv[i + 1]
            i += 2
        elif a == "--force":
            args["force"] = True
            i += 1
        elif a == "--dry-run":
            args["dry_run"] = True
            i += 1
        elif a == "--characters":
            args["characters"] = True
            i += 1
        else:
            i += 1

    if not args.get("content") and not args["characters"]:
        print(__doc__)
        raise SystemExit(1)

    api_key = _load_env_key()
    if not api_key and not args["dry_run"]:
        raise SystemExit(
            "GEMINI_API_KEY not found.\n"
            "Set it in `<repo_root>/.env` (see `.env.example`) or `$env:GEMINI_API_KEY`."
        )

    if args["characters"]:
        generate_missing_characters(api_key, args["model"], args["force"], args["dry_run"])
    if args.get("content"):
        generate_comic_panels(
            Path(args["content"]), api_key, args["model"], args["force"], args["dry_run"]
        )


if __name__ == "__main__":
    main(sys.argv[1:])
