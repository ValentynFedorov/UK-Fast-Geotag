import spacy
from pathlib import Path
import sys
sys.path.append(str(Path(__file__).parent))
import components

MODEL_PATH = Path("training/model-best")

TEST_EXAMPLES = [
    "Учора в Бахмуті та Авдіївці тривали важкі бої.",
    "ЗСУ звільнили село на Херсонщині.",
    "Артемівськ зараз називається Бахмут.",
    "Президент виступив у Києві на Майдані Незалежності, а потім поїхав до Львова через Житомирську трасу.",
    "Бої точаться в Донецькій та Луганській областях.",
    "Російські війська обстріляли Харків, Полтаву та Суми.",
    "У Кропивницькому (колишній Кіровоград) пройшов парад.",
    "Селище Торецьк знаходиться під постійним вогнем.",
    "Одеса, Миколаїв та Херсон готуються до можливих атак.",
    "Вулиці Дніпра заповнені людьми."
]


def test_model():
    """Model testing on examples."""

    if not MODEL_PATH.exists():
        print(f"Error: Model not found at {MODEL_PATH}")
        print("Run training first: python -m spacy project run train")
        sys.exit(1)

    print(f"Loading model from: {MODEL_PATH}")
    nlp = spacy.load(MODEL_PATH)

    print("Starting model evaluation...")

    for i, text in enumerate(TEST_EXAMPLES, 1):
        print(f"Text {i}: {text}")

        doc = nlp(text)

        if doc.ents:
            print(f"Entities found: {len(doc.ents)}")
            for ent in doc.ents:
                info = f" - {ent.text} [{ent.label_}]"

                if ent._.canonical_name:
                    info += f" -> canonical: {ent._.canonical_name}"
                if ent._.old_name:
                    info += f" (old: {ent._.old_name})"

                print(info)
        else:
            print("No entities found.")

        print("-" * 20)

    print("Testing completed.")

    print("Pipeline components:")
    for name, component in nlp.pipeline:
        print(f" - {name}")

    print(f"NER labels: {nlp.get_pipe('ner').labels}")


def benchmark_speed():
    """Model speed benchmark."""
    import time

    if not MODEL_PATH.exists():
        return

    nlp = spacy.load(MODEL_PATH)
    test_texts = TEST_EXAMPLES * 10

    print("Starting speed benchmark...")
    start = time.time()

    for text in test_texts:
        doc = nlp(text)

    elapsed = time.time() - start
    avg_time = elapsed / len(test_texts)

    print(f"Processed texts: {len(test_texts)}")
    print(f"Total time: {elapsed:.2f}s")
    print(f"Average time per text: {avg_time * 1000:.2f}ms")
    print(f"Speed: {len(test_texts) / elapsed:.1f} texts/sec")


if __name__ == "__main__":
    test_model()

    import sys
    if "--benchmark" in sys.argv:
        benchmark_speed()