---
name: pcu-art-direction
description: Generate consistent, style-locked Pagloo Comic Universe (PCU) 1:1 panel artwork using the image-generator subagent anchored to carousel/assets/style-references/ and carousel/assets/characters/. Use whenever creating or regenerating comic panels or new PCU character sheets.
---

# PCU Art Direction & Character Consistency (`pcu-art-direction`)

You enforce the visual identity of the **Pagloo Comic Universe (PCU)** so every panel looks like it came from the exact same cartoonist and comic strip.

## Mandatory Reading
- `carousel/knowledge/style-pcu.md`
- `carousel/knowledge/pcu-characters.md`

## Visual Anchor Files (Always Reference These!)
1. **Style DNA (`carousel/assets/style-references/`)**:
   - `ref-01-grumpy-bull.jpg` through `ref-06-derpy-dog.jpg`
   - Defines: squishy **squircle** (rounded-square/loaf, NOT purely round balls) silhouettes, bold clean `#141414` ink outlines, flat cel fills, 1–2 glossy oval highlight blobs, heavy half-lidded OR wide derpy eyes, matte muted backgrounds.
2. **Character Reference Sheets (`carousel/assets/characters/`)**:
   - Always pass the relevant character sheet PNG(s) for any recurring PCU character appearing in the strip (`bunty.png`, `guddu.png`, `pappu-ji.png`, `chinki.png`, `babloo.png`, `dadi-maa.png`).

## Generating Artwork (Default Free Unlimited Colab Backend + Fallbacks)

1. **Google Colab T4 Art Machine (DEFAULT — Free, Unlimited, Style-Locked)**:
   - Uses `colab/PCU_Colab_Art_Machine.ipynb` (`SDXL 1.0 + IP-Adapter Plus + optional 1-time pcu_style_lora.safetensors`) on a free 15 GB Colab T4 GPU — zero rolling quotas and zero laptop storage.
   - Always generate a prompt manifest `colab/prompts/<slug>.json` describing each panel/scene (`name`, `prompt`, `ref`, `aspect`, `ip_scale`, `seed`).
   - Do **not** ask SDXL to spell tiny brand/price text (`"OVR"`, `"₹800"`, `"VIP"`); stamp those crisply in `carousel_render.py` via `signs[]`.
   - Extract the downloaded `art_<slug>.zip` directly into `carousel/content/art/<slug>/`.
2. **Direct Gemini API Script (Optional Paid Key)**:
   - Uses `gemini-nano-banana-2.1` via `carousel/scripts/pcu_art_gen.py` (requires Pay-As-You-Go `GEMINI_API_KEY` in `.env`).
   ```bash
   python carousel/scripts/pcu_art_gen.py --characters
   python carousel/scripts/pcu_art_gen.py --content carousel/content/<slug>.json
   ```
3. **Built-in `image-generator` Subagent (Quota-Limited Fallback)**:
   - Generate panels **sequentially** (one at a time), pass **at most 3 reference images** (`ImagePaths` cap), and copy/convert each returned artifact file into `carousel/content/art/<slug>/panel-01.png` .. `panel-04.png`.
   - **Never put real celebrity/person names directly inside image prompts** (describe the signature outfit/hairstyle parody visually instead so image safety filters do not drop the generation).

## Panel Generation Rules

1. **Generate Text-Free Art Plates**:
   - Explicitly instruct `image-generator`: **"NO speech bubbles, NO text, NO captions, NO watermarks anywhere in the image"** (exception: a specific environmental prop gag in Panel 4 such as a tiny crossed-out wall plaque `"LIVE LAUGH BHOOT"` when scripted).
   - Why: `carousel_render.py` composites razor-sharp vector comic speech bubbles & SFX on top so text is never garbled and dialogue can be tweaked instantly.
2. **Reserve Bubble Safe Zones**:
   - Instruct `image-generator` to compose characters in the **lower 65–70%** of the 1:1 square frame, leaving **clean, uncluttered background space in the top 25–30%** (or top-left / top-right corner matching `bubbles[].box` in the content JSON).
   - For silent Panel 4 punchlines (`bubbles: []`), characters and environmental gags can fill the full frame naturally.
3. **Cross-Panel Continuity & Rate-Limit Safety**:
   - Generate panels **sequentially** (one `image-generator` call at a time) to avoid parallel quota bursts.
   - Pass Panel 1's output as a visual reference alongside the character sheet when generating Panels 2–4 so room colors, clothing/props, and character proportions stay locked across the entire 4-panel strip.
   - `image-generator` saves outputs into the conversation artifact directory; copy/convert each returned file into `carousel/content/art/<slug>/panel-01.png` .. `panel-04.png`.
   - Keep **1:1 square aspect ratio** (`1080×1080` or square output).
4. **Prompt Template for `image-generator`**:
   ```
   Create a 1:1 square 2D cartoon comic panel illustration in the exact art style, chunky squircle (rounded-square/loaf, NOT purely circular) character shape language, thick clean black ink outlines, flat cel shading, and glossy oval highlight blobs of the attached style reference images and character sheet(s).
   NO speech bubbles, NO floating text, NO watermarks.
   Scene: [Exact setting, muted pastel/earthy palette, lighting].
   Characters & Pose: [Character name(s) matching attached character sheet, exact expression, stubby limbs, prop].
   Composition: Keep characters and key action in the lower 68% of the frame; leave clean uncluttered background in the top-left/top-right [specify where bubble sits] for comic bubble placement.
   ```

## Creating New Guest Pagloos
When a script introduces a new episodic character (e.g., *Broker Bhoot*, *Traffic Rhino*):
- Design them with a **chunky squircle (rounded-square/loaf) silhouette**, **stubby limbs**, **1 signature Indian prop**, and **flat cel palette** matching `style-pcu.md`.
- If they will appear in multiple panels, generate Panel 1 first (or a quick mini character reference) and pass it into Panels 2–4.
