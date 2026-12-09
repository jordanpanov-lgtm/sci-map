#!/usr/bin/env python3
"""
Science Atlas – Pioneer Portrait Downloader
Fetches public-domain / CC-licensed portraits from Wikimedia Commons.
Run from any Python 3.8+ on Windows: python download_pioneers.py
Requires: pip install Pillow requests
Output goes to the same folder as this script.
"""

import os
import re
import sys
import time
import json
import shutil
from pathlib import Path

# ── Optional deps ────────────────────────────────────────────────────────────
try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    import urllib.request, urllib.parse, urllib.error
    REQUESTS_AVAILABLE = False

try:
    from PIL import Image
    import io as _io
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

# ── Config ───────────────────────────────────────────────────────────────────
OUTPUT_DIR  = Path(__file__).parent          # same folder as this script
LOG_FILE    = OUTPUT_DIR / "_download_log.txt"
TARGET_W, TARGET_H = 300, 400
MAX_BYTES   = 100 * 1024                     # 100 KB
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
UA          = "SciAtlasPortraitBot/1.0 (jordanpanov@gmail.com)"

# ── Pioneer manifest ─────────────────────────────────────────────────────────
PIONEERS = [
    # quantum
    ("quantum-fg6",  "Marie Curie"),
    ("quantum-fg1",  "Max Planck"),
    ("quantum-fg2",  "Albert Einstein"),
    ("quantum-fg7",  "Ernest Rutherford"),
    ("quantum-fg3",  "Niels Bohr"),
    ("quantum-fg4",  "Werner Heisenberg"),
    ("quantum-fg5",  "Erwin Schrödinger"),
    ("quantum-fg9",  "Paul Dirac"),
    ("quantum-fg12", "James Chadwick"),
    ("quantum-fg11", "Lise Meitner"),
    ("quantum-fg10", "Enrico Fermi"),
    ("quantum-fg8",  "Richard Feynman"),
    ("quantum-fg13", "Vera Rubin"),
    # zoology
    ("zoology-fg1",  "Konrad Lorenz"),
    ("zoology-fg2",  "Nikolaas Tinbergen"),
    ("zoology-fg3",  "Karl von Frisch"),
    ("zoology-fg4",  "Edward O. Wilson"),
    ("zoology-fg5",  "William D. Hamilton"),
    ("zoology-fg6",  "Robert Trivers"),
    ("zoology-fg7",  "John Maynard Smith"),
    ("zoology-fg8",  "Jane Goodall"),
    ("zoology-fg9",  "Richard Dawkins"),
    ("zoology-fg10", "Ernst Mayr"),
    ("zoology-fg11", "Donald Griffin"),
    ("zoology-fg12", "Frans de Waal"),
    ("zoology-fg13", "Lyudmila Trut"),
    # anatomy
    ("anatomy-fg11", "Galen of Pergamon"),
    ("anatomy-fg9",  "Marcello Malpighi"),
    ("anatomy-fg1",  "Andreas Vesalius"),
    ("anatomy-fg2",  "William Harvey"),
    ("anatomy-fg3",  "Giovanni Battista Morgagni"),
    ("anatomy-fg4",  "Xavier Bichat"),
    ("anatomy-fg5",  "Rudolf Virchow"),
    ("anatomy-fg6",  "Santiago Ramón y Cajal"),
    ("anatomy-fg7",  "Henry Gray"),
    ("anatomy-fg8",  "Walther Flemming"),
    ("anatomy-fg10", "Henry Vandyke Carter"),
    ("anatomy-fg12", "Frank Netter"),
    # neuro
    ("neuro-fg1",    "Santiago Ramón y Cajal"),
    ("neuro-fg2",    "Charles Sherrington"),
    ("neuro-fg3",    "Donald Hebb"),
    ("neuro-fg4",    "Wilder Penfield"),
    ("neuro-fg5",    "Roger Sperry"),
    ("neuro-fg6",    "David Hubel"),
    ("neuro-fg7",    "John O'Keefe"),
    ("neuro-fg8",    "Antonio Damasio"),
    ("neuro-fg9",    "Bruce McEwen"),
    ("neuro-fg10",   "Francis Crick"),
    ("neuro-fg11",   "Karl Friston"),
    ("neuro-fg12",   "Brenda Milner"),
    # cogpsych
    ("cogpsych-fg1",  "William James"),
    ("cogpsych-fg2",  "Hermann Ebbinghaus"),
    ("cogpsych-fg3",  "George Armitage Miller"),
    ("cogpsych-fg4",  "Alan Baddeley"),
    ("cogpsych-fg5",  "Elizabeth Loftus"),
    ("cogpsych-fg6",  "Anne Treisman"),
    ("cogpsych-fg7",  "Ulric Neisser"),
    ("cogpsych-fg8",  "Eleanor Rosch"),
    ("cogpsych-fg9",  "Fergus Craik"),
    ("cogpsych-fg10", "Philip Johnson-Laird"),
    ("cogpsych-fg11", "Donald Broadbent"),
    ("cogpsych-fg12", "Noam Chomsky"),
    ("cogpsych-fg13", "Daniel Kahneman"),
    # socpsych
    ("socpsych-fg1",  "Kurt Lewin"),
    ("socpsych-fg2",  "Leon Festinger"),
    ("socpsych-fg3",  "Solomon Asch"),
    ("socpsych-fg4",  "Stanley Milgram"),
    ("socpsych-fg5",  "Henri Tajfel"),
    ("socpsych-fg6",  "Gordon Allport"),
    ("socpsych-fg7",  "Muzafer Sherif"),
    ("socpsych-fg8",  "Albert Bandura"),
    ("socpsych-fg9",  "Susan Fiske"),
    ("socpsych-fg10", "Daniel Kahneman"),        # reuse cogpsych-fg13
]

