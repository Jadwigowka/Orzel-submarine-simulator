# Plan rozwoju – ORP Orzeł: The Submarine Simulator

**Repozytorium:** https://github.com/Jadwigowka/Orzel-submarine-simulator  
**Główna gałąź:** `main`  
**Silnik:** Python + Arcade 3.3.3  
**Kierunek:** realistyczny symulator polskiego okrętu podwodnego z pełnym wnętrzem 3D, kampanią i docelowym multiplayerem.

## Zasady rozwoju

1. Najpierw stabilność i działające mechaniki, potem nowa zawartość.
2. Nie przepisywać gry od zera ani nie zmieniać silnika bez uzasadnionej decyzji.
3. Nie usuwać istniejących funkcji tylko po to, aby uprościć naprawę.
4. Każda większa zmiana musi mieć testy i opis ograniczeń.
5. Funkcji nie oznaczać jako działającej, jeśli nie została zweryfikowana w runtime.
6. Multiplayer rozwijać dopiero po ustabilizowaniu trybu jednoosobowego.

## Etapy rozwoju

### Etap 1 – Stabilizacja i naprawa błędów
- Audyt całego repozytorium, importów, zależności i inicjalizacji klas.
- Naprawa błędów składniowych, wyjątków runtime i nieistniejących atrybutów.
- Kontrola zapisu, odczytu i migracji starszych kampanii.
- Usunięcie powielonego przetwarzania zdarzeń i błędów aktualizacji symulacji.
- Uruchomienie compileall, pełnego zestawu testów i gry.
- Raport błędów oraz znanych ograniczeń.

**Warunek ukończenia:** brak znanych błędów krytycznych; testy automatyczne przechodzą; gra uruchamia się i pozwala rozpocząć oraz zapisać kampanię.

### Etap 2 – Sterowanie pierwszoosobowe i poruszanie
- Stabilna kamera pierwszej osoby i przechwytywanie myszy.
- Płynny ruch gracza po wnętrzu.
- Kolizje z kadłubem, ścianami, wyposażeniem i grodziami.
- Przejścia pomiędzy przedziałami.
- Klikane stanowiska, podejście do urządzenia i rzeczywista interakcja.
- Poprawne przełączanie wejścia myszy przy menu, ekwipunku i wyjściu z wnętrza.

**Warunek ukończenia:** można przejść między wszystkimi dostępnymi pomieszczeniami i użyć każdego stanowiska bez widoku zewnętrznego.

### Etap 3 – Wnętrze ORP Orzeł
- Odwzorowanie układu przedziałów na podstawie planu generalnego.
- Centrala, kiosk, maszynownia, przedziały torpedowe, pomieszczenia załogi i akumulatory.
- Grodzie, drzwi, włazy, drabinki i przejścia.
- Realistyczne wyposażenie, szafy, przewody, zawory, manometry i oświetlenie.
- Poprawna skala modeli i wolne ciągi komunikacyjne.
- Fizycznie dostępna drabinka i właz wyjściowy; wyjście zgodne ze stanem okrętu.

**Warunek ukończenia:** wnętrze jest spójne przestrzennie, nie ma blokujących przejścia modeli, a wszystkie zaprojektowane przejścia działają.

### Etap 4 – Systemy okrętowe i sterowanie
- Ster, telegraf maszynowy i rozkazy napędu.
- Silniki Diesla i elektryczne, baterie oraz zarządzanie energią.
- Zanurzanie, wynurzanie, balast i trym.
- Wentylacja, tlen, ciśnienie i hałas.
- Zawory, pompy, awaryjne odcięcia i kontrola zalewania.
- Rzeczywiste zależności pomiędzy stanem urządzeń a osiągami okrętu.

**Warunek ukończenia:** sterowanie okrętem odbywa się przez funkcjonalne stanowiska i systemy, a ich stan wpływa na symulację.

