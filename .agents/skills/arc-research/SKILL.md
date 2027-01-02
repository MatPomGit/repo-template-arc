---
name: arc-research
description: Coordinate one bounded ARC manuscript task from article.yaml and existing Autopilot or PR state through evidence, targeted implementation, review and submission-package preparation. Use for ARC article development and continuation, not unrelated repository maintenance.
---

# ARC Research

## 1. Wybierz pracę, nie twórz drugiej kolejki

Polecenie autora i aktualny AGENTS.md właściciela mają pierwszeństwo. Research Autopilot pozostaje jedynym kontrolerem kolejki i leasingu; Dot koordynuje, Codex wykonuje złożone zmiany, HomeServer wykonuje deterministyczne obliczenia tylko w dostępnym, zatwierdzonym środowisku. Nie zakładaj dostępu ani nie uruchamiaj płatnych API.

- W pierwszej kolejności realizuj wskazany artykuł/PR lub już przydzielone zadanie. Sprawdź bieżący SHA, otwarte PR (także draft), zadanie, lease, zależności i prawa; nie powielaj pracy.
- Przy wyborze z istniejącej kolejki preferuj końcowy pakiet publikacyjny lub najbliższy osiągalny kamień milowy. Następnie badania symulacyjne albo wiarygodne dane wtórne o niskim koszcie, z realnym wkładem naukowym. Priorytet habilitacyjny lub termin autora rozstrzyga remis. Nie wybieraj po samym procencie.
- Pracuj w repozytorium kanonicznym, również dla zewnętrznych submodułów. Nie kopiuj metadanych ani źródeł prywatnych. Zachowaj lokalne limity WIP.

## 2. Minimalny kontekst

Odczytaj obowiązkowe instrukcje i stan zgodnie z polityką repozytorium. Wczytaj właściwy article.yaml, fragment manuskryptu, dowody i komentarze PR. Wyszukuj ścieżki i symbole; zamiast pełnych drzew, PDF, logów i rejestrów używaj wyników skryptów, zachowując oryginały lokalnie. Nie powtarzaj niezmienionego audytu: aktualność zweryfikuj przez SHA, manifest i zakres poprzedniego testu.

### Adaptacyjny budżet kontekstu

Wykorzystaj ujawniony tryb rozumowania i pozostały kontekst; nie zgaduj limitu. Skill nie zmienia technicznego okna modelu ani ustawień użytkownika. Przy nieznanym trybie wybierz profil według trudności zadania.

| Tryb / profil | Orientacyjny kontekst dodatkowy na iterację | Materiały |
| --- | ---: | --- |
| Instant / low / proste | 2–6 tys. tokenów | Wybrany fragment, zmiana, krótki wynik testu |
| Medium / standardowe | 6–16 tys. tokenów | Istotne sekcje, plan, zależności i testy |
| High / xhigh / złożone | 16–32 tys. tokenów, więcej tylko przy uzasadnionej potrzebie | Pełny zakres dowodów, metody, źródła i porównania |

To miękkie cele ilości dodatkowo odczytanej treści, nie gwarantowane limity modelu ani rozliczeń. Obowiązkowe instrukcje i dowody zawsze mają pierwszeństwo. Zacznij od najwęższego profilu wystarczającego dla zadania, rozszerzaj tylko po wykryciu konkretnej luki. Przy znanej pojemności zostaw zapas na rozumowanie, odpowiedź i wyniki narzędzi. Przy zbliżaniu się do limitu zakończ spójny krok i wykorzystaj checkpoint. Nie pomijaj dowodów ani recenzji dla budżetu.

### Odzyskiwanie postępu bez zapętlenia

W Instant/low podawaj agentowi jedno krótkie polecenie: ID artykułu i SHA, jedno działanie, właściwe ścieżki, kryterium odbioru. Nie doklejaj historii pracy. Po próbie bez postępu sprawdź stan plików, PR i narzędzi; nie uznawaj identycznej odpowiedzi za wykonanie. Rozróżnij przepełnienie kontekstu, błąd narzędzia, brak dostępu oraz zbyt trudne zadanie. Ponów najwyżej raz, wyłącznie po zmianie strategii: zmniejsz wejście, podziel krok lub zastosuj inny dostępny sposób. Przy przepełnieniu zapisz zwięzły checkpoint i wznów w świeżym kontekście, jeśli środowisko na to pozwala. Nie powtarzaj bez końca „spróbuj ponownie”. Po drugiej nieudanej próbie zachowaj postęp, wskaż konkretną przyczynę i przejdź do niezależnego wykonalnego kroku albo zakończ tę próbę; wyższy tryb tylko gdy dostępny i dozwolony. Nie ponawiaj niepewnego zapisu bez odczytu stanu ani nie obchodź uprawnień.

Użyj istniejących specjalistycznych skilli tylko tam, gdzie są potrzebne: gh-prepare-research-manuscript (dowody i publikacja), materialy-naukowe (treść), latex-scientific-figures (grafika), humanizer/write-as-mateusz (redakcja), gh-code-review (kod), coordinate-ai-agents (niezależny odbiór lub rzeczywiście rozłączne zadania). Brak skilla nie blokuje równoważnej pracy bezpośredniej.

## 3. Jedna iteracja, od zadania do dowodu

1. Ustal rezultat, kryterium odbioru i punkt wyjścia w istniejącym Issue lub PR.
2. Wykonaj najmniejszą kompletną zmianę pozwalającą osiągnąć rezultat. Zachowaj zamrożone protokoły, źródła, wyniki, prawa do danych i rzeczywiste deklaracje autora.
3. Uruchom odpowiednie istniejące testy, symulacje lub kompilację PDF; nie narzucaj pełnego budowania portfolio przy zmianie pojedynczego artykułu, poza wymaganym CI. Rozbieżności diagnozuj od konkretnego błędu; nie powtarzaj identycznej próby bez przyczyny.
4. Redaguj naukowy język naturalnie, zachowując znaczenie, liczby i cytowania. Sprawdź aktualne wymagania wybranego wydawcy przed pakietem zgłoszeniowym. Oddziel próbne symulacje, wtórne dane i empirię. Zweryfikuj PDF wizualnie, gdy zmienia się treść lub skład.
5. Zastosuj obowiązujący cykl E i przegląd. Na żądanie niezależnej recenzji użyj odrębnego recenzenta na dokładnym HEAD; równoległych agentów nie kieruj do tego samego pliku. Scalaj tylko w granicach udzielonej zgody i wymaganych kontroli. Nie publikuj, nie składaj do czasopisma i nie rekrutuj bez odrębnej autoryzacji.

## 4. Wznawianie i koszt

W tym samym PR uaktualnij istniejący roadmap, evidence, publication i historię article.yaml tylko w zakresie faktycznego postępu; metadata.completion_percent zmieniaj po istotnym wyniku. Nie dodawaj nowego schematu ani drugiego TODO. Zapisz krótki punkt wznowienia w istniejącym zadaniu: ID, SHA, wynik, dowód, następna czynność i istotna niewiadoma. Użyj tego zapisu przy kontynuacji; stary kontekst zastępuj nowym stanem.

Preferuj standardową prędkość i najniższy adekwatny poziom rozumowania dla rutynowych zmian; wyższy zostaw na metodologię, trudne regresje i niezależną recenzję. Nie wydawaj dodatkowych środków, nie dubluj przeglądów, nie obniżaj rzetelności w celu oszczędzania tokenów. Raportuj krótko faktyczny rezultat, testy, link do PR oraz kolejny krok. Nie przedstawiaj kompilacji ani merge jako dowodu naukowego.
