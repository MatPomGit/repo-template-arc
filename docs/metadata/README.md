# Metadane programu ARC

Rejestry techniczne przechowują linie badawcze (`areas.json`), projekty (`projects.json`), manuskrypty (`papers.json`) i zależności (`dependencies.json`). Każdy manuskrypt ma jednego właściciela kanonicznego: `local` (ARC) albo `external` (MSC). Nie utrzymuje się równoległych rejestrów w katalogach głównych `areas/` i `portfolio/`. Adapter odczytu obsługuje starszy układ, ale odrzuca duplikaty oraz dowiązania symboliczne. Metadane nie są źródłem publicznej witryny `site/`; publiczny katalog zawiera wyłącznie jawnie zatwierdzone pozycje.
