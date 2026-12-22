#!/usr/bin/env python3
"""Measure published papers the way stylecheck.py measures a manuscript, and write the range it compares with.

    python style_baseline.py --corpus paper_assets/style_corpus --about "12 papers of the target journal"
    python style_baseline.py --corpus ~/papers --out baselines/or.json --about "..."

The corpus is a folder with one entry per paper: a .tex or .txt file, or a folder with the LaTeX sources (the main file is the
largest .tex with \\documentclass; \\input and \\include are followed). The sources are read as text, never compiled. Ten papers
or more give a usable upper end; with two or three it is the maximum of those. stylecheck.py takes the file through
--baseline, and by itself when it is called style_baseline.json and stands next to it.

Written: for every check the rate per 1,000 words of the median paper and of the ninth in ten; the variation of the sentence
length; the words and hyphen spellings that at least two papers (and a tenth of them) use, which are then allowed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import re
import statistics
import sys
import tempfile
from pathlib import Path

import stylecheck as sc


def flatten(path: Path, root: Path, depth: int = 0) -> str:
    text = re.sub(r"(?m)^[ \t]*%.*$", "", path.read_text(encoding="utf-8", errors="replace"))

    def sub(m):
        name = m.group(1).strip()
        f = root / (name if name.endswith(".tex") else name + ".tex")
        return flatten(f, root, depth + 1) if f.is_file() and depth < 5 else ""
    return re.sub(r"(?<!\\)\\(?:input|include|subfile)\s*\{([^}]+)\}", sub, text)


def papers(corpus: Path) -> dict[str, str]:
    """name -> text of every paper: one file each, without the bibliography."""
    out = {}
    for entry in sorted(corpus.iterdir()):
        files = [entry] if entry.suffix in {".tex", ".txt"} else sorted(entry.rglob("*.tex")) if entry.is_dir() else []
        mains = [f for f in files if entry.suffix == ".txt" or re.search(r"^[^%\n]*\\documentclass", f.read_text(encoding="utf-8", errors="replace"), re.M)] or files[:1]
        if mains:
            top = max(mains, key=lambda f: f.stat().st_size)
            text = top.read_text(encoding="utf-8", errors="replace") if top.suffix == ".txt" else flatten(top, top.parent)
            out[entry.name] = re.split(r"\\begin\{thebibliography\}|\\bibliography\{|\\printbibliography", text)[0]
    return out


def rank(values, q: float) -> float:
    """Nearest-rank percentile."""
    v = sorted(values)
    return v[max(0, math.ceil(q * len(v)) - 1)]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpus", type=Path, nargs="+", default=[sc.HERE.parent / "style_corpus"])
    ap.add_argument("--out", type=Path, default=sc.HERE / "style_baseline.json")
    ap.add_argument("--about", default=None, help="one line on what the papers are; stylecheck.py prints it")
    a = ap.parse_args()
    texts = {n: t for c in a.corpus for n, t in papers(c).items()}
    if not texts:
        sys.exit(f"[FAIL] no .tex or .txt in {', '.join(map(str, a.corpus))}")
    with tempfile.TemporaryDirectory() as tmp:
        files = []
        for i, t in enumerate(texts.values()):
            files.append(Path(tmp) / f"p{i}.tex")
            files[-1].write_text(t, encoding="utf-8")
        blank = Path(tmp) / "blank.json"

        def measure(known):
            blank.write_text(json.dumps({"p90": {}, "known": sorted(known), "papers": 0}), encoding="utf-8")
            return [sc.review([f], baseline=blank) for f in files]
        first, need, used = measure(()), max(2, math.ceil(len(files) / 10)), {}
        for r in first:                                                             # what several papers write is the usage of the field
            for w in {d.split(" -> ")[0] for name in ("obscure-word", "colloquial-word", "hyphen-chain") for _, d in r.hits[name]}:
                used[w] = used.get(w, 0) + 1
        for t in texts.values():
            for w in set(re.findall(r"\b(?:non|pre|re|sub|multi|co|semi|anti|inter|intra|post|over|under)-[a-z]{3,}\b", sc.prose_of(t).lower())):
                used[w] = used.get(w, 0) + 1
        known = {w for w, n in used.items() if n >= need}
        result = [r for r in measure(known) if r.units >= 1000]
    if not result:
        sys.exit("[FAIL] no paper with 1,000 words of prose")
    rates = {name: [1000 * len(r.hits[name]) / r.units for r in result] for name in sc.CHECKS if name not in ("even-sentences", "sentence-length")}
    cv = [statistics.pstdev(r.lengths) / statistics.mean(r.lengths) for r in result]
    base = {"about": a.about or f"{len(result)} published papers", "papers": len(result), "measured": dt.date.today().isoformat(),
            "median": {k: round(rank(v, .5), 2) for k, v in rates.items()}, "p90": {k: round(rank(v, .9), 2) for k, v in rates.items()},
            "sentence_cv": {"p10": round(rank(cv, .1), 2), "median": round(rank(cv, .5), 2)},
            "sentence_length": {"p10": round(rank([statistics.mean(r.lengths) for r in result], .1), 1), "median": round(rank([statistics.mean(r.lengths) for r in result], .5), 1),
                                "p90": round(rank([statistics.mean(r.lengths) for r in result], .9), 1)},
            "known": sorted(known)}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(base, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[OK] {len(result)} papers, median {rank([r.units for r in result], .5):,} words -> {a.out}")
    for k in rates:
        print(f"  {k:20} median {base['median'][k]:6.2f}   ninth in ten {base['p90'][k]:6.2f}   none at all in {sum(x == 0 for x in rates[k])} of {len(result)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