# Entries that are the same person as another entry — just copy the file
REUSE_MAP = {
    "neuro-fg1":     "anatomy-fg6",             # Santiago Ramón y Cajal
    "socpsych-fg10": "cogpsych-fg13",            # Daniel Kahneman
}

# Alternative search terms when the primary name returns nothing useful
FALLBACK_NAMES = {
    "Galen of Pergamon":       ["Galen physician", "Claudius Galenus portrait"],
    "Lyudmila Trut":           ["Lyudmila Trut scientist", "Dmitry Belyayev geneticist"],
    "David Hubel":             ["David Hunter Hubel", "Hubel Wiesel Nobel"],
    "Daniel Kahneman":         ["Daniel Kahneman psychologist"],
    "George Armitage Miller":  ["George A Miller psychologist", "George Miller cognitive scientist"],
    "John O'Keefe":            ["John O Keefe neuroscientist", "John O'Keefe Nobel"],
    "Karl von Frisch":         ["Karl von Frisch ethologist"],
    "William D. Hamilton":     ["W D Hamilton biologist", "William Donald Hamilton"],
    "Henry Vandyke Carter":    ["Henry Vandyke Carter anatomist", "HV Carter Gray's Anatomy"],
    "Frank Netter":            ["Frank H Netter", "Frank Netter medical illustrator"],
    "Donald Griffin":          ["Donald Redfield Griffin", "Donald Griffin zoologist"],
    "Bruce McEwen":            ["Bruce S McEwen", "Bruce McEwen neuroscientist"],
    "Karl Friston":            ["Karl J Friston", "Karl Friston neuroscientist"],
}

# ── HTTP helpers ──────────────────────────────────────────────────────────────

def _get_json(url: str) -> dict:
    if REQUESTS_AVAILABLE:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=20)
        r.raise_for_status()
        return r.json()
    else:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode())


def _get_bytes(url: str) -> bytes:
    if REQUESTS_AVAILABLE:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=30)
        r.raise_for_status()
        return r.content
    else:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.read()


def api_get(params: dict) -> dict:
    import urllib.parse
    params["format"] = "json"
    url = COMMONS_API + "?" + urllib.parse.urlencode(params)
    return _get_json(url)

# ── License check ─────────────────────────────────────────────────────────────

def cc_ok(text: str) -> bool:
    s = text.lower()
    if any(x in s for x in ("pd", "public domain", "cc0", "cc-pd", "no restrictions")):
        return True
    if re.search(r"cc[- ](by|by-sa)\b", s):
        return True
    return False

# ── Commons search ────────────────────────────────────────────────────────────

def search_portrait(name: str, limit: int = 20) -> list:
    data = api_get({
        "action": "query",
        "list": "search",
        "srsearch": f'"{name}" portrait filetype:bitmap',
        "srnamespace": "6",
        "srlimit": str(limit),
    })
    return data.get("query", {}).get("search", [])


def get_image_info(title: str) -> dict | None:
    data = api_get({
        "action": "query",
        "titles": title,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata|size",
        "iiurlwidth": str(TARGET_W),
    })
    for page in data.get("query", {}).get("pages", {}).values():
        ii = page.get("imageinfo", [])
        if ii:
            return ii[0]
    return None


def score_candidate(info: dict) -> float:
    w = info.get("width", 1) or 1
    h = info.get("height", 1) or 1
    ratio = h / w
    score = 0.0
    if ratio >= 1.0:   score += 3.0
    if ratio >= 1.2:   score += 1.0
    if 150 <= w <= 600: score += 1.0
    if 200 <= h <= 800: score += 1.0
    return score

# ── Image processing ──────────────────────────────────────────────────────────

