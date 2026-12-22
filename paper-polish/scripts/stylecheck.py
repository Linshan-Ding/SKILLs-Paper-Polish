#!/usr/bin/env python3
"""Where a text stands against published papers: counts of prose habits, their published range, and the places to look at.

    python stylecheck.py sections/*.tex                    # LaTeX sections, or a whole manuscript
    python stylecheck.py draft.md notes.txt                # Markdown or plain text (**bold** counts as emphasis; headings are
                                                           # sections; tables, code and block quotes are not prose)
    python stylecheck.py paper/zh-draft.tex --zh           # Chinese text (found by itself when over 30% of it is Chinese)
    python stylecheck.py sections/*.tex --baseline or      # the range of a field: or | ml | general, or a file of style_baseline.py
    python stylecheck.py sections/*.tex --method-name FeasiSched   # the one CamelCase name that is allowed
    python stylecheck.py response.md --genre rebuttal      # response letters and cover letters (--genre letter)
    python stylecheck.py sections/*.tex --display-style cited      # the house style of numbered displays
    python stylecheck.py sections/*.tex --outline-dir notes        # write reverse-outline.md there
    python stylecheck.py --list                            # every check by name

What it prints
  FAIL    decided by the author and never left in: a dash used as a parenthetical, and with --display-style cited a
          numbered display that breaks that style. Exit code 1.
  look    more often than in nine of ten published papers: the places to rework first. A text may keep one for a reason.
  note    for the reader to judge
  range   everything else, with its rate per 1,000 words (Chinese: characters) and the published upper end

The published range comes from baselines/: `or` (operations research and manufacturing), `ml` (machine learning), `general` (both).
style_baseline.py measures any other set of papers the same way. For Chinese text there is no measured range; the limits are built in.
A line that breaks a rule on purpose carries `% style-exempt` (in Markdown: `<!-- style-exempt -->`).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# name -> (what is counted, what to do about it). The names are the interface: documents, check.py and the baselines use them.
CHECKS = {
    "dash": ("a dash used as a parenthetical", "use commas, or two sentences"),
    "display-form": ("a numbered display outside the cited style", "the sentence before it ends with its number, no punctuation after it, a new sentence follows"),
    "semicolon": ("a semicolon in the prose", "end the sentence"),
    "colon": ("a colon inside a sentence", "write the clause out"),
    "connective": ("a sentence that opens with a connective", "let the order of the sentences carry the logic"),
    "stock-phrase": ("a stock phrase", "delete it or state the fact"),
    "hedge": ("a hedge", "narrow the claim and cite the number"),
    "stacked-hedge": ("two hedges in one sentence", "keep one at most"),
    "vague-qualifier": ("a qualifier without its condition", "name the condition, or leave [FACT NEEDED]"),
    "meta-comment": ("a comment on the writing", "state the point itself"),
    "defence": ("a defence against an imagined reader", "give the evidence; a real weakness goes to the limitations"),
    "disclaimer": ("a disclaimer outside the limitations", "state the boundary there as a checkable condition, or delete it"),
    "scope-caveat": ("a scope caveat outside the limitations", "collect boundaries and future work in one place"),
    "excuse": ("an apology or an excuse", "drop it, keep the pointer"),
    "novelty-hedge": ("'to the best of our knowledge' more than once outside the abstract", "keep it once, next to the claim it qualifies"),
    "acronym": ("a self-made acronym with fewer than ten uses, besides the method's own name", "spell it out"),
    "coined-name": ("a coined name", "name the mechanism with existing terms"),
    "bold": ("bold inside running text", "no bold for emphasis"),
    "italic": ("italic emphasis", "keep it for the first definition of a term"),
    "run-in-heading": ("a run-in heading", "merge short paragraphs"),
    "abstract-paragraphs": ("an abstract in several paragraphs", "one paragraph"),
    "even-sentences": ("sentences of nearly equal length", "vary long and short sentences"),
    "sentence-length": ("an average sentence length outside the published range", "join sentences that share a subject, or split the long ones"),
    "triplet": ("a list of three single words", "keep the items that carry information"),
    "intensifier": ("an intensifier", "give the number"),
    "generic-verb": ("a generic verb", "name the action"),
    "abstract-noun": ("an abstract noun", "name the thing"),
    "empty-paragraph": ("a method or results paragraph with nothing concrete", "add a number, an equation, a reference or an example"),
    "summary-sentence": ("a paragraph that closes on a summary sentence", "end on the last fact"),
    "citation-cluster": ("a citation of more than four works at once", "give each work its sentence, or cite the survey"),
    "obscure-word": ("a word the field does not use", "write the plain one"),
    "colloquial-word": ("a colloquial word or a contraction", "use the written form"),
    "so-clause": ("a clause joined by ', so'", "write 'and therefore', or split the sentence"),
    "symbol-for-word": ("an arrow or an operator in place of a word", "write it out"),
    "table-arrow": ("an arrow glyph in a table", "say in the caption which direction is better"),
    "hyphen-chain": ("a chain of three or more hyphenated words", "rewrite it as a phrase"),
    "compound": ("a hyphenated compound", "use fewer modifiers"),
    "prose-proof": ("a long proof without a displayed step", "one step per line"),
    "relation-chain": ("a chain of relations inside a sentence", "set the derivation as a display"),
    "enumeration": ("an enumerated sequence in the prose", "let the order of the sentences carry the structure"),
    "summary-paragraph": ("a summary paragraph outside the conclusions", "delete it"),
    "roadmap": ("a roadmap paragraph outside the introduction", "delete it"),
    "parenthesis": ("a parenthesis", "cut the aside or make it a sentence"),
    "abbreviation": ("i.e., e.g. or etc.", "say 'for example', or name the thing"),
    "list": ("a bullet list", "carry the structure in sentences"),
    "straight-quotes": ("ASCII quotes around Chinese text", "use the curly quotes \u201c \u201d"),
}
DEFENSIVE_NAME = {"vague qualifier": "vague-qualifier", "meta-comment": "meta-comment", "pre-emptive defence": "defence", "disclaimer": "disclaimer",
                  "scope caveat": "scope-caveat", "apology or excuse": "excuse", "novelty hedge": "novelty-hedge"}
# Chinese: per 1,000 characters, from the rules (style-rules.md), not from published papers
ZH_LIMITS = {"connective": 2.0, "hedge": 2.0, "intensifier": 3.0, "generic-verb": 6.0, "abstract-noun": 8.0, "italic": 0.5, "run-in-heading": 1.5,
             "parenthesis": 8.0, "list": 0.5, "enumeration": 0.5, "obscure-word": 0.5, "colloquial-word": 0.5}


def strip_comments(s: str) -> str:
    return re.sub(r"(?<!\\)%.*", "", s)


MARK_MATH, MARK_REF = " \u27e6m\u27e7 ", " \u27e6r\u27e7 "      # what prose_of(marks=True) leaves for inline math and references
# environments that hold no prose; a drawing ends its statements with semicolons
MATH_ENVS = (r"(?:equation|align|alignat|flalign|gather|multline|eqnarray|algorithmic|algorithm|tabular|tabularx|longtable|thebibliography|center|titlepage"
             r"|tikzpicture|axis|lstlisting|verbatim)\*?")
# Macros whose argument is structural text (captions, placeholders, notes), not running prose.
STRUCTURAL_MACROS = {"caption": 1, "figplace": 4, "draftnote": 1, "label": 1, "includegraphics": 1,
                     "input": 1, "bibliography": 1, "texttt": 1, "url": 1,
                     # citations and cross-references: their keys and labels (fig:x, DBLP:conf/...) are not prose
                     "cite": 1, "citep": 1, "citet": 1, "citealp": 1, "citealt": 1, "citeauthor": 1, "citeyear": 1,
                     "citeyearpar": 1, "nocite": 1, "parencite": 1, "textcite": 1, "autocite": 1, "footcite": 1,
                     "ref": 1, "eqref": 1, "autoref": 1, "pageref": 1, "nameref": 1, "subref": 1,
                     "cref": 1, "Cref": 1, "crefrange": 2, "Crefrange": 2}


def strip_macro(t: str, name: str, nargs: int) -> str:
    """Remove \\name{...}{...} with balanced braces, keeping newlines for line numbers."""
    out, i, pat = [], 0, re.compile(r"\\" + name + r"\*?(?:\[[^\]]*\])*\s*\{")      # \citep[see][p.~3]{key}: any number of optional arguments
    while True:
        m = pat.search(t, i)
        if not m:
            out.append(t[i:]); break
        out.append(t[i:m.start()])
        j, removed = m.end() - 1, 0
        while removed < nargs and j < len(t) and t[j] == "{":
            depth, k = 0, j
            while k < len(t):
                depth += t[k] == "{"
                depth -= t[k] == "}"
                k += 1
                if depth == 0:
                    break
            out.append("\n" * t[j:k].count("\n")); j, removed = k, removed + 1
            while j < len(t) and t[j] in " \t":
                j += 1
        out.append(" "); i = j
    return "".join(out)


def prose_of(text: str, marks: bool = False) -> str:
    """Strip everything that legitimately carries semicolons, colons, bold or keywords.

    Multi-line strips keep their newlines so line numbers still match the
    source file (the style-exempt lookup depends on that). With marks=True, inline
    math becomes MARK_MATH and a citation or cross-reference becomes MARK_REF, so a
    check can still see that a sentence points at a number, a formula or a table."""
    keep_lines = lambda m: "\n" * m.group(0).count("\n")
    t = strip_comments(text)
    if "\\begin{document}" in t:                              # single-file sources: drop the preamble
        i = t.index("\\begin{document}")
        t = "\n" * t[:i].count("\n") + t[i:]
    t = re.sub(r"\\(?:re)?newcommand\*?\{[^}]*\}(?:\[\d\])*\{.*?\}\s*$", keep_lines, t, flags=re.M | re.S)
    t = re.sub(r"^.*(?:\\noindent\s*\\textbf\{(?:关键词|Highlights|Keywords)|通讯作者|Corresponding author)[^\n]*$", "", t, flags=re.M)
    t = re.sub(r"^[ \t]*(?:\\textbf\{(?:关键词|Highlights|Keywords|Key words|Index Terms)"
               r"|(?:关键词|Keywords|Key words|Index Terms)[ \t]*[:：])[^\n]*$", "", t, flags=re.M)   # keyword lines without \noindent (Markdown, plain text)
    t = re.sub(r"〔[^〕]*〕|\[FACT NEEDED:[^\]]*\]", " ", t)       # placeholders: template slots, facts the author owes
    t = re.sub(r"\\begin\{(%s)\}.*?\\end\{\1\}" % MATH_ENVS, keep_lines, t, flags=re.S)
    t = re.sub(r"\$\$.*?\$\$", keep_lines, t, flags=re.S)
    t = re.sub(r"\$[^$]*\$", (lambda m: MARK_MATH + "\n" * m.group(0).count("\n")) if marks else " ", t)
    t = re.sub(r"\\\[.*?\\\]", keep_lines, t, flags=re.S)
    if marks:
        t = re.sub(r"\\(?:(?:cite|parencite|textcite|autocite|footcite)[a-zA-Z]*|(?:eq|auto|page|name|sub|c|C)?ref)\*?(?:\[[^\]]*\])*\{[^}]*\}",
                   lambda m: MARK_REF + "\n" * m.group(0).count("\n"), t)
    t = re.sub(r"\\hyperref\[[^\]]*\]", " ", t)              # \hyperref[sec:x]{Section 2}: the label goes, the text stays
    for name, n in STRUCTURAL_MACROS.items():
        t = strip_macro(t, name, n)
    t = re.sub(r"\\item\[[^\]]*\]", r"\\item", t)          # list labels such as \item[\textbf{A1}]
    t = re.sub(r"\\(?:section|subsection|subsubsection|paragraph)\*?\{[^}]*\}", " ", t)
    t = re.sub(r"\\(?:begin|end)\{[^}]*\}", " ", t)
    return t



# ---- word lists: English -------------------------------------------------
CONNECTIVES = ("moreover", "furthermore", "additionally", "in addition", "notably",
               "consequently", "specifically", "overall", "meanwhile", "nevertheless", "thus",
               "note that", "importantly", "interestingly", "crucially", "it is important to note",
               "in particular", "in other words", "that is,", "to this end", "in this way")
BANNED = ("it is worth noting", "plays a crucial role", "plays a pivotal role",
          "delve into", "leverage", "in this section, we will", "aims to")
# Defensive writing (style-rules.md section 3). Disclaimers and scope caveats belong in the limitations section, and
# "to the best of our knowledge" is allowed once. Regular expressions over lower-cased prose.
HEDGES = (r"\bmay\b", r"\bmight\b", r"\bpossibly\b", r"\bperhaps\b", r"\bpotentially\b", r"\bto (?:some|a certain) (?:extent|degree)\b",
          r"\brelatively\b", r"\barguably\b", r"\bsomewhat\b", r"\bpresumably\b", r"\bconceivably\b", r"\bseemingly\b",
          r"\b(?:appears?|seems?) to\b", r"\bwe (?:believe|feel|hope|suspect|speculate|think)\b")
HEDGE_MODALS = r"\b(?:may|might|could)\b"
HEDGE_SOFTENERS = (r"\b(?:possibly|perhaps|potentially|arguably|somewhat|presumably|conceivably|seemingly|to (?:some|a certain) (?:extent|degree)"
                   r"|(?:appears?|seems?) to|we (?:believe|feel|hope|suspect|speculate|think))\b")
NAMED = r"(?!,? (?:where|when|in which|for which|with|whose|that|of|such as|such that|like)\b)"   # "in cases where ..." names its condition
DEFENSIVE = {
    # undecidable qualifier: fine when the sentence also carries a number, a formula, a reference or an example
    "vague qualifier": (r"\b(?:in|for) (?:some|certain|many|most|specific|particular) (?:cases|settings|scenarios|situations|circumstances|instances)\b" + NAMED,
                        r"\bunder (?:some|certain|specific|particular|mild|suitable|appropriate|reasonable) (?:conditions|circumstances|settings|assumptions)\b" + NAMED,
                        r"\bto a (?:large|great|limited) (?:extent|degree)\b", r"\bin (?:some|a certain) (?:sense|respects?|ways)\b"),
    "meta-comment": (r"\bit (?:should|must|has to|needs to) be (?:noted|emphasi[sz]ed|stressed|pointed out|mentioned|clarified|remembered|recalled)\b",
                     r"\bit is (?:worth|important to) (?:emphasi[sz]ing|mentioning|pointing out|stressing|emphasi[sz]e|stress|mention|point out|clarify)\b",
                     r"\bwe (?:would like to|wish to|want to) (?:stress|emphasi[sz]e|point out|note|clarify|highlight|remind)\b",
                     r"\bwe (?:stress|emphasi[sz]e|caution) (?:that|again)\b", r"\bneedless to say\b", r"\bit goes without saying\b",
                     r"\bit bears (?:repeating|emphasi[sz]ing|mentioning)\b"),
    "pre-emptive defence": (r"\b(?:one|some|readers?|reviewers?|critics?|skeptics?) (?:may|might|could|would) (?:argue|object|wonder|question|ask|think|suspect|contend)\b",
                            r"\bit (?:could|can|may|might) be (?:argued|objected|questioned|claimed) that\b",
                            r"\ba (?:skeptical|sceptical|careful|critical) reader\b", r"\badmittedly\b",
                            r"^(?:of course|granted|to be fair|in fairness),", r"\bwhile (?:it is|this is) true that\b"),
    "disclaimer": (r"\bwe (?:do not|don't|did not|cannot|can't|make no|are not) (?:claim|argue|suggest|intend|guarantee|assert|purport|pretend)",
                   r"\b(?:this|that|it|these results?|our results?|the results?|our findings?) (?:does not|do not|doesn't|don't) (?:mean|suggest|say|indicate) that\b",
                   r"\bthis is not to say\b", r"\b(?:is|are) not (?:intended|meant) (?:to|as)\b", r"\bno claim is made\b",
                   r"\bwe (?:acknowledge|admit|concede) that\b"),
    "scope caveat": (r"\b(?:beyond|outside) the scope of (?:this|the present|our|the current) (?:paper|work|study|article|manuscript)\b",
                     r"\b(?:leave|leaves|left|leaving)\b[^.]{0,60}?\b(?:for|to) future (?:work|research|studies|investigation)\b",
                     r"\bfuture (?:work|research|studies) (?:will|could|may|might|should|can)\b", r"\b(?:is|are) (?:left|reserved) for future\b"),
    "apology or excuse": (r"\b(?:due|owing) to (?:the )?(?:space|page|time|length) (?:limitations?|limits?|constraints?|restrictions?)\b",
                          r"\bunfortunately\b", r"\bregrettably\b", r"\bwe apologi[sz]e\b"),
    "novelty hedge": (r"\bto the best of (?:our|the authors'?) knowledge\b", r"\bas far as we (?:know|are aware)\b"),
}
INTENSIFIERS = ("significantly", "substantially", "remarkably", "effectively", "seamlessly",
                "comprehensively", "robustly", "dramatically", "greatly", "highly")
GENERIC_VERBS = ("facilitate", "enable", "ensure", "enhance", "demonstrate", "exhibit", "achieve", "utilize")
ABSTRACT_NOUNS = ("framework", "paradigm", "mechanism", "scheme", "module", "pipeline", "strategy")
NAME_ADJ = ("efficient", "robust", "novel", "smart", "adaptive", "dynamic", "hierarchical", "intelligent")
SUFFIX = r"(?:aware|driven|guided|enhanced|adaptive|based|oriented)"
COMMON_ACRONYMS = {"PPO", "GNN", "GAT", "GCN", "DRL", "RL", "VRP", "TSP", "JSSP", "FJSP", "CVRP", "MDP",
                   "MLP", "CNN", "RNN", "LSTM", "LLM", "GPU", "CPU", "SOTA", "MIP", "MILP", "CP", "GA",
                   "SA", "PSO", "TS", "LKH", "HV", "IGD", "OOD", "API", "CI", "SGD", "KL", "GAE",
                   "AM", "POMO", "OR", "AI", "ML", "DL", "NN", "FIFO", "SPT", "MWKR", "LoRA",
                   # machine learning: models, training, evaluation
                   "NLP", "CV", "ViT", "BERT", "GPT", "VAE", "GAN", "RAG", "VLM", "LM", "PLM", "MLM", "CLM",
                   "SFT", "RLHF", "DPO", "PEFT", "QA", "VQA", "CoT", "ICL", "KD", "EMA", "MoE", "CLIP",
                   "DDPM", "DDIM", "SAE", "NAS", "HPO", "KG", "GP", "BO", "ASR", "TTS", "OCR", "NER", "MT",
                   "NLL", "MSE", "MAE", "RMSE", "AUC", "ROC", "AUROC", "BLEU", "ROUGE", "FID", "IoU", "ECE",
                   "TPR", "FPR", "FLOPs", "SVM", "PCA", "KNN", "ELBO", "MCMC", "MLE", "MAP", "EM", "ERM",
                   "IRM", "DRO", "PAC", "NTK", "ODE", "SDE", "PDE", "IID", "ReLU", "GELU", "DQN", "SAC",
                   "TD", "MCTS", "DDPG", "TRPO", "MARL", "IRL", "BC", "MPC", "CQL", "IQL"}
SUMMARY_TAIL = r"^(this|the proposed|our)\s+(design|approach|mechanism|strategy|scheme|framework|module)\s+(ensures|guarantees|enables|allows|makes)"
# Obscure word -> what the field writes. A word that the published papers of the baseline use is allowed.
OBSCURE = {
    "elucidate": "explain", "delineate": "describe", "epitomize": "typify", "underpin": "support",
    "underpins": "supports", "salient": "main", "myriad": "many", "plethora": "many", "intricate": "complex",
    "nuanced": "(delete or say what differs)", "holistic": "(delete or say what is included)",
    "synergistic": "combined", "synergy": "combined effect", "harness": "use", "harnesses": "uses",
    "bolster": "support", "foster": "encourage", "garner": "gain", "pertinent": "relevant",
    "endeavor": "effort", "ameliorate": "improve", "expedite": "speed up", "necessitate": "require",
    "necessitates": "requires", "encompass": "include", "encompasses": "includes", "albeit": "although",
    "whilst": "while", "hitherto": "so far", "heretofore": "so far", "vis-a-vis": "compared with",
    "vis-\u00e0-vis": "compared with", "in lieu of": "instead of", "paramount": "most important",
    "quintessential": "typical", "multifaceted": "(say which facets)", "meticulously": "carefully",
    "pivotal": "key", "cornerstone": "basis", "landscape": "field", "realm": "field", "tapestry": "(delete)",
    "testament": "evidence", "underscore": "show", "underscores": "shows", "showcase": "show",
    "showcases": "shows", "unravel": "explain", "unveil": "present", "usher": "(delete)",
    "embark": "begin", "pave the way": "enable", "shed light on": "explain", "bridge the gap": "(say what is bridged)",
    "at the forefront": "leading", "cutting-edge": "recent", "groundbreaking": "(delete)",
    "transformative": "(delete)", "commence": "begin", "ascertain": "determine", "exemplify": "show",
    "posit": "propose", "purport": "claim", "substantiate": "support", "corroborate": "confirm",
    "amalgamate": "combine", "juxtapose": "compare", "paradigm shift": "(delete)",
    "an array of": "several", "hinges on": "depends on", "boils down to": "reduces to", "akin to": "similar to",
    "wherein": "where", "whereby": "by which", "thereof": "(rewrite)", "therein": "(rewrite)",
    "hereinafter": "(rewrite)", "aforementioned": "these", "utmost": "(delete)", "intriguing": "(delete)",
    "elegant": "(delete)", "noteworthy": "(delete)", "burgeoning": "growing", "ubiquitous": "common",
    "seminal": "early", "profound": "(delete)", "immense": "large", "vast": "large", "sheer": "(delete)",
}
# The other end of the register: colloquial word or phrase -> the written form. Regular expressions over
# lower-cased prose; a word of the baseline papers is allowed. Domain words that only sound
# informal (crew, shop, people) are not listed: they are terms in scheduling and human-factors papers.
COLLOQUIAL = {
    r"a lot of|lots of|plenty of|tons of": "many / much",
    r"a bit(?! (?:of information|string|vector|mask|flip|rate))": "slightly",          # a bit string is a term
    r"a couple of": "two / a few", r"kinda|sorta": "(delete)", r"pretty much": "largely",
    r"really": "(delete)", r"huge": "large", r"big(?:ger|gest)?(?!-m\b| data\b)": "large", r"tired": "fatigued",   # big-M, big data
    r"get|gets|got|gotten|getting": "obtain / become", r"(?<!internet of )things?": "(name it)", r"stuff": "(name it)",
    r"nowadays": "currently", r"anyway": "(delete)", r"okay": "acceptable", r"nice": "(name the property)",
    r"tough": "difficult", r"cheap(?:er|est)?(?! talk)": "inexpensive / less costly", r"till": "until",
    r"figure(?:s|d)? out|find(?:s)? out|found out": "determine",
    r"come(?:s)? up with|came up with": "devise", r"look(?:s|ed)? (?:at|into)": "examine", r"make(?:s)? sure|made sure": "ensure / verify",
    r"go(?:es)? up|went up": "increase", r"go(?:es)? down|went down": "decrease", r"end(?:s|ed)? up": "result in",
    r"more and more": "increasingly", r"and so on": "(list the items)", r"on top of that": "in addition",
    r"(?:about|around) (?=\d)": "approximately",
}
CONTRACTION = r"\b(?:\w+n't|(?:it|that|there|here|what|let)'s|\w+'(?:re|ve|ll))\b"     # don't, it's, we've: written out in a paper
COLLOQUIAL_OPENERS = ("so,", "so ", "plus,", "plus ")                              # sentence-initial So / Plus
ZH_COLLOQUIAL = ("好多", "一大堆", "搞清", "搞定", "弄清", "差不多", "没法", "说白了", "大白话")
ZH_OBSCURE = ("赋能", "抓手", "底层逻辑", "闭环", "颗粒度", "擘画", "彰显", "凸显", "阐释", "诠释", "赋予",
              "不可或缺", "举足轻重", "行之有效", "有力支撑", "深度融合", "全方位", "多维度", "层层递进",
              "应运而生", "蔚然成风", "纵观", "剖析", "探究")
# Hyphen chains the field writes as fixed phrases, and prefix words the field writes solid
HYPHEN_OK = {"state-of-the-art", "end-to-end", "out-of-distribution", "out-of-the-box", "off-the-shelf",
             "one-to-one", "one-to-many", "many-to-one", "many-to-many", "peer-to-peer", "first-in-first-out",
             "first-come-first-served", "learning-to-rank", "learning-to-optimize", "in-the-loop",
             "nearest-neighbor-based", "hard-to-solve", "editor-in-chief", "proof-of-concept", "rule-of-thumb",
             # algorithms, queues and settings with an established name
             "branch-and-bound", "branch-and-cut", "branch-and-price", "branch-and-price-and-cut", "cut-and-solve", "cut-and-branch", "relax-and-fix",
             "fix-and-optimize", "ruin-and-recreate", "destroy-and-repair", "k-nearest-neighbor", "k-nearest-neighbors", "last-in-first-out",
             "first-come-first-serve", "just-in-time", "make-to-order", "make-to-stock", "assemble-to-order", "engineer-to-order", "pick-up-and-delivery",
             "vehicle-to-grid", "trial-and-error", "large-neighborhood-search", "learning-to-branch", "learning-to-search", "sequence-to-sequence",
             "mixture-of-experts", "chain-of-thought", "bag-of-words", "human-in-the-loop", "text-to-image", "image-to-image", "point-to-point"}
PREFIX_SOLID = {"nonlinear", "nonconvex", "nontrivial", "nonnegative", "nonzero", "nonstationary",
                "nondeterministic", "nonuniform", "nonempty", "preprocessing", "preprocess", "subproblem",
                "subproblems", "subset", "subsequence", "subgraph", "suboptimal", "subspace", "subtask", "subtasks",
                "multiobjective", "multiagent", "multimodal", "multistage", "coevolution", "reoptimization",
                "reoptimize", "recompute", "reuse", "semidefinite", "interdependent", "intraday", "postprocessing"}
CAMEL_OK = {"PyTorch", "TensorFlow", "GitHub", "OpenAI", "DeepMind", "LaTeX", "BibTeX", "JavaScript",
            "MATLAB", "LightGBM", "XGBoost", "AdamW", "ResNet", "BatchNorm", "LayerNorm", "OpenReview",
            "ArXiv", "YouTube", "MinMax", "OpenMP", "MuJoCo", "GraphSAGE", "PageRank", "WordNet", "ImageNet",
            "HuggingFace", "LangChain", "NumPy", "SciPy", "TensorBoard", "GloVe", "MoCo", "AlphaFold", "AlphaGo",
            "AlphaZero", "HumanEval", "MobileNet", "EfficientNet", "DenseNet", "AlexNet", "SentencePiece",
            "WordPiece", "ControlNet", "DreamBooth", "PointNet", "DeepWalk", "CodeLlama",
            # hardware, office and simulation products named in experimental setups
            "GeForce", "PowerPoint", "LibreOffice", "GitLab", "CatBoost", "AnyLogic", "FlexSim"}
# Scaffolding openers
SUMMARY_OPENERS = ("in summary", "to summarize", "to sum up", "in conclusion", "taken together",
                   "in this section, we have", "we have shown that", "overall, this section", "all in all")
ROADMAP_OPENERS = ("the remainder of this", "the rest of this", "this section is organized", "this paper is organized",
                   "the remainder of the paper", "the rest of the paper")
ZH_SUMMARY_OPENERS = ("综上", "总之", "总而言之", "总的来说", "本节总结")
ZH_ROADMAP_OPENERS = ("本文其余部分", "本节其余部分", "本文的组织", "本文结构安排", "下文安排")

# ---- word lists: Chinese -------------------------------------------------
# "值得注意的是" and "综上所述" are stock phrases, so they do not also count as connectives
ZH_CONNECTIVES = ("此外", "而且", "另外", "首先", "其次", "最后", "总之", "与此同时")
ZH_BANNED = ("值得注意的是", "综上所述", "旨在", "本文所提出的")
ZH_HEDGES = (r"在?一定程度上", r"某种(?:程度|意义)上", r"或许", r"也许", r"大概(?!率)", r"似乎", r"或多或少",
             r"(?<![尽不])(?<!所有)(?<!一切)(?<!各种)(?<!任何)(?<!全部)(?<!每个)(?<!每种)可能(?![性解值])",   # 尽可能、不可能、所有可能的解 are not hedges
             r"(?:我们|笔者)(?:相信|猜测|推测)")
ZH_DEFENSIVE = {
    "vague qualifier": (r"在?(?:某些|一些|部分|特定|大多数|多数|很多|许多|一定)(?:情况|情形|场景|条件|场合)(?:下|中)",
                        r"在?(?:适当|合适|温和|合理)的?(?:条件|假设)(?:下|中)"),
    "meta-comment": (r"需要(?:指出|说明|强调|注意)的是", r"(?:必须|应当|应该|有必要)(?:指出|强调|说明)", r"值得(?:一提|强调|指出|说明)的是",
                     r"不言而喻", r"毋庸(?:赘言|讳言)"),
    "pre-emptive defence": (r"诚然", r"不可否认", r"固然", r"(?:有人|读者|审稿人|批评者)(?:可能|或许|也许)?会(?:认为|质疑|问|怀疑|担心|指出)",
                            r"(?:可能|或许|也许)有人会", r"^当然[，,]", r"(?<=[，；])当然[，,]"),
    "disclaimer": (r"(?:本文|我们|笔者|本研究)并?(?:不|没有|无意)(?:声称|主张|宣称|保证|试图|意在|打算)",
                   r"(?:这|此|上述结果|该结果|这一结果)并?不(?:意味着|代表|表示|是说)", r"并不是说", r"并非(?:要|意在|声称)",
                   r"(?:我们|本文|笔者)(?:也)?(?:承认|坦承)"),
    "scope caveat": (r"超出(?:了)?本(?:文|研究)(?:的)?(?:研究|讨论)?范围", r"不在本(?:文|研究)(?:的)?(?:研究|讨论)?范围", r"留待(?:今后|未来|后续|以后|将来)",
                     r"有待(?:今后|未来|后续|进一步)(?:的)?(?:研究|工作|探索)", r"(?:未来|今后|后续)(?:的)?工作(?:中)?(?:将|可以|会|可|拟)"),
    "apology or excuse": (r"(?:限于|受限于|囿于)(?:篇幅|精力)", r"(?:限于|受限于|囿于|由于|鉴于)时间(?:所限|有限|关系)",
                          r"(?:由于|鉴于)(?:篇幅|精力)(?:所限|有限|限制|关系)", r"遗憾的是", r"不幸的是"),
    "novelty hedge": (r"据(?:我们|笔者|作者)所知", r"就(?:我们|笔者)所知"),
}
# where disclaimers and scope caveats belong: a section, subsection or \paragraph{} run-in heading with such a title
# (or a file named that way); the abstract is where a novelty hedge may repeat the one in the body
LIMIT_TITLE = re.compile(r"limit|conclu|discuss|future|threat|outlook|scope|局限|不足|结论|讨论|展望|未来|研究边界|适用范围", re.I)
ABSTRACT_TITLE = re.compile(r"abstract|摘\s*要", re.I)
# what makes a qualifier decidable: a number, inline math, a citation or cross-reference, an appendix, an example
ANCHOR = re.compile("\\d|\u27e6[mr]\u27e7|\\bappendix\\b|\\btable [ivxl]+\\b|\\be\\.g\\.|\\bfor example\\b|\\bsuch as\\b|附录|例如|比如", re.I)
ZH_INTENSIFIERS = ("显著地", "有效地", "极大地", "大幅", "充分地", "全面地")
ZH_GENERIC_VERBS = ("实现了", "有助于", "促进了", "提升了")
ZH_ABSTRACT_NOUNS = ("框架", "范式", "策略", "模块", "体系")
ZH_SUMMARY_TAIL = r"^(这一|该|上述)(设计|机制|做法|策略)(保证|确保|使得)"




def plain_to_texish(text: str) -> str:
    """Markdown / plain text -> the subset of LaTeX the checks understand. The line count is kept.

    Not prose, dropped: fenced code, YAML front matter, HTML comments, thematic breaks, and
    block quotes (quoted material: other people's words, reviewer comments, status lines).
    Mapped: headings -> \\section{} / \\subsection{} (the section level is the shallowest
    heading level used at least twice; a single title above it is dropped), pipe tables ->
    a tabular block (cells are not prose; arrow glyphs in them are still reported),
    inline code -> \\texttt{}, [text](url) -> text, **bold** -> \\textbf{}, *italic* -> \\emph{}.
    A literal % is escaped so that it does not start a LaTeX comment; a line carrying
    <!-- style-exempt --> ends up with a trailing "% style-exempt"."""
    keep_lines = lambda m: "\n" * m.group(0).count("\n")
    t = re.sub(r"`{3}.*?`{3}", keep_lines, text, flags=re.S)        # fenced code (written without literal triple backticks so the file embeds in Markdown)
    t = re.sub(r"\A---[ \t]*\n.*?\n(?:---|\.\.\.)[ \t]*(?=\n|\Z)", keep_lines, t, count=1, flags=re.S)   # YAML front matter
    t = re.sub(r"<!--.*?-->", lambda m: ("\x00" if "style-exempt" in m.group(0) else "") + keep_lines(m), t, flags=re.S)
    t = re.sub(r"`([^`\n]+)`", lambda m: "\\texttt{" + re.sub(r"[{}$%\\]", " ", m.group(1)) + "}", t)   # inline code
    t = re.sub(r"(?<!\\)%(?!\s*style-exempt)", r"\\%", t)
    levels = [len(m.group(1)) for m in re.finditer(r"^(#{1,6})[ \t]+\S", t, flags=re.M)]
    sec = min((n for n in set(levels) if levels.count(n) >= 2), default=min(levels, default=1))
    lines = t.split("\n")
    is_row = [bool(re.match(r"\s*\|.*\|\s*$", ln)) for ln in lines]
    for i, ln in enumerate(lines):
        exempt = "\x00" in ln
        ln = ln.replace("\x00", "")
        h = re.match(r"(#{1,6})[ \t]+(.*?)[ \t]*#*[ \t]*$", ln)
        if h:
            title, lvl = re.sub(r"\\texttt|[`*{}\\$%]", "", h.group(2)).strip(), len(h.group(1))
            ln = "" if lvl < sec else ("\\section{%s}" if lvl == sec else "\\subsection{%s}") % title
        elif re.match(r"\s*>", ln) or re.match(r"\s*([-*_=])(?:[ \t]*\1){2,}[ \t]*$", ln):
            ln = ""                                                 # block quote, thematic break, setext underline
        elif is_row[i]:
            if i == 0 or not is_row[i - 1]:
                ln = "\\begin{tabular}{l} " + ln
            if i + 1 == len(lines) or not is_row[i + 1]:
                ln = ln + " \\end{tabular}"
        lines[i] = ln + (" % style-exempt" if exempt else "")
    t = "\n".join(lines)
    t = re.sub(r"!\[[^\]\n]*\]\([^)\n]*\)", " ", t)                  # images
    t = re.sub(r"\[([^\]\n]+)\]\([^)\s]*\)", r"\1", t)              # links keep their text
    t = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", t)
    t = re.sub(r"(?<![*\w])\*(?!\*)([^*\n]+?)\*(?![*\w])", r"\\emph{\1}", t)
    return t


# ---- one source text ---------------------------------------------------------------------------------------------------
class Text:
    """A file, the prose in it, and what the checks found there."""

    def __init__(self, path: Path, zh: bool):
        self.path, self.name, self.zh = path, path.name, zh
        t = path.read_text(encoding="utf-8")
        self.raw = plain_to_texish(t) if path.suffix.lower() in {".md", ".txt"} else t
        self.lines = self.raw.splitlines()
        self.stripped = strip_comments(self.raw)
        self.prose, self.marked = prose_of(self.raw), prose_of(self.raw, marks=True)
        self.low = self.prose.lower()
        self.units = len(re.findall(r"[\u4e00-\u9fff]" if zh else r"[A-Za-z]{2,}", self.prose))
        self.sentences = self.spans(self.prose)

    def spans(self, text: str) -> list[tuple[int, int, str]]:
        """(first line, last line, sentence) for every sentence of a text, line numbers 1-based."""
        out, start = [], 0
        for m in list(re.finditer(r"(?<=[。！？])" if self.zh else r"(?<=[.!?])\s+", text)) + [None]:
            end = m.start() if m else len(text)
            seg = text[start:end]
            lead = len(seg) - len(seg.lstrip())
            if len(re.findall(r"\w", seg)) >= (6 if self.zh else 3):
                a = text.count("\n", 0, start + lead) + 1
                out.append((a, a + seg.strip().count("\n"), " ".join(seg.split())))
            start = m.end() if m else len(text)
        return out

    def exempt(self, first: int, last: int | None = None) -> bool:
        return any("style-exempt" in ln for ln in self.lines[first - 1:(last or first)])

    def find(self, pattern: str, text: str | None = None):
        """(line, matched words) of a pattern in the lower-cased prose; a blank of the pattern matches a line break too."""
        text = self.low if text is None else text
        parts = re.split(r"(\(\?<[!=][^()]*\))", pattern)                            # a look-behind has a fixed width: its blanks stay
        for m in re.finditer("".join(x if x.startswith("(?<") else x.replace(" ", r"\s+") for x in parts), text):
            yield text.count("\n", 0, m.start()) + 1, " ".join(m.group(0).split())

    def under(self, title: re.Pattern, env: str | None = None) -> set[int]:
        """Line numbers under a heading whose title matches (a section runs to the next heading at its level or above, a run-in
        heading to the next blank line) and, with `env`, inside that environment."""
        out, active, depth = set(), {}, 0
        for i, ln in enumerate(self.stripped.split("\n"), 1):
            m = re.search(r"\\(section|subsection|subsubsection|paragraph)\*?\{([^}]*)\}", ln)
            if m:
                k = ("section", "subsection", "subsubsection", "paragraph").index(m.group(1))
                active = {lv: hit for lv, hit in active.items() if lv < k}
                active[k] = bool(title.search(m.group(2)))
            elif not ln.strip():
                active.pop(3, None)
            depth += ln.count("\\begin{%s}" % env) if env else 0
            if depth or any(active.values()):
                out.add(i)
            depth = max(0, depth - ln.count("\\end{%s}" % env)) if env else 0
        return out


class Report:
    """hits: check name -> [(place, detail)]; note: for the reader to judge. fail, look and range are filled in by judge()."""

    def __init__(self):
        self.hits: dict[str, list] = {name: [] for name in CHECKS}
        self.note, self.fail, self.look, self.range = [], [], [], []
        self.units, self.lengths, self.outline = 0, [], []

    def add(self, name: str, t: Text | None, line: int | None, detail: str = "", last: int | None = None) -> None:
        if t is not None and line is not None and t.exempt(line, last):
            return
        self.hits[name].append((f"{t.name}:{line}" if t is not None and line else t.name if t is not None else "", detail))


# ---- the checks: each one adds what it finds -----------------------------------------------------------------------------
def punctuation(t: Text, r: Report) -> None:
    semi, colon = ("；", "：") if t.zh else (";", ":")
    # number ranges such as 20--50 are no dash, and neither is a range of references, Eqs.~\eqref{a}--\eqref{b}
    ref = r"\\(?:eq|auto|page|name|sub|c|C)?ref\*?\{[^}]*\}"
    ranged = prose_of(re.sub("(" + ref + r")([\s~]*--[\s~]*)(?=" + ref + ")", lambda m: m.group(1) + m.group(2).replace("--", "  "), t.raw))
    for i, line in enumerate(t.prose.splitlines(), 1):
        for _ in range(line.count(semi)):
            r.add("semicolon", t, i)
        body = line.rstrip().rstrip("\\").rstrip()                                  # a colon that ends the line introduces a display, a list or an algorithm
        if colon in body[:-1] and not re.search(r"https?:|\d:\d", line):
            r.add("colon", t, i)
    for i, line in enumerate(ranged.splitlines(), 1):
        if ("—" in line) if t.zh else (re.search(r"---|—|\s--\s|\s–\s", line)):
            r.add("dash", t, i, " ".join(line.split())[:70])


def words(t: Text, r: Report, known: set) -> None:
    """Connectives, stock phrases, density words and the register, both ways."""
    for a, b, s in t.sentences:
        if s.lower().startswith(ZH_CONNECTIVES if t.zh else CONNECTIVES):
            r.add("connective", t, a, s[:36], b)
    for phrase in ZH_BANNED if t.zh else BANNED:
        for i, _ in t.find(re.escape(phrase).replace(r"\ ", " ")):
            r.add("stock-phrase", t, i, phrase)
    for name, listed, form in (("intensifier", ZH_INTENSIFIERS if t.zh else INTENSIFIERS, r"\b%s\b"), ("generic-verb", ZH_GENERIC_VERBS if t.zh else GENERIC_VERBS, r"\b%s[sd]?\b"),
                               ("abstract-noun", ZH_ABSTRACT_NOUNS if t.zh else ABSTRACT_NOUNS, r"\b%ss?\b")):
        for w in listed:
            for i, _ in t.find(w if t.zh else form % w):
                r.add(name, t, i, w)
    if t.zh:
        plain = {w: "" for w in ZH_OBSCURE}
        loose = {re.escape(w): "" for w in ZH_COLLOQUIAL}
    else:
        plain, loose = OBSCURE, {**COLLOQUIAL, CONTRACTION: "write it out"}
    for w, better in plain.items():
        if w not in known:
            for i, _ in t.find(re.escape(w) if t.zh else r"(?<![A-Za-z])%s(?![A-Za-z])" % re.escape(w).replace(r"\ ", " ")):
                r.add("obscure-word", t, i, w + (f" -> {better}" if better else ""))
    for pat, better in loose.items():
        for i, w in t.find(pat if t.zh or pat == CONTRACTION else r"(?<![A-Za-z-])(?:%s)(?![A-Za-z])" % pat):
            if w not in known:
                r.add("colloquial-word", t, i, w + (f" -> {better}" if better else ""))
    if not t.zh:
        for a, b, s in t.sentences:
            if s.lower().startswith(COLLOQUIAL_OPENERS) and not s.lower().startswith("so far"):
                r.add("colloquial-word", t, a, f"{s.split()[0]} (sentence-initial) -> therefore / in addition", b)
        for i, _ in t.find(r", so (?!that\b|far\b|as\b|called\b)"):
            r.add("so-clause", t, i)


def defensive(t: Text, r: Report, genre: str) -> None:
    """Hedges, and the six kinds of defensive writing (style-rules.md section 3)."""
    flat = t.marked.lower()
    for i, w in t.find("|".join(ZH_HEDGES if t.zh else HEDGES), flat):
        r.add("hedge", t, i, w)
    everywhere, stem = set(range(1, t.marked.count("\n") + 2)), Path(t.name).stem
    limits = everywhere if LIMIT_TITLE.search(stem) else t.under(LIMIT_TITLE)
    abstract = everywhere if ABSTRACT_TITLE.search(stem) else t.under(ABSTRACT_TITLE, "abstract")
    sectioned, letter = re.search(r"\\section\*?\{", t.stripped), genre in ("rebuttal", "letter")
    for a, b, s in t.spans(t.marked):
        plain = " ".join(s.replace(MARK_MATH.strip(), " ").replace(MARK_REF.strip(), " ").split()).lower()
        shown = " ".join(s.replace(MARK_MATH.strip(), "$..$").replace(MARK_REF.strip(), "[..]").split())
        if (len(re.findall("|".join(ZH_HEDGES), plain)) >= 2) if t.zh else (
                re.search(HEDGE_MODALS, plain) and re.search(HEDGE_SOFTENERS, plain) or len(re.findall(HEDGE_SOFTENERS, plain)) >= 2):
            r.add("stacked-hedge", t, a, shown[:40 if t.zh else 60], b)
        for kind, patterns in (ZH_DEFENSIVE if t.zh else DEFENSIVE).items():
            hit = next((m for m in (re.search(p, plain) for p in patterns) if m), None)
            if not hit:
                continue
            name, phrase = DEFENSIVE_NAME[kind], hit.group(0).strip(" ,，")
            if name == "novelty-hedge":
                if a not in abstract and genre == "paper":
                    r.add(name, t, a, phrase, b)
            elif name == "vague-qualifier":
                if not ANCHOR.search(s):
                    r.add(name, t, a, phrase, b)
            elif name in ("disclaimer", "scope-caveat"):
                if letter:                                                          # a response letter discusses scope with the reviewer
                    continue
                if a in limits:
                    r.note.append(f"{t.name}:{a} {name} '{phrase}' inside the limitations -- fine when it names a checkable condition")
                elif sectioned:
                    r.add(name, t, a, phrase, b)
                else:
                    r.note.append(f"{t.name}:{a} {name} '{phrase}' (no headings in this file: it goes to the limitations section)")
            elif letter:
                r.note.append(f"{t.name}:{a} {name} '{phrase}' -- a {genre} may keep it as courtesy or concession, once per answer")
            else:
                r.add(name, t, a, phrase, b)


def emphasis(t: Text, r: Report) -> None:
    legend = re.compile(r"\s*(?:\\(?:noindent|medskip|par|item)\b\s*)*\\textbf\{\s*(?:Extended Data|Supplementary|Fig|Table|Figure|图|表)")     # a legend's label is bold by convention
    for i, line in enumerate(t.prose.splitlines(), 1):
        if "\\textbf{" in line and not legend.match(line):
            r.add("bold", t, i)
        for _ in re.findall(r"\\(?:emph|textit)\{", line):
            r.add("italic", t, i)
    for i, line in enumerate(t.stripped.splitlines(), 1):
        for _ in re.findall(r"\\paragraph\*?\{", line):
            r.add("run-in-heading", t, i)
        if t.zh and re.match(r"\s*\\textbf\{[^}]{1,12}。\}", line):
            r.add("run-in-heading", t, i, "bold: use \\paragraph{}")


def paragraphs(t: Text, r: Report) -> None:
    """Concrete content and closing sentences of method and results paragraphs, summaries, roadmaps, citation clusters, the outline."""
    core_title = re.compile(r"方法|实验|问题|模型|method|experiment|result|problem", re.I)
    text = t.stripped
    offset = text.index("\\begin{document}") if "\\begin{document}" in text else 0
    title, at = "", offset
    core = not t.zh and any(k in t.name.lower() for k in ("method", "experiment", "result", "problem"))
    for chunk in re.split(r"(\\section\*?\{[^}]*\})", text[offset:]):
        if chunk.startswith("\\section"):
            title, core = chunk.lower(), bool(core_title.search(chunk))
            at += len(chunk)
            continue
        named = lambda *keys: any(k in title or k in t.name.lower() for k in keys)
        start = at
        for gap in list(re.finditer(r"\n\s*\n", chunk)) + [None]:
            end = at + gap.start() if gap else at + len(chunk)
            p = text[start:end]
            line = text.count("\n", 0, start + len(p) - len(p.lstrip())) + 1
            start = at + gap.end() if gap else end
            body = prose_of(p)
            head = body.strip()[:60].lower()
            if head.startswith(ZH_SUMMARY_OPENERS if t.zh else SUMMARY_OPENERS) and not named("conclu", "discussion", "结论", "总结", "讨论"):
                r.add("summary-paragraph", t, line, body.strip()[:50])
            if head.startswith(ZH_ROADMAP_OPENERS if t.zh else ROADMAP_OPENERS) and not named("intro", "引言", "绪论"):
                r.add("roadmap", t, line, body.strip()[:50])
            if len(re.findall(r"[\u4e00-\u9fff]" if t.zh else r"[A-Za-z]{3,}", body)) < (60 if t.zh else 30) or "〔填写" in p or "\\draftnote" in p:
                continue
            inside = [s for _, _, s in t.spans(body)]
            if inside:
                r.outline.append(f"- ({t.name}) {inside[0][:120]}")
            if core:
                if not (re.search(r"\d", p) or re.search(r"\\(?:eq)?ref\{|\\cite|\$[^$]+\$", p) or re.search(r"例如|譬如|比如|for example|e\.g\.", p)):
                    r.add("empty-paragraph", t, line, " ".join(body.split())[:50])
                if inside and re.match(ZH_SUMMARY_TAIL if t.zh else SUMMARY_TAIL, inside[-1], re.I):
                    r.add("summary-sentence", t, line, inside[-1][:60])
        at += len(chunk)
    for m in re.finditer(r"\\cite[a-z]*\*?(?:\[[^\]]*\])*\{([^}]+)\}", text):
        n = len([k for k in m.group(1).split(",") if k.strip()])
        if n > 4:
            r.add("citation-cluster", t, text.count("\n", 0, m.start()) + 1, f"{n} works")


def symbols(t: Text, r: Report, known: set) -> None:
    """Glyphs in place of words, hyphens, Chinese punctuation."""
    blank = lambda m: "\n" * m.group(0).count("\n")                                 # line numbers must match the source
    body = re.sub(r"\\begin\{(%s)\}.*?\\end\{\1\}" % MATH_ENVS, blank, t.stripped, flags=re.S)
    body = re.sub(r"\$\$.*?\$\$|\\\[.*?\\\]", blank, body, flags=re.S)
    for macro, n in STRUCTURAL_MACROS.items():
        body = strip_macro(body, macro, n)
    for i, line in enumerate(body.splitlines(), 1):
        if re.search(r"[→⇒↑↓⇐⇔]", line) or re.search(r"\$\s*\\(?:to|rightarrow|Rightarrow|longrightarrow|uparrow|downarrow|nearrow|searrow)\s*\$", line):
            r.add("symbol-for-word", t, i, "arrow: 'leads to', 'higher is better'")
        if (re.search(r"[×÷≈≤≥]", line) or re.search(r"(?<![\w$])[+\u2212]\d+(?:\.\d+)?\s*(?:\\?%|pp\b|points?\b)", line)
                or re.search(r"\b\d+(?:\.\d+)?\s*[×x]\s*(?:faster|slower|fewer|more|larger|smaller|speed)", line) or re.search(r"\$\s*\d+(?:\.\d+)?\s*\\times\s*\$", line)
                or "±" in line and not re.search(r"\d\s*±\s*\d", line) or re.search(r"(?<![\w.}\])])~\s*\d", line)):
            r.add("symbol-for-word", t, i, "operator: 'three times faster', 'an increase of 2.1 points', 'about 40'")
    for m in re.finditer(r"\\begin\{(tabular\*?|tabularx|longtable)\}(.*?)\\end\{\1\}", t.stripped, re.S):
        if re.search(r"[→⇒↑↓]|\\(?:uparrow|downarrow|nearrow|searrow|rightarrow)\b", m.group(2)):
            r.add("table-arrow", t, t.stripped.count("\n", 0, m.start()) + 1)
    if t.zh:
        for i, line in enumerate(t.prose.splitlines(), 1):
            if re.search(r'(?<!\\)"[^"\n]*[\u4e00-\u9fff][^"\n]*(?<!\\)"', line):
                r.add("straight-quotes", t, i)
            half = re.search(r"(?<=[\u4e00-\u9fff])[ \t]*[,;:]|[,;:][ \t]*(?=[\u4e00-\u9fff])", line)
            if half and not t.exempt(i):
                r.note.append(f"{t.name}:{i} half-width '{half.group(0).strip()}' next to a Chinese character -- use the full-width mark")
        return
    for i, w in t.find(r"\b[a-z]+(?:-[a-z]+){2,}\b"):
        if w not in HYPHEN_OK and w not in known:
            r.add("hyphen-chain", t, i, w)
    for i, w in t.find(r"\b[a-z]+-[a-z]+\b"):
        r.add("compound", t, i, w)
    for i, w in t.find(r"\b(?:non|pre|re|sub|multi|co|semi|anti|inter|intra|post|over|under)-[a-z]{3,}\b"):
        solid = w.replace("-", "")
        if solid in PREFIX_SOLID and w not in known and not t.exempt(i):
            r.note.append(f"{t.name}:{i} '{w}' -- the field writes '{solid}'")
    for i, line in enumerate(t.prose.splitlines(), 1):
        for _ in re.findall(r"\((?!\s*\d{4}\))", line):
            r.add("parenthesis", t, i)
        for w in re.findall(r"\b(?:i\.e\.|e\.g\.|etc\.)", line.lower()):
            r.add("abbreviation", t, i, w)


def derivations(t: Text, r: Report, display_style: str) -> None:
    """Proofs, relation chains and, in the cited style, the numbered displays."""
    rel = r"=|\\le\b|\\leq\b|\\ge\b|\\geq\b|\\neq\b|\\equiv\b|\\subseteq\b|\\subset\b|(?<![<>\\])<(?![<])|(?<![<>\\])>(?![>])"
    display = r"\\begin\{(?:align|equation|gather|multline|eqnarray|alignat|flalign)\*?\}|\\\["
    s = t.stripped
    row = lambda pos: s.count("\n", 0, pos) + 1
    proofs = [(m.start(), m.end()) for m in re.finditer(r"\\begin\{proof\}.*?\\end\{proof\}", s, re.S)]
    for a, b in proofs:
        body = s[a:b]
        n = len(re.findall(r"[\u4e00-\u9fff]" if t.zh else r"[A-Za-z]{2,}", prose_of(body)))
        if n > 120 and not re.search(display, body):
            r.add("prose-proof", t, row(a), f"{n} words, no displayed step")
    flat = re.sub(r"\\begin\{(%s)\}.*?\\end\{\1\}" % MATH_ENVS, lambda m: re.sub(r"[^\n]", " ", m.group(0)), s, flags=re.S)
    for m in re.finditer(r"\$([^$]+)\$", flat):
        chain = len(re.findall(rel, m.group(1)))
        if chain >= (2 if any(a <= m.start() < b for a, b in proofs) else 3):
            r.add("relation-chain", t, row(m.start()), f"{chain} relations in ${' '.join(m.group(1).split())[:40]}$")
    if display_style != "cited":
        return
    numbered = r"\\begin\{(equation|align|alignat|flalign|gather|multline|eqnarray)\}(.*?)\\end\{\1\}"
    cite = r"\\(?:eq|auto|c|C)?ref\*?\{([^}]*)\}"
    for m in re.finditer(numbered, s, re.S):
        line = row(m.start())
        blk = re.sub(r"\\begin\{(cases|aligned|split|array|[pbvBV]?matrix)\}.*?\\end\{\1\}", "X", m.group(2), flags=re.S)
        labels = set(re.findall(r"\\label\{([^}]*)\}", blk))
        rows = [re.sub(r"\\(?:label\{[^}]*\}|nonumber\b|notag\b)|\s", "", x) for x in re.split(r"\\\\", blk)]
        bad = next((x[-1] for x in rows if x and x[-1] in ",.;"), None)
        if bad:
            r.add("display-form", t, line, f"a row ends with '{bad}': no punctuation after a numbered equation")
        before = s[: m.start()].rstrip()
        para = before[before.rfind("\n\n") + 1:] if "\n\n" in before else before
        lead = re.split(r"(?<=[.!?])\s+", para.strip())[-1] if para.strip() else ""
        cited = {k.strip() for g in re.findall(cite, lead) for k in g.split(",")}
        if labels and (not before.endswith(".") or not (cited & labels)):
            r.add("display-form", t, line, f"no complete sentence before it cites it: '... is given by Eq.~\\eqref{{{sorted(labels)[0]}}}.'")
        after = re.match(r"[ \t]*\n?[ \t]*(?:\\noindent\s*)?([a-z]+)", s[m.end():])
        if after:
            r.add("display-form", t, line, f"the text after it goes on with '{after.group(1)} ...': start a new sentence")


def scaffolding(t: Text, r: Report) -> None:
    for pat, mode in ((r"（一）.*?（二）", 0), (r"（1）.*?（2）.*?（3）", 0), (r"首先.{0,200}?其次", 0)) if t.zh else (
            (r"\(i\).*?\(ii\).*?\(iii\)", 1), (r"\(1\).{1,300}?\(2\).{1,300}?\(3\)", 1), (r"\b(?:first|firstly),.{1,400}?\b(?:second|secondly),", 1)):
        text = t.low if mode else t.prose
        for m in re.finditer(pat, text, re.S):
            r.add("enumeration", t, text.count("\n", 0, m.start()) + 1)
    for m in re.finditer(r"\\begin\{(?:itemize|enumerate)\}", t.stripped):
        r.add("list", t, t.stripped.count("\n", 0, m.start()) + 1)
    if not t.zh:
        for i, w in t.find(r"\b[a-z]+, [a-z]+,? and [a-z]+\b"):
            r.add("triplet", t, i, w)


def naming(texts: list, r: Report, method_name: str | None) -> None:
    """Acronyms and coined names over the whole text: a name counts once, wherever it stands."""
    whole = "\n".join(t.stripped for t in texts)
    zh = texts[0].zh
    seen = {a: len(re.findall(r"(?<![A-Za-z])%s(?![A-Za-z])" % re.escape(a), whole)) - 1
            for a in dict.fromkeys(re.findall(r"[（(]([A-Z][A-Za-z]{1,5})[)）]", whole))
            if (a.upper() == a or a in COMMON_ACRONYMS) and not re.fullmatch(r"[IVX]+", a)}                                  # (II) is a number
    if seen:
        r.note.append("acronyms: " + ", ".join(f"{a} ({n} uses)" for a, n in sorted(seen.items())))
    own = sorted((a for a in seen if a not in COMMON_ACRONYMS), key=lambda a: -seen[a])
    for a in own[1:]:                                                               # the most used one is taken as the method's own name
        if seen[a] < 10:
            r.add("acronym", None, None, f"{a} ({seen[a]} uses)")
    if zh:
        for m in sorted(set(re.findall(r"[\u4e00-\u9fff]{2,6}(?:感知|驱动|增强|自适应)[\u4e00-\u9fff]{0,4}(?:机制|模块|框架|策略|网络)", whole))):
            r.add("coined-name", None, None, m)
        return
    for m in sorted(set(re.findall(r"(?<![.!?]\s)(?<!\n)\b((?:[A-Z][a-z]+[- ]){2,}[A-Z][a-z]+)\b", whole))):
        if any(w.lower() in NAME_ADJ for w in re.split(r"[- ]", m)):
            r.add("coined-name", None, None, f"'{m}' praises itself")
    for m in sorted(set(re.findall(r"\b\w+-%s-\w+-%s\b|\b\w+-%s\s+\w+-%s\b" % (SUFFIX, SUFFIX, SUFFIX, SUFFIX), whole))):
        r.add("coined-name", None, None, f"'{m}' stacks modifiers")
    camel = sorted({c for t in texts for c in re.findall(r"(?<![\\\w])[A-Z][a-z]+(?:[A-Z][a-z]+)+\b", t.prose) if c not in CAMEL_OK and c != method_name})
    for c in camel if method_name else camel[1:]:
        r.add("coined-name", None, None, f"'{c}' in CamelCase: only the method's own name is one")
    if camel and not method_name:
        r.note.append(f"CamelCase name '{camel[0]}' taken as the method's name; pass --method-name to confirm")


def abstract_of(texts: list) -> str | None:
    whole = "\n".join(t.stripped for t in texts)
    if texts[0].zh:                                                                 # \section*{摘要} in LaTeX, a heading in Markdown
        m = re.search(r"\\section\*?\{\s*(?:中文)?摘\s*要\s*\}(.*?)(?=\\vspace|(?:\\noindent\s*)?\\textbf\{关键词|^\s*关键词\s*[:：]|\\section|\Z)", whole, re.S | re.M)
    else:
        m = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", whole, re.S) or re.search(
            r"\\section\*?\{\s*abstract\s*\}(.*?)(?=(?:\\noindent\s*)?\\textbf\{(?:keywords|key words|index terms)|^\s*(?:keywords|index terms)\s*[:：]|\\section|\Z)",
            whole, re.S | re.M | re.I)
    return m.group(1) if m else None


# ---- against the published range -----------------------------------------------------------------------------------------
def load_baseline(given, zh: bool) -> dict:
    """The range to compare with: a file, or a name in baselines/. {} for Chinese text: the limits are built in."""
    if zh:
        return {}
    for path in ([Path(given), HERE / "baselines" / f"{given}.json"] if given else [HERE / "style_baseline.json", HERE / "baselines" / "general.json"]):
        if path.is_file():
            base = json.loads(path.read_text(encoding="utf-8"))
            if "p90" not in base:
                sys.exit(f"[FAIL] {path} was written by an older version: run style_baseline.py again")
            return base
    if given:
        sys.exit(f"[FAIL] no baseline {given!r}: a file of style_baseline.py, or one of {', '.join(sorted(p.stem for p in (HERE / 'baselines').glob('*.json')))}")
    return {}


def judge(r: Report, base: dict, zh: bool, blocking: set) -> Report:
    p90, median, unit = base.get("p90", {}), base.get("median", {}), "characters" if zh else "words"
    who = f"{base['papers']} published papers" if base else ""
    k = max(r.units, 1) / 1000
    over = []
    for name, (what, do) in CHECKS.items():
        hits = r.hits[name]
        if name in ("even-sentences", "sentence-length"):                           # two measures of the text, not counts
            if len(r.lengths) >= (8 if name == "even-sentences" else 30):
                mean = statistics.mean(r.lengths)
                if name == "even-sentences":
                    cv, low = statistics.pstdev(r.lengths) / max(mean, 1), base.get("sentence_cv", {}).get("p10", 0.35)
                    if cv < low:
                        over.append((low / max(cv, 0.01), f"{name}: the variation of the sentence length is {cv:.2f}; {'nine in ten of ' + who + ' have' if who else 'the limit is'} "
                                                          f"{low:.2f} or more -- {do}", []))
                    r.note.append(f"sentences of {mean:.1f} {unit} on average, variation {cv:.2f}")
                elif "sentence_length" in base and not base["sentence_length"]["p10"] <= mean <= base["sentence_length"]["p90"]:
                    low, high = base["sentence_length"]["p10"], base["sentence_length"]["p90"]
                    over.append((max(low / mean, mean / high), f"{name}: {mean:.1f} words on average; eight in ten of {who} lie between {low:.1f} and {high:.1f} -- {do}", []))
            continue
        if not hits:
            continue
        places = [x for x in (f"{p}{'  ' + d if d else ''}".strip() for p, d in dict.fromkeys(hits)) if x]
        if name in blocking:
            r.fail += [f"{name}: {x} -- {what}: {do}" for x in places]
            continue
        limit = p90.get(name, 0.0) if base else ZH_LIMITS.get(name, 0.0)
        rate, allowed = len(hits) / k, math.ceil(limit * k - 1e-9)
        if len(hits) > allowed:
            ref = f"; nine in ten of {who} have at most {limit:.1f}, the median {median.get(name, 0):.1f}" if base else f"; the limit is {limit:g}"
            over.append((len(hits) / max(allowed, 0.5), f"{name}: {len(hits)} in {r.units:,} {unit}, {rate:.1f} per 1,000{ref} -- {what}: {do}", places))
        else:
            r.range.append(f"{name} {rate:.1f} (to {limit:.1f})")
    r.look = [(head, places) for _, head, places in sorted(over, key=lambda x: -x[0])]
    return r


def review(sources, zh: bool = False, baseline=None, outline_dir=None, abstract: str | None = None, method_name: str | None = None,
           genre: str = "paper", display_style: str = "sentence") -> Report:
    """All checks over `sources`, judged against the published range. `abstract` passes the abstract that check.py has parsed already.
    genre: in a rebuttal or a letter, concessions and courtesy phrases are notes, and scope is not checked. display_style: sentence (a
    display is part of its sentence) or cited (a numbered display carries no punctuation, the sentence before it cites its number)."""
    base = load_baseline(baseline, zh)
    known = set(base.get("known", []))
    texts, r = [Text(Path(p), zh) for p in sources], Report()
    for t in texts:
        r.units += t.units
        r.lengths += [len(re.findall(r"[\u4e00-\u9fff]", s)) if zh else len(s.split()) for _, _, s in t.sentences]
        punctuation(t, r)
        words(t, r, known)
        defensive(t, r, genre)
        emphasis(t, r)
        paragraphs(t, r)
        symbols(t, r, known)
        derivations(t, r, display_style)
        scaffolding(t, r)
    naming(texts, r, method_name)
    r.hits["novelty-hedge"] = r.hits["novelty-hedge"] if len(r.hits["novelty-hedge"]) > 1 else []
    text = abstract if abstract is not None else abstract_of(texts)
    if text is not None:
        inner = re.sub(r"^\s*\\noindent", "", text.strip()).strip()
        if re.search(r"\n\s*\n", inner) or re.search(r"\\par(?![A-Za-z])", inner):
            r.add("abstract-paragraphs", None, None)
    if r.outline and outline_dir is None:
        r.note.append(f"reverse outline: {len(r.outline)} paragraphs, not written -- --outline-dir <folder> writes it (keep it out of the manuscript folder)")
    elif r.outline:
        out = Path(outline_dir) / ("reverse-outline-zh.md" if zh else "reverse-outline.md")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("# Reverse outline (first sentence of every paragraph)\n\n" + "\n".join(r.outline) + "\n", encoding="utf-8")
        r.note.append(f"reverse outline: {out} ({len(r.outline)} paragraphs) -- read it top to bottom; it must argue on its own")
    return judge(r, base, zh, {"dash"} | ({"display-form"} if display_style == "cited" else set()))


def looks_chinese(paths) -> bool:
    text = "".join(Path(p).read_text(encoding="utf-8", errors="replace") for p in paths)
    return len(re.findall(r"[\u4e00-\u9fff]", text)) > 0.3 * max(len(re.findall(r"[\u4e00-\u9fffA-Za-z]", text)), 1)


def show_look(entry, everything: bool = False, indent: str = "           ") -> str:
    """A `look` with its places: the first six, or all of them."""
    head, places = entry
    shown = places if everything else places[:6]
    return "\n".join([head] + [indent + p for p in shown] + ([f"{indent}... and {len(places) - 6} more (--all)"] if len(places) > len(shown) else []))


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", type=Path, help=".tex, .md or .txt files, read as one text")
    ap.add_argument("--zh", action="store_true", help="Chinese text (default: found by itself)")
    ap.add_argument("--baseline", default=None, help="or, ml, general, or a file of style_baseline.py (default: style_baseline.json here, else general)")
    ap.add_argument("--outline-dir", type=Path, default=None, help="write reverse-outline.md into this folder")
    ap.add_argument("--method-name", default=None, help="the one CamelCase name allowed (the method's own name)")
    ap.add_argument("--genre", choices=("paper", "rebuttal", "letter"), default="paper")
    ap.add_argument("--display-style", choices=("sentence", "cited"), default="sentence")
    ap.add_argument("--all", action="store_true", help="every place, not the first six")
    ap.add_argument("--list", action="store_true", help="the checks by name")
    a = ap.parse_args()
    if a.list:
        for name, (what, do) in CHECKS.items():
            print(f"  {name:20} {what} -- {do}")
        return 0
    if not a.files:
        ap.error("name at least one file")
    zh = a.zh or looks_chinese(a.files)
    r = review(a.files, zh=zh, baseline=a.baseline, outline_dir=a.outline_dir, method_name=a.method_name, genre=a.genre, display_style=a.display_style)
    base = load_baseline(a.baseline, zh)
    print(f"files   : {len(a.files)}, {r.units:,} {'characters' if zh else 'words'}" + ("" if a.genre == "paper" else f", {a.genre}"))
    print(f"range   : {base['about'] if base else 'built-in limits, not measured on published papers'}")
    for x in r.fail:
        print(f"  FAIL   {x}")
    for entry in r.look:
        print(f"  look   {show_look(entry, a.all)}")
    for x in r.note:
        print(f"  note   {x}")
    if r.range:
        print("  range  " + ", ".join(r.range))
    print()
    if r.fail:
        print(f"{len(r.fail)} place(s) break a rule of the author, {len(r.look)} habit(s) above the published range.")
        return 1
    print(f"no rule broken, {len(r.look)} habit(s) above the published range.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
