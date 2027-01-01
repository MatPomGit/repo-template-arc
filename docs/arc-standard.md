# Wspólny standard dokumentacji ARC

Wersja 2.1.0, 2027-01-01. Źródło kanoniczne: [repo-template-arc](https://github.com/MatPomGit/repo-template-arc). Kopie lokalne tego dokumentu, config/arc-standard.json, scripts/validate_arc_standard.py, scripts/article_metadata.py, scripts/migrate_article.py oraz odpowiednie testy synchronizuje się w jednym PR na repozytorium po zmianie wersji standardu.

## Dokumentacja

Jedno źródło prawdy dla każdego faktu. README jest skierowany do czytelnika zewnętrznego, bez instrukcji edytorskich, agentowych i zaproszeń do współtworzenia. Limity Unicode określa config/arc-standard.json; lokalna polityka dokumentacji realizuje wspólne limity i zachowuje uzasadnione wyjątki dziedzinowe. README: 8000, AGENTS i ARCHITECTURE: 12000, GOVERNANCE: 7000, RESEARCH i ROADMAP: 9000, SECURITY i REPRODUCIBILITY: 10000, ADR: 6500, recenzja: 20000, publiczna strona: 6000 znaków. Wygenerowany katalog artykułów ma osobny limit 100000. Pełny manuskrypt, bibliografia, rzeczywisty protokół, kod i dane nie podlegają limitom dokumentacji administracyjnej. README manuskryptu: 10000.

## Pakiet manuskryptu

Każdy lokalny MSC ma jedno kanoniczne `article.yaml` (schemat 1), `main.tex` i `references.bib`. Nie utrzymywać osobnych paper.json, study.yaml, study.md, README.md, ROADMAP.md, journal-targets.md, CHANGELOG.md, TODO.md i RESULTS_PLAN.md po zakończeniu migracji. Katalogi nadal powstają tylko dla istniejących artefaktów: sections/, figures/, tables/, protocol/, analysis/, tests/, results/. Zachować źródła, licencje, rzeczywiste protokoły, dowody, dane i kod. Właściciela naukowego i autorów podawać zgodnie z potwierdzonym wkładem.

| Sekcja | Zawartość kanoniczna |
| --- | --- |
| metadata | ID, tytuł, obszar, właściciel, stan badań, ścieżka manuskryptu, completion_percent |
| overview | Zwięzły opis projektu |
| study.formal / study.description | Pytanie, hipotezy, projekt, estymand, analiza oraz opis metodologiczny |
| dependencies | Zależności i statusy ich weryfikacji |
| roadmap.plan / todo / results_plan | Plan wykonawczy, zadania, zależności, następny krok i pomocnicze ustalenia |
| publication.record / strategy | Etap i źródła, czasopisma, wymagania, koszty, status zgłoszenia |
| evidence | Stan dowodów, zamrożenia i statusu publikacji |
| history | Istotne wersje i decyzje naukowe; historia Git dokumentuje drobne zmiany |

Plan może zawierać Markdown jako wielowierszową wartość YAML, aby zachować szczegółowe kryteria odbioru i dowody bez narzucania jednego typu badania. Nie utrzymywać drugiej listy statusów. Odsyłacze do protokołów pozostają odsyłaczami, nie kopiami. Każde zadanie ma ID, zależności, status, rezultat, kryterium, dowód oraz następny dopuszczalny krok. Nie utożsamiać planu z wykonaniem badania.

Odczyt przez `article_metadata.py`: `read_paper`, `read_study`, `read_document` zwracają projekcje w pamięci, z obsługą zastanej struktury podczas migracji. Nie zapisywać projekcji jako kolejnych plików w pakiecie. Rejestr programu v2 może zachować sprawdzaną projekcję indeksu do chwili migracji do v3; odmienny rekord jest błędem, nie drugim źródłem prawdy. Nie zmieniono naukowego schematu v3 ani statusów dowodów.

## Szacunkowy stopień ukończenia

`metadata.completion_percent` to zaokrąglony, ekspercki szacunek 0–100 (liczba całkowita), aktualizowany po istotnym postępie na podstawie planu, dowodów, manuskryptu i przygotowania zgłoszenia. Nie jest pomiarem, udziałem ukończonych zadań, zgodą na badanie ani deklaracją gotowości. Brak danych do oceny: `null`; odczyt starszych plików bez pola pozostaje zgodny. Migracja z legacy domyślnie zapisuje `null`; projekcja legacy nie zawiera pola.

Orientacyjne poziomy: 0–10 idea; 15–25 pytanie, literatura i projekt; 30–40 wykonalny protokół, narzędzie lub pilotaż; 45–60 zweryfikowany pilotaż lub realizacja głównych analiz; 65–75 końcowe wyniki i ich interpretacja; 80–90 pełny manuskrypt oparty na dowodach i recenzja; 95 pakiet gotowy do zgłoszenia; 100 potwierdzone zgłoszenie, akceptacja lub publikacja (praca autora zakończona). Uwzględniać zakres konkretnego badania; nie utożsamiać próbnych symulacji z badaniem docelowym ani obecności PDF z ukończeniem.

## Redakcja naukowa

Stosować APA 7 jako domyślny styl cytowań i bibliografii, chyba że udokumentowane wymagania docelowego czasopisma stanowią inaczej. Nie mieszać stylów. Zalecana klasa apa7 z biblatex APA i biber albo szablon wymagany przez wydawcę. Publikacja musi mieć wersję SemVer i datę; 0.x oznacza szkic, 1.x zatwierdzoną wersję dokumentu, nie akceptację wydawcy. Stosować pełne zdania, nie używać pauz typograficznych ani krótkich pogrubionych nagłówków rozpoczynających akapit. Nie umieszczać notatek redakcyjnych w treści przeznaczonej dla czytelnika. Rysunki wektorowe, osie, jednostki, podpisy, źródła i miary niepewności stosować adekwatnie do danych. Rozróżniać hipotezy, symulacje, wyniki empiryczne oraz dowody. Brak danych, zgody, cytowania lub czasopisma oznaczać jako nieustalony; nie fabrykować informacji.

## Walidacja i migracja

1. Zidentyfikować wszystkie odbiorniki starych nazw: skrypty, walidatory, katalog, Autopilot, dashboard, AutoCzat i odwołania. Najpierw wdrożyć odczyt zgodny ze starym i nowym formatem; nie zmieniać aktywnych, przypiętych pakietów wykonawczych.
2. `python scripts/migrate_article.py --root .` wykonuje próbę bez zapisu. Sprawdza zgodność kluczy, pełną projekcję danych i zachowanie wszystkich treści Markdown. Nie rozstrzyga automatycznie rozbieżności merytorycznych.
3. `--apply` zapisuje article.yaml z pełnym odczytem kontrolnym, pozostawiając stare źródła do odbioru. `--apply --remove-legacy` dopiero po migracji konsumentów i sprawdzeniu linków; usuwa wyłącznie dziewięć uprzednio wskazanych plików. Jeśli istniejący article.yaml i stare treści różnią się, przerwać usuwanie i uzgodnić dane. Zachować historię Git.
4. `python scripts/validate_arc_standard.py --strict --report` wymaga pojedynczego article.yaml oraz braku dokumentów legacy; zwykły odczyt obsługuje przejściowo pakiety 1.x. Nie dodawać nowych pakietów w starym formacie. Zweryfikować schematy, katalogi, testy i CI przed scaleniem każdego repozytorium.

Nie zastępować zamrożonych protokołów, nie podnosić statusów naukowych. Kompilację LaTeX i walidację Pages utrzymywać jako odrębne kontrole; publikacja i zgłoszenie artykułu wymagają osobnej zgody. Zachować zero-spend i limit 4 PR / 4 gałęzie na każde ARC.
