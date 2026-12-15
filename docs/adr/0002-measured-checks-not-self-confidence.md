# 2. Every answer is scored by checks we can measure

Date: 2026-12-15. Status: accepted.

## Decision
Score = 0.4 x relevance + 0.4 x grounded + 0.2 x citations valid.
- relevance: cosine similarity of the best chunk (reranker probability when a reranker is on). Below MIN_RELEVANCE the question is not covered: hand off, no LLM call.
- citations valid: at least one [n], every n points at a source given to the writer.
- grounded: each answer sentence's best cosine (same embedder) against sentences of the sources it cites.
Below MIN_SCORE, an invalid citation, "NO_ANSWER" or a model refusal: hand off.

## Why
Model self-confidence is not calibrated. These three are cheap, explainable to a support lead, and stored per message
(`messages.score/relevance/grounded`) so thresholds can be tuned on real traffic.

## Limits
Embedding similarity does not catch every wrong detail (a wrong number in a right sentence). The eval reports how often
the expected page is cited; an LLM judge is a planned add-on when an API budget exists.
