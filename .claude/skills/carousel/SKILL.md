---
name: carousel
description: Master orchestrator for Pagloo Comic Universe (PCU) Instagram comic carousels. Handles ideation (3 concepts + angles), anti-repeat checking, comic scripting, style-locked panel generation, 1:1 + 2x2 grid rendering, and visual QA. Use whenever the user asks for carousel ideas, "test", "create carousels", or any PCU comic request.
---

# Pagloo Comic Universe (PCU) Carousel Machine

This repo builds punchy 1:1 Instagram comic carousels for **Pagloo Comic Universe (PCU)** inspired by `@theodd1sout`'s viral carousel format (`Dgh9eEUG4wA`) and rendered in PCU's original squishy cel-shaded art style.

## Modes & Triggers

| User intent | What to do |
|---|---|
| Asks for ideas / `"next carousel"` / `"make me a carousel"` (no locked script) | Follow `.claude/skills/pcu-ideate/SKILL.md`: check `topics-repo.md`, pull live Google Trends India (`geo=IN&hours=168`), and present **3 concepts + angles + questions** before generating art. |
| **`test`** (or `"test <topic/slug>"`) | Build a complete PCU comic carousel into `carousel/test-output/<stamp>/`. **No** batch folder. **No** `topics-repo.md` row. |
| **`create carousels`** (or `"create <slug>"` after concept approval) | Build into next `carousel/output/batch-NN/pcu-<slug>/`, write `manifest.json`, and log rows in `topics-repo.md` AND `humour-repo.md`. |

## Mandatory Reading

1. `carousel/knowledge/00-how-to-run.md`
2. `carousel/knowledge/style-pcu.md`
3. `carousel/knowledge/pcu-characters.md`
4. `carousel/knowledge/story-engine.md`
5. `carousel/knowledge/hinglish-sarcasm-bank.md`
6. `topics-repo.md` (last 90 rows) & `humour-repo.md` (comedy psychology + past batch logs)

## End-to-End Build Workflow

1. **Concept & Anti-Repeat Check**:
   - Run `python carousel/scripts/carousel_run.py check "<topic>" --angle "<angle>"`.
   - Never repeat a topic + angle within the 90-post window.
2. **Script the 5-Slide Manga Comic (`.claude/skills/pcu-scriptwriter/SKILL.md` → `carousel/content/<slug>.json`)**:
   - **5 total 1:1 slides (`01.png`–`05.png`)**: **4 story slides** (each with **3, 4, 5, or 6 separated manga panels** using `manga_3_*`, `grid_2x2`, `manga_4_*`, `manga_5_*`, or `manga_6_*`) + **1 Summary Slide** (`grid_2x2` or `manga_4_bottom` with title and `@pagloouniverse` footer, no corner watermark pill).
   - Anchor the entire story on **One Big Idea**, cast PCU characters whose flaws collide (`pcu-characters.md`), and use `@theodd1sout`'s straight-faced sarcasm + hyper-specific Indian details in **natural conversational Hinglish** (≤ 8–10 words per bubble).
   - Use `emotion` presets (`normal`, `angry`, `shout`, `panic`, `smug`, `whisper`, `thought`) and inline `*red*` emphasis sparingly so emotion hits hard without clutter.
   - **Caption**: Match `@theodd1sout`'s exact post formatting — **1 short, punchy single-line conversational Hinglish question/line, 0 hashtags** (`"hashtags": []`).
3. **Generate Panel Artwork (`.claude/skills/pcu-art-direction/SKILL.md`)**:
   - **Default (Free, Unlimited, Style-Locked)**: Write `colab/prompts/<slug>.json` and run `colab/PCU_Colab_Art_Machine.ipynb` (`SDXL + IP-Adapter Plus + pcu_style_lora.safetensors` on free T4 GPU). Extract the ZIP into `carousel/content/art/<slug>/`. Use `signs[]` in the content JSON for crisp parody signage (`"OVR"`, `"₹800"`, etc.).
   - *(Optional fallback only)*: `pcu_art_gen.py` (Gemini API) or `image-generator` subagent (subject to rolling 5h quota).
4. **Compose & Export Slides**:
   ```bash
   # TEST — not logged, not batched
   python carousel/scripts/carousel_run.py test --content carousel/content/<slug>.json

   # CREATE — logged in topics-repo.md, saved in carousel/output/batch-NN/
   python carousel/scripts/carousel_run.py create --content carousel/content/<slug>.json
   ```
   - Outputs **5 slides (1080×1080)** in `4plus1` mode (`01.png`–`04.png` individual panels + `05.png` 2×2 all-4-in-one grid), or **4 slides** in `3plus1` mode, plus `caption.txt`.
5. **Visual QA (Mandatory)**:
   - Open **every exported PNG** (`01.png`–`05.png`).
   - Check: speech bubbles don't cover character faces/eyes, tails point to the right speaker, text is crisp and readable even inside Slide 5's 2×2 grid, borders are even, and character style stays consistent across all 4 panels.
   - If bubble box/tail placement needs adjustment, edit `carousel/content/<slug>.json` and re-run immediately (no need to regenerate artwork!).
