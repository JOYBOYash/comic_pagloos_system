# 00 — How to Run the Pagloo Machine

The **Pagloo Comic Universe (PCU)** carousel pipeline builds clean 1:1 comic carousels inspired by `@theodd1sout` (`Dgh9eEUG4wA`), rendered in PCU's original squishy cel-shaded art style.

## Pipeline Overview

```
1. Ideate   → 3 concepts (Trend Satire / Indian Adaptation / Evergreen Desi) + angles
2. Check    → Verify against topics-repo.md (no repeats in 90-post window)
3. Script   → Write carousel/content/<slug>.json (4 panels, dialogue, art briefs, caption)
4. Art      → Export colab/prompts/<slug>.json → run Colab T4 (SDXL + IP-Adapter + PCU LoRA) → unzip to carousel/content/art/<slug>/
5. Compose  → python carousel/scripts/carousel_run.py test|create --content <json>
6. QA       → Open every PNG (01..05) to check bubbles, faces, borders, and 2×2 grid
```

## User Commands

| Trigger | Action | Output | Logged? |
|---|---|---|---|
| Ask for ideas / `"give me concepts"` / `"next carousel"` | Run `pcu-ideate`: pull India trends + check `topics-repo.md` + present **3 concepts & angles** + ask for input | Concept proposal in chat | No |
| **`test`** (or `"test <slug>"`) | Build one PCU comic carousel into `carousel/test-output/<stamp>/` | `01.png`..`05.png` + `caption.txt` | **No** |
| **`create carousels`** (or `"create <slug>"`) | Build into next `carousel/output/batch-NN/pcu-<slug>/` and append row to `topics-repo.md` | `01.png`..`05.png` + `caption.txt` + `manifest.json` | **Yes** |

## CLI Reference

```bash
# Check for topic/angle collisions in the last 90 posts
python carousel/scripts/carousel_run.py check "panchayat binge" --angle "asking for season 6 at 3am"

# Pull quick live Google Trends India RSS snapshot
python carousel/scripts/pcu_trends.py

# Generate missing panel art via Gemini API (gemini-nano-banana-2.1, requires GEMINI_API_KEY in .env)
python carousel/scripts/pcu_art_gen.py --content carousel/content/<slug>.json

# Render a test comic (not logged, not batched)
python carousel/scripts/carousel_run.py test --content carousel/content/<slug>.json

# Render a published batch comic (logged in topics-repo.md)
python carousel/scripts/carousel_run.py create --content carousel/content/<slug>.json

# Re-render an existing run folder after tweaking speech bubble text or positions
python carousel/scripts/carousel_render.py carousel/runs/<run-folder>

# Export a 9:16 comic Reel directly (alternating videos/backgrounds/ + lowered videos/bgms/ + videos/sfx/)
python carousel/scripts/carousel_reel.py --content carousel/content/<slug>.json
```

## Content JSON Schema

```jsonc
{
  "slug": "haunted-1bhk-bengaluru",
  "title": "ROOMMATES",
  "layout": "4plus1",                      // "4plus1" (5 slides, default) or "3plus1" (4 slides)
  "handle": "@pagloouniverse",
  "watermark": "",                         // keep empty; only @pagloouniverse handle is shown
  "topic": "Bengaluru 1BHK hunting",
  "angle": "Broker calls a literal bhoot a low-maintenance roommate who splits rent and makes Maggi",
  "archetype": "cozy-horror-subversion",   // trend-satire | consumer-frustration | pop-escalation | cozy-horror | desi-slice
  "characters": ["Bunty", "Broker Bhoot"],
  "panels": [
    {
      "art": "carousel/content/art/haunted-1bhk-bengaluru/panel-01.png",
      "bubbles": [
        {
          "text": "ONLY 14K RENT IN INDIRANAGAR?!",
          "box": [0.07, 0.05, 0.86, 0.20],  // normalized [x, y, w, h] in art viewport
          "tail": [0.42, 0.36]              // optional normalized [tx, ty] pointer toward speaker
        }
      ],
      "signs": [],                          // optional crisp prop badges (e.g. "OVR", "₹800", "VIP")
      "sfx": [],
      "narration": ""
    },
    // ... panels 2, 3, 4 (Panel 4 ideally silent: bubbles: [])
  ],
  "caption": "Would you split rent with a ghost for 14k in Indiranagar?",
  "hashtags": []
}
```

## Non-Negotiables
1. **Never put AI-generated text inside panel artwork**: Speech bubbles, SFX, and clean brand/price signs (`"OVR"`, `"₹800"`, `"VIP"` via `signs[]`) are always rendered razor-sharp by `carousel_render.py` on top of SDXL/Colab artwork.
2. **Keep bubbles short**: max 10–12 words so Slide 5's 2×2 grid stays crisp and readable.
3. **Open every PNG** after building (`01.png`–`05.png`) before delivering to the user.
