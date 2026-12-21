# Satire held-out evaluation

Dataset: `benchmark/heldout.jsonl` (12 satire, 6 news-style, 6 hoax/rumor-style).
These 24 items were written for this repository and are **not** used in training
or threshold selection.
The classifier is trained on the open CC BY 4.0 News Headlines Dataset for
Sarcasm Detection (The Onion vs HuffPost) plus
285 curated training examples in `data/satire_train_extra.jsonl`.

Decision threshold: **0.510**.

## Summary

| Variant | Accuracy | Precision | Recall | F1 | TP | TN | FP | FN |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Generic heuristic only | 0.500 | 0.000 | 0.000 | 0.000 | 0 | 12 | 0 | 12 |
| Trained classifier only | 0.958 | 1.000 | 0.917 | 0.957 | 11 | 12 | 0 | 1 |
| Combined gate (heuristic + classifier) | 0.958 | 1.000 | 0.917 | 0.957 | 11 | 12 | 0 | 1 |

Positive class = satire. Precision is the share of items flagged as satire
that really are satire. Recall is the share of satire items that were caught.
A high precision matters more here: flagging real news as satire hides a
real story, while a missed satire still goes through the normal check.

## Per-item results

| ID | Kind | Expected | Heuristic | Classifier P(satire) | Classifier | Combined |
| --- | --- | --- | --- | ---: | --- | --- |
| HS01 | satire | Satire | - | 0.946 | satire | satire |
| HS02 | satire | Satire | - | 0.868 | satire | satire |
| HS03 | satire | Satire | - | 0.984 | satire | satire |
| HS04 | satire | Satire | - | 0.936 | satire | satire |
| HS05 | satire | Satire | - | 0.649 | satire | satire |
| HS06 | satire | Satire | - | 0.773 | satire | satire |
| HS07 | satire | Satire | - | 0.423 | - | - |
| HS08 | satire | Satire | - | 0.904 | satire | satire |
| HS09 | satire | Satire | - | 0.856 | satire | satire |
| HS10 | satire | Satire | - | 0.785 | satire | satire |
| HS11 | satire | Satire | - | 0.769 | satire | satire |
| HS12 | satire | Satire | - | 0.682 | satire | satire |
| HN01 | news | Not satire | - | 0.025 | - | - |
| HN02 | news | Not satire | - | 0.139 | - | - |
| HN03 | news | Not satire | - | 0.005 | - | - |
| HN04 | news | Not satire | - | 0.003 | - | - |
| HN05 | news | Not satire | - | 0.063 | - | - |
| HN06 | news | Not satire | - | 0.025 | - | - |
| HN07 | hoax | Not satire | - | 0.181 | - | - |
| HN08 | hoax | Not satire | - | 0.004 | - | - |
| HN09 | hoax | Not satire | - | 0.142 | - | - |
| HN10 | hoax | Not satire | - | 0.298 | - | - |
| HN11 | hoax | Not satire | - | 0.034 | - | - |
| HN12 | hoax | Not satire | - | 0.371 | - | - |

## Limits

- This is a small 24-item held-out set. It checks this change; it is not
  a general accuracy claim.
- The Onion/HuffPost test split is a larger external check; see
  `models/satire_metrics.json` for validation, headline test and held-out metrics.
- Satire classification is a style signal. A satirical post can still
  contain a false claim, and a serious report can quote a joke.
