import spacy
from spacy.tokens import DocBin
import pandas as pd
import srsly
from tqdm import tqdm
from pathlib import Path
import logging
import sys

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

INPUT_CSV = Path("assets/event_info_latest_2025.csv")
PATTERNS_FILE = Path("assets/patterns.jsonl")
CORPUS_DIR = Path("corpus")

COL_TEXT = 21

def load_patterns(nlp):
    if not PATTERNS_FILE.exists():
        logger.error(f"Patterns not found: {PATTERNS_FILE}")
        logger.info("Run first: python scripts/codifier_parser.py")
        sys.exit(1)

    logger.info("Loading patterns into EntityRuler...")
    ruler = nlp.add_pipe("entity_ruler")

    patterns = list(srsly.read_jsonl(PATTERNS_FILE))
    ruler.add_patterns(patterns)
    logger.info(f"Loaded {len(patterns)} patterns.")

def main():
    if not INPUT_CSV.exists():
        logger.error(f"Data file not found: {INPUT_CSV}")
        sys.exit(1)

    logger.info(f"Reading file {INPUT_CSV}...")

    try:
        df = pd.read_csv(INPUT_CSV, header=None, on_bad_lines='skip', low_memory=False)
    except Exception as e:
        logger.error(f"CSV reading error: {e}")
        sys.exit(1)

    if COL_TEXT >= len(df.columns):
        logger.error(f"File contains only {len(df.columns)} columns, expected index {COL_TEXT}")
        sys.exit(1)

    logger.info(f"Total rows: {len(df)}")

    df = df[df[COL_TEXT].notna()]
    df = df[df[COL_TEXT].str.len() > 20]

    if len(df) > 20000:
        df = df.sample(20000, random_state=42)

    logger.info(f"Selected for processing: {len(df)} records")

    nlp = spacy.blank("uk")
    load_patterns(nlp)

    db_train = DocBin()
    db_dev = DocBin()

    split_idx = int(len(df) * 0.8)
    processed = 0
    empty = 0

    logger.info("Starting corpus generation...")

    for i, text in tqdm(enumerate(df[COL_TEXT]), total=len(df)):
        text = str(text).strip().strip('"')

        doc = nlp(text)

        if len(doc.ents) > 0:
            if i < split_idx:
                db_train.add(doc)
            else:
                db_dev.add(doc)
            processed += 1
        else:
            empty += 1

    CORPUS_DIR.mkdir(exist_ok=True)
    db_train.to_disk(CORPUS_DIR / "train.spacy")
    db_dev.to_disk(CORPUS_DIR / "dev.spacy")

    logger.info(f"Generation completed.")
    logger.info(f"Train docs: {len(db_train)}")
    logger.info(f"Dev docs:   {len(db_dev)}")
    logger.info(f"Skipped (no locations): {empty}")

if __name__ == "__main__":
    main()