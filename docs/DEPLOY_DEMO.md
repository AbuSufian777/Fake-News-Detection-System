# Deploy the free zero-install demo

Two folders/files matter:

- `deploy/huggingface-space/`: ready-to-upload Hugging Face Space (Docker SDK,
  free CPU, port 7860). It clones this repository at build time, installs the
  CPU model and pre-downloads both models.
- `scripts/deploy_space.py`: creates the Space and uploads the folder.

## Steps (about 5 minutes + build time)

1. Create a free Hugging Face account and a **write** token:
   <https://huggingface.co/settings/tokens>
2. Install the client and deploy:

```bash
pip install -U huggingface_hub
export HF_TOKEN=hf_xxxxxxxxxxxxxxxxx
python scripts/deploy_space.py
```

3. Wait for the Space build (the first build downloads about 1 GB of models,
   so it can take 5–10 minutes). Then open:

   <https://huggingface.co/spaces/rdxhemadri/fake-news-detector>

4. Put that URL in the GitHub About box ("Website"), add the description and
   topics, and keep the demo badge at the top of the README:

```bash
export GITHUB_TOKEN=ghp_xxxxxxxx    # classic token with "repo" scope
export DEMO_URL=https://huggingface.co/spaces/rdxhemadri/fake-news-detector
python scripts/set_github_about.py
```

## Notes

- Free CPU Spaces sleep after inactivity. The first request after sleep is slow.
- The Space uses `FND_ENABLE_LEGACY=false` because the pickle files are not in
  git. The web check, RoBERTa and the AI-text check work.
- To update the demo after a code change, push to GitHub and click "Factory
  rebuild" on the Space, or run `python scripts/deploy_space.py` again.
- The demo GIF can be recorded again with `python scripts/record_demo.py`
  while the app is running on `127.0.0.1:5000` (`pip install playwright pillow`).
