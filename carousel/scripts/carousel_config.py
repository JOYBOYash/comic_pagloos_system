"""Config for the Pagloo Comic Universe (PCU) carousel generator.

Self-contained and fully local: Python 3.10+ and Pillow only.
"""
import os
from pathlib import Path

CAROUSEL_ROOT = Path(__file__).resolve().parent.parent   # .../carousel
REPO_ROOT = CAROUSEL_ROOT.parent

# --- Paths ---
SCRIPTS_DIR = CAROUSEL_ROOT / "scripts"
ASSETS_DIR = CAROUSEL_ROOT / "assets"
STYLE_REFS_DIR = ASSETS_DIR / "style-references"
CHARACTERS_DIR = ASSETS_DIR / "characters"
KNOWLEDGE_DIR = CAROUSEL_ROOT / "knowledge"
CONTENT_DIR = CAROUSEL_ROOT / "content"
RUNS_DIR = CAROUSEL_ROOT / "runs"
OUTPUT_DIR = CAROUSEL_ROOT / "output"
TEST_DIR = CAROUSEL_ROOT / "test-output"
TOPICS_REPO = REPO_ROOT / "topics-repo.md"

# --- Output canvas: Instagram 1:1 square comic carousel ---
CANVAS_W = int(os.getenv("CAROUSEL_W", "1080"))
CANVAS_H = int(os.getenv("CAROUSEL_H", "1080"))
SUPERSAMPLE = int(os.getenv("CAROUSEL_SUPERSAMPLE", "2"))

DEFAULT_HANDLE = "@pagloouniverse"
DEFAULT_WATERMARK = ""
DEFAULT_LAYOUT = "4plus1"  # "4plus1" (5 slides) or "3plus1" (4 slides)
