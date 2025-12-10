import pandas as pd
import json
import pymorphy3
import requests
from tqdm import tqdm
from pathlib import Path
from typing import Set, List, Dict
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

CODIFIER_URL = "https://data.gov.ua/dataset/2f4beef4-6bba-43d3-9e9e-120c696f1123/resource/baa61b78-4e0d-499f-89d9-f2863abdb094/download/kodifikator.xlsx"
ASSETS_DIR = Path("assets")
PATTERNS_FILE = ASSETS_DIR / "patterns.jsonl"
CODIFIER_FILE = ASSETS_DIR / "katotth.xlsx"

morph = pymorphy3.MorphAnalyzer(lang='uk')


def download_codifier(force: bool = False) -> None:
    if CODIFIER_FILE.exists() and not force:
        if CODIFIER_FILE.stat().st_size > 1024:
            logger.info(f"Codifier already exists: {CODIFIER_FILE}")
            return
        else:
            logger.warning("File exists but empty. Redownloading...")

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    logger.info(f"Downloading codifier from {CODIFIER_URL}...")

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }

    try:
        resp = requests.get(CODIFIER_URL, headers=headers, stream=True, timeout=60)
        resp.raise_for_status()

        with open(CODIFIER_FILE, 'wb') as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)

        logger.info(f"Codifier saved: {CODIFIER_FILE}")
    except requests.RequestException as e:
        logger.error(f"Download error: {e}")
        logger.warning("Using dummy data...")
        create_dummy_codifier()


def create_dummy_codifier():
    data = {
        'Назва': [
            'Київ', 'Харків', 'Одеса', 'Дніпро', 'Донецьк', 'Запоріжжя',
            'Львів', 'КривийРіг', 'Миколаїв', 'Маріуполь', 'Луганськ',
            'Вінниця', 'Сімферополь', 'Херсон', 'Полтава', 'Чернігів',
            'Черкаси', 'Суми', 'Житомир', 'Хмельницький', 'Чернівці',
            'Київська область', 'Харківська область', 'Одеська область',
            'Бахмут', 'Авдіївка', 'Маріуполь', 'Торецьк', 'Лиман',
            'Кропивницький', 'Кам\'янське', 'Покровськ', 'Мирноград'
        ],
        'Категорія': [
            'М', 'М', 'М', 'М', 'М', 'М', 'М', 'М', 'М', 'М', 'М',
            'М', 'М', 'М', 'М', 'М', 'М', 'М', 'М', 'М', 'М',
            'О', 'О', 'О',
            'М', 'М', 'М', 'М', 'М',
            'М', 'М', 'М', 'М'
        ]
    }

    df = pd.DataFrame(data)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    df.to_excel(CODIFIER_FILE, index=False, engine='openpyxl')
    logger.info(f"Created dummy codifier: {CODIFIER_FILE}")


def generate_word_forms(word: str) -> Set[str]:
    if not word or not word.strip():
        return set()

    forms = set()
    parsed = morph.parse(word.strip())

    if not parsed:
        return {word.strip()}

    p = parsed[0]

    for form in p.lexeme:
        if form.word:
            forms.add(form.word)
            forms.add(form.word.capitalize())

    forms.add(word.strip())
    forms.add(word.strip().capitalize())

    return forms


