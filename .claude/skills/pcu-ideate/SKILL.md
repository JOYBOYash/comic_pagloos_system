---
name: pcu-ideate
description: Generate 3 fresh Pagloo Comic Universe (PCU) carousel concepts and angles using live Google Trends India (geo=IN), @theodd1sout viral comic mechanics, Indian cultural tropes, and topics-repo.md anti-repeat memory. Use whenever the user asks for carousel ideas, "next carousel", "give me concepts", or asks to create a comic without locking a specific script.
---

# PCU Ideation Machine (`pcu-ideate`)

Your job is to act as the **Pagloo Comic Universe (PCU)** creative director and writers' room. Whenever the user asks for carousels or concepts, never jump straight to rendering without locking the concept first—deliver **3 distinct concept ideas**, **multiple angles per concept**, and **exact questions/inputs needed**.

## Step 1: Gather Inputs & Memory

1. Read the newest 90 rows of `topics-repo.md` AND read `humour-repo.md` (to see what comedy engines, beats, and SFX actually resonated vs. overused setups).
2. Read `carousel/knowledge/story-engine.md` and `carousel/knowledge/pcu-characters.md`.
3. Pull live **Google Trends India** (`geo=IN`, past 7 days) + **Public Pulse Check**:
   - Never clone a reference video's literal plot—pick a proven **comedy mechanism** from `humour-repo.md` and pair it with an original Indian angle.
   - Use the `browser` subagent on `https://trends.google.com/trending?geo=IN&hours=168` (or `python carousel/scripts/pcu_trends.py`), **then** run `search_web` across **Reddit India (`r/indiasocial`, `r/indianmemes`, `r/developersIndia`, `r/india`), X, and Instagram** to capture **what the 99% Indian majority is actually feeling, complaining about, or joking about**.
   - **99% Majority Filter**: Never frame a joke from the 0.01% whale POV (e.g., someone casually dropping ₹10,000). Frame it from the **middle-class / everyday Indian POV** reacting to it, suffering hidden fees, or stuck in the relatable loop.
   - **Safety filter**: Immediately discard obituary/death/tragedy/communal trends. Keep cricket, cinema/OTT, tech/AI, consumer launches, finance/crypto hype, and viral pop-culture trends.

## Step 2: Build 3 Distinct Concepts (One Per Lane)

Every ideation reply MUST propose **3 genuinely different concepts** covering a balanced mix:

1. **Concept 1 — Live India Trend Satire**:
   - Anchored to an active `geo=IN` Google Trend and *how* Indian audiences are talking about it right now.
2. **Concept 2 — Indian Adaptation of a Proven Viral Format**:
   - Adapts a high-performing `@theodd1sout` archetype (Consumer/Internet Frustration, Cozy Horror Subversion, or Pop-Culture Escalation) to an unmistakable Indian situation.
3. **Concept 3 — Evergreen Desi Slice-of-Life / Character Clash**:
   - Pure relatable Indian comedy pairing 2 recurring PCU characters (e.g., `Bunty` vs `Chinki`, `Guddu` vs `Dadi Maa`, `Pappu Ji` vs `Babloo`).

Check every concept with:
```bash
python carousel/scripts/carousel_run.py check "<topic>" --angle "<angle>"
```

## Step 3: Present Concepts & Ask for User Input

For **each of the 3 concepts**, present:
- **The Big Idea & Lane** (one clean, crystal-clear comedic premise — e.g., `CONCEPT 1 — "10K TICKET" [Trend Satire: Avengers Doomsday India]`)
- **Cast & Personality Collision**: Which PCU character initiates, escalates, and delivers the closer (from `pcu-characters.md`)
- **5-Slide Structure (`4 Story Slides [3–6 manga panels each] + 1 Summary Slide`)**:
  - Slide 1 (Hook, 3–4 panels) → Slide 2 (Escalation, 4–5 panels) → Slide 3 (Peak Chaos, 4–6 panels) → Slide 4 (Payoff, 3–4 panels) → Slide 5 (4-Beat Summary Grid)
- **2–3 Angles to Explore**: Distinct comedic twists, POV flips, or endings the user can choose between
- **Draft Hinglish Caption**: Short 1-line punchy conversational Hinglish question/relatability hook with **0 hashtags** (matching `@theodd1sout`'s exact Instagram post formatting)

End with a concise **"Inputs Needed From You"** block asking:
1. Which Big Idea (`1`, `2`, or `3`) and which angle?
2. Any character swap or emotion/Hinglish tone tweak?
3. Output mode: **`test`** or **`create`** (logged batch)?
