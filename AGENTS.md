# Guide for coding agents and contributors

Read [CONTRIBUTING.md](CONTRIBUTING.md) before you change code.

## Commands

```bash
make run     # start the app on 127.0.0.1:5000
make test    # run pytest
make lint    # run ruff
make check   # run lint and tests
```

You do not need PyTorch for tests or for the web layer. Tests use test doubles and must not touch the network.

## Rules

- Keep `requirements.txt` light. Load `torch`, `transformers`, `nltk`, `ddgs` and `newspaper` inside the function that uses them.
- A pipeline stage must never raise. Log the error, record it in the trail, and let the next stage run.
- Do not invent a confidence number. Report the number the model gives you.
- The AI-generated text check is separate. It must never change the Real/Fake verdict.
- The model brain (`fnd/brain/`) must work with local open-weight models first. Hosted providers are optional BYOK only. Never send one provider's key to another provider's base URL.
- Tests must not need a model or API key. Use injected fake HTTP responses for brain tests.
- Add a test for new behaviour.
- Do not add a Co-Authored-By or tool credit line to commits.
