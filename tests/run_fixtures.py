#!/usr/bin/env python3
"""Self-test for paper-polish/scripts/stylecheck.py and style_baseline.py: python tests/run_fixtures.py

Every planted habit must be found under its name and at its line, and nothing may be found where a fixture keeps the legitimate
form of it. Then the verdicts: only what the author decided fails, a habit is reported above the published range and only there,
and a baseline measured by style_baseline.py is accepted back. Run it after every change to the scripts. Exit code 1 on any mismatch.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS, FIX = REPO / "paper-polish" / "scripts", Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(SCRIPTS))
import stylecheck as sc  # noqa: E402

COUNTED = {"compound", "parenthesis"}                      # rates of ordinary things: no planted cases
TEXT = {"even-sentences", "sentence-length"}               # measures of the whole text
# fixture -> ({check: lines it must be found at, "" for a finding about the whole text}, lines that must stay clean, notes that must be there)
HITS = {
    "zh-planted.md": ({"semicolon": [15],                   # after a literal %
                       "empty-paragraph": [24, 30],         # headings are sections, so the paragraph counts as method text
                       "abstract-paragraphs": [""], "straight-quotes": [26], "summary-paragraph": [30]},
                      [9, 13, 17, 18, 19, 20], [r"zh-planted\.md:28 half-width ','"]),        # keywords, status line, table marker, table rows
    "zh-clean.md": ({}, [], []),
    "zh-planted.tex": ({"stock-phrase": [10], "straight-quotes": [7]}, [8, 9], [r"zh-planted\.tex:7 half-width ','"]),
    "zh-defensive.md": ({"hedge": [9, 13, 13, 17], "stacked-hedge": [13], "vague-qualifier": [13], "meta-comment": [9], "defence": [9, 13], "disclaimer": [9],
                         "scope-caveat": [13, 17], "excuse": [9, 17]}, [5, 19, 23],           # abstract, exempt line, the limitations section
                        [r"zh-defensive\.md:23 disclaimer '本文并不声称' inside the limitations"]),
    "en-planted.md": ({"semicolon": [19], "colon": [33],    # the colon inside the text of a link
                       "empty-paragraph": [29], "abstract-paragraphs": [""], "table-arrow": [23], "summary-paragraph": [31]},
                      [1, 2, 3, 13, 17, 21], []),           # front matter, keywords, quotation, thematic break
    "en-clean.md": ({}, [], []),
    "en-planted.tex": ({"dash": [20], "semicolon": [16], "colon": [19], "connective": [15, 15, 15], "stock-phrase": [17], "hedge": [18] * 6, "stacked-hedge": [18],
                        "bold": [21], "abstract-paragraphs": [""], "empty-paragraph": [25], "citation-cluster": [40],
                        "obscure-word": [22],               # 'myriad of' is one phrase, one hit
                        "colloquial-word": [15, 34], "symbol-for-word": [22],                  # +2.1\% written the LaTeX way
                        "hyphen-chain": [23], "prose-proof": [30], "summary-paragraph": [28]},
                       [], [r"CamelCase name 'GradSieve'", r"acronyms: BERT"]),                # HumanEval and HuggingFace are known names
    "en-clean.tex": ({}, [], []),                           # \partial in the abstract is not \par; keys and labels are no prose
    "en-defensive.tex": ({"hedge": [11, 20, 27, 28, 29], "stacked-hedge": [20], "vague-qualifier": [17], "meta-comment": [10], "defence": [11, 21], "disclaimer": [12],
                          "scope-caveat": [22, 31], "excuse": [13, 30], "novelty-hedge": [9, 23], "colloquial-word": [16]},
                         [4, 18, 19, 24, 34, 35],           # abstract, named condition, anchored, exempt, the limitations section
                         [r"en-defensive\.tex:34 disclaimer 'we do not claim' inside", r"en-defensive\.tex:35 scope-caveat"]),
    "en-display.tex --display-style cited": ({"display-form": [9, 9, 9]}, [5, 15], []),
    "en-display.tex": ({}, [], []),                         # by default a display is part of its sentence
    "en-rebuttal.md": ({"hedge": [17, 17], "stacked-hedge": [17], "vague-qualifier": [17], "meta-comment": [7], "defence": [9], "disclaimer": [8], "scope-caveat": [9],
                        "excuse": [16, 16]}, [5], []),      # the quoted comment of the reviewer is no prose
    "en-rebuttal.md --genre rebuttal": ({"hedge": [17, 17], "stacked-hedge": [17], "vague-qualifier": [17]}, [5, 8],
                                        [r"en-rebuttal\.md:7 meta-comment 'we would like to clarify' -- a rebuttal may keep it", r"en-rebuttal\.md:16 excuse"]),
    "en-register.tex --baseline none": ({"colloquial-word": 5}, [], []),                       # with no published usage to excuse them
    "en-terms.tex": ({}, [], []),                           # branch-and-cut, Fig.~1, a drawing, (II), a bold legend: no habit
}


def options(extra: list) -> dict:
    o = {extra[i].lstrip("-").replace("-", "_"): extra[i + 1] for i in range(0, len(extra), 2)}
    if o.get("baseline") == "none":
        o["baseline"] = BLANK
    return o


def cli(*args) -> tuple[int, str]:
    r = subprocess.run([sys.executable, str(SCRIPTS / "stylecheck.py"), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


def main() -> int:
    global BLANK
    bad, n = 0, 0

    def result(name: str, errors: list) -> None:
        nonlocal bad, n
        n += 1
        bad += bool(errors)
        print(f"{'ok  ' if not errors else 'FAIL'}  {name}" + "".join(f"\n        {e}" for e in errors))

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        BLANK = tmp / "blank.json"
        BLANK.write_text(json.dumps({"p90": {}, "papers": 0, "about": "nothing"}), encoding="utf-8")
        for key, (want, clean, notes) in HITS.items():
            name, *extra = key.split()
            f = FIX / name
            r = sc.review([f], zh=sc.looks_chinese([f]), **options(extra))
            got = {k: [int(p.rsplit(":", 1)[1]) if ":" in p else "" for p, _ in v] for k, v in r.hits.items() if v and k not in COUNTED}
            errors = [f"{k}: found at {got.get(k)}, planted at {v}" for k, v in want.items() if (len(got.get(k, [])) if isinstance(v, int) else got.get(k)) != v]
            errors += [f"false alarm: {k} at {v}" for k, v in got.items() if k not in want]
            errors += [f"false alarm: {k} at line {ln}" for k, v in got.items() for ln in v if ln in clean]
            errors += [f"no note {p}" for p in notes if not any(re.search(p, x) for x in r.note)]
            result(key, errors)

        # the verdicts
        dash = tmp / "dash.txt"
        dash.write_text("The filter --- a single threshold --- keeps aligned samples and accuracy rises by 2.1 points in Table 2.\n", encoding="utf-8")
        code, out = cli(dash)
        result("a dash fails, whatever published papers do", [] if code == 1 and "FAIL   dash: dash.txt:1" in out else [out])
        prose = ("The filter keeps the examples whose gradients agree with the reference gradient. It compares 64 examples in every step. " * 30).strip()
        few, many = tmp / "few.txt", tmp / "many.txt"
        few.write_text(prose + "\nThe rule is fast; it needs one pass.\n", encoding="utf-8")
        many.write_text(prose + "\n" + "The rule is fast; it needs one pass.\n" * 9, encoding="utf-8")
        (c1, o1), (c2, o2) = cli(few, "--baseline", "or"), cli(many, "--baseline", "or")
        result("a semicolon inside the published range is counted, nine of them are reported, neither fails",
               [] if c1 == c2 == 0 and "look   semicolon" not in o1 and "semicolon" in o1 and "look   semicolon: 9 in" in o2 else [o1, o2])
        code, out = cli(few, "--baseline", "nowhere")
        result("an unknown baseline is refused", [] if code == 1 and "no baseline 'nowhere'" in out else [out])
        code, out = cli("--list")
        result("--list names every check", [] if code == 0 and all(f"  {k} " in out for k in sc.CHECKS) else [out])

        # the calibration tool: same counts as the checker, and its output is accepted back
        corpus = tmp / "corpus"
        (corpus / "paper3").mkdir(parents=True)
        body = "\\documentclass{article}\\begin{document}\n" + (prose + " Moreover, the multi-agent variant is used; a lot of runs agree.\n\n") * 6 + "\\end{document}\n"
        for k in (1, 2):
            (corpus / f"paper{k}.tex").write_text(body, encoding="utf-8")
        (corpus / "paper3" / "main.tex").write_text(body.replace("Moreover, ", "\\input{part}"), encoding="utf-8")
        (corpus / "paper3" / "part.tex").write_text("Furthermore, ", encoding="utf-8")
        made = tmp / "style_baseline.json"
        r = subprocess.run([sys.executable, str(SCRIPTS / "style_baseline.py"), "--corpus", str(corpus), "--out", str(made), "--about", "three toy papers"],
                           capture_output=True, text=True, encoding="utf-8")
        base = json.loads(made.read_text(encoding="utf-8")) if made.exists() else {}
        code, out = cli(few, "--baseline", made)
        result("style_baseline.py measures files and folders, and the checker takes its file",
               [] if r.returncode == 0 and base.get("papers") == 3 and base["p90"]["semicolon"] > 0 and base["p90"]["connective"] > 0 and {"a lot of", "multi-agent"} <= set(base["known"])
               and code == 0 and "three toy papers" in out else [r.stdout + r.stderr, str(base)[:300], out])
        shipped = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (SCRIPTS / "baselines").glob("*.json")}
        result("the shipped baselines cover every check", [f"{k}: {sorted(set(sc.CHECKS) - set(v['p90']) - TEXT)}" for k, v in shipped.items()
                                                          if set(sc.CHECKS) - set(v["p90"]) != TEXT] or ([] if set(shipped) == {"or", "ml", "general"} else [str(set(shipped))]))
    print(f"\n{n - bad} of {n} passed.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
