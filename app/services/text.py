"""Small text helpers shared by the parser and the categorizer."""


def normalize(text: str) -> str:
    """Lower-case, fold ё→е and collapse whitespace so matching is forgiving."""
    return " ".join(text.casefold().replace("ё", "е").split())
