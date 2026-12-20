# Training and fine-tuning with no subscription and no GPU

This folder contains small open-source recipes to fine-tune and plug in the
models this project uses. Everything here is optional: the app works with
pretrained Hugging Face models, a local Ollama model or the offline fallbacks.

Read [`docs/FREE_MODELS.md`](../docs/FREE_MODELS.md) for the full list of free
APIs, free GPU notebooks, datasets and licenses. This page is the short path.

## What can be fine-tuned, and where it plugs in

| Model role | Base model idea | How to plug it into the app |
| --- | --- | --- |
| Real/Fake text classifier | `distilroberta-base`, `roberta-base`, `xlm-roberta-base` | `FND_TRANSFORMER_MODEL=/path/to/saved-model` |
| AI-text classifier | `distilroberta-base`, `Hello-SimpleAI/chatgpt-detector-roberta` | `FND_AI_MODEL=/path/to/saved-model` |
| Clickbait / style classifier | `distilbert-base-uncased` | `FND_CLICKBAIT_MODEL=/path/to/saved-model` |
| Evidence stance (NLI) | `cross-encoder/nli-deberta-v3-xsmall` or `MoritzLaurer/mDeBERTa-v3-base-mnli-xnli` | `FND_NLI_MODEL=...` and `FND_ENABLE_NLI=true` |
| System 1 decision server | zero-shot / NLI / classifier model | `FND_DECISION_ENDPOINT=http://127.0.0.1:8010/v1/systemone` |
| Image AI detector | `OwensLab/commfor-model-384` or `wiltodelta/ai-image-detector` | `FND_MEDIA_IMAGE_MODEL=...` |
| System 2 LLM | Qwen3, Llama, Gemma, Phi via Ollama or a free API | `FND_BRAIN_PROVIDER=...` and `FND_BRAIN_MODEL=...` |

## Path 1: run an LLM for testing with no own hardware

Use a free API key (see `docs/FREE_MODELS.md` for limits and caveats):

- **Google AI Studio / Gemini free tier**:
  `export FND_BRAIN_PROVIDER=gemini`, `export GEMINI_API_KEY=...`
- **Groq free tier**: `export FND_BRAIN_PROVIDER=groq`, `export GROQ_API_KEY=...`
- **OpenRouter `:free` models**: `export FND_BRAIN_PROVIDER=openrouter`,
  `export OPENROUTER_API_KEY=...`, set a `:free` model id with `FND_BRAIN_MODEL`.
- **Cloudflare Workers AI free daily allowance**: use the OpenAI-compatible
  endpoint with `FND_BRAIN_PROVIDER=custom` and `FND_BRAIN_BASE_URL`.
- **CPU only, offline**: `ollama pull qwen3:0.6b` or `gemma3:270m` and run
  with `OLLAMA_NUM_PARALLEL=1`.

Check the connection with `python -m fnd.brain test`. Free tiers can train on
your prompts, so do not send private newsroom text to free hosted APIs.

## Path 2: train a small encoder on a free GPU (Kaggle or Colab)

1. Open a free **Kaggle Notebook** (about 30 GPU hours per week, T4 x2) or
   **Google Colab** (free T4 when available).
2. In the notebook:

```bash
%cd /kaggle/working
!git clone https://github.com/rdxhemadri/Fake-News-Detection-System.git
%cd Fake-News-Detection-System
!pip install -q -r requirements-ml.txt
```

3. Prepare a CSV with `text,label` columns. The script maps `fake/real`,
   `ai/human`, `clickbait/not_clickbait` and `0/1`.
4. Fine-tune:

```bash
!python training/finetune_encoder.py \
  --data /kaggle/input/your-dataset/train.csv \
  --text-column text --label-column label \
  --model distilroberta-base \
  --output /kaggle/working/out/fake-news \
  --epochs 2 --batch-size 8
```

5. Download the output folder, or keep it on the notebook and set
   `FND_TRANSFORMER_MODEL=/kaggle/working/out/fake-news` in a demo Flask run.

`training/colab_quickstart.ipynb` has these cells ready to open in Colab.

For a tiny CPU-only experiment, use SetFit (few-shot, 8 labels per class can
work) or the built-in TF-IDF trainer (`make train DATA=path/to/data.csv`).

## Path 3: serve a local System 1 decision model

`training/systemone_server.py` wraps any Hugging Face zero-shot classifier in
the JSON contract used by `fnd/decision.py`:

```bash
pip install -r requirements-ml.txt
python training/systemone_server.py --model cross-encoder/nli-deberta-v3-xsmall
```

Then:

```bash
export FND_DECISION_PROVIDER=custom
export FND_DECISION_ENDPOINT=http://127.0.0.1:8010/v1/systemone
export FND_DECISION_MODEL=local-zero-shot
```

For local Laya or Kev weights, follow their own repositories. The app only
needs the HTTP contract (see `docs/PLATFORM.md`).

## Path 4: train a System 2 model (LoRA on free Kaggle/Colab)

Use [Unsloth](https://github.com/unslothai/unsloth) or
[TRL](https://github.com/huggingface/trl) + PEFT on a small model (0.6B-4B):

1. Build a JSONL dataset of verification dialogues with `system`, `user`,
   `assistant` turns. The assistant output must be a JSON verdict with
   citations, like the prompt in `fnd/brain/prompts.py`.
2. Fine-tune with QLoRA on Kaggle T4x2 or Colab T4.
3. Export GGUF with Unsloth/llama.cpp and load it in Ollama, or serve the
   adapter with vLLM.
4. Point `FND_BRAIN_PROVIDER=ollama` and `FND_BRAIN_MODEL=<your model>`.

Do not train on the 50-item benchmark. Keep a held-out set and report both
accuracy and calibration; a model that memorises the test items is not useful.

## Open datasets (check each license)

| Task | Dataset | Notes |
| --- | --- | --- |
| Fake news / fact verification | [FEVER](https://fever.ai/dataset/fever.html) | Wikipedia claims with SUPPORTS/REFUTES/NEI |
| Fake news statements | [LIAR](https://huggingface.co/datasets/ucsbai/liar) | Short political statements, 6 labels |
| Fake news articles | ISOT `Fake.csv` / `True.csv` | Common baseline; deduplicate near-duplicates |
| AI-text detection | [M4](https://github.com/mbzuai-nlp/M4) | Multi-generator, multi-domain, multilingual |
| AI-text robustness | [RAID](https://github.com/liamdugan/raid) | Large benchmark with attacks; use for eval |
| AI-image detection | [CommunityForensics](https://huggingface.co/datasets/OwensLab/CommunityForensics) | 2.7M generated images, inspect license terms |
| Clickbait | [clickbait_detection_dataset](https://huggingface.co/datasets/christinacdl/clickbait_detection_dataset) | About 38K headlines with binary labels |
| Satire / parody | Add your own small labelled set | Collect from known satire sites with source URLs |

Some datasets are non-commercial (for example AVeriTeC, DeepfakeBench and
some model weights). Record the license of every dataset and checkpoint you
use. Do not claim benchmark accuracy from a model trained on benchmark items.

## Checklist before you publish a model

- [ ] Held-out split with no near-duplicates from train
- [ ] Report precision, recall and calibration, not only accuracy
- [ ] Test on non-English and Indian-context examples
- [ ] Record base model, data, license and training settings
- [ ] Never let the model decide alone: keep the human review and audit trail
