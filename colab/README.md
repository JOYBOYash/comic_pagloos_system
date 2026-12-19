# PCU Free Google Colab T4 Art Machine (Default Backend)

Run [`PCU_Colab_Art_Machine.ipynb`](PCU_Colab_Art_Machine.ipynb) on Google Colab's free **T4 GPU (15 GB VRAM)** using **0 GB** of your laptop's drive and **zero API quotas**.

## One-Time Setup (~15 min)
1. Open [Google Colab](https://colab.research.google.com/) and upload `colab/PCU_Colab_Art_Machine.ipynb`.
2. Go to **Runtime -> Change runtime type -> T4 GPU**.
3. Run **Cells 1–3** and upload your 6 `carousel/assets/style-references/*.jpg` + `carousel/assets/characters/*.png` images once.
4. Run **Part B (Cell 7)** once to train `pcu_style_lora.safetensors` on Google Drive — this locks the chunky **squircle** character shapes, thick `#141414` ink outlines, flat cel fills, and glossy blobs across every future carousel.

## Every New Carousel (2 min)
1. Open `PCU_Colab_Art_Machine.ipynb`, run **Cell 4 & Cell 5**, then run **Cell 6** and upload `colab/prompts/<slug>.json`.
2. Download `<slug>_art.zip` and extract into `carousel/content/art/<slug>/`.
3. Compose & inspect locally (Pillow adds razor-sharp speech bubbles and crisp brand/price signage like `OVR`, `₹800`, `VIP`):
   ```bash
   python carousel/scripts/carousel_run.py test --content carousel/content/<slug>.json
   python carousel/scripts/carousel_run.py create --content carousel/content/<slug>.json
   ```
