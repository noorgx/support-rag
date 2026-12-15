from functools import lru_cache

from lingua import Language, LanguageDetectorBuilder

LANGS = [Language.ENGLISH, Language.SPANISH, Language.GERMAN, Language.FRENCH, Language.PORTUGUESE, Language.ARABIC, Language.ITALIAN, Language.DUTCH]


@lru_cache(maxsize=1)
def _detector():
    return LanguageDetectorBuilder.from_languages(*LANGS).with_minimum_relative_distance(0.1).build()


def detect(text: str) -> str:
    lang = _detector().detect_language_of(text)
    return lang.iso_code_639_1.name.lower() if lang else "en"
