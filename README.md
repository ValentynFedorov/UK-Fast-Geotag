# UK Fast Geotag: Ukrainian News NER 🇺🇦

![Python](https://img.shields.io/badge/python-3.11-blue)
![spaCy](https://img.shields.io/badge/spaCy-3.7-green)
![License](https://img.shields.io/badge/license-MIT-grey)
![Architecture](https://img.shields.io/badge/arch-Hybrid%20Transformer-orange)

**UK Fast Geotag** is a lightweight, offline-capable Named Entity Recognition (NER) pipeline designed to extract **GPE** (cities, villages) and **LOC** (regions, routes, landmarks) from Ukrainian news texts.

It combines the recall of rule-based matching with the contextual understanding of the `ukr-roberta-base` transformer, optimized for CPU inference.

---

## Key Features

- **Hybrid Architecture:** Uses a "Silver Labeling" approach where a Transformer learns from strict rule-based annotations.
- **Official Registry Support:** Pre-loaded with **270,000+** location patterns derived from the official KATOTTH registry.
- **Decommunization Aware:** Automatically maps obsolete names (e.g., *Artemivsk*) to canonical ones (*Bakhmut*) via metadata.
- **Morphology Handling:** Robust against Ukrainian declensions (7 cases) using `pymorphy3` lemmas.
- **CPU Optimized:** Fine-tuned for inference on standard hardware without GPU requirements.

---

## Installation

### Option 1: From Source (Recommended)

```bash
git clone https://github.com/yourusername/uk_fast_geotag.git
cd uk_fast_geotag
pip install -r requirements.txt
python -m spacy download uk_core_news_sm
```

### Option 2: Docker

```bash
docker build -t uk_fast_geotag .
docker run -it uk_fast_geotag
```

---

## Usage

Once installed (or built via `make package`), you can use it like any standard spaCy model.

```python
import spacy

# Load the model
nlp = spacy.load("uk_fast_geotag")

text = "Вчора під Бахмутом та на Херсонщині ЗСУ відбили атаки ворога."
doc = nlp(text)

print(f"{'Entity':<20} {'Label':<10} {'Canonical Name'}")
print("-" * 50)

for ent in doc.ents:
    canonical = ent._.canonical_name if ent._.canonical_name else "-"
    print(f"{ent.text:<20} {ent.label_:<10} {canonical}")
```

Output:

```
Entity               Label      Canonical Name
--------------------------------------------------
Бахмутом             GPE        Бахмут
Херсонщині           LOC        -
```

---

## Development Workflow

We use `make` to manage the lifecycle of the project.

| Command | Description |
|---------|-------------|
| `make download` | Download raw dictionaries and datasets (KATOTTH, VIINA). |
| `make preprocess` | Convert raw data into spaCy binary format (.spacy) with silver labels. |
| `make train` | Train the model (Transformer fine-tuning). |
| `make test` | Run inference tests on sample sentences. |
| `make package` | Build a pip-installable .tar.gz package. |

---

## Performance

| Metric | Score | Description |
|--------|-------|-------------|
| F1-Score | ~0.96 | High balance between precision and recall. |
| Recall | 99.9% | Driven by the exhaustive EntityRuler dictionary. |
| Precision | ~93% | The Transformer successfully filters out homonyms (e.g., "Надія" as an emotion vs. village). |

---

## Project Structure

```
├── assets/          # Raw data (KATOTTH.xlsx, VIINA.csv)
├── configs/         # spaCy training configurations
├── corpus/          # Binary training data (.spacy)
├── packages/        # Exported installable models
├── scripts/         # ETL and pipeline logic
│   ├── 01_codifier_parser.py  # Generates patterns.jsonl
│   ├── 02_data_converter.py   # Generates training corpus
│   ├── components.py          # Custom pipeline components
│   └── test_model.py          # Inference tests
├── Dockerfile       # Reproducible environment
├── Makefile         # Automation
└── README.md        # Documentation
```