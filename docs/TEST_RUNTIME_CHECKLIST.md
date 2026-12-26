# Checklista ręcznego testu runtime

**Powiązane zadanie:** [Issue #9](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/9)

Test wykonuj w zwykłym oknie gry, nie tylko w CI/Xvfb. Zapisuj wynik jako **PASS**, **FAIL** albo **NOT TESTED**. Nie oznaczaj punktu jako PASS bez sprawdzenia w rzeczywistym runtime.

## 1. Przygotowanie
- [ ] Uruchom python3 main.py.
- [ ] Rozpocznij nową kampanię z okrętem Orzeł i portem Gdynia.
- [ ] Rozpocznij patrol; sprawdź układ interfejsu i widoku gry.
- [ ] Zapisz commit gry i system operacyjny; zachowaj konsolę uruchomienia.

## 2. Kiosk i sterowanie pierwszoosobowe
- [ ] Wejdź do kiosku z pokładu.
- [ ] Poruszaj się w obu kierunkach i sprawdź kolizje z wyposażeniem.
- [ ] Steruj okrętem z wnętrza kiosku.
- [ ] Sprawdź peryskop i zmianę widoku optycznego.
- [ ] Wyjdź na pokład; sprawdź, czy postać nie blokuje się przy kolumnie peryskopu ani drabince.

## 3. Przedziały, włazy i drabinki
- [ ] Zejdź z kiosku do wnętrza okrętu.
- [ ] Przejdź przez dostępne przejścia między przedziałami.
- [ ] Sprawdź kolizje z torpedami, wyposażeniem i drzwiami.
- [ ] Otwórz i zamknij dostępne włazy; sprawdź wejście i zejście po drabinkach.
- [ ] Powtórz przejścia po alarmie lub zmianie stanu okrętu, jeśli dostępne.

## 4. Torpedy — pełna procedura ręczna
W przedziale torpedowym sprawdź osobno wyrzutnie dziobowe i rufowe.
- [ ] Otwórz stanowisko torpedowe.
- [ ] Naciśnij B: wyrzutnia ma zostać zalana, menu portu nie może się otworzyć.
- [ ] Naciśnij U, aby uzbroić wyrzutnię, a następnie oddaj strzał Spacją lub przyciskiem ekranowym.
- [ ] Potwierdź zmniejszenie liczby załadowanych torped.
- [ ] Naciśnij R, aby rozpocząć ręczne przeładowanie.
- [ ] Obserwuj marynarza: powinien dojść do magazynu, podnieść torpedę i przenieść ją do wyrzutni.
- [ ] Potwierdź, że amunicja zmienia stan dopiero po zakończeniu zadania.
- [ ] Naciśnij ponownie B: nowa torpeda wymaga osobnego zalania.
- [ ] Powtórz procedurę dla wyrzutni rufowej.
- [ ] Sprawdź brak amunicji i brak dostępnego marynarza; oczekuj czytelnego komunikatu, nie błędu.

## 5. Nawigacja i porty
Wykonuj po scaleniu PR #45.
- [ ] Autopilot Gdynia–Gdańsk: tor ruchu nie może przecinać lądu.
- [ ] Autopilot Gdynia–Scapa Flow: sprawdź podejście przez Hoxa Sound.
- [ ] Autopilot Scapa Flow–Gdynia: sprawdź wyjście przez Hoxa Sound i powrót na Bałtyk.
- [ ] Autopilot Gdańsk–Gdynia: sprawdź trasę powrotną bez przecięcia lądu.
- [ ] Sprawdź trasy do Świnoujścia i Lizbony.
- [ ] Przerwij autopilota ręcznie i ponownie przejmij sterowanie.
- [ ] Sprawdź prawidłowy stan kampanii po dopłynięciu do portu.

## 6. Zapis i odczyt
- [ ] Zapisz kampanię po przeładowaniu torped.
- [ ] Wczytaj zapis i sprawdź pozycję, port, amunicję, zalanie i stan wyrzutni.
- [ ] Sprawdź, czy po wczytaniu nie ma zdublowanych zadań marynarzy ani błędnych animacji.

## 7. Wyniki
| Test | Wynik (PASS/FAIL/NOT TESTED) | Uwagi / współrzędne / komunikat |
|---|---|---|
| Kiosk i sterowanie z wnętrza |  |  |
| Wyjście na pokład |  |  |
| Przejścia, włazy i drabinki |  |  |
| Kolizje wyposażenia |  |  |
| Torpedy dziobowe i rufowe |  |  |
| Ręczne przeładowanie przez marynarza |  |  |
| Autopilot Gdynia–Gdańsk |  |  |
| Autopilot Gdynia–Scapa Flow |  |  |
| Zapis i odczyt kampanii |  |  |

### Raport błędu
Zapisz commit i system operacyjny, kroki odtworzenia, oczekiwane i rzeczywiste zachowanie, współrzędne lub przedział, pełny traceback/log oraz zrzut ekranu, jeśli pomaga.
