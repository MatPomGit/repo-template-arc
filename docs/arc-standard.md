# Wspólny standard dokumentacji ARC

Wersja 1.1.0, 2026-11-30. Źródło kanoniczne: [repo-template-arc](https://github.com/MatPomGit/repo-template-arc). Kopie lokalne tego dokumentu, config/arc-standard.json, scripts/validate_arc_standard.py i tests/test_arc_standard.py synchronizuje się w jednym PR na repozytorium po zmianie wersji standardu.

## Dokumentacja

Jedno źródło prawdy dla każdego faktu. README jest skierowany do czytelnika zewnętrznego, bez instrukcji edytorskich, agentowych i zaproszeń do współtworzenia. Limity Unicode określa config/arc-standard.json; lokalna polityka dokumentacji realizuje wspólne limity i zachowuje uzasadnione wyjątki dziedzinowe. README: 8000, AGENTS i ARCHITECTURE: 12000, GOVERNANCE: 7000, RESEARCH i ROADMAP: 9000, SECURITY i REPRODUCIBILITY: 10000, ADR: 6500, recenzja: 20000, publiczna strona: 6000 znaków. Wygenerowany katalog artykułów ma osobny limit 100000. Pełny manuskrypt, bibliografia, rzeczywisty protokół, kod i dane nie podlegają limitom dokumentacji administracyjnej. README manuskryptu: 10000.

## Pakiet manuskryptu

Nowa własna praca ma jeden globalny identyfikator MSC, jedno repozytorium kanoniczne oraz main.tex, README.md, references.bib, study.md, study.yaml, journal-targets.md i CHANGELOG.md; przy schemacie v3 także paper.json. Katalogi sections/, figures/, tables/, protocol/, analysis/, tests/ i results/ tworzy się, gdy są potrzebne. Pliki study.md i study.yaml mają odpowiednio rolę opisu dla człowieka i formalnego planu; nie utrzymywać dwóch sprzecznych definicji. Właściciela naukowego Mateusz Pomianek należy jawnie wskazać w nowych własnych pracach; potwierdzonych autorów i współautorów zapisywać zgodnie z wkładem, bez przypisywania autorstwa prac zewnętrznych. Schemat v3 i statusy dowodów pozostają obowiązujące.

## Plan wykonawczy manuskryptu

Każda lokalna praca MSC ma kanoniczny plan wykonawczy: domyślnie ROADMAP.md, alternatywnie istniejący niepusty plik Markdown w pakiecie wskazany w jednowierszowym ROADMAP.md w postaci `Plan: [kanoniczny plan](ścieżka.md)`. Odsyłacz nie powiela treści. Plan identyfikuje indywidualne zadania, zależności, statusy, mierzalne rezultaty, kryteria odbioru, dowody i następny dopuszczalny krok; odsyła do istniejących Issues zamiast powielać kolejkę. Dla IDEA/HOLD stosować GO/NO-GO i zachować wymagane zgody. Nie wymuszać pełnego cyklu empirycznego dla prac teoretycznych lub technicznych. Plan zewnętrznego MSC pozostaje u właściciela; lokalny indeks nie jest pakietem manuskryptu.

Walidator offline sprawdza obecność niepustego planu lub poprawność lokalnego odsyłacza, nie potwierdza jakości naukowej ani statusu zadań w GitHub. Odsyłacz musi wskazywać zwykły niepusty plik Markdown wewnątrz tego samego pakietu, bez symlinków i kolejnych odsyłaczy. Plan oparty na Issues może zawierać ich zweryfikowane odnośniki i lokalny punkt wznowienia. Przy migracji zachować udokumentowane zastane wyjątki per ścieżka; brak ROADMAP.md można wpisać tylko dla faktycznie istniejącego historycznego pakietu, z usunięciem wyjątku po uzupełnieniu. W trybie strict wyjątki nie obowiązują. Nie propagować nowej wersji do innych ARC bez ich lokalnej rekonsyliacji.

## Redakcja naukowa

Stosować APA 7 jako domyślny styl cytowań i bibliografii, chyba że udokumentowane wymagania docelowego czasopisma stanowią inaczej. Nie mieszać stylów. Zalecana klasa apa7 z biblatex APA i biber albo szablon wymagany przez wydawcę. Publikacja musi mieć wersję SemVer i datę; 0.x oznacza szkic, 1.x zatwierdzoną wersję dokumentu, nie akceptację wydawcy. Stosować pełne zdania, nie używać pauz typograficznych ani krótkich pogrubionych nagłówków rozpoczynających akapit. Nie umieszczać notatek redakcyjnych w treści przeznaczonej dla czytelnika. Rysunki wektorowe, osie, jednostki, podpisy, źródła i miary niepewności stosować adekwatnie do danych. Rozróżniać hipotezy, symulacje, wyniki empiryczne oraz dowody. Brak danych, zgody, cytowania lub czasopisma oznaczać jako nieustalony; nie fabrykować informacji.

## Walidacja i migracja

python scripts/validate_arc_standard.py kontroluje strukturę i wspólne budżety offline. Opcja --report pokazuje istniejące braki, --strict wymaga pełnej struktury także dla historycznych prac. W CI test regresji blokuje nowe braki, a config/arc-standard-legacy.json zawiera wyłącznie zastane wyjątki per ścieżka; po uzupełnieniu pliku usuwa się jego wyjątek. Nie dodawać wyjątków dla nowych prac ani nie podnosić statusu naukowego na podstawie obecności plików. Nie zastępować historycznych źródeł lub zamrożonych protokołów. Kompilację LaTeX i walidację Pages utrzymywać jako odrębne kontrole; publikacja i zgłoszenie artykułu wymagają osobnej zgody. Zachować bezpieczeństwo i zero-spend; nie wykonywać niezaufanego kodu na stałym runnerze. Limit WIP wynosi 4 PR i 4 aktywne gałęzie na każde ARC niezależnie, bez sumowania portfela.
