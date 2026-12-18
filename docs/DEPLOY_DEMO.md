# Deploy the free zero-install demo

Two folders/files matter:

- `deploy/huggingface-space/`: ready-to-upload Hugging Face Space (Docker SDK,
  free CPU, port 7860). The deploy script uploads the app code next to the
  Dockerfile, installs the CPU model and pre-downloads the NLTK data and both
  models.
- `scripts/deploy_space.py`: creates or updates the Space and cleans old files.

## Steps (about 5 minutes + build time)

1. Create a free Hugging Face account and a **write** token:
   <https://huggingface.co/settings/tokens>
2. Install the client and deploy. It asks for the token if `HF_TOKEN` is not set:

```bash
cd "/config/Documents/Fake news detection/Fake-News-Detection-System"
pip install -U huggingface_hub
python3 scripts/deploy_space.py
```

3. Wait for the Space build (the first build downloads about 1 GB of models,
   so it can take 5–10 minutes). Then open:

   <https://huggingface.co/spaces/rdxhemadri/fake-news-detector>

4. Put that URL in the GitHub About box ("Website"), add the description and
   topics, and keep the demo badge at the top of the README. The script asks
   for your GitHub username and token:

```bash
cd "/config/Documents/Fake news detection/Fake-News-Detection-System"
python3 scripts/set_github_about.py
```

## Notes

- If the Space already exists with another SDK (for example an old Gradio
  Space), `deploy_space.py` deletes it and creates a clean Docker Space. Old
  files such as an old `app.py` are removed before upload, so the
  `Resource 'stopwords' not found` error cannot come back from stale files.
- Free CPU Spaces sleep after inactivity. The first request after sleep is slow.
- The Space uses `FND_ENABLE_LEGACY=false` because the pickle files are not in
  git. The web check, RoBERTa and the AI-text check work.
- To update the demo after a code change, run `python3 scripts/deploy_space.py`
  again. It cleans the Space repo and triggers a factory rebuild.
- The demo GIF can be recorded again with `python3 scripts/record_demo.py`
  while the app is running on `127.0.0.1:5000` (`pip install playwright pillow`).
