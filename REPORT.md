# Engineering Report: Ukrainian NER Architecture & Decisions

## 1. Problem Analysis & Constraints

The objective was to build a named entity recognition system specifically for Ukrainian geographical locations (GPE/LOC) in news texts.

**Key Constraints:**
1. **Offline & CPU-only:** Excludes Large Language Models (LLMs) like GPT-4 or heavy models like Llama-3.
2. **High Recall:** Must recognize small villages (hromadas) listed in the official registry.
3. **Specific Labels:** Distinguish between settlements (GPE) and regions/routes (LOC).
4. **Morphology:** Ukrainian is a highly inflected language (e.g., *Kyiv, Kyieva, Kyievi*).

---

## 2. Architectural Solution: Hybrid Pipeline

I rejected a pure Machine Learning approach (End-to-End Deep Learning) and a pure Rule-Based approach in favor of a **Hybrid "Silver Labeling" Pipeline**.

### 2.1 Why Hybrid?

| Approach | Pros | Cons | Verdict |
|:---------|:-----|:-----|:--------|
| **Pure Rules (Regex/Matcher)** | 100% Recall on known names. Fast. | Fails on ambiguity (Homonyms). Cannot detect context. | ❌ Too noisy (Low Precision). |
| **Pure Transformer (BERT)** | Excellent context understanding. | Hallucinates. Fails on rare/new villages not in training set. | ❌ Low Recall on rare entities. |
| **Hybrid (Silver Labeling)** | **Best of both worlds.** Rules provide candidates, ML filters context. | Complex setup. | ✅ **Selected.** |

### 2.2 The Pipeline Steps

1. **Data Ingestion (KATOTTH):**
   * I parsed the official Ministry of Communities registry (~30k unique entries).
   * Used `pymorphy3` to generate declensions for every city name, resulting in **270,000+ patterns**.

2. **Silver Labeling:**
   * Using the `EntityRuler`, I automatically annotated the VIINA news dataset.
   * This created a large "Silver Standard" dataset without manual human effort.

3. **Transformer Training:**
   * I fine-tuned `youscan/ukr-roberta-base` on this silver dataset.
   * **Goal:** The model learned to respect the dictionary matches *only* when the context implies a location.

4. **Post-Processing (Deterministic Layer):**
   * A custom component (`LocationPostprocessor`) runs after the model to correct types (`GPE` -> `LOC`) based on keywords like "region", "district", or suffixes like "-shchyna".

---

## 3. Technology Stack Selection

* **Framework: spaCy v3.7**
  * *Reason:* Industry standard for NLP pipelines. Allows easy serialization, packaging, and integration of custom Python components alongside tensors.

* **Base Model: `youscan/ukr-roberta-base`**
  * *Reason:* Monolingual models outperform multilingual ones (like mBERT or XLM-R) on morphologically rich languages. This model was pre-trained on the UberText 2.0 corpus.

* **Environment: Docker**
  * *Reason:* Ensures reproducibility. Solves "it works on my machine" issues regarding library versions (`thinc`, `torch`).

---

## 4. Technical Challenges & Solutions

### 🔴 Challenge 1: Docker & Path Resolution

**Issue:** During training, the `EntityRuler` component (which is frozen) failed to load the pattern file because spaCy's initialization phase inside Docker couldn't resolve relative paths defined in `config.cfg`.

**Solution:** I implemented a **Factory Pattern Callback** in `components.py`.

```python
@spacy.registry.callbacks("load_patterns_callback")
def make_patterns_callback():
    def internal_callback(nlp):
        # Force load patterns from absolute path
        ...
    return internal_callback
```

This forces pattern injection immediately after pipeline creation, ensuring the model is never empty.

### 🔴 Challenge 2: False Positives (Homonyms)

**Issue:** Words like "Надія" (Hope/Name), "Роман" (Novel/Name), "Бар" (Bar/City) were initially tagged as GPE by the rule engine.

**Solution:**
* **Transformer Context:** The RoBERTa model learned that "мати надію" (to have hope) is not a GPE, while "село Надія" is.
* **Blocklist:** Added a `LocationPostprocessor` to explicitly ban common false positives (e.g., "атака", "вибух") that appear capitalized at the start of sentences.

### 🔴 Challenge 3: Label Confusion (GPE vs LOC)

**Issue:** The model struggled to distinguish "Kherson" (City/GPE) from "Kherson region" (Area/LOC).

**Solution:** Implemented a logic check: If a GPE entity contains keywords like "область" (region), "район" (district), or ends in "-щина", it is programmatically retagged as LOC.

---

## 5. Decommunization Strategy

Instead of replacing text (which destroys data integrity), I used **metadata extension**.

* **Old Name:** "Artemivsk"
* **New Name:** "Bakhmut"

**Implementation:** The `Decommunizer` component adds `ent._.canonical_name = "Bakhmut"` to the entity span. This allows downstream systems to search by either name.

---

## 6. Training Optimization

Since the target environment is CPU-based:

* **Gradient Accumulation:** Set to 3 to simulate larger batch sizes on limited RAM.
* **Early Stopping:** Enabled with `patience=2000` to prevent overfitting to the silver labels.
* **Dynamic Batching:** Used spaCy's `batch_by_padded` to optimize throughput.

---

## 7. Future Roadmap

To further improve this for a high-load production environment:

* **Distillation:** Train a student model (e.g., DistilRoBERTa or LSTM) to mimic this pipeline, reducing size from ~500MB to <100MB.
* **Quantization:** Convert the model to ONNX format and quantize weights to INT8 for 4x faster CPU inference.