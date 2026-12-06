# Grounded or not

Checks which claims in an AI answer a reference document supports. Deterministic, stdlib only (pytest for tests).

## Run
    python grounded.py --reference cases/policy.txt --answer cases/mixed.txt --require "Gift cards are non-refundable"
    pip install pytest && pytest

Output is JSON: one verdict per claim (`supported`, `partial`, `unsupported`, `contradicted`) with the evidence sentence and a reason, plus `omitted_required_facts`.

## How it works
1. Split the answer into claims (sentences) and the reference into sentences.
2. Per claim, find the reference sentence covering the most claim content words (lowercased, stopwords removed, crude stemming).
3. Verdict: high overlap + reversed negation or different numbers → `contradicted`; high overlap + numbers present → `supported`; middling overlap or an unsupported number → `partial`; low overlap → `unsupported` (reason says "off topic" when overlap is near zero).
4. `--require` facts are checked against the answer with the same overlap test.

## Cases (`cases/`)
- `supported.txt`: restates the policy.
- `unsupported.txt`: invents price matching and store exchanges.
- `mixed.txt`: one grounded claim, one wrong number (contradicted), one off-topic claim.

## Where it gets it wrong
- Word overlap is not meaning: "free return shipping on every order" scores `partial` against "free for defective items", though it overgeneralises the policy.
- Synonyms and paraphrases ("money back" vs "refund") look unsupported.
- Claims needing two reference sentences, or pronouns referring to earlier sentences, are missed.
- Negation is a word-count heuristic; "unless", "except" and scope words are ignored.
- Sentence = claim, so compound sentences with one bad clause get one blended verdict.

## What I'd change
Replace the overlap score with an entailment model (or an LLM judge) for the verdict, keeping this checker as the cheap deterministic first pass and as a regression baseline.
