import spacy
from spacy.language import Language
from spacy.tokens import Span, Doc
from typing import Dict, Optional
import json
from pathlib import Path
from spacy.util import filter_spans

# Ensure metadata extensions exist
if not Span.has_extension("canonical_name"):
    Span.set_extension("canonical_name", default=None)

if not Span.has_extension("old_name"):
    Span.set_extension("old_name", default=None)

if not Span.has_extension("context"):
    Span.set_extension("context", default=None)


class DecommunizationMapper:
    """
    Mapper for normalizing obsolete geographical names.
    Stores old names in metadata and offers canonical ones.
    """

    def __init__(self, mapping_file: Optional[Path] = None):
        self.mapping = self._load_mapping(mapping_file)
        self.reverse_mapping = {v.lower(): k for k, v in self.mapping.items()}

    def _load_mapping(self, mapping_file: Optional[Path]) -> Dict[str, str]:
        """Loads decommunization dictionary from file or uses built-in default."""

        default_mapping = {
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
            "червоноармійськ": "Покровськ",
            "орджонікідзе": "Покров",
            "червоногвардійське": "Нововолодимирівка",
            "ілліча": "Білозерське",
            "свердловськ": "Довжанськ",
            "красний лиман": "Лиман",
        }

        if mapping_file and mapping_file.exists():
            try:
                with open(mapping_file, encoding='utf-8') as f:
                    loaded = json.load(f)
                    return {k.lower(): v for k, v in loaded.items()}
            except Exception:
                pass

        return default_mapping

    def normalize(self, text: str) -> Optional[str]:
        """Returns modern name for obsolete one."""
        text_lower = text.lower().strip()

        if text_lower in self.mapping:
            return self.mapping[text_lower]

        for old, new in self.mapping.items():
            if text_lower.startswith(old) and len(text_lower) - len(old) <= 2:
                return new

        return None

    def is_old_name(self, text: str) -> bool:
        return text.lower().strip() in self.mapping


@Language.factory("decommunizer")
def create_decommunizer(nlp: Language, name: str):
    return DecommunizerComponent(nlp)


class DecommunizerComponent:
    def __init__(self, nlp: Language, mapping_file: Optional[Path] = None):
        self.nlp = nlp
        self.mapper = DecommunizationMapper(mapping_file)

    def __call__(self, doc: Doc) -> Doc:
        for ent in doc.ents:
            if ent.label_ not in ["GPE", "LOC"]:
                continue

            canonical = self.mapper.normalize(ent.text)

            if canonical:
                ent._.canonical_name = canonical
                ent._.old_name = ent.text

        return doc


@Language.factory("location_postprocessor")
def create_location_postprocessor(nlp: Language, name: str):
    return LocationPostprocessor(nlp)


class LocationPostprocessor:
    """
    Smart post-processor (version with declension support).
    """

    def __init__(self, nlp: Language):
        self.nlp = nlp

        # 1. Blocklist
        self.black_list = {
            "вулиці", "вулиця", "проспект", "будинок", "квартира",
            "селище", "село", "місто", "смт",
            "атак", "атака", "вибух", "тривога", "постійним", "тривали",
            "зсу", "тєрo", "вогнем", "північ", "південь", "захід", "схід",
            "січень", "лютий", "березень", "квітень", "травень", "червень",
            "липень", "серпень", "вересень", "жовтень", "листопад", "грудень",
            "російські", "українські", "військові", "ворог", "президент", "звільнили"
        }

        # 2. Expander roots
        self.expander_roots = [
            "област", "обл", "район", "р-н",
            "трас", "шосе", "магістрал",
            "напрям", "півостров", "кос"
        ]

        # 3. Capitalized expander roots
        self.capitalized_expander_roots = [
            "майдан", "площ", "проспект", "парк"
        ]

        # 4. GPE -> LOC indicators
        self.loc_indicators = [
            "област", "район", "трас", "шосе", "майдан", "площ", "парк", "сквер", "яр", "мор", "гор"
        ]

    def __call__(self, doc: Doc) -> Doc:
        new_ents = []
        original_ents = list(doc.ents)

        # Step 1: Missing regions check
        for token in doc:
            if token.is_title:
                text_lower = token.text.lower()
                if "щин" in text_lower or "чин" in text_lower:
                    is_covered = any(e.start <= token.i < e.end for e in original_ents)
                    if not is_covered:
                        span = doc[token.i: token.i + 1]
                        span.label_ = "LOC"
                        new_ents.append(span)

        # Step 2: Processing existing entities
        for ent in original_ents:
            text_lower = ent.text.lower().strip()

            if text_lower in self.black_list:
                continue
            if len(text_lower) < 3 and text_lower not in ["яр", "бар"]:
                continue

            current_ent = ent

            if ent.end < len(doc):
                next_token = doc[ent.end]
                next_text = next_token.text.lower()

                is_expander = any(next_text.startswith(root) for root in self.expander_roots)

                if is_expander:
                    current_ent = doc[ent.start: ent.end + 1]
                    current_ent.label_ = "LOC"
                else:
                    is_cap_expander = any(root in text_lower for root in self.capitalized_expander_roots)

                    if is_cap_expander and next_token.is_title:
                        current_ent = doc[ent.start: ent.end + 1]
                        current_ent.label_ = "LOC"

            if current_ent.label_ == "GPE":
                is_loc = any(root in current_ent.text.lower() for root in self.loc_indicators)
                is_region = "щин" in current_ent.text.lower() or "чин" in current_ent.text.lower()

                if is_loc or is_region:
                    current_ent.label_ = "LOC"

            new_ents.append(current_ent)

        doc.ents = filter_spans(new_ents)
        return doc


import srsly
from pathlib import Path


@spacy.registry.readers("custom_patterns_reader")
def custom_patterns_reader(path: Path):
    """Custom reader for debugging pattern loading."""
    path = Path(path)
    print(f"Debug: Attempting to load patterns from: {path.absolute()}")

    if not path.exists():
        print(f"Error: Patterns file not found.")
        return []

    patterns = list(srsly.read_jsonl(path))
    print(f"Success: Loaded {len(patterns)} patterns.")
    return patterns


@spacy.registry.callbacks("load_patterns_callback")
def make_patterns_callback():
    """Factory returning the callback function."""

    def internal_callback(nlp):
        """Actual pattern loading logic."""
        patterns_path = Path("/workspace/assets/patterns.jsonl")

        if not patterns_path.exists():
            print(f"Callback warning: Patterns not found at {patterns_path}")
            return

        try:
            ruler = nlp.get_pipe("entity_ruler")
            if len(ruler.patterns) > 0:
                print(f"Callback info: EntityRuler already has {len(ruler.patterns)} patterns. Skipping.")
                return

            print(f"Callback: Loading patterns into EntityRuler...")
            patterns = list(srsly.read_jsonl(patterns_path))
            ruler.add_patterns(patterns)
            print(f"Callback: Successfully added {len(patterns)} patterns.")
        except Exception as e:
            print(f"Callback error: {e}")
        return nlp
    return internal_callback