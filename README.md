# Pagloo Comic Universe (PCU) — Comic Carousel & Reel Machine

Automated Instagram **1:1 Comic Carousel + 9:16 Vertical Reel** generator for **Pagloo Comic Universe (PCU)**.

Inspired by `@theodd1sout`'s clean comic pacing (`4 story slides` with 1–6 separated manga panels per slide + `1 summary 2×2 grid` = **5 slides**), illustrated in PCU's original chunky **squircle** cel-shaded cast, fueled by Indian cultural comedy, *Kapil Sharma Show*-style satire, and live Google Trends India (`geo=IN`) in conversational Hinglish.

---

## Features

- **Dual Output in One Command**: Every `test` and `create` run exports **both**:
  - **5 Carousel Slides (`01.png`–`05.png`, `1080×1080`)** + **`caption.txt`** (Pillow 2×-supersampled manga grids: `split_v`, `split_h`, `manga_3_*`, `grid_2x2`, `manga_4_*`, `manga_5_*`, `manga_6_*`)
  - **9:16 Vertical Reel (`reel.mp4`, `1080×1920`, 30 fps)** featuring rounded comic cards, reading-paced word-by-word bubble typing, alternating vertical backgrounds, lowered ducked BGM, and synced meme SFX (zero TTS voices required).
- **Emotional Speech Bubbles & Crisp Signage**: Supports `normal`, `angry`, `shout`, `panic`, `whisper`, `smug`, `thought`, inline `*word*` red emphasis, `sfx[]`, and `signs[]` brand/price overlays (`"OVR"`, `"₹800"`).
- **Free Unlimited Art Backend**: Included [`colab/PCU_Colab_Art_Machine.ipynb`](colab/PCU_Colab_Art_Machine.ipynb) runs `SDXL 1.0 + IP-Adapter Plus + PCU Squircle LoRA` on Google Colab's free 15 GB T4 GPU (`0 GB` local weights). Optional Gemini API fallback via `carousel/scripts/pcu_art_gen.py`.
- **Anti-Repeat & Comedy Memory**:
  - [`topics-repo.md`](topics-repo.md) prevents topic/angle repeats across a 90-post rolling window.
  - [`humour-repo.md`](humour-repo.md) tracks psychological comedy engines, Indian pulse triggers, and batch performance notes so you replicate *why* jokes land without cloning reference skits.

---

## Quick Start (Clone & Run in 60 Seconds)

### 1. Prerequisites
- **Python 3.10+**
- Optional (for Linux/macOS): place `comicbd.ttf` / `comic.ttf` in `carousel/assets/fonts/` for identical comic lettering (Windows uses `C:/Windows/Fonts/comicbd.ttf` automatically; Linux falls back cleanly to system fonts).

