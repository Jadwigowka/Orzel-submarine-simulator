# Poradnik współpracy wielu AI – ORP Orzeł

## 1. Cel i zasady

Ten dokument określa, jak kilka asystentów AI może równolegle pomagać przy rozwoju gry bez nadpisywania pracy innych, rozbijania architektury i wprowadzania sprzecznych zmian.

**Repozytorium:** https://github.com/Jadwigowka/Orzel-submarine-simulator  
**Główna gałąź:** `main`  
**Silnik i wersja:** Python + Arcade 3.3.3

Zasady obowiązkowe:

1. Jedno zadanie ma jednego właściciela AI. Pozostałe AI mogą robić przegląd, ale nie powinny równolegle implementować tego samego zakresu.
2. Przed rozpoczęciem pracy AI sprawdza aktualny `main`, plan rozwoju, powiązane pliki, testy i otwarte PR-y.
3. Nie wolno zakładać, że kod wygląda tak jak w poprzedniej rozmowie. Zawsze pobierz aktualny plik z repozytorium.
4. Nie zmieniamy silnika, nie przepisujemy gry od zera i nie usuwamy działających funkcji bez osobnej decyzji właściciela projektu.
5. Każde AI pracuje na osobnej gałęzi i tworzy PR do `main`. Nie wolno kilku AI równocześnie wypychać zmian na `main`.
6. Każdy PR powinien mieć wąski zakres, testy, opis zmienionych plików, instrukcję ręcznego sprawdzenia i listę znanych ograniczeń.
7. AI nie może deklarować, że gra działa w runtime, jeśli uruchomiło jedynie testy automatyczne lub kompilację.
8. Nie wolno dodawać nowych bibliotek ani zmieniać publicznych interfejsów bez uzasadnienia i opisania wpływu.
9. Nie wolno modyfikować plików należących do innego aktywnego zadania. Jeśli zmiana jest konieczna, najpierw uzgodnij ją z właścicielem zadania.
10. Ostateczne decyzje, kolejność prac i scalanie PR-ów należą do właściciela projektu.

## 2. Role AI

### AI-1 – Koordynator i architekt

- Dzieli duże cele na małe, numerowane zadania.
- Sprawdza zależności i kolejność prac.
- Przydziela dokładnie jednego właściciela każdemu zadaniu.
- Uzgadnia kontrakty między systemami przed implementacją.
- Pilnuje, by zakres PR-u nie wykraczał poza przydzielone zadanie.
- Nie powinien równolegle przepisywać kodu implementowanego przez inne AI.

### AI-2 – Mechaniki i logika symulacji

- Odpowiada za reguły gry, stan kampanii, uzbrojenie, zalewanie, pompy, śluzy, uszkodzenia i logistykę.
- Implementuje logikę niezależną od grafiki, jeśli to możliwe.
- Dodaje testy jednostkowe i migracje zapisów.
- Nie tworzy samodzielnie nowych animacji ani nie zmienia układu wnętrza.

### AI-3 – Wnętrze 3D, GUI i interakcje

- Odpowiada za wygląd wnętrza, stanowiska, modele, oświetlenie, animacje interfejsu i interakcje gracza.
- Zachowuje istniejące sterowanie i geometrię, chyba że zadanie wyraźnie dotyczy ich zmiany.
- Uzgadnia z AI-2, jakie dane i akcje udostępnia logika.
- Nie implementuje alternatywnego systemu symulacji.

### AI-4 – Załoga, nawigacja NPC i animacje czynności

- Odpowiada za poruszanie marynarzy, omijanie przeszkód, przydziały stanowisk i widoczne czynności.
- Implementuje animacje przeładunku torped oraz obsługi działa.
- Korzysta z ustalonych przez AI-2 poleceń i stanów, zamiast zmieniać reguły symulacji.
- Nie zmienia samodzielnie geometrii wnętrza ani zapisu kampanii.

### AI-5 – Testy, audyt i kontrola jakości

- Analizuje błędy i przygotowuje testy regresji.
- Sprawdza zgodność implementacji z planem i kontraktami.
- Uruchamia testy dostępne w środowisku oraz sprawdza CI.
- Wykonuje przegląd PR i zgłasza problemy; nie poprawia po cichu kodu właściciela zadania.
- Wyraźnie rozdziela: testy automatyczne, CI i ręczny test w oknie gry.

### AI-6 – Dokumentacja i historia projektu

- Utrzymuje plan rozwoju, instrukcje, opisy mechanik i listy sterowania.
- Aktualizuje dokumentację po scaleniu funkcji.
- Nie opisuje funkcji jako gotowej, jeśli istnieje tylko prototyp lub otwarty PR.
- Nie zmienia kodu gry, chyba że otrzyma osobne zadanie.

## 3. Numerowany podział zadań

Numery są stałymi identyfikatorami. W PR-ze, commitach i raportach należy podawać numer zadania, np. `[Z-03]`. Jedno zadanie może być podzielone na mniejsze podzadania, np. `Z-03.1`.

### Etap A – stabilność i dokumentacja

| ID | Zadanie | Właściciel | Współpraca |
|---|---|---|---|
| Z-01 | Ręczny test runtime: kiosk, włazy, drabinki, kolizje i stanowiska | AI-5 | Właściciel projektu uruchamia grę i przekazuje wyniki |
| Z-02 | Audyt dokumentacji, instrukcji uruchamiania i sterowania | AI-6 | AI-5 weryfikuje zgodność z kodem |
| Z-03 | Uporządkowanie logów błędów i listy znanych problemów | AI-5 | AI-6 zapisuje wyniki |

### Etap B – wnętrze i systemy okrętowe

| ID | Zadanie | Właściciel | Współpraca |
|---|---|---|---|
| Z-04 | Poprawa jakości wizualnej wnętrza bez naruszania działającego układu | AI-3 | AI-5 testuje kolizje |
| Z-05 | Kontekstowe GUI i interakcje urządzeń | AI-3 | AI-2 definiuje akcje i stany |
| Z-06 | Kiosk jako pełne stanowisko sterowania | AI-3 | AI-2 dostarcza logikę sterowania |
| Z-07 | Animacje włazów, drabinek i przejść na pokład | AI-3 | AI-5 sprawdza blokady i kolizje |
| Z-08 | Śluzy i odcinanie zalanych przedziałów | AI-2 | AI-3 tworzy interfejs; AI-5 testuje |
| Z-09 | Pompy i wentylatory | AI-2 | AI-3 tworzy stanowiska i GUI |
| Z-10 | Profilowanie i optymalizacja wnętrza 3D | AI-3 | AI-5 mierzy i porównuje wyniki |

### Etap C – załoga i uzbrojenie

| ID | Zadanie | Właściciel | Współpraca |
|---|---|---|---|
| Z-11 | Usprawnienie nawigacji marynarzy i omijania przeszkód | AI-4 | AI-5 przygotowuje testy ruchu |
| Z-12 | Fizyczne przeładowywanie torped przez marynarzy — ZAKOŃCZONE, integracja schedulera PR #57 | AI-4 | AI-2 udostępnia bezpieczną operację przeładowania; AI-3 pokazuje postęp |
| Z-13 | Obsada i czynności załogi przy dziale pokładowym | AI-4 | AI-2 definiuje stany działa; AI-3 GUI |
| Z-14 | Przydziały stanowisk i rozkazy załogi | AI-4 | AI-2 określa wpływ obsady na mechaniki |
| Z-15 | Reakcje załogi na awarie, pożary i zalania | AI-4 | AI-2 udostępnia zdarzenia; AI-5 testuje |

### Etap D – walka i kampania

| ID | Zadanie | Właściciel | Współpraca |
|---|---|---|---|
| Z-16 | Dopracowanie działa: celowanie, ładowanie i interfejs | AI-2 | AI-3 GUI; AI-4 obsługa przez załogę |
| Z-17 | Czytelny stan magazynu, wyrzutni i procedur torpedowych | AI-2 | AI-3 GUI; AI-4 animacje |
| Z-18 | Wykrywanie i identyfikacja kontaktów | AI-2 | AI-3 prezentacja taktyczna |
| Z-19 | Audyt alarmów lotniczych i ataków samolotów | AI-2 | AI-5 testy scenariuszy |
| Z-20 | Spójność uszkodzeń i raportów po walce | AI-2 | AI-5 testy regresji |
| Z-21 | Konwoje, eskorty, patrole i ruch jednostek | AI-2 | AI-5 testy symulacji |
| Z-22 | Porty, bazy i interakcje po zacumowaniu | AI-2 | AI-3 GUI i obiekty świata |
| Z-23 | Odzyskiwanie zasobów z wraków i przejętych statków | AI-2 | AI-3 interfejs ładowni |
| Z-24 | Zaopatrzenie, naprawy i uzupełnianie zapasów | AI-2 | AI-3 interfejs portowy |
| Z-25 | Spójność czasu, pogody i zapisu kampanii | AI-2 | AI-5 testy zapisu i odczytu |

### Etap E – grafika i wydajność

| ID | Zadanie | Właściciel | Współpraca |
|---|---|---|---|
| Z-26 | Pomiar FPS i czasu klatek w rzeczywistym runtime | AI-5 | Właściciel projektu dostarcza wyniki ze swojego sprzętu |
| Z-27 | Optymalizacja renderowania sceny zewnętrznej i wnętrza | AI-3 | AI-5 porównuje pomiary |
| Z-28 | Woda, mgła, deszcz, oświetlenie i efekty uszkodzeń | AI-3 | AI-5 kontrola wydajności |
| Z-29 | Dźwięki urządzeń, alarmów, maszyn i załogi | AI-3 | AI-6 dokumentuje ustawienia |

### Etap F – zawartość niskiego priorytetu

| ID | Zadanie | Właściciel | Współpraca |
|---|---|---|---|
| Z-30 | Kolejne polskie okręty podwodne | AI-2 | AI-3 modele i GUI |
| Z-31 | Historyczne scenariusze i alternatywne kampanie | AI-2 | AI-6 dokumentacja historyczna |
| Z-32 | Edytor misji | AI-3 | AI-2 format danych |
| Z-33 | Bardziej zaawansowane AI jednostek | AI-2 | AI-5 testy zachowań |
| Z-34 | Długie kampanie, wydarzenia losowe i modowanie | AI-2 | AI-3 narzędzia; AI-6 dokumentacja |

### Etap G – multiplayer (dopiero po stabilizacji)

| ID | Zadanie | Właściciel | Współpraca |
|---|---|---|---|
| Z-35 | Oddzielenie logiki symulacji od prezentacji | AI-1 | AI-2 i AI-3 |
| Z-36 | Projekt serwera autorytatywnego i synchronizacji | AI-1 | AI-2 |
| Z-37 | Kilku graczy na jednym okręcie | AI-1 | AI-2, AI-3 i AI-4 |
| Z-38 | Kilka okrętów na wspólnej mapie | AI-1 | AI-2 |
| Z-39 | Rozłączenia, ponowne dołączanie i zapis sesji | AI-1 | AI-2, AI-5 |

### 3a. Aktualny stan i nowe zadania (26.12.2026)

**Scalone i zamknięte:**
- [x] Z-40 — dwa zbiorniki balastowe, trym, procedury zanurzania/przedmuchu i zapis kampanii; PR #55.
- [x] Z-40.1 — zużycie hydrauliki zależne od rzeczywistego ruchu zbiorników; PR #56.
- [x] Fundament Z-41 — `CrewTaskScheduler`, kwalifikacje, rezerwacje, kolejka, przerwanie/wznowienie i zapis; PR #52.
- [x] Z-41.1 — integracja ręcznego przeładunku torped z schedulerem; PR #57.
- [x] Z-12 — fizyczny przeładunek torped przez marynarzy; wcześniejsza implementacja i integracja #57.
- [x] Analiza bazowa UBOAT — raport `docs/ANALIZA_UBOAT.md`; Issue #11 zamknięte. Dalsze kwerendy historyczne pozostają w planie.

