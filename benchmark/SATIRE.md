# Satire held-out evaluation

Dataset: `benchmark/heldout.jsonl` (12 satire, 6 news-style, 6 hoax/rumor-style).
These 24 items were written for this repository and are **not** used in training
or threshold selection.
The classifier is trained on the open CC BY 4.0 News Headlines Dataset for
Sarcasm Detection (The Onion vs HuffPost) plus
68 curated training examples in `data/satire_train_extra.jsonl`.

Decision threshold: **0.490**.

## Summary

| Variant | Accuracy | Precision | Recall | F1 | TP | TN | FP | FN |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Generic heuristic only | 0.500 | 0.000 | 0.000 | 0.000 | 0 | 12 | 0 | 12 |
| Trained classifier only | 0.667 | 0.833 | 0.417 | 0.556 | 5 | 11 | 1 | 7 |
| Combined gate (heuristic + classifier) | 0.667 | 0.833 | 0.417 | 0.556 | 5 | 11 | 1 | 7 |

Positive class = satire. Precision is the share of items flagged as satire
that really are satire. Recall is the share of satire items that were caught.
A high precision matters more here: flagging real news as satire hides a
real story, while a missed satire still goes through the normal check.

## Per-item results

| ID | Kind | Expected | Heuristic | Classifier P(satire) | Classifier | Combined |
| --- | --- | --- | --- | ---: | --- | --- |
| HS01 | satire | Satire | - | 0.826 | satire | satire |
| HS02 | satire | Satire | - | 0.196 | - | - |
| HS03 | satire | Satire | - | 0.729 | satire | satire |
| HS04 | satire | Satire | - | 0.356 | - | - |
| HS05 | satire | Satire | - | 0.251 | - | - |
| HS06 | satire | Satire | - | 0.037 | - | - |
| HS07 | satire | Satire | - | 0.544 | satire | satire |
| HS08 | satire | Satire | - | 0.834 | satire | satire |
| HS09 | satire | Satire | - | 0.484 | - | - |
| HS10 | satire | Satire | - | 0.546 | satire | satire |
| HS11 | satire | Satire | - | 0.414 | - | - |
| HS12 | satire | Satire | - | 0.390 | - | - |
| HN01 | news | Not satire | - | 0.141 | - | - |
| HN02 | news | Not satire | - | 0.589 | satire | satire |
| HN03 | news | Not satire | - | 0.023 | - | - |
| HN04 | news | Not satire | - | 0.025 | - | - |
| HN05 | news | Not satire | - | 0.257 | - | - |
| HN06 | news | Not satire | - | 0.059 | - | - |
| HN07 | hoax | Not satire | - | 0.051 | - | - |
| HN08 | hoax | Not satire | - | 0.016 | - | - |
| HN09 | hoax | Not satire | - | 0.281 | - | - |
| HN10 | hoax | Not satire | - | 0.336 | - | - |
| HN11 | hoax | Not satire | - | 0.023 | - | - |
| HN12 | hoax | Not satire | - | 0.274 | - | - |

## Limits

- This is a small 24-item held-out set. It checks this change; it is not
  a general accuracy claim.
- The Onion/HuffPost test split is a larger external check; see
  `models/satire_metrics.json` for validation, headline test and held-out metrics.
- Satire classification is a style signal. A satirical post can still
  contain a false claim, and a serious report can quote a joke.