### Etap 5 – Uzbrojenie i systemy wykrywania
- Peryskop: kamera, zoom, pomiar namiaru i dalmierz.
- Rozpoznawanie jednostek i zapisywanie kontaktów.
- Hydrofony/sonar i wykrywanie zależne od hałasu, odległości oraz warunków.
- Obliczanie rozwiązania torpedowego.
- Obsługa wyrzutni, torped i zapasu amunicji.
- Czas przeładowania torped: osobny cykl dla wyrzutni dziobowych i rufowych, widoczne odliczanie oraz wpływ sprawności wyrzutni i obsady.
- Działo pokładowe i miny morskie.
- Spójne uszkodzenia celów, dziennik walki i raport misji.

**Warunek ukończenia:** cały cykl wykrycia, identyfikacji, przygotowania ataku i użycia uzbrojenia jest grywalny.

### Etap 6 – Załoga i życie na pokładzie
- Marynarze poruszający się po okręcie i omijający przeszkody.
- Przydziały stanowisk, funkcje, specjalizacje i rozkazy.
- Warty, zmęczenie, morale, zdrowie i żołd.
- Naprawy urządzeń i reagowanie na awarie.
- Pożary, zalania, obrażenia, choroby i konflikty.
- Procedury alarmowe oraz współpraca kilku działów załogi.

**Warunek ukończenia:** załoga wykonuje zadania w świecie gry, a jej stan ma mierzalny wpływ na działanie okrętu.

### Etap 7 – Świat, mapa i kampania
- Mapa Europy i poprawne współrzędne portów oraz baz.
- Nawigacja wielopunktowa i autopilot.
- Dystans, namiar i ETA.
- Dynamiczna kontrola baz w czasie kampanii.
- Konwoje, eskorty, patrole lotnicze i ruch jednostek.
- Pogoda, mgła, widoczność, dzień i noc.
- Misje patrolowe, rozpoznawcze i konwojowe.
- Zaopatrzenie, naprawy i rozwój okrętu w portach.

**Warunek ukończenia:** kampania jest spójna czasowo, geograficznie i mechanicznie; zapis i wczytanie zachowują jej stan.

### Etap 8 – Grafika, dźwięk i wydajność
- Stabilne shadery OpenGL i obsługa błędów kompilacji.
- Modele okrętów i wyposażenia o spójnej skali.
- Oświetlenie wnętrza, woda, mgła, pogoda i efekty podwodne.
- Dźwięki maszyn, urządzeń, alarmów i załogi.
- Efekty uszkodzeń, zalewania i awarii.
- Profilowanie wydajności i optymalizacja renderowania.
- Test na słabszym sprzęcie.

**Warunek ukończenia:** grafika i dźwięk są stabilne, a wydajność pozostaje akceptowalna na docelowym sprzęcie.

### Etap 9 – Multiplayer
- Oddzielenie logiki symulacji od prezentacji.
- Serwer autorytatywny i synchronizacja stanu.
- Kilku graczy na jednym okręcie, z podziałem stanowisk.
- Uprawnienia i blokowanie konfliktowego sterowania tym samym urządzeniem.
- Wspólna kampania i komunikacja załogi.
- Kilka okrętów w jednej sesji, wspólna mapa i synchronizacja floty.
- Obsługa rozłączeń, ponownego dołączania i zapisu sesji.

**Warunek ukończenia:** stabilna sesja wieloosobowa na jednym okręcie, a następnie na kilku okrętach.

### Etap 10 – Rozbudowa zawartości
- Kolejne polskie okręty podwodne.
- Historyczne scenariusze i alternatywne kampanie.
- Edytor misji.
- Bardziej zaawansowane AI jednostek.
- Długie kampanie i wydarzenia losowe.
- Udokumentowane API modów i wsparcie rozszerzeń.

## Stan prac — 26.12.2026

