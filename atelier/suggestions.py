"""Combine real closet items without materializing the full Cartesian product."""

import re
import unicodedata
from math import prod

from django.core.paginator import Paginator

from .models import Item

CATEGORIES = {
    "parte de cima": set(
        "c po t s camisa camisas camiseta camisetas polo polos sueter sueteres blusa blusas regata regatas moletom".split()
    ),
    "parte de baixo": set(
        "p b calca calcas bermuda bermudas shorts short jeans saia saias".split()
    ),
    "calçado": set(
        "f calcado calcados tenis sapato sapatos bota botas mocassim mocassins sandalia sandalias sneaker sneakers sapatilha chinelo".split()
    ),
}


def group(category: str):
    normalized = (
        unicodedata.normalize("NFKD", category.casefold())
        .encode("ascii", "ignore")
        .decode()
    )
    words = set(re.findall("[a-z]+", normalized))
    for label, aliases in CATEGORIES.items():
        if aliases & words:
            return label
    return None


def suggestions(items, number):
    groups: dict[str, list[Item]] = {label: [] for label in CATEGORIES}
    for item in items:
        label = group(item.category)
        if label:
            groups[label].append(item)
    missing = [label for label, choices in groups.items() if not choices]
    tops, bottoms, shoes = groups.values()
    total = prod(map(len, groups.values()))
    page = Paginator(range(total), 6).get_page(number)
    combinations = []
    for index in page:
        pair, shoe = divmod(index, len(shoes))
        top, bottom = divmod(pair, len(bottoms))
        combinations.append((tops[top], bottoms[bottom], shoes[shoe]))
    return {"missing": missing, "options": combinations, "pagination": page}
