Published PCU batches land here as batch-01/, batch-02/, ...
Each batch contains 5 slides (01.png - 05.png), caption.txt, and reel.mp4,
plus batch manifest.json and README.md, and is logged to topics-repo.md & humour-repo.md.

Build a batch:
  python carousel/scripts/carousel_run.py create --content carousel/content/<slug>.json
