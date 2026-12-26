# Checklista ręcznego testu runtime

**Powiązane zadanie:** [Issue #9](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/9)

Test wykonuj w zwykłym oknie gry, nie tylko w CI/Xvfb. Zapisuj wynik każdego punktu jako **PASS**, **FAIL** albo **NOT TESTED**. Nie oznaczaj całego zadania jako zakończonego, dopóki nie przejdziesz wymaganych punktów w rzeczywistym runtime.

## 1. Przygotowanie

- [ ] Uruchom python3 main.py.
- [ ] Rozpocznij nową kampanię z okrętem Orzeł i portem początkowym Gdynia.
- [ ] Rozpocznij patrol i sprawdź, czy widok gry oraz interfejs nie nakładają się.
- [ ] Zapisz wersję/commit gry i system operacyjny.
- [ ] Otwórz konsolę uruchomienia, aby zachować ewentualne tracebacki.

## 2. Kiosk i sterowanie pierwszoosobowe

- [ ] Wejdź do kiosku z pokładu.
- [ ] Sprawdź ruch postaci w obu kierunkach i kolizje z wyposażeniem.
- [ ] Sprawdź sterowanie okrętem z wnętrza kiosku.
- [ ] Sprawdź peryskop i zmianę widoku optycznego.
- [ ] Wyjdź z kiosku na pokład.
- [ ] Sprawdź, czy postać nie blokuje się przy kolumnie peryskopu ani przy drabince.

## 3. Przedziały, włazy i drabinki

- [ ] Zejdź z kiosku do wnętrza okrętu.
- [ ] Przejdź przez wszystkie dostępne przejścia między przedziałami.
- [ ] Sprawdź kolizje z torpedami, wyposażeniem i drzwiami.
- [ ] Otwórz i zamknij dostępne włazy.
- [ ] Sprawdź wejście i zejście po drabinkach.
- [ ] Powtórz przejścia po zmianie stanu okrętu (np. alarm lub zalanie, jeśli dostępne).
- [ ] Upewnij się, że nie można utknąć w geometrii po animacji przejścia.

## 4. Torpedy — pełna procedura ręczna

W przedziale torpedowym sprawdź osobno wyrzutnie dziobowe i rufowe.

- [ ] Otwórz stanowisko torpedowe.
- [ ] Naciśnij B i potwierdź, że wyrzutnia zostaje zalana, a menu portu się nie otwiera.
- [ ] Naciśnij U, aby uzbroić wyrzutnię.
- [ ] Oddaj strzał przyciskiem ekranowym lub Spacją.
- [ ] Potwierdź, że liczba załadowanych torped zmniejszyła się.
- [ ] Naciśnij R, aby rozpocząć ręczne przeładowanie.
- [ ] Obserwuj marynarza: powinien dojść do magazynu, podnieść torpedę i przenieść ją do wyrzutni.
- [ ] Potwierdź, że amunicja zmienia stan dopiero po zakończeniu zadania.
- [ ] Naciśnij ponownie B i potwierdź, że nowa torpeda wymaga osobnego zalania.
- [ ] Powtórz procedurę dla wyrzutni rufowej.
- [ ] Sprawdź, czy brak torped w magazynie lub brak dostępnego marynarza daje czytelny komunikat zamiast błędu.

## 5. Nawigacja i porty

Wykonuj po scaleniu poprawki nawigacji z PR #45.

- [ ] Ustaw autopilota z Gdyni do Gdańska.
- [ ] Obserwuj tor ruchu i sprawdź, czy okręt nie przecina lądu ani nie zatrzymuje się przed przeszkodą.
- [ ] Ustaw autopilota z Gdyni do Scapa Flow.
- [ ] Sprawdź podejście przez Hoxa Sound i wejście do portu.
- [ ] Sprawdź trasę do Świnoujścia i Lizbony.
- [ ] Sprawdź ręczne przerwanie autopilota i ponowne przejęcie sterowania.
- [ ] Sprawdź, czy po dopłynięciu do portu stan kampanii i pozycja są prawidłowe.

## 6. Zapis i odczyt

- [ ] Zapisz kampanię po przeładowaniu torped.
- [ ] Wczytaj zapis.
- [ ] Potwierdź zachowanie pozycji, portu, amunicji, stanu zalania i stanu wyrzutni.
- [ ] Sprawdź, czy po wczytaniu nie pojawiają się zdublowane zadania marynarzy ani nieprawidłowe animacje.

## 7. Wyniki i logi

| Test | Wynik (PASS/FAIL/NOT TESTED) | Uwagi / współrzędne / komunikat |
|---|---|---|
| Kiosk i sterowanie z wnętrza |  |  |
| Wyjście na pokład |  |  |
| Przejścia, włazy i drabinki |  |  |
| Kolizje wyposażenia |  |  |
| Torpedy dziobowe |  |  |
| Torpedy rufowe |  |  |
| Ręczne przeładowanie przez marynarza |  |  |
| Autopilot Gdynia–Gdańsk |  |  |
| Autopilot Gdynia–Scapa Flow |  |  |
| Zapis i odczyt kampanii |  |  |

### Zgłoszenie błędu

Dla każdego błędu zapisz:
1. commit gry i system operacyjny,
2. dokładne kroki od uruchomienia do błędu,
3. oczekiwane zachowanie,
4. rzeczywiste zachowanie,
5. współrzędne lub nazwę przedziału/stanowiska,
6. pełny traceback albo log z konsoli,
7. zrzut ekranu, jeśli pomaga odtworzyć problem.

**Status końcowy:** nie wpisuj PASS dla punktu, którego nie sprawdzono w rzeczywistym oknie gry.
