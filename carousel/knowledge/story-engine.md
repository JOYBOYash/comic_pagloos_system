# PCU Story & Trend Engine (`story-engine.md`)

How the **Pagloo Machine** turns **one Big Idea**, proven comedic satires, Indian cultural comedy, and live Google Trends India (`geo=IN`) into **5-slide manga-panel Pagloo Comic Universe carousels** (`4 story slides + 1 summary slide`).

---

## 1. The 5-Slide Manga Carousel Architecture

- **Total Slides**: **5 slides (`01.png`–`05.png`, all 1:1 `1080×1080`)**:
  - **Slides 1–4 (Story Slides)**: Each slide has **3, 4, 5, or 6 separated manga/comic panels** depending on comedic pacing (`manga_3_top`, `manga_3_left`, `grid_2x2`, `manga_4_top`, `manga_5_top`, `manga_5_hero`, `manga_6_2x3`, `manga_6_3x2`).
    - **Slide 1 — The Big Idea Hook (3–4 panels)**: Establish character + desire + immediate funny problem.
    - **Slide 2 — Escalation (4–5 panels)**: Confident bad decisions, domino effect, secondary character enters.
    - **Slide 3 — Peak Chaos / Twist (4–6 panels)**: Rapid-fire manga cuts (`5` or `6` panels work great for fast comedy beats!), emotional bubbles (`shout`, `panic`, `angry` red caps sparingly!).
    - **Slide 4 — The Payoff / Punchline (3–4 panels)**: Expectation shattered; final sub-panel is ideally a **silent visual gag** (`bubbles: []`) or ultra-short 3-word deadpan closer.
  - **Slide 5 — Summary / Finale Strip (`grid_2x2` or `manga_4_bottom`)**:
    - Clean `TITLE` top-left, the **4 biggest punchline moments** distilled into one shareable/saveable compilation slide, and `@pagloouniverse` footer bottom-left (no bottom-right watermark pill; unified `comicbd.ttf` / `comic.ttf` font everywhere).

### Emotional Text & Bubble Rules (Expressive, Never Overdone)
Use `emotion` and inline `*word*` red accents selectively (1–2 emotional spikes per slide max so normal bubbles stay clean):
- `normal`: Clean white rounded bubble, `#141414` bold lettering.
- `angry` / `shout`: Subtle spiky burst outline; `angry` uses bold crimson `#C61C1C` text for genuine rage/snap moments.
- `panic`: Red-outlined rounded bubble when someone sees a ₹10,000 bill or ₹14 bank balance.
- `smug`: Subtle warm-cream bubble + cool navy text for uncle lectures or startup pitches.
- `whisper`: Subtle dashed outline for sneaky asides.
- `*word*` inline accent: Turns a single key word crimson `#C61C1C` inside a normal bubble (`"SIRF *₹14* BACHE HAIN?!"`).

---

## 2. Story Sourcing: One Big Idea + Proven Satires + India Trends

### Rule of One Big Idea + 99% Majority Pulse + Kapil-Style Screenplay
Every carousel commits to **one clean, crystal-clear Big Idea** grounded in **what the 99% Indian majority actually experiences** (checked via Reddit/X/Insta public pulse), and builds a **4-Scene Storyboard / Screenplay** (modeled after *Kapil Sharma Show* skits + `@theodd1sout` timing) before mapping into panels:
1. **Write for the 99% Majority**: Never center the joke on a 0.01% niche outlier. Center it on the universal desi reaction (e.g., checking ₹10K prices in shock, getting robbed by BookMyShow convenience fees + ₹850 popcorn, swearing "only OTT", then booking next Friday anyway).
2. **Stay Inside the Big Idea**: Every slide must escalate the SAME core absurdity (never jump to an unrelated side-plot in Slide 4).
3. **Kapil-Style Rapid Banter & Show-Don't-Tell Parody**: Pair a delulu initiator (`Guddu` / `Chinki`) with a deadpan roaster (`Bunty` / `Dadi Maa`) using `"Itne mein toh..."` comparisons, **visual contradictions** (e.g., VIP flex vs auto-rickshaw), **brand spoofs** (`OVR` instead of PVR, never real trademarks), and **visual outfit parodies** (never real celebrity names inside image prompts). Let artwork & `sfx` carry at least half the punchlines so bubbles stay razor-short (2–8 words).

### Source 1: Proven Viral Comic Satires Adapted for India
Study what already works on `@theodd1sout` and classic webcomics, then transplant the comedic engine into Indian life:
1. **Consumer / Scalper / App Frustration** (`@theodd1sout` 55K–79K likes) → IRCTC Tatkal freeze, Blinkit 10-min guilt, Zomato ₹95 fee math, ₹10K concert/movie tickets + ₹850 popcorn.
2. **Cozy Horror / Supernatural Mundanity** (`@theodd1sout` 25.8K–38K likes) → Haunted Indiranagar 1BHK where the bhoot splits rent & cooks Maggi (`"LIVE LAUGH BHOOT"`), Yamraj auditing screen-time.
3. **Pop-Culture Escalation** (`@theodd1sout` 48.8K likes) → Bollywood/Tollywood physics at 9 AM Monday, *Panchayat* Phulera politics in a Bengaluru standup.
4. **Everyday Social Absurdity** (`@theodd1sout` 26K–31K likes) → Bargaining with Dadi Maa, uncle WhatsApp groups, wedding relatives asking CTC.

### Source 2: Live Google Trends India (`geo=IN&hours=168`)
1. Pull `https://trends.google.com/trending?geo=IN&hours=168` (or `python carousel/scripts/pcu_trends.py`).
2. Read *how* Indian audiences are reacting (related queries + headlines), filter out tragedies/obituaries, and pair the trend's core absurdity with 2–3 PCU characters whose personalities naturally clash over it.

---

## 3. Conversational Hinglish & `@theodd1sout` Caption Format

- **In-Panel Dialogue**: Natural, **conversational Hinglish** (the way friends/family actually speak—short, snappy, effortless to read inside 4/5/6-panel manga grids, ≤ 8–10 words per bubble).
- **Instagram Caption (`caption.txt`)**: Follow `@theodd1sout`'s exact post formatting: **1 punchy single-line Hinglish question or relatable one-liner**, **zero hashtag spam** (`"hashtags": []`).