### 2. Install Dependencies
```bash
git clone <your-repo-url>
cd comic_pagloos

python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Test-Render an Included Comic + Reel Right Away
Three complete example scripts and panel sets are already included (`avengers-10k-ticket`, `doomsday-in-india`, `office-wrapped-2026`), so you can run a build immediately with **zero API keys**:

```bash
python carousel/scripts/carousel_run.py test --content carousel/content/office-wrapped-2026.json
```

Outputs `01.png`–`05.png`, `caption.txt`, and `reel.mp4` into `carousel/test-output/<timestamp>-pcu-office-wrapped-2026/`.
*(Pass `--no-reel` if you only want the 5 PNG carousel slides.)*

---

## Optional Media Assets for Reels (`videos/`)

Large `.mp4` backgrounds and third-party `.mp3` audio files are excluded via `.gitignore` to keep the repository lightweight. Add your own royalty-free files locally:

- **`videos/backgrounds/`**: Drop 9:16 `.mp4` loops (`bg1.mp4`, `bg2.mp4`, etc.). `carousel_reel.py` automatically alternates across them per batch. *(If empty, a built-in procedural kinetic backdrop is used automatically.)*
- **`videos/bgms/`**: Drop `.mp3`/`.wav` comedy music tracks. Lowered automatically (`0.16` gain) and ducked whenever SFX fire.
- **`videos/sfx/`**: Drop meme/comic SFX `.mp3`/`.wav` files (see [`videos/sfx/README.md`](videos/sfx/README.md) for expected cue names like `whoosh`, `soft-tap`, `funny-vine-boom`, `error`, `failure-trumpet`). Missing SFX are skipped gracefully.

---

## Creating Your Own Comic & Reel

1. **Check Live India Trends & Memory**:
   ```bash
   python carousel/scripts/pcu_trends.py
   python carousel/scripts/carousel_run.py check "your topic" --angle "your sarcastic angle"
   ```
   Review [`topics-repo.md`](topics-repo.md) and [`humour-repo.md`](humour-repo.md) first.

2. **Generate Panel Artwork (Free Colab T4 — Recommended)**:
   - Write a prompt manifest `colab/prompts/<slug>.json` (see [`colab/prompts/office-wrapped-2026.json`](colab/prompts/office-wrapped-2026.json)).
   - Open [`colab/PCU_Colab_Art_Machine.ipynb`](colab/PCU_Colab_Art_Machine.ipynb) in Google Colab (**T4 GPU**), upload `carousel/assets/style-references/*` + `carousel/assets/characters/*` once (optionally train the 1-time `pcu_style_lora.safetensors` in Cell 7), run Cell 6 with your manifest, and unzip into `carousel/content/art/<slug>/`.
   - *Optional Gemini API path*: copy `.env.example` to `.env`, set `GEMINI_API_KEY`, and run `python carousel/scripts/pcu_art_gen.py --content carousel/content/<slug>.json`.

3. **Write Script & Compose**:
   - Create `carousel/content/<slug>.json` following [`carousel/knowledge/00-how-to-run.md`](carousel/knowledge/00-how-to-run.md).
   - Preview without logging:
     ```bash
     python carousel/scripts/carousel_run.py test --content carousel/content/<slug>.json
     ```
   - Export production batch (writes `carousel/output/batch-NN/pcu-<slug>/` and appends to `topics-repo.md`):
     ```bash
     python carousel/scripts/carousel_run.py create --content carousel/content/<slug>.json
     ```
   - Re-render just a Reel anytime:
     ```bash
     python carousel/scripts/carousel_reel.py --content carousel/content/<slug>.json
     ```

---

## Repository Structure

```
├── AGENTS.md                        Master agent contract & build rules
├── README.md                        This guide
├── requirements.txt                 Minimal Python deps (Pillow, NumPy, imageio-ffmpeg)
├── .env.example                     Optional Gemini API key template
├── topics-repo.md                   90-post topic & angle anti-repeat log
├── humour-repo.md                   Living comedy psychology & retention log
├── .claude/skills/                  Workflow prompts (carousel, pcu-ideate, pcu-scriptwriter, pcu-art-direction)
├── colab/
│   ├── PCU_Colab_Art_Machine.ipynb  Free T4 GPU SDXL + IP-Adapter + LoRA generator
│   └── prompts/                     Per-comic Colab prompt manifests
├── videos/
│   ├── backgrounds/                 Drop your 9:16 looping .mp4 backdrops (gitignored)
│   ├── bgms/                        Drop your comedy .mp3 tracks (gitignored)
│   └── sfx/                         Drop your comic SFX .mp3 cues (gitignored)
└── carousel/
    ├── assets/
    │   ├── style-references/        6 immutable visual-style reference sheets
    │   ├── characters/              PCU character sheets (bunty, guddu, chinki, babloo, dadi-maa)
    │   └── branding/                Channel avatar assets
    ├── content/                     Example comic JSON scripts + panel artwork plates
    ├── knowledge/                   Visual law, PCU cast bible, story engine, Hinglish sarcasm bank
    ├── scripts/                     carousel_run.py, carousel_render.py, carousel_reel.py, pcu_trends.py, pcu_art_gen.py
    ├── runs/                        Local build cache (gitignored)
    ├── test-output/                 Local test renders (gitignored)
    └── output/                      Production batch exports (gitignored)
```
