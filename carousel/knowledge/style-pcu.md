# PCU Visual & Format Law (`style-pcu.md`)

The **Pagloo Comic Universe (PCU)** blends two locked references:
1. **Carousel & Comic Format** — inspired by `@theodd1sout` (`Dgh9eEUG4wA`): clean 1:1 square panels, crisp comic speech bubbles, 4-beat pacing, and a shareable 2×2 all-4-in-one compilation final slide.
2. **Art Style & Shape Language** — strictly locked to `carousel/assets/style-references/ref-01` through `ref-06`.

---

## 1. Carousel Canvas & Slide Architecture

- **Canvas**: `1080 × 1080` (1:1 square), exported at 1080×1080 PNG (2× supersampled down to 1080×1080 for crisp lines).
- **Standard PCU Carousel (`slides[]` — 5 total slides: 4 story slides + 1 summary slide)**:
  - **Slides 1–4 (Story Slides)**: Each slide uses a separated manga/comic panel grid with **3, 4, 5, or 6 sub-panels** (`16px` white gutters, `4px` `#141414` borders) depending on the comedic pacing:
    - 1–2 panels: `single`, `split_v`, `split_h`
    - 3 panels: `manga_3_top`, `manga_3_bottom`, `manga_3_left`, `manga_3_right`
    - 4 panels: `grid_2x2`, `manga_4_top`, `manga_4_bottom`, `manga_4_left`
    - 5 panels: `manga_5_top`, `manga_5_bottom`, `manga_5_hero`
    - 6 panels: `manga_6_2x3`, `manga_6_3x2`
  - **Slide 5 (Summary Slide)**: `grid_2x2` (or `manga_4_bottom`) recapping the 4 core story beats with top-left condensed `TITLE` and bottom-left `@pagloouniverse` handle (no corner watermark pill).
  - **Consistent Typography**: All titles, speech bubbles, narration boxes, SFX, and the `@pagloouniverse` footer share one unified comic font family (`comicbd.ttf` / `comic.ttf`).
- **Classic `4plus1` / `3plus1` Mode (`panels[]`)**: Still supported for simple 4-panel strips.

### Individual Slide Framing (`01`–`04`)
- Pure white outer margin: `44px` on all four sides.
- Crisp inner panel border: `5px` solid `#141414` surrounding a `992 × 992` square artwork viewport.
- Zero external clutter, zero header/footer bars on standalone panels (the art + comic bubbles own the frame).

### Final Compilation Slide (`2×2` Grid)
- Clean white background (`#FFFFFF`).
- Top-left title above Panel 1: bold condensed uppercase title (e.g., `ROOMMATES`, `TATKAL WAR`, `BENGALURU 1BHK`), `#141414`, ~50px bold.
- 2×2 grid of all 4 panels with `20px` crisp white gutters and `4px` black borders around each panel.
- Bottom-left brand line below Panel 3: `@pagloouniverse` (set via `"footer": "@pagloouniverse"` on Slide 5), muted `#2B2B2B`.
- **No bottom-right watermark pill**: Do not render `Pagloo Comic Universe` watermark pills on panels.

---

## 2. Art Style & Shape Language (Locked to `style-references/`)

Every generated panel illustration MUST follow these non-negotiable visual rules:

1. **Squishy Squircle / Loaf Silhouettes (NOT Pure Circles)**:
   - Characters are ultra-chubby, compact **squircle** (rounded-square / soft-cornered loaf, like `ref-01` & `ref-06`) blobs with blocky-yet-squishy oversized heads/torsos (60–75% of mass) and tiny stubby arms, legs, tails, or wings — avoid pure circular/ball-shaped silhouettes.
   - Zero realistic anatomy, zero lanky limbs, zero sharp razor edges on bodies (soft squircle corners only).
2. **Bold Clean Ink Outlines**:
   - Uniform-to-slightly-weighted `#141414` black outlines around characters and major foreground props.
   - Smooth vector-clean curves; never sketchy, hairy, or painted-over lines.
3. **Flat Cel Color + Glossy Highlight Blobs**:
   - Flat, saturated-yet-earthy cel fills with **1–2 rounded/oval specular highlight blobs** on foreheads, cheeks, snouts, or bellies (e.g., `+15%` lighter tint, no blurry airbrushing).
   - Minimal cel shadow shapes only under chins/arms and a simple flat oval ground shadow.
   - **Never** use photorealistic textures, 3D rendering, soft gradients on characters, or anime-sparkle over-rendering (except comedic exaggerated eyes in a single reaction beat).
4. **Two Signature Eye/Expression Modes**:
   - **Deadpan / Exhausted / Grumpy**: Heavy horizontal half-lidded eyelids + thick dark rectangular/curved brows (`ref-01`, `ref-04`, `ref-05`).
   - **Chaotic / Derpy / Hyped**: Huge wide circular white eyes with tiny pin-dot pupils + wide open grin or tiny sticking-up fangs (`ref-03`, `ref-06`).
5. **Matte Muted Environments & Props**:
   - Backgrounds use cozy, muted, slightly desaturated palettes (dusty rose `#D4B8B8`, powder sky `#9CC4E4`, warm buttercream `#E6DFAC`, warm taupe `#CEC4B2`, dusk slate, warm wood/wall tones) in simple 2D cartoon vector style so bold-outlined characters pop instantaneously.
   - Leave clean **negative space in the upper 25–30% or top corners** of Panels 1–3 so programmatic comic speech bubbles never cover character faces!

---

## 3. Typography, Speech Bubbles & SFX

Speech bubbles and SFX are composited cleanly in Python (`carousel_render.py`) on top of text-free illustrated panels:
- **Bubble shape & Emotion presets (`emotion`)**:
  - `normal` (default): Rounded comic box, `#FFFFFF` fill, `4px` `#141414` outline, `#141414` bold text.
  - `angry` / `shout`: Subtle clean spiky burst perimeter; `angry` uses bold crimson `#C61C1C` text on soft `#FFF5F5` tint.
  - `panic`: Red-outlined rounded bubble (`#C61C1C` border) for shock/bill-panic beats.
  - `smug`: Subtle `#FFFDF4` cream fill with cool navy `#183E76` text.
  - `whisper`: Subtle dashed muted border with softer `#46464E` text.
  - `thought`: Rounded box with trailing thought circles.
  - **Inline red emphasis**: Wrap a single key word in `*stars*` (`"SIRF *₹14* BACHE?!"`) to highlight just that word in `#C61C1C` red without overdoing it.
- **Lettering**: Bold all-caps comic sans-serif (`Comic Sans MS Bold` / condensed comic sans), `#141414`, tight clean line height, centered inside generous padding.
- **Word budget**: Max **10–12 words per bubble** (ideally 3–8 words). Must remain readable even when shrunk to 1/4 size inside Slide 5's 2×2 grid!
- **SFX**: Angled bold hand-lettered sound effect (`*GASP*`, `*SIP*`, `*PING*`, `*CLINK*`) with crisp thick `#FFFFFF` outer stroke + `#141414` fill (or vice-versa on dark scenes) and optional 2–3 cartoon shock lines.
- **Narration Box (optional)**: Pale buttercream `#FFF6D6` rectangle with `4px` `#141414` border anchored top-left when a quick time/place stamp (`"MONDAY, 9:02 AM"`, `"BENGALURU, OUTER RING ROAD"`) makes the joke land faster.
