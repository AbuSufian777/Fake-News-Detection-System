---
title: Fake News Detector
emoji: 📰
colorFrom: indigo
colorTo: pink
sdk: docker
app_port: 7860
pinned: false
license: mit
short_description: Check a news link or text for misinformation and AI writing.
---

# Fake News Detector — live demo

Paste a news URL or some text. The app shows which stage decided, how sure
it is, and the pages used as evidence:

1. Live web check against trusted outlets and fact-checkers
2. RoBERTa fake-news classifier
3. TF-IDF fallback (off in this demo)
4. A separate AI-generated text check

The demo runs the CPU model on Hugging Face Spaces. The first request after a
cold start can take a few seconds.

Source code: <https://github.com/rdxhemadri/Fake-News-Detection-System>
