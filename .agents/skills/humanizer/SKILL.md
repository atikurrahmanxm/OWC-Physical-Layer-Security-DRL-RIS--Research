---
name: humanizer
description: |
  Humanize AI-generated text by removing robotic patterns while preserving facts and voice. Use when rewriting robotic, generic, or over-polished content.
license: MIT
metadata:
  version: "0.300.1"
  lineage: "2.9.1-antigravity.1"
  upstream: "blader/humanizer@523374dee72d67c7b2b5f858ea0094ffda49c3ac"
---

# Humanizer: remove AI writing patterns

Humanize prose by removing clustered AI-writing patterns while preserving its information, register, and authorial voice. The pattern catalog is based on Wikipedia's "Signs of AI writing" page, maintained by WikiProject AI Cleanup.

## Core Workflow & Reference Routing

Load only the matching verbatim reference module(s) below for the user's specific task:

- [`references/operating-contract.md`](./references/operating-contract.md) — Read when working on: Operating contract, Invocation modes, Rewrite loop, Voice calibration, Voice and personality, CONTENT PATTERNS (+14 more sections) (verbatim `L19-L181`, 163 lines).
- [`references/style-patterns.md`](./references/style-patterns.md) — Read when working on: STYLE PATTERNS, 14. Em Dashes (and En Dashes): Cut Them, 15. Overuse of Boldface, 16. Inline-Header Vertical Lists, 17. Title Case in Headings (+6 more sections) (verbatim `L182-L267`, 86 lines).
- [`references/filler-and-hedging.md`](./references/filler-and-hedging.md) — Read when working on: FILLER AND HEDGING, 23. Filler Phrases, 24. Excessive Hedging, 25. Generic Positive Conclusions, 26. Hyphenated Word Pair Overuse (+11 more sections) (verbatim `L268-L406`, 139 lines).

## Completion Checklist

- [ ] Loaded the relevant reference module(s) before applying domain rules or thresholds.
- [ ] Verified outputs against all constraints and edge cases in the loaded module(s).
