# Historia zmian

## Unreleased
- Uproszczono strukturę KISS: dokumentacja aparatury i oprogramowania w `docs/`, przykłady w `tests/fixtures/`, brak osobnych katalogów audytów i pustych szablonów.

## 0.2.0 (robocza rewizja, bez wydania)

- Standard ARC 2.0: jeden article.yaml, migrator z kontrolą zachowania treści, zgodny odczyt starszych pakietów i tryb ścisły.

## Zmiany robocze (bez wydania szablonu)

- Dodano izolowany test pełnego przebiegu CLI oraz kontrolę braku niezamierzonej publikacji MSC.
- Migrator odrzuca niespójne rejestry schematu 2 zamiast zwracać fałszywe `ALREADY_V2`.
- Oddzielono numer schematu danych od numeru rewizji szablonu. Starsze metadane pozostają obsługiwane.
- Numer `0.1.0` oznacza roboczą rewizję szablonu, nie dowodzi istnienia tagu ani GitHub Release.

Nie ma potwierdzonej historii wydań szablonu 1.x ani 2.x. Nie odtwarzamy fikcyjnych wydań.