def process_and_save(data: bytes, out_path: Path) -> bool:
    if not PIL_AVAILABLE:
        if len(data) <= MAX_BYTES:
            out_path.write_bytes(data)
            return True
        print("    PIL not available and raw image is too large — skipping")
        return False

    try:
        import io
        img = Image.open(io.BytesIO(data)).convert("RGB")
        img.thumbnail((TARGET_W, TARGET_H), Image.LANCZOS)

        # Centre on white canvas
        canvas = Image.new("RGB", (TARGET_W, TARGET_H), (255, 255, 255))
        x = (TARGET_W - img.width)  // 2
        y = (TARGET_H - img.height) // 2
        canvas.paste(img, (x, y))

        for quality in (85, 75, 65, 55, 45):
            buf = io.BytesIO()
            canvas.save(buf, "JPEG", quality=quality, optimize=True)
            if buf.tell() <= MAX_BYTES:
                out_path.write_bytes(buf.getvalue())
                return True

        print("    Could not compress below 100 KB")
        return False

    except Exception as e:
        print(f"    Image error: {e}")
        return False

# ── Per-pioneer fetch ─────────────────────────────────────────────────────────

def fetch_pioneer(entry_id: str, name: str, log: list) -> bool:
    out_path = OUTPUT_DIR / f"{entry_id}.jpg"

    if out_path.exists():
        log.append(f"SKIP  {entry_id}: already present")
        return True

    if entry_id in REUSE_MAP:
        src = OUTPUT_DIR / f"{REUSE_MAP[entry_id]}.jpg"
        if src.exists():
            shutil.copy2(src, out_path)
            log.append(f"REUSE {entry_id}: copied from {REUSE_MAP[entry_id]}.jpg")
            print(f"  ↩ {entry_id} — reused {REUSE_MAP[entry_id]}.jpg")
            return True

    search_terms = [name] + FALLBACK_NAMES.get(name, [])

    for term in search_terms:
        try:
            results = search_portrait(term)
            time.sleep(0.4)
        except Exception as e:
            print(f"    Search error for '{term}': {e}")
            continue

        candidates = []
        for r in results:
            title = r.get("title", "")
            try:
                info = get_image_info(title)
                time.sleep(0.3)
            except Exception:
                continue
            if not info:
                continue

            ext = info.get("extmetadata", {})
            lic_text = " ".join([
                ext.get("LicenseShortName", {}).get("value", ""),
                ext.get("License",          {}).get("value", ""),
                ext.get("LicenseUrl",       {}).get("value", ""),
            ])
            if not cc_ok(lic_text):
                continue

            candidates.append((score_candidate(info), info, lic_text.strip()))

        candidates.sort(key=lambda x: x[0], reverse=True)

        for _, info, lic in candidates[:3]:
            url = info.get("thumburl") or info.get("url")
            if not url:
                continue
            try:
                raw = _get_bytes(url)
                time.sleep(0.3)
                if process_and_save(raw, out_path):
                    log.append(f"OK    {entry_id}: {name}  [{lic}]  ({url.split('/')[-1]})")
                    print(f"  ✓ {entry_id} — {name}")
                    return True
            except Exception as e:
                print(f"    Download error: {e}")

    log.append(f"FAIL  {entry_id}: {name} — no suitable CC-licensed portrait found on Commons")
    print(f"  ✗ {entry_id} — {name} NOT FOUND")
    return False

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    if not PIL_AVAILABLE:
        print("WARNING: Pillow not installed. Run: pip install Pillow")
        print("Images will be saved raw (may exceed 100 KB or wrong size).\n")
    if not REQUESTS_AVAILABLE:
        print("NOTE: requests not installed; using urllib (slower).\n")

    log   = [f"Science Atlas Portrait Downloader — {time.strftime('%Y-%m-%d %H:%M:%S')}",
             f"Output dir: {OUTPUT_DIR}", ""]
    ok = fail = skip = reuse = 0

    print(f"\nScience Atlas Portrait Downloader")
    print(f"Output: {OUTPUT_DIR}")
    print(f"Targets: {len(PIONEERS)}\n")

    for entry_id, name in PIONEERS:
        print(f"→ {entry_id}  {name}")
        prev_len = len(log)
        result   = fetch_pioneer(entry_id, name, log)
        last     = log[-1] if log else ""
        if result:
            if last.startswith("SKIP"):   skip  += 1
            elif last.startswith("REUSE"): reuse += 1
            else:                          ok    += 1
        else:
            fail += 1
        time.sleep(0.3)

    summary = (
        f"\n=== Summary ===\n"
        f"Downloaded : {ok}\n"
        f"Reused     : {reuse}\n"
        f"Skipped    : {skip}\n"
        f"Failed     : {fail}\n"
    )
    log.append(summary)
    LOG_FILE.write_text("\n".join(log) + "\n", encoding="utf-8")
    print(summary)
    print(f"Log: {LOG_FILE}")


if __name__ == "__main__":
    main()
