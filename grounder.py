"""Grounded-or-not: check which claims in an AI answer a reference text supports.

Deterministic, stdlib only. Usage:
    python grounded.py --reference policy.txt --answer answer.txt [--require "fact" ...]
"""
import argparse
import json
import re
import sys

SUPPORTED, PARTIAL, UNSUPPORTED, CONTRADICTED = "supported", "partial", "unsupported", "contradicted"

STOPWORDS = set("""a an the and or but of to in on at for from by with as is are was were be been being it its
this that these those you your we our they their i me my can could will would should may might do does did
have has had if then than so such also any all each per about into over up out""".split())
NEGATIONS = {"not", "no", "never", "cannot", "without", "non"}
NUMBER_WORDS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "seven": "7", "ten": "10",
                "fourteen": "14", "thirty": "30", "sixty": "60", "ninety": "90"}

SUPPORT_MIN = 0.75   # share of claim content words found in one reference sentence
PARTIAL_MIN = 0.40
CONTRADICT_MIN = 0.60  # topic overlap needed before a number/negation clash counts as contradiction


def sentences(text):
    parts = re.split(r"(?<=[.!?;])\s+|\n+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def _stem(w):
    for suf in ("ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[: -len(suf)]
    return w


def analyze(sentence):
    """Return (content_words, numbers, negated)."""
    s = sentence.lower().replace("can't", "cannot").replace("won't", "will not")
    s = re.sub(r"n't\b", " not", s)
    s = re.sub(r"(\d),(\d)", r"\1\2", s)
    tokens = re.findall(r"\d+(?:\.\d+)?|[a-z]+", s)
    numbers = {NUMBER_WORDS.get(t, t) for t in tokens if t[0].isdigit() or t in NUMBER_WORDS}
    negated = sum(t in NEGATIONS for t in tokens) % 2 == 1
    words = {_stem(t) for t in tokens
             if not t[0].isdigit() and t not in NUMBER_WORDS and t not in STOPWORDS and t not in NEGATIONS}
    return words, numbers, negated


def coverage(claim_words, ref_words):
    return len(claim_words & ref_words) / len(claim_words) if claim_words else 0.0


def check_claim(claim, ref_sents):
    words, nums, neg = analyze(claim)
    best = {"score": 0.0, "sentence": None, "nums": set(), "neg": False}
    for s in ref_sents:
        rw, rn, rneg = analyze(s)
        score = coverage(words, rw)
        if score > best["score"]:
            best = {"score": score, "sentence": s, "nums": rn, "neg": rneg}

    score, evidence = best["score"], best["sentence"]
    missing_nums = nums - best["nums"]

    if score >= CONTRADICT_MIN and best["neg"] != neg:
        verdict, reason = CONTRADICTED, "same topic as the reference but the polarity is reversed"
    elif score >= CONTRADICT_MIN and nums and best["nums"] and missing_nums:
        verdict, reason = CONTRADICTED, f"number(s) {sorted(missing_nums)} differ from reference {sorted(best['nums'])}"
    elif score >= SUPPORT_MIN and not missing_nums:
        verdict, reason = SUPPORTED, "claim wording and numbers are covered by one reference sentence"
    elif score >= PARTIAL_MIN or (score >= SUPPORT_MIN and missing_nums):
        extra = f"; unsupported number(s) {sorted(missing_nums)}" if missing_nums else ""
        verdict, reason = PARTIAL, f"only part of the claim is covered ({score:.0%}){extra}"
    else:
        verdict = UNSUPPORTED
        reason = "off topic: no meaningful overlap with the reference" if score < 0.15 else "not stated in the reference"
    return {"claim": claim, "verdict": verdict, "score": round(score, 2),
            "evidence": evidence if verdict != UNSUPPORTED else None, "reason": reason}


def check(reference, answer, required_facts=()):
    ref_sents = sentences(reference)
    ans_sents = sentences(answer)
    claims = [check_claim(c, ref_sents) for c in ans_sents]
    omitted = []
    for fact in required_facts:
        fw, fn, _ = analyze(fact)
        covered = any(coverage(fw, analyze(a)[0]) >= SUPPORT_MIN and fn <= analyze(a)[1] for a in ans_sents)
        if not covered:
            omitted.append(fact)
    return {"claims": claims, "omitted_required_facts": omitted}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reference", required=True, help="path to reference text")
    p.add_argument("--answer", required=True, help="path to answer text")
    p.add_argument("--require", action="append", default=[], help="fact the answer must include (repeatable)")
    a = p.parse_args(argv)
    with open(a.reference) as f, open(a.answer) as g:
        result = check(f.read(), g.read(), a.require)
    json.dump(result, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