def load_and_process_codifier() -> pd.DataFrame:
    logger.info("Reading codifier...")

    try:
        df_raw = pd.read_excel(CODIFIER_FILE, header=None, engine='openpyxl')
    except Exception as e:
        logger.error(f"Excel reading error: {e}")
        raise

    header_row_idx = None

    for idx, row in df_raw.head(20).iterrows():
        row_text = " ".join([str(x).lower() for x in row.values])
        if "категорія" in row_text and "назва" in row_text:
            header_row_idx = idx
            break

    if header_row_idx is None:
        logger.info("Headers not found, assuming first row")
        header_row_idx = 0

    logger.info(f"Headers found at row {header_row_idx + 1}")

    df = pd.read_excel(CODIFIER_FILE, header=header_row_idx, engine='openpyxl')
    df.columns = [str(col).strip().replace('\n', ' ') for col in df.columns]

    name_col = next((col for col in df.columns if 'назва' in col.lower()), None)
    cat_col = next((col for col in df.columns if 'категорія' in col.lower() or 'категорія' in col.lower()), None)

    if not name_col or not cat_col:
        logger.warning("Columns not found automatically, using first two")
        name_col = df.columns[0]
        cat_col = df.columns[1] if len(df.columns) > 1 else df.columns[0]

    logger.info(f"Using columns: '{name_col}' and '{cat_col}'")

    return df[[name_col, cat_col]].rename(columns={name_col: 'name', cat_col: 'category'})


def determine_label(category: str) -> str:
    cat = str(category).strip().upper()

    if cat in ['М', 'Т', 'С', 'Щ', 'СМТ']:
        return 'GPE'
    if cat in ['О', 'Р', 'Г', 'П']:
        return 'LOC'

    return 'GPE'


def load_decommunization_mappings() -> Dict[str, str]:
    return {
        "артемівськ": "Бахмут",
        "артемовськ": "Бахмут",
        "кіровоград": "Кропивницький",
        "кіровськ": "Голубівка",
        "дніпропетровськ": "Дніпро",
        "дніпродзержинськ": "Кам'янське",
        "димитров": "Мирноград",
        "красноармійськ": "Покровськ",
        "комсомольськ": "Горішні Плавні",
        "жданівка": "Мар'їнка",
        "ілліча": "Білозерське",
        "орджонікідзе": "Покров",
        "червоногвардійське": "Нововолодимирівка",
        "свердловськ": "Довжанськ",
        "красний лиман": "Лиман",
    }


def create_patterns() -> None:
    if not CODIFIER_FILE.exists():
        logger.warning("Codifier not found, creating dummy...")
        create_dummy_codifier()

    df = load_and_process_codifier()

    patterns: List[Dict] = []
    seen_names: Set[str] = set()

    logger.info(f"Generating patterns from {len(df)} locations...")

    for _, row in tqdm(df.iterrows(), total=len(df), desc="Processing"):
        name = str(row['name']).strip()
        category = str(row['category']).strip()

        if not name or name.lower() in ['nan', 'none', '']:
            continue

        if name in seen_names:
            continue

        seen_names.add(name)
        label = determine_label(category)

        forms = generate_word_forms(name)

        for form in forms:
            if len(form) < 2:
                continue

            patterns.append({
                "label": label,
                "pattern": form
            })

    old_names = load_decommunization_mappings()
    logger.info(f"Adding {len(old_names)} decommunized names...")

    for old_name, new_name in old_names.items():
        forms = generate_word_forms(old_name)
        for form in forms:
            patterns.append({
                "label": "GPE",
                "pattern": form,
                "id": f"decom_{form}"
            })

    unique_patterns = []
    pattern_set = set()

    for p in patterns:
        pattern_str = json.dumps(p, sort_keys=True, ensure_ascii=False)
        if pattern_str not in pattern_set:
            pattern_set.add(pattern_str)
            unique_patterns.append(p)

    logger.info(f"Saving {len(unique_patterns)} patterns to {PATTERNS_FILE}...")
    PATTERNS_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(PATTERNS_FILE, "w", encoding="utf-8") as f:
        for pattern in unique_patterns:
            f.write(json.dumps(pattern, ensure_ascii=False) + "\n")

    logger.info(f"Done. Created {len(unique_patterns)} patterns")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Codifier parser and NER pattern generator")
    parser.add_argument("--download", action="store_true", help="Download codifier")
    parser.add_argument("--force", action="store_true", help="Force reload")

    args = parser.parse_args()

    if args.download or args.force:
        download_codifier(force=args.force)

    if not CODIFIER_FILE.exists():
        logger.error("Codifier not found. Run with --download")
        create_dummy_codifier()

    create_patterns()