#!/usr/bin/env python3
"""Check docs/backpack/xhe-format*.md against the XHE schema (xense-human-exp-schema).

Compares every topic row of the page's topic tables with the schema catalogue for the
three UMI profiles: the topic exists, the message type matches, and "required / optional /
absent" per profile matches the raw-layer requirement (need_raw). Also checks that every
raw-layer topic the schema requires for a UMI profile is named on the page.

usage: python scripts/check_xhe_doc.py <path to xense-human-exp-schema> [page.md ...]
"""
import itertools
import json
import re
import sys
from pathlib import Path

PROFILES = ["umi", "umi.pico-stereo", "umi.pico-mono"]   # page column order
COLS = {"umi": "umi", "pico-stereo": "umi.pico-stereo", "pico-mono": "umi.pico-mono"}
MARK = {"必有": "required", "可选": "optional", "—": None,
        "Required": "required", "Optional": "optional"}
PER = {"每路相机的": "camera", "每路视触觉的": "tactile",
       "for every camera": "camera", "for every visuotactile": "tactile"}


def expand(pattern):
    alts = re.findall(r"\{([^}]*)\}", pattern)
    out = []
    for combo in itertools.product(*[a.split(",") for a in alts]):
        s = pattern
        for c in combo:
            s = re.sub(r"\{[^}]*\}", c, s, count=1)
        out.append(s)
    return out


def load_catalogue(schema_dir):
    cat = json.loads((Path(schema_dir) / "xhe-schema-v0.2" / "catalogue.json").read_text())
    need = {}      # concrete topic -> (schema set, {profile: need_raw})
    per = {}       # (group, suffix) -> (schema set, {profile: need_raw})
    for e in cat["entries"]:
        types = set(e["schema"] if isinstance(e["schema"], list) else [e["schema"]])
        nr = {p: e.get("need_raw", {}).get(p) for p in PROFILES}
        if e["key"].startswith("per:"):
            group, suffix = e["key"][4:].split("/")
            per[(group, suffix)] = (types, nr)
        else:
            for t in expand(e["key"]):
                need[t] = (types, nr)
    required = {p: set(cat["required"][p]["raw"]) for p in PROFILES}
    return need, per, required


def table_rows(text):
    header = None
    for line in text.splitlines():
        if not line.startswith("|"):
            header = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if set("".join(cells)) <= set("-: "):
            continue
        if header is None:
            header = [c.strip("`") for c in cells]
            continue
        yield header, cells


def check(page, need, per, required):
    errors, named = [], set()
    text = page.read_text()
    for header, cells in table_rows(text):
        cols = [i for i, h in enumerate(header) if h in COLS]
        if len(cols) != 3:
            continue
        first = cells[0]
        topics = re.findall(r"`(/[^`]+)`", first)
        type_col = next((i for i, h in enumerate(header) if h in ("消息类型", "Message type")), None)
        types = set(re.findall(r"`([a-z]+\.[A-Za-z0-9]+)`", cells[type_col])) if type_col is not None else None
        marks = {COLS[header[i]]: MARK.get(cells[i], "?") for i in cols}
        group = next((g for k, g in PER.items() if k in first), None)
        if group:
            suffix = re.search(r"…/(\w+)", first).group(1)
            ref = per.get((group, suffix))
            if ref is None:
                errors.append(f"{page.name}: no schema entry for per:{group}/{suffix}")
                continue
            entries = [(f"per:{group}/{suffix}", ref)]
        else:
            entries = []
            for pat in topics:
                if "<" in pat or "→" in first:
                    continue
                for t in expand(pat):
                    named.add(t)
                    if t not in need:
                        errors.append(f"{page.name}: {t} is not in the schema catalogue")
                    else:
                        entries.append((t, need[t]))
        for name, (stypes, nr) in entries:
            if types is not None and types != stypes:
                errors.append(f"{page.name}: {name} type {sorted(types)} != schema {sorted(stypes)}")
            for p in PROFILES:
                if marks[p] != nr[p]:
                    errors.append(f"{page.name}: {name} [{p}] page={marks[p]} schema={nr[p]}")
    generic = ("/calibration", "/timing", "/image")
    for p in PROFILES:
        for t in sorted(required[p]):
            if t not in named and not t.endswith(generic):
                errors.append(f"{page.name}: required for {p} but not named: {t}")
    return errors


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    need, per, required = load_catalogue(sys.argv[1])
    pages = [Path(p) for p in sys.argv[2:]] or sorted(Path("docs/backpack").glob("xhe-format*.md"))
    errors = [e for page in pages for e in check(page, need, per, required)]
    for e in errors:
        print(e)
    print(f"{len(pages)} page(s), {len(errors)} problem(s)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