**Gałąź główna:** `main`  
**Ostatni scalony commit:** `523c37781ca6433700ecc256095d9d8f0c5911f4`  
**PR #3:** [Audyt i stabilizacja — etapy 1–9](https://github.com/Jadwigowka/Orzel-submarine-simulator/pull/3) — scalony do `main`.  
**Bieżąca praca:** [PR #4 — optymalizacja renderowania 3D](https://github.com/Jadwigowka/Orzel-submarine-simulator/pull/4) — otwarty, oczekuje na kontrolę CI i przegląd.

### Ostatnio scalone — PR #3
- [x] Patrolowe samoloty mają modele 3D i symbole na mapie taktycznej.
- [x] Mapa taktyczna pokazuje kontakty wykryte lub zaprzyjaźnione; ukrywa niewykryte jednostki wrogie i wraki.
- [x] Ochrona portowa działa na podstawie globalnych współrzędnych, także w Scapa Flow.
- [x] Dodano geometrię zalania, przestrzenne uszkodzenia kadłuba i ślady przebić.
- [x] Dodano bieg wsteczny oraz ograniczenia prędkości astern.
- [x] Zachowano strzelanie torpedami bez blokady wykrytym celem.
- [x] Dodano obsługę torped z przycisków ekranowych.
- [x] Użytkownik potwierdził uruchomienie i działanie scalonej wersji.

### Bieżące zmiany — PR #4
- [ ] Odrzucanie jednostek znajdujących się poza polem widzenia kamery 3D.
- [ ] Odrzucanie samolotów i torped poza kadrem.
- [ ] Testy matematyki projekcji kamery: przód, tył, krawędź kadru i wysokość.
- [ ] Oczekiwanie na CI; optymalizacja nie ma jeszcze pomiaru FPS z rzeczywistego okna OpenGL.

### Znane ograniczenia i testy
- W poprzednim audycie raportowano 290 testów uruchomionych i 39 pominiętych z powodu braku środowiska graficznego. To wynik poprzedniej gałęzi, nie wynik PR #4.
- Testy automatyczne nie potwierdzają przechwytywania myszy, animacji ani zachowania kamery w rzeczywistym oknie.
- Nadal wymagają ręcznej kontroli: przechodzenie przez włazy, wejście do kiosku, sterowanie z kiosku, ruch wsteczny w runtime, wygląd zalania i obsługa stanowisk.
- Widoczność jednostek z peryskopu nie jest obecnie traktowana jako zadanie do naprawy.
- Brak ograniczenia szybkiego strzelania torpedami jest zaakceptowanym zachowaniem projektu.

### Najbliższa kolejność prac
1. Dokończyć optymalizację renderowania 3D i zebrać porównywalny pomiar FPS.
2. Usprawnić renderowanie wnętrza bez zmiany jego układu i sterowania.
3. Ręcznie zweryfikować kiosk, włazy, drabinkę i kolizje w oknie gry.
4. Sprawdzić stanowiska okrętowe oraz interakcje w pierwszej osobie.
5. Poprawić wydajność i stabilność na słabszym sprzęcie.
6. Dopiero po ustabilizowaniu trybu jednoosobowego wrócić do multiplayera.

### Zasady przyjmowania zmian
- Nie scalać zmian renderera bez przejścia CI.
- Nie oznaczać poprawy FPS jako potwierdzonej bez pomiaru w runtime.
- Nie zmieniać działających mechanik kampanii przy optymalizacji grafiki.
- Nie przywracać blokady torped ani nie traktować widoczności peryskopowej jako regresji.

## Kryterium ukończenia projektu

Projekt można uznać za gotowy do wydania, gdy:
- gra stabilnie uruchamia się i pozwala ukończyć kampanię;
- sterowanie pierwszoosobowe i wszystkie podstawowe stanowiska działają;
- wnętrze jest przechodnie i funkcjonalne;
- systemy okrętowe, załoga, peryskop, uzbrojenie i nawigacja współpracują;
- zapis i odczyt kampanii są niezawodne;
- nie ma znanych błędów krytycznych;
- testy automatyczne i testy runtime przechodzą;
- multiplayer, jeśli zostanie wydany, jest przetestowany oddzielnie.

**Priorytet projektu: jakość i działające mechaniki, nie liczba funkcji.**
