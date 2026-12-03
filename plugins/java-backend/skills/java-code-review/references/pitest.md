# Testy mutacyjne przez PIT

Wspólna procedura dla `java-code-review`, `java-code-review-on-bb`, `reviewing-java-commits` i `implementing-jira-task`.

## Kiedy

Repozytorium ma w `build.gradle` plugin `info.solidsoft.pitest` z właściwością `pitTarget` (`grep -n "pitest\|pitTarget" build.gradle`). Bez pluginu wróć do ręcznej mutacji opisanej w skillu, który tu odesłał.

## Uruchomienie

1. **Klasy do mutacji.** Zmienione pliki produkcyjne Javy z zakresu zmiany:
   `git diff --name-only <baza> <koniec> -- 'src/main/java/*.java'`.
   Ścieżkę zamień na nazwę klasy z `*` na końcu (łapie klasy wewnętrzne i lambdy):
   `src/main/java/pl/x/document/query/Foo.java` → `pl.x.document.query.Foo*`. Pomiń pliki bez logiki (sam rekord, interfejs, stałe).
2. **Komenda** w katalogu z kodem przeglądanej wersji (nie w cudzym drzewie roboczym):
   ```shell
   ./gradlew pitest -PpitTarget='<Klasa1>*,<Klasa2>*'
   ```
   Jeżeli `settings.gradle` ma właściwość `useLocalApi`, dodaj `-PuseLocalApi=false`. Domyślnie PIT pomija testy z kontekstem Springa i trwa sekundy–minuty. `-PpitSpring=true` (testy IT, jeden wątek, godziny na dużych zmianach) tylko na prośbę użytkownika.
3. **Wynik** czytaj z `build/reports/pitest/mutations.xml`. Licz tylko mutacje w liniach zmienionych przez przeglądaną zmianę (`git diff -U0 <baza> <koniec>`, nagłówki `@@ … +start,count @@`).

## Interpretacja

| Status | Co zrobić |
|---|---|
| `KILLED`, `TIMED_OUT`, `MEMORY_ERROR`, `RUN_ERROR` | Wykryta. Nic. |
| `SURVIVED` | Uwaga: testy przechodzą mimo zmienionego zachowania. Podaj `plik:linia`, opis mutacji (`description` z XML) i przypadek testowy, który by ją zabił. Waga jak brak testu reguły, której dotyczy linia. |
| `NO_COVERAGE` | Testy jednostkowe nie dotykają linii, bo regułę testuje IT. Samo w sobie to nie uwaga. Dla warunków realizujących reguły biznesowe (REG) zrób ręczną mutację z pełnym zestawem testów (z IT): odwróć warunek, uruchom testy klasy IT, przywróć plik z kopii i sprawdź `git status`. Wystarczą 2–3 najważniejsze warunki. |

## Raport

W sekcji o testach podaj: komendę, liczby dla zmienionych linii (wygenerowane / wykryte / przeżyły / bez pokrycia), listę przeżytych mutacji, wyniki ręcznych mutacji dla `NO_COVERAGE`. Gdy PIT nie zadziałał (błąd kompilacji, brak pluginu, przekroczony czas), napisz to wprost i opisz, co sprawdzono zamiast niego.

## Bezpieczeństwo

PIT mutuje bytecode w pamięci i nie zmienia plików źródłowych. Raport ląduje w `build/`, nie commituj go.