**Nadal otwarte:**
- Z-01 / Issue #9 — ręczny test runtime w zwykłym oknie gry.
- QA / Issue #53 — pełny test zintegrowanej wersji.
- Z-42 / Issue #15 — ręczny TDC i niepewność danych kontaktu.
- Z-43 / Issue #17 — rozwój kampanii.
- Z-44 / Issue #19 — porty i usługi zależne od kontroli historycznej.
- Z-45 / Issue #21 — osiem historycznych przedziałów wodoszczelnych.

**Nowe, rozdzielone integracje schedulera:**
| ID | Zadanie | Właściciel | Zależności | Śledzenie |
|---|---|---|---|---|
| Z-46 | Integracja pomp z systemem zadań załogi | AI-2 | Z-41, Z-40 | [Issue #58](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/58) |
| Z-47 | Integracja napraw okrętu z systemem zadań załogi | AI-2 | Z-41, model uszkodzeń | [Issue #59](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/59) |
| Z-48 | Integracja obsługi działa pokładowego z systemem zadań załogi | AI-4 | Z-41, istniejące GUI i model działa | [Issue #60](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/60) |

**Kolejność:** Z-46 → Z-47 → Z-48. Każde zadanie ma osobny branch i PR. Branch powstaje z aktualnego `main`; przed scaleniem wymagane są zielone testy/CI, review diffu i porównanie `main...branch` z `behind_by=0`. Nie prowadzić dwóch integracji modyfikujących te same pliki równolegle.

**Status Z-46 / Issue #58:** Pracownik 1 prowadzi implementację na `feat/crew-task-scheduler-pump-integration`. Symulacja i wnętrze korzystają ze wspólnej instancji `CrewTaskScheduler`; wydajność pracy marynarza jest dodawana per przedział w jednym wywołaniu modelu zalewania. Bazowa wydajność pomp pozostaje zgodna ze starszymi kampaniami. Zmiany oczekują na testy CI i przegląd.

**Stan gałęzi testowej:** `test/manual-all-changes-v2` jest zsynchronizowana z `main` na commicie `65ee1efdeae65a39237bd6cf1ebc69e0ad93f3c4` (0 ahead / 0 behind). Ręczny test runtime nadal nie został wykonany.

## 4. Jak AI mają współpracować

### Krok 1 – Przydział

Koordynator wybiera jedno zadanie z tabeli i zapisuje:
- ID zadania;
- właściciela AI;
- cel i kryteria akceptacji;
- pliki, których można dotykać;
- pliki wyłączone z zakresu;
- zależności od innych zadań.

### Krok 2 – Rozpoznanie

AI-właściciel przed kodowaniem:
1. pobiera aktualny `main`;
2. sprawdza plan i ostatnie commity;
3. czyta pliki powiązane z zadaniem;
4. sprawdza istniejące testy;
5. przedstawia krótki plan zmian i ryzyka.

### Krok 3 – Kontrakt między systemami

Jeśli zadanie wymaga współpracy kilku ról, najpierw ustalają kontrakt. Przykład dla przeładowania torped:
- AI-2: jedna operacja domenowa rozpoczyna i kończy przeładowanie oraz pilnuje zapasu i stanu wyrzutni;
- AI-4: wybiera marynarza, wyznacza trasę i odtwarza czynność przenoszenia torpedy;
- AI-3: pokazuje postęp, stan magazynu i komunikaty;
- AI-5: testuje brak zapasu, zajętą wyrzutnię, przerwanie czynności, zapis i odczyt.

AI-4 nie może samodzielnie zmniejszać zapasu torped poza ustaloną operacją AI-2. Animacja nie może powodować podwójnego zużycia torpedy.

### Krok 4 – Implementacja

1. AI tworzy własną gałąź, np. `feature/z-12-crew-torpedo-loading`.
2. Zmienia tylko uzgodniony zakres.
3. Dodaje lub aktualizuje testy.
4. Uruchamia testy i kontrolę składni.
5. Opisuje, czego nie udało się sprawdzić.

### Krok 5 – Przegląd i integracja

- AI-5 sprawdza poprawność i regresje.
- AI-1 sprawdza zgodność architektury i zakresu.
- Właściciel projektu decyduje o scaleniu.
- Po scaleniu AI-6 aktualizuje plan i dokumentację.
- Następne zadanie rozpoczyna się na podstawie nowego `main`, a nie starej kopii.

## 5. Zasady pracy równoległej

Można równolegle prowadzić zadania tylko wtedy, gdy ich pliki i interfejsy nie kolidują.

**Przykład bezpiecznej równoległości:**
- AI-2: logika pomp i śluz w osobnych modułach;
- AI-3: niezależna poprawa materiałów wnętrza;
- AI-5: testy istniejących kolizji.

**Przykład niebezpiecznej równoległości:**
- dwa AI edytują ten sam plik obsługi wyrzutni;
- AI-2 zmienia strukturę zapisu, gdy AI-4 zapisuje do niej animację;
- AI-3 i AI-4 niezależnie zmieniają pozycje i geometrię tych samych przedziałów.

Jeśli kilka zadań wymaga tego samego pliku, wykonuj je kolejno albo najpierw wydziel wspólny moduł w osobnym PR-ze.

## 6. Szablon polecenia dla AI

Skopiuj i uzupełnij ten szablon przy przydzielaniu zadania:

> Pracujesz nad repozytorium `Jadwigowka/Orzel-submarine-simulator`.
>
> Twoja rola: **[AI-2 / AI-3 / AI-4 / AI-5 / AI-6]**.  
> Numer zadania: **[Z-XX]**.  
> Cel: **[konkretny rezultat]**.
>
> Najpierw pobierz aktualny `main` i przeczytaj `docs/PLAN_ROZWOJU.md` oraz `docs/KOOPERACJA_AI.md`. Sprawdź powiązane pliki, testy i otwarte PR-y.
>
> Nie zmieniaj silnika ani niezwiązanych funkcji. Nie nadpisuj pracy innych AI. Jeśli potrzebujesz zmiany poza swoim zakresem, opisz zależność zamiast samodzielnie rozszerzać zadanie.
>
> Pracuj na osobnej gałęzi `feature/z-xx-krotki-opis`. Dodaj testy. Utwórz PR do `main`.
>
> W raporcie podaj: zmienione pliki, zachowanie przed i po zmianie, testy wraz z wynikami, ograniczenia, instrukcję ręcznego sprawdzenia oraz link do PR. Nie twierdź, że test runtime przeszedł, jeśli nie uruchomiłeś gry w środowisku graficznym.

## 7. Niezmienniki projektu

Każde AI musi zachować następujące decyzje, dopóki właściciel projektu ich nie zmieni:

- Silnik pozostaje Python + Arcade 3.3.3.
- Nie przepisujemy gry od zera.
- Nie usuwamy działających funkcji przy okazji niezwiązanych zmian.
- Szybkie strzelanie torpedami bez dodatkowego cooldownu pozostaje dozwolone.
- Wyrzutnie dziobowe i rufowe są obsługiwane niezależnie.
- Ręczne przeładowanie, zalewanie i uzbrajanie pozostają odrębnymi etapami.
- Zachowujemy zgodność starszych zapisów kampanii.
- Nie uznajemy braku widoczności statku z peryskopu za zgłoszony błąd do naprawy.
- Multiplayer pozostaje ostatnim etapem, po ustabilizowaniu trybu jednoosobowego.

## 8. Raport po zakończeniu zadania

Każde AI kończy pracę raportem:

1. **ID i nazwa zadania:**
2. **Gałąź i PR:**
3. **Pliki zmienione:**
4. **Najważniejsze zmiany:**
5. **Testy automatyczne:** polecenia i wynik.
6. **CI:** oczekuje / przeszło / nie przeszło / niedostępne.
7. **Test ręczny:** wykonany / niewykonany; środowisko i wynik.
8. **Ryzyka i ograniczenia:**
9. **Zależności lub kolejne zadania:**

Zadanie uznaje się za zakończone dopiero po przeglądzie, scaleniu i aktualizacji dokumentacji.
