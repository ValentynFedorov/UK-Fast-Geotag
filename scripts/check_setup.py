import sys
from pathlib import Path
import json
import spacy
from spacy.util import load_config
from spacy.tokens import DocBin


def check_file(path: Path, description: str, min_size: int = 0) -> bool:
    if not path.exists():
        print(f"FAIL: {description} - File not found: {path}")
        return False

    size = path.stat().st_size
    if size < min_size:
        print(f"FAIL: {description} - File too small ({size} bytes): {path}")
        return False

    print(f"OK: {description} ({size:,} bytes)")
    return True


def check_patterns(path: Path) -> bool:
    if not check_file(path, "Patterns file", min_size=100):
        return False

    try:
        count = 0
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                json.loads(line)
                count += 1
        print(f" - Loaded {count:,} patterns")
        return count > 0
    except Exception as e:
        print(f"Error reading patterns: {e}")
        return False


def check_corpus(path: Path, name: str) -> bool:
    if not check_file(path, f"{name} corpus", min_size=10):
        return False

    try:
        nlp = spacy.blank("uk")
        db = DocBin().from_disk(path)
        docs = list(db.get_docs(nlp.vocab))

        total_ents = sum(len(doc.ents) for doc in docs)
        print(f" - {len(docs)} documents, {total_ents} entities")

        if len(docs) == 0:
            print(f"Error: Corpus is empty")
            return False

        return True
    except Exception as e:
        print(f"Error reading corpus: {e}")
        return False


def check_config(path: Path) -> bool:
    if not check_file(path, "Config file", min_size=100):
        return False

    try:
        config = load_config(path)

        required = ['nlp', 'components', 'training', 'initialize']
        for section in required:
            if section not in config:
                print(f"Error: Missing section in config: {section}")
                return False

        pipeline = config['nlp']['pipeline']
        print(f" - Pipeline: {', '.join(pipeline)}")
        return True
    except Exception as e:
        print(f"Config validation error: {e}")
        return False


def main():
    print("Checking training readiness...")

    checks = []

    print("Checking directories:")
    for dir_name in ['assets', 'corpus', 'training', 'scripts', 'configs']:
        dir_path = Path(dir_name)
        if dir_path.exists():
            print(f"OK: {dir_name}/")
        else:
            print(f"FAIL: {dir_name}/ - Does not exist")
            checks.append(False)
    print()

    print("Checking patterns:")
    checks.append(check_patterns(Path("assets/patterns.jsonl")))
    print()

    print("Checking corpora:")
    checks.append(check_corpus(Path("corpus/train.spacy"), "Training"))
    checks.append(check_corpus(Path("corpus/dev.spacy"), "Development"))
    print()

    print("Checking config:")
    checks.append(check_config(Path("configs/config.cfg")))
    print()

    print("Checking components:")
    checks.append(check_file(Path("scripts/components.py"), "Custom components", min_size=100))
    print()

    if all(checks) and len(checks) > 0:
        print("All checks passed.")
        return 0
    else:
        print("Some checks failed.")
        return 1


if __name__ == "__main__":
    sys.exit(main())