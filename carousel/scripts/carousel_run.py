"""Pagloo Comic Universe (PCU) carousel orchestrator.

Subcommands
-----------
  test --content <json>
        Render one PCU comic carousel into carousel/test-output/<stamp>-<slug>/.
        Never creates a batch folder or logs to topics-repo.md.

  create --content <json> [--force]
        Render one PCU comic carousel, export into the next
        carousel/output/batch-NN/pcu-<slug>/ folder, write manifest.json,
        and append the topic + angle to topics-repo.md.

  build --content <json> [--no-export] [--out <dir>]
        Render into carousel/runs/<stamp>-pcu-<slug>/ (and optionally export).

  check "<topic>" [--angle "<angle>"]
        Compare a planned topic/angle with the last 90 logged carousels.

  export <run_dir> [--batch auto|NN]
        Re-export an already rendered run folder.
"""
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import carousel_config as cfg


def _slugify(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")
    return s[:52] or "comic"


def _stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")


def _esc_pipe(s) -> str:
    return str(s or "").replace("|", "\\|").replace("\n", " ").strip()


def _load_content(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        raise SystemExit(f"Content file not found: {p}")
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise SystemExit(f"Invalid JSON in {p}: {e}")


def _content_to_plan(content: dict, stamp: str) -> dict:
    topic = str(content.get("topic") or "").strip()
    angle = str(content.get("angle") or "").strip()
    title = str(content.get("title") or topic or "PAGLOO COMICS").strip()
    panels = content.get("panels") or []
    slides_spec = content.get("slides") or []

    if not topic:
        raise SystemExit("content.topic is required (used for topics-repo.md memory)")
    if not angle:
        raise SystemExit("content.angle is required (what makes this comic distinct)")
    if not slides_spec and len(panels) != 4:
        raise SystemExit(f"PCU comics require `slides[]` or 4 `panels[]` (got {len(panels)}).")

    layout = content.get("layout", f"manga-{len(slides_spec)}" if slides_spec else cfg.DEFAULT_LAYOUT)
    if not slides_spec and layout not in ("4plus1", "3plus1"):
        raise SystemExit(f"Unknown layout '{layout}' (use '4plus1', '3plus1', or provide 'slides').")

    slug = content.get("slug") or _slugify(title)
    if not slug.startswith("pcu-"):
        slug = f"pcu-{slug}"

    characters = content.get("characters") or []
    if isinstance(characters, str):
        characters = [c.strip() for c in characters.split(",") if c.strip()]

    plan = {
        "slug": slug,
        "title": title,
        "layout": layout,
        "handle": content.get("handle", cfg.DEFAULT_HANDLE),
        "watermark": content.get("watermark", cfg.DEFAULT_WATERMARK),
        "topic": topic,
        "angle": angle,
        "archetype": content.get("archetype", "desi-slice"),
        "characters": characters,
        "created": stamp,
        "canvas": [cfg.CANVAS_W, cfg.CANVAS_H],
        "caption": content.get("caption", ""),
        "hashtags": content.get("hashtags", []),
    }
    if slides_spec:
        plan["slides"] = slides_spec
    else:
        plan["panels"] = panels
    return plan


def _next_batch_no() -> int:
    cfg.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    nums = []
    for p in cfg.OUTPUT_DIR.glob("batch-*"):
        m = re.fullmatch(r"batch-(\d+)", p.name)
        if m:
            nums.append(int(m.group(1)))
    return (max(nums) + 1) if nums else 1


def _batch_dir(no: int) -> Path:
    return cfg.OUTPUT_DIR / f"batch-{no:02d}"


def _write_caption(dest: Path, plan: dict):
    cap = (plan.get("caption") or "").strip()
    tags = plan.get("hashtags") or []
    if isinstance(tags, str):
        tags = tags.split()
    tags = [t if str(t).startswith("#") else f"#{t}" for t in tags if str(t).strip()]
    body = cap
    if tags:
        body = (body + "\n\n" if body else "") + " ".join(tags)
    if body.strip():
        (dest / "caption.txt").write_text(body.strip() + "\n", encoding="utf-8")


def _copy_slides(run_dir: Path, dest: Path):
    dest.mkdir(parents=True, exist_ok=True)
    for png in sorted((run_dir / "slides").glob("slide*.png")):
        n = re.search(r"(\d+)", png.stem).group(1)
        shutil.copy2(png, dest / f"{int(n):02d}.png")


def _build_one(content: dict, stamp: str) -> Path:
    plan = _content_to_plan(content, stamp)
    run_dir = cfg.RUNS_DIR / f"{stamp}-{plan['slug']}"
    (run_dir / "slides").mkdir(parents=True, exist_ok=True)
    (run_dir / "content.json").write_text(
        json.dumps(content, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (run_dir / "plan.json").write_text(
        json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"\n[pcu] {plan['title']} ({plan['layout']})")
    print(f"  run: {run_dir}")

    import carousel_render

    carousel_render.render(run_dir)
    return run_dir


# --------------------------------------------------------------------------- #
# topics repo (90-post memory)
# --------------------------------------------------------------------------- #
def _read_repo() -> str:
    if not cfg.TOPICS_REPO.exists():
        return ""
    return cfg.TOPICS_REPO.read_text(encoding="utf-8")


def _log_rows(text: str):
    m = re.search(r"<!-- LOG:START -->(.*?)<!-- LOG:END -->", text, re.S)
    if not m:
        return []
    rows = []
    for line in m.group(1).splitlines():
        line = line.strip()
        if not line.startswith("|") or re.match(r"^\|[\s\-|:]+\|$", line):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if cells and cells[0].isdigit():
            rows.append(cells)
    return rows


def _next_log_no() -> int:
    return max((int(r[0]) for r in _log_rows(_read_repo())), default=0) + 1


def _append_log(plan: dict, folder: str, number: int = None):
    text = _read_repo()
    if not text:
        raise SystemExit("topics-repo.md is missing — cannot log this carousel.")
    if number is None:
        number = _next_log_no()
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    chars = ", ".join(plan.get("characters") or []) or "-"
    row = (
        f"| {number} | {date} | {plan['batch']} | {_esc_pipe(plan['archetype'])} | "
        f"{_esc_pipe(plan['topic'])} | {_esc_pipe(plan['angle'])} | "
        f"{_esc_pipe(chars)} | {plan.get('slide_count', 5)} | "
        f"[{_esc_pipe(plan['slug'])}]({folder}) |"
    )
    text = text.replace("<!-- LOG:START -->", "<!-- LOG:START -->\n" + row, 1)
    cfg.TOPICS_REPO.write_text(text, encoding="utf-8")


_STOP = set(
    """a an the and or but if then than that this these those you your yours
    i me my we our us they them their it its is are was were be been being do
    does did doing have has had having to of in on at for with from by about
    into over after before as not no so just very more most much many few
    every each can could should would will may might must get got make made
    use used using how what when where why who which while also only own same
    out up down off again once here there all any both other some such""".split()
)


def _tokens(s: str):
    words = re.findall(r"[a-z0-9]+", str(s).lower())
    out = set()
    for w in words:
        if len(w) < 4 or w in _STOP:
            continue
        if w.endswith("ies"):
            w = w[:-3] + "y"
        elif w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        out.add(w)
    return out


def cmd_check(topic: str, angle: str = ""):
    rows = _log_rows(_read_repo())[:90]
    q = _tokens(topic) | _tokens(angle)
    print(f"Checked the last {len(rows)} logged carousel(s) (90-post window).")
    if not rows or not q:
        print("No topic/angle collision found. Clear to build.")
        return
    hits = []
    for r in rows:
        logged = _tokens(r[4] if len(r) > 4 else "") | _tokens(r[5] if len(r) > 5 else "")
        shared = sorted(q & logged)
        if len(shared) >= 2:
            hits.append((len(shared), r[0], r[4], r[5], r[2]))
    if not hits:
        print("No topic/angle collision found. Clear to build.")
        return
    hits.sort(reverse=True)
    print("Potential overlaps - reuse only with a genuinely different angle:")
    for score, num, t, a, batch in hits[:5]:
        print(f"  #{num} ({batch}) topic: {t}")
        print(f"       angle: {a}")
        print(f"       shared: {score} keyword(s)")


def _norm(s) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(s or "").lower()).strip()


def _duplicate_row(topic, angle):
    t, a = _norm(topic), _norm(angle)
    if not t or not a:
        return None
    for r in _log_rows(_read_repo())[:90]:
        if len(r) > 5 and _norm(r[4]) == t and _norm(r[5]) == a:
            return r
    return None


# --------------------------------------------------------------------------- #
# subcommands
# --------------------------------------------------------------------------- #
def cmd_build(args):
    stamp = args.get("stamp") or _stamp()
    content = _load_content(args["content"])
    run_dir = _build_one(content, stamp)
    if not args.get("no_export"):
        out = args.get("out")
        dest = Path(out) if out else cfg.OUTPUT_DIR / f"_unsorted-{stamp}"
        plan = json.loads((run_dir / "plan.json").read_text(encoding="utf-8"))
        post = dest / plan["slug"]
        _copy_slides(run_dir, post)
        _write_caption(post, plan)
        print(f"  exported -> {post}")


def cmd_test(args):
    stamp = _stamp()
    content = _load_content(args["content"])
    run_dir = _build_one(content, stamp)
    plan = json.loads((run_dir / "plan.json").read_text(encoding="utf-8"))
    dest = cfg.TEST_DIR / f"{stamp}-{plan['slug']}"
    _copy_slides(run_dir, dest)
    _write_caption(dest, plan)
    if not args.get("no_reel"):
        import carousel_reel
        carousel_reel.build_reel(Path(args["content"]).resolve(), dest / "reel.mp4")
    print(f"\nTEST build complete -> {dest}")
    print("Not added to topics-repo.md and not placed in a batch folder.")


def cmd_create(args):
    content = _load_content(args["content"])
    if not args.get("force"):
        dup = _duplicate_row(content.get("topic"), content.get("angle"))
        if dup:
            raise SystemExit(
                f"Blocked: this exact topic + angle already exists (#{dup[0]}, {dup[2]}).\n"
                f"  topic: {dup[4]}\n  angle: {dup[5]}\n"
                "Change the angle, or pass --force only if fixing a bad repo row."
            )

    stamp = _stamp()
    run_dir = _build_one(content, stamp)
    plan = json.loads((run_dir / "plan.json").read_text(encoding="utf-8"))

    no = _next_batch_no()
    dest_root = _batch_dir(no)
    batch_label = dest_root.name
    plan["batch"] = batch_label

    post = dest_root / plan["slug"]
    _copy_slides(run_dir, post)
    _write_caption(post, plan)
    if not args.get("no_reel"):
        import carousel_reel
        carousel_reel.build_reel(Path(args["content"]).resolve(), post / "reel.mp4", bg_index=no - 1)

    rel = str(post.relative_to(cfg.REPO_ROOT)).replace("\\", "/")
    manifest = [
        {
            "title": plan["title"],
            "slug": plan["slug"],
            "archetype": plan["archetype"],
            "topic": plan["topic"],
            "angle": plan["angle"],
            "characters": plan["characters"],
            "layout": plan["layout"],
            "slides": plan.get("slide_count", 5),
            "batch": batch_label,
            "folder": rel,
            "created": plan["created"],
        }
    ]
    (dest_root / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    readme_lines = [
        f"# {batch_label} — {plan['title']}",
        "",
        f"- **Archetype**: {plan['archetype']}",
        f"- **Topic**: {plan['topic']}",
        f"- **Angle**: {plan['angle']}",
        f"- **Characters**: {', '.join(plan['characters']) or '-'}",
        f"- **Folder**: `{post.name}/`",
        "",
    ]
    (dest_root / "README.md").write_text("\n".join(readme_lines), encoding="utf-8")

    _append_log(plan, rel)
    print(f"\nLogged in {cfg.TOPICS_REPO.name}.")
    print(f"Batch complete -> {dest_root}")


def cmd_export(args):
    run_dir = Path(args["run_dir"])
    plan = json.loads((run_dir / "plan.json").read_text(encoding="utf-8"))
    no = _next_batch_no() if args.get("batch") in (None, "auto") else int(args["batch"])
    dest = _batch_dir(no) / plan["slug"]
    _copy_slides(run_dir, dest)
    _write_caption(dest, plan)
    print(f"Exported -> {dest}")


def _parse(argv):
    if not argv:
        print(__doc__)
        raise SystemExit(1)
    cmd = argv[0]
    args = {}
    rest = argv[1:]
    i = 0
    while i < len(rest):
        a = rest[i]
        if a.startswith("--"):
            key = a[2:]
            if key in ("no-export", "force", "no-reel"):
                args[key.replace("-", "_")] = True
                i += 1
                continue
            if i + 1 >= len(rest):
                raise SystemExit(f"Missing value for {a}")
            args[key.replace("-", "_")] = rest[i + 1]
            i += 2
        else:
            args.setdefault("_pos", []).append(a)
            i += 1
    return cmd, args


def main(argv):
    cmd, args = _parse(argv)
    pos = args.get("_pos", [])

    if cmd == "build":
        if not args.get("content"):
            raise SystemExit("build needs --content <json>")
        cmd_build(args)
    elif cmd == "test":
        if not args.get("content"):
            raise SystemExit("test needs --content <json>")
        cmd_test(args)
    elif cmd == "create":
        if not args.get("content"):
            raise SystemExit("create needs --content <json>")
        cmd_create(args)
    elif cmd == "check":
        if not pos:
            raise SystemExit('check needs a topic: check "topic" [--angle "angle"]')
        cmd_check(pos[0], args.get("angle", ""))
    elif cmd == "export":
        if not pos:
            raise SystemExit("export needs a run folder")
        args["run_dir"] = pos[0]
        cmd_export(args)
    else:
        print(__doc__)
        raise SystemExit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
