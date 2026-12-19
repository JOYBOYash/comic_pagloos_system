# Agent instructions — Pagloo Comic Universe (PCU)

This repo is the **Pagloo Comic Universe (PCU)** Instagram comic carousel machine.
It generates punchy 1:1 comic carousels inspired by `@theodd1sout`'s clean comic
format (`4 story slides` with 3–6 separated manga panels per slide + `1 summary
compilation slide` = **5 total slides**), illustrated in PCU's original squishy
cel-shaded art style and fueled by Indian cultural humor + proven viral satires +
live Google Trends India (`geo=IN`) satire in conversational Hinglish.

Read `.claude/skills/carousel/SKILL.md` before doing anything, plus:
- `.claude/skills/pcu-ideate/SKILL.md` (when ideating concepts)
- `.claude/skills/pcu-scriptwriter/SKILL.md` (when writing Hinglish comic scripts)
- `.claude/skills/pcu-art-direction/SKILL.md` (when generating panel artwork)
- `carousel/knowledge/style-pcu.md`, `pcu-characters.md`, `story-engine.md`, and `hinglish-sarcasm-bank.md`
- `humour-repo.md` (living comedy psychology memory & per-batch retention log)

## Command contract

- User shares **comedy reels / reference videos** → Deconstruct *why* people find them funny (psychological mechanism, pacing, visual irony, SFX beat—never clone the literal plot), log those Hinglish comedic insights into `humour-repo.md` (and `carousel/knowledge/hinglish-sarcasm-bank.md`), and combine them with live online pulse for future angles.
- User asks for carousel ideas / `"next carousel"` / topic without locked script
  → Run `pcu-ideate`: pull live Google Trends India (`geo=IN&hours=168`) + Reddit/X/Insta pulse, check `topics-repo.md` & `humour-repo.md`, and present **3 distinct concept ideas + angles + inputs needed** before generating art.
- User says **`test`** → build one PCU comic carousel + `reel.mp4` into
  `carousel/test-output/<stamp>/`. Do **not** create a batch folder. Do **not**
  add rows to `topics-repo.md` or `humour-repo.md`.
- User says **`create carousels`** or **`new batch`** (or approves a concept for production) →
  if no topic is locked yet, pick the strongest live India trend + Hinglish sarcastic angle from `pcu-trends` / Reddit/X/Insta + `humour-repo.md`, then build the 5-slide carousel (`01.png`–`05.png`) + `caption.txt` + 9:16 `reel.mp4` into `carousel/output/batch-NN/pcu-<slug>/`, visually verify PNGs + MP4, and log into both `topics-repo.md` and `humour-repo.md`.

## Before writing a script or generating art

1. Read the newest 90 rows of `topics-repo.md` AND read `humour-repo.md`.
2. Run `python carousel/scripts/carousel_run.py check "<topic>" --angle "<angle>"`.
3. Never reuse a topic + angle from the 90-post window, and **never clone a
   reference skit's literal plot**—deconstruct *why* people find it funny and
   build an original Indian PCU scenario around that comedy physics.
4. Never copy the 6 style reference characters verbatim — always cast original
   PCU characters from `carousel/knowledge/pcu-characters.md` (or original
   episodic Pagloos built from the same shape language).

## Build & Art Generation

- **Default Free Unlimited Art Backend**: Generate clean, text-free squircle panel plates via **`colab/PCU_Colab_Art_Machine.ipynb`** on Google Colab's free T4 GPU (`SDXL + IP-Adapter Plus + pcu_style_lora.safetensors`), fed by a per-comic prompt manifest (`colab/prompts/<slug>.json`). Render crisp parody signs (`"OVR"`, `"₹800"`) via `"signs"` in the content JSON rather than relying on diffusion text.
- **Optional Paid/Quota Cloud Art Fallback**: `pcu_art_gen.py` (Gemini API) or built-in `image-generator` (subject to 5h rolling quota).

- **Reel Auto-Export (`reel.mp4`)**: Every `test` and `create` run now renders **both** the 5-slide 1:1 carousel (`01.png`–`05.png`) and a 9:16 vertical comic Reel (`reel.mp4`) using alternating `videos/backgrounds/*.mp4`, lowered `videos/bgms/*.mp3`, and context-matched `videos/sfx/*.mp3` sound effects (no TTS/voices; pass `--no-reel` to skip video export).

```bash
python carousel/scripts/carousel_run.py test --content carousel/content/<slug>.json
python carousel/scripts/carousel_run.py create --content carousel/content/<slug>.json
```

Always open **every exported PNG** (`01.png`..`05.png`) and verify `reel.mp4`
visual sync/SFX before delivering.
