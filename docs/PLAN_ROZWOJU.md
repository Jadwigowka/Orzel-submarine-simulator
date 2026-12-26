# Plan rozwoju – ORP Orzeł: The Submarine Simulator

**Repozytorium:** https://github.com/Jadwigowka/Orzel-submarine-simulator  
**Gałąź:** `main`  
**Silnik:** Python + Arcade 3.3.3  
**Kierunek:** symulator polskiego okrętu podwodnego z funkcjonalnym wnętrzem 3D, kampanią i docelowym multiplayerem.

## Zasady

1. Najpierw stabilność i działające mechaniki, potem nowa zawartość.
2. Nie zmieniamy silnika ani nie przepisujemy gry od zera bez uzasadnionej decyzji.
3. Nie usuwamy działających funkcji przy okazji napraw.
4. Większe zmiany wymagają testów i opisu ograniczeń.
5. Testy automatyczne nie zastępują ręcznego testu gry w oknie.
6. Multiplayer dopiero po ustabilizowaniu trybu jednoosobowego.
7. Nie ograniczamy szybkiego strzelania torpedami — to zaakceptowane zachowanie.
8. Nie traktujemy braku widoczności statku z peryskopu jako zgłoszonego błędu do naprawy.

## Zrobione i scalone

Poniższe zadania usunięto z listy prac do wykonania. Ich implementacje znajdują się już w `main`.

### Stabilizacja i podstawowe systemy
- [x] Audyt i stabilizacja kodu oraz naprawy błędów objętych PR #3.
- [x] Obsługa zapisu kampanii i migracji starszych danych w zakresie objętym audytem.
- [x] Modele 3D samolotów patrolowych i ich symbole na mapie taktycznej.
- [x] Mapa taktyczna pokazuje jednostki wykryte lub przyjazne; ukrywa niewykryte jednostki wrogie i wraki.
- [x] Ochrona portowa oparta na globalnych współrzędnych, także w Scapa Flow.
- [x] Geometria zalania i przestrzenne uszkodzenia kadłuba.
- [x] Bieg wsteczny oraz ograniczenia prędkości astern.
- [x] Obsługa torped z przycisków ekranowych.
- [x] Odrzucanie obiektów 3D poza kadrem kamery (frustum culling) dla jednostek, samolotów i torped.
- [x] Wydzielenie matematyki projekcji kamery i testy projekcji.
- [x] Ręczne przeładowywanie wyrzutni torpedowych.
- [x] Osobne zalewanie wyrzutni dziobowych i rufowych.
- [x] Wymóg załadowania, zalania i uzbrojenia wyrzutni przed strzałem.
- [x] Zapisywanie stanu wyrzutni w kampanii i migracja starszych zapisów.

**Scalone PR-y:**
- [PR #3 – audyt i stabilizacja](https://github.com/Jadwigowka/Orzel-submarine-simulator/pull/3)
- [PR #4 – optymalizacja renderowania 3D](https://github.com/Jadwigowka/Orzel-submarine-simulator/pull/4)
- [PR #5 – zalewanie wyrzutni i ręczne przeładowanie](https://github.com/Jadwigowka/Orzel-submarine-simulator/pull/5)
- [PR #24 – czas patrolu i atomowe rozpoczęcie misji](https://github.com/Jadwigowka/Orzel-submarine-simulator/pull/24)

## Aktualny plan prac

### 1. Testy runtime i stabilność rozgrywki

<escape>**STATUS: IN PROGRESS — automatyczne testy GUI i nawigacji wdrożone; oczekuje wyłącznie ręczny test w zwykłym oknie gry.**</escape> Śledzenie zadania: [GitHub Issue #9](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/9). Przegląd repozytorium i planu wykonany; ręczny test w uruchomionej grze nadal oczekuje na wykonanie i nie jest oznaczony jako zaliczony.

**Audyt automatyczny wykonany 26.12.2026:**
- [x] Potwierdzono, że `tests/test_interior_layout.py` obejmuje kolizje wyposażenia, przejścia w grodziach, drożność korytarza, dostępność stanowisk, kiosk, włazy oraz trasowanie po pokładzie.
- [x] PR #51 — pełne testy GUI przez Xvfb/Mesa oraz poprawki nawigacji; scalony do `main` w commit `9dae820fd8d4a95d0b01840502f9c752ea0eaf71`. Workflow `Python tests` i `Python checks` zakończyły się powodzeniem.
- [x] PR #55 — model balastu i trym; scalony.
- [x] PR #56 — poprawione zużycie hydrauliki; scalony.
- [x] PR #57 — integracja przeładunku torped ze schedulerem; scalony w `f45642b3d9dbc24b427acb197d0d2a8f0afc24f0`.
- [ ] Ręczny test w zwykłym oknie gry nadal oczekuje — [Issue #9](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/9) i [Issue #53](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/53).

**Nadal wymaga ręcznego sprawdzenia w uruchomionej grze:**
- [ ] Ręcznie sprawdzić przechodzenie między przedziałami, kolizje i interakcje.
- [ ] Zweryfikować wejście do kiosku, sterowanie z jego wnętrza oraz wyjście na pokład.
- [ ] Sprawdzić włazy i drabinki w różnych stanach okrętu.
- [ ] Zweryfikować stanowiska okrętowe, w tym przedziały torpedowe, w rzeczywistym oknie gry.
- [ ] Zebrać logi i naprawić błędy znalezione podczas pełnego przejścia kampanii.
- [ ] Oddzielić wyniki testów automatycznych od testów wymagających środowiska graficznego.

**Cel:** stabilna, możliwa do rozegrania kampania bez błędów blokujących.

### 1a. Dokumentacja i współpraca AI
- [x] Przygotowano i zaktualizowano poradnik `docs/KOOPERACJA_AI.md`.
- [x] Podzielono role między koordynatora/architekta, mechaniki, wnętrze 3D i GUI, załogę, testy oraz dokumentację.
- [x] Ponumerowano zadania Z-01–Z-48, wraz z właścicielami, zależnościami, statusami i osobnymi Issues.
- [x] Ustalono kontrolę zgodności branchy z aktualnym `main` przed i po implementacji.
- [x] Wydzielono integracje pomp, napraw i działa do osobnych Issues #58–#60.

**Poradnik:** [KOOPERACJA_AI.md](KOOPERACJA_AI.md).
### 1b. Analiza UBOAT jako wzorca rozwoju Orła

**STATUS: ANALIZA BAZOWA ZAKOŃCZONA 26.12.2026.** [Issue #11 zamknięte](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/11); raport: `ANALIZA_UBOAT.md`. Nierozstrzygnięte kwerendy historyczne i dalsze wdrożenia pozostają osobnymi punktami poniżej.

- [x] Wykonać wstępne porównanie publicznych materiałów UBOAT z aktualnymi modułami Orła.
- [x] Spisać istniejące mechaniki, luki i zależności techniczne.
- [x] Potwierdzić historyczny podział kadłuba na 8 przedziałów wodoszczelnych.
- [x] Potwierdzić konfigurację 8 wyrzutni wewnętrznych i 4 zewnętrznych obrotowych.
- [x] Potwierdzić historyczną obsługę hydrofonów przez marynarzy-podsłuchowców.
- [x] Znaleźć reprodukcję oryginalnego planu ogólnego „GENERAL ARRANGEMENT ORZEL-SEP Z25” w publikacji IPN.
- [x] Znaleźć reprodukcję „PLANU GENERALNEGO ORŁA” w „Naszych Sygnałach” nr 162 (1988); odczytać z legendy kategorie zbiorników balastowych, wyrównawczych, odwietrzników i drzwi wodoszczelnych.
- [x] Audytować istniejącą procedurę przeładunku torped jako wzorzec przyszłego systemu zadań załogi i opisać kontrakt architektoniczny.
- [x] Powiązać projekt systemu zadań z istniejącym Z-14 i potwierdzić, że Z-12 (ręczny przeładunek torped) pozostaje zakończony.
- [x] Porównać konfigurację torped w kodzie z historycznymi 12 wyrzutniami/20 torpedami; ustalić brak czterech wyrzutni zewnętrznych i uzbrojenia per wyrzutnia.
- [ ] Rozszerzyć istniejące Z-17 o 12 niezależnych wyrzutni (8 wewnętrznych + 4 zewnętrzne), 12 torped załadowanych i 8 zapasowych oraz migrację starych zapisów.
- [ ] Zweryfikować konstrukcję i procedurę aparatu strzału dyskretnego ŁS/ŁŚ (pisownia rozbieżna): czy używał zbiornika impulsowego, odprowadzał powietrze do wnętrza, czy miał osobny tłumik pęcherzy; nie kopiować mechanizmu ani zużycia powietrza z UBOAT bez potwierdzenia.
- [ ] Zweryfikować mapowanie obecnego petty_battery na historyczny przedział pomocniczy lub przedni akumulatorowy oraz zaplanować brakujące przedziały pomocniczy, przedni akumulatorowy i rufowy torpedowy na podstawie czytelnego planu.
- [x] Znaleźć dodatkową fotografię planu technicznego z zasobów prezentowanych przez Muzeum Marynarki Wojennej; odczytać ogólne etykiety zbiorników bez przypisywania im niezweryfikowanych pojemności.
- [ ] Wysłać do MMW prośbę o kopię elektroniczną Mapy nr 1, mapę Sundu, szkic Kattegatu i światłokopię planu technicznego (potwierdzić rozbieżne wymiary 188 × 68 / 160 × 70 cm); równolegle przeszukać Zeeuws Archief: zespół 7532 (rysunki marynarki), 7506 (maszyny), 7542 (specyfikacje/kontrakty) i 7214 (korespondencja KMS).
- [ ] Uzyskać skan planu generalnego w wysokiej rozdzielczości i odczytać numery, położenie oraz przeznaczenie zbiorników; OCR nie wystarcza do ustalenia pojemności.
- [ ] Zweryfikować w dokumentacji pierwotnej pojemności paliwa i wody słodkiej oraz zbiorników balastowych/trymowych; źródło wtórne podaje sprzeczne wartości paliwa i jednostki, więc nie przenosić ich do kodu.
- [ ] Wykonać kwerendę MMW: sprawdzić relację S. Rymszewicza „Organizacja służby technicznej w KMW w Warszawie w latach 1938–1939”, sygn. 48, s. 10–11 i 18, dokumenty o echosondach Atlas-Werke i holenderskich dalmierzach/goniometrach oraz oznaczenia urządzeń 78/81/98/99 na planie; rozdzielić hydrofony, echonamierzanie, echosondę i oscylator łączności.
- [ ] Uzupełnić porównanie po analizie konkretnych materiałów z rozgrywki.
- [ ] Uzgodnić priorytety wdrożenia i dodać zaakceptowane zadania do planu.

**Uzupełnienie audytu kampanii, portów i GUI (26.12.2026):**
- [x] Porównać strukturę misji, nagród, zaopatrzenia, napraw i raportów z aktualnym kodem.
- [x] Wskazać brak nieliniowych rozkazów, reputacji dowódcy, badań i trwałych ulepszeń okrętu.
- [x] Wskazać brak zróżnicowania usług zależnie od historycznej kontroli portu.
- [x] Wskazać statyczne przyciski ekranu bazy bez animacji hover.
- [x] Zweryfikować dokładne daty kontroli bazy morskiej Gdynia: 19.09.1939 (upadek Oksywia) i 28.03.1945 — [PR #32](https://github.com/Jadwigowka/Orzel-submarine-simulator/pull/32).
- [Z-43 / Issue #17 — rozkazy, reputacja, badania i ulepszenia](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/17).
- [Z-44 / Issue #19 — kontrola portów i dostępność usług](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/19).
- [Z-45 / Issue #21 — historyczny model ośmiu przedziałów wodoszczelnych](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/21): migracja modelu sześciu sekcji wymaga osobnego projektu i testów starych zapisów.
- [x] Issue #22 — atomowe przygotowanie patrolu, scalone w [PR #24](https://github.com/Jadwigowka/Orzel-submarine-simulator/pull/24).
- [x] Issue #23 — czas patrolu liczony na morzu, scalone w [PR #24](https://github.com/Jadwigowka/Orzel-submarine-simulator/pull/24).

**Raport roboczy:** [ANALIZA_UBOAT.md](ANALIZA_UBOAT.md).

**Aktualizacja historyczna (26.12.2026):** potwierdzono 8 przedziałów wodoszczelnych oraz konfigurację 8 wyrzutni wewnętrznych + 4 zewnętrznych obrotowych. Nie potwierdzono jeszcze pełnego schematu zbiorników balastowych/trymowych ani modelu hydrolokatora. Szczegóły i źródła w raporcie.

**Zasada:** UBOAT jest wzorcem funkcjonalnym i jakościowym. Nie kopiujemy jego kodu ani assetów. Zachowujemy Python + Arcade 3.3.3, działające mechaniki Orła i obecny priorytet stabilizacji; multiplayer pozostaje na końcu.

### 2. Wnętrze i interakcje
- [ ] Poprawić jakość wizualną wnętrza bez zmiany działającego układu i sterowania.
- [ ] Zaprojektować migrację modelu sześciu sekcji do historycznych ośmiu przedziałów wodoszczelnych — [Issue #21](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/21).
- [ ] Ulepszyć modele, materiały, oświetlenie i czytelność stanowisk.
- [ ] Dopracować kolizje wyposażenia oraz przejścia między przedziałami.
- [ ] Dodać wyraźne, kontekstowe interakcje z urządzeniami.
- [ ] Upewnić się, że kiosk jest pełnoprawnym stanowiskiem sterowania, a nie tylko miejscem do wejścia.
- [ ] Dopracować animacje i obsługę drabinek, włazów oraz wyjścia na pokład.
- [ ] Dodać śluzy i możliwość odcinania zalanych przedziałów.
- [ ] Dodać pompy wody do wypompowywania i wentylację.

**Cel:** wnętrze ma być głównym, funkcjonalnym miejscem rozgrywki.

### 2a. Model balastu i trymu — Z-40

**STATUS: IMPLEMENTACJA ZAKOŃCZONA — PR #55 i #56 scalone.** [Issue #13 zamknięte](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/13).

- [x] Rozdzielić stan napełnienia zbiornika dziobowego i rufowego.
- [x] Zachować średni poziom jako zgodny wstecznie interfejs dla dotychczasowego sterowania zanurzeniem.
- [x] Wyliczać uproszczony trym z różnicy napełnienia i udostępnić głębokość dziobu oraz rufy.
- [x] Zapisywać oba poziomy i migrować stare zapisy z pojedynczym `ballast_level`.
- [x] Dodać niezależne rozkazy zmiany poziomu obu zbiorników oraz testy regresji.
- [x] Dodać czasowe napełnianie i opróżnianie; rzeczywisty poziom podąża za nastawą z ograniczoną szybkością i bez przekraczania celu.
- [x] Rozdzielić zwykłe balastowanie, szybkie zanurzanie i awaryjne przedmuchiwanie na osobne tryby i komendy.
- [x] Dodać zasób sprężonego powietrza zużywany podczas awaryjnego przedmuchu oraz jego uzupełnianie w porcie przy pracujących silnikach.
- [x] Dodać interaktywne stanowisko balastowe z klikanymi przyciskami, nastawami dziobu/rufy oraz podglądem aktualnego i docelowego trymu.
- [x] Dodać sprawność hydrauliki do stanu obsługi technicznej, jej zużycie podczas zwykłego balastowania oraz zatrzymanie normalnych operacji po awarii; przedmuch awaryjny pozostaje niezależnym obejściem.
- [x] Uzależnić zwykłe sterowanie hydrauliką od akumulatorów lub pracujących diesli na powierzchni; awaryjny przedmuch pozostaje niezależny od zasilania elektrycznego.
- [x] Powiązać uszkodzenie centrali nawigacyjnej z pogorszeniem stanu hydrauliki i możliwością naprawy przez system warsztatowy.
- [ ] Dodać przydzielanie marynarzy do obsługi stanowiska balastowego.
- [ ] Zweryfikować historyczne rozmieszczenie i pojemności zbiorników; do tego czasu parametry modelu pozostają jawną abstrakcją gry.

**Ograniczenie:** obecny model procentowy i zakres kąta trymu ±8° są parametrami symulacji, nie zatwierdzonymi danymi historycznymi ORP „Orzeł”.

### 3. Załoga i obsługa urządzeń
- [ ] Rozbudować ruch marynarzy po okręcie i omijanie przeszkód.
- [ ] Dodać rolę kucharza, interaktywne stanowisko kuchni i zadanie przygotowania posiłku; wykorzystać istniejące campaign_state.supplies["food"] oraz działające zużycie racji, bez tworzenia drugiego magazynu żywności.
- [ ] Rozwinąć obowiązki oficerów i przydzielanie im aktywnych zadań z wykorzystaniem istniejących ról, specjalizacji i umiejętności.
- [x] Dodać fizyczną obsługę ręcznego przeładowania torped: przydzielony marynarz idzie do magazynu, podnosi torpedę i przenosi ją do wyrzutni; stan amunicji zmienia się dopiero po zakończeniu animacji.
- [ ] Dodać przydzielanie marynarzy do obsługi działa pokładowego.
- [ ] Marynarze powinni dojść do stanowiska działa, zająć pozycje i wykonywać czynności obsługowe.
- [ ] Dopracować przydziały stanowisk, rozkazy i współpracę załogi podczas alarmów.
- [x] Zrealizować fundament wspólnego schedulera: zadania, kwalifikacje, rezerwacje, kolejka, przerwanie/wznowienie i zapis/odtworzenie — PR #52.
- [x] Zintegrować ręczny przeładunek torped ze schedulerem, zachowując fazy animacji i zapis kampanii — PR #57; [Issue #14 zamknięte jako zakończony etap bazowy](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/14).
- [ ] Z-46: podłączyć pompy do schedulera — W TRAKCIE na `feat/crew-task-scheduler-pump-integration`; [Issue #58](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/58). Implementacja adaptera, współdzielonego schedulera i testów rozpoczęta; oczekuje na CI i review.
- [ ] Z-47: podłączyć naprawy do schedulera — [Issue #59](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/59).
- [ ] Z-48: podłączyć obsługę działa pokładowego do schedulera — [Issue #60](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/60).
- [ ] Rozbudować reakcje załogi na awarie, pożary i zalania.

**Cel:** załoga wykonuje widoczne czynności, a jej obecność ma znaczenie dla działania okrętu.

### 4. Uzbrojenie i walka
- [ ] Dopracować obsługę działa pokładowego: celowanie, ładowanie, obsadę i interfejs stanowiska.
- [ ] Uzupełnić procedury obsługi torped o animacje i czytelny stan magazynu oraz wyrzutni.
- [ ] Dopracować wykrywanie, identyfikację kontaktów i prezentację informacji taktycznych.
- [ ] Zweryfikować zachowanie alarmów lotniczych i ataków samolotów w różnych lokalizacjach, także w Scapa Flow.
- [ ] Poprawić spójność uszkodzeń statków i okrętu oraz raportowanie wyników starcia.
- [ ] Rozważyć etapowy model uszkodzeń statków nawodnych: lokalne trafienia, przedziały, zalanie, utrata napędu, pożary i aktywna kontrola uszkodzeń przez załogi NPC; najpierw uproszczone klasy jednostek.

**Cel:** kompletny i czytelny cykl wykrycia, przygotowania ataku, walki i oceny skutków.

### 5. Świat, kampania i zaopatrzenie
- [ ] Dopracować ruch jednostek, konwoje, eskorty i patrole.
- [ ] Rozważyć opcjonalny model nawigacji z pozycją szacowaną, dryfem prądów i narastającą niepewnością podczas długiego zanurzenia; aktualizować pozycję na podstawie obserwacji, sondowań i wiarygodnych meldunków radiowych.
- [ ] Rozbudować nawigację o pozycję szacowaną, dryf prądów, błąd żyrokompasu i poprawki z obserwacji/sondowania; wyłączenie przetwornic w trybie cichego biegu ma zmniejszać hałas, ale pogarszać dokładność kursu i pozycji.
- [ ] Rozbudować pogodę o sezonowość i region, stopniową widzialność, prognozy radiowe z czasem/ważnością/niepewnością oraz wpływ fal na peryskop, prędkość nawodną, ładowanie akumulatorów i operacje pokładowe — na podstawie dziennika patrolu i potwierdzonej polskiej służby radiowej z 1932 r.; zweryfikować dostępność prognoz dla okrętu wojennego w 1939 r.
- [ ] Rozbudować porty, bazy i interakcje dostępne po zacumowaniu — uwzględnić kontrolę historyczną i dostęp do usług ([Issue #19](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/19)).
- [ ] Dodać odzyskiwanie wyposażenia z wraków i przejętych statków: amunicji, części, paliwa i żywności.
- [ ] Uwzględnić limity ładowności oraz ryzyko i czas postoju podczas operacji odzyskiwania.
- [ ] Uporządkować zaopatrzenie, naprawy i uzupełnianie zapasów w portach.
- [ ] Rozbudować rozkazy kampanii, reputację, rozwój okrętu i zadania oficerów ([Issue #17](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/17)).
- [x] Zabezpieczyć rozpoczęcie patrolu jako operację atomową — [Issue #22](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/22), scalone w [PR #24](https://github.com/Jadwigowka/Orzel-submarine-simulator/pull/24).
- [x] Liczyć czas patrolu wyłącznie podczas służby na morzu — [Issue #23](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/23), scalone w [PR #24](https://github.com/Jadwigowka/Orzel-submarine-simulator/pull/24).
- [ ] Zweryfikować spójność czasu, pogody, widoczności i zapisu kampanii.

**Cel:** świat kampanii reaguje na działania gracza, a wyprawy mają konsekwencje logistyczne.

### 6. Grafika i wydajność
- [ ] Zmierzyć FPS przed i po optymalizacjach w rzeczywistym oknie gry.
- [ ] Profilować renderowanie wnętrza — dotychczasowe cullingowe zmiany dotyczyły głównie sceny zewnętrznej.
- [ ] Ograniczyć kosztowne operacje renderowania bez pogarszania widoczności i interakcji.
- [ ] Dopracować efekty wody, mgły, deszczu, oświetlenia i uszkodzeń.
- [x] Dodać reakcje hover i animacje do przycisków bazy morskiej — [PR #29](https://github.com/Jadwigowka/Orzel-submarine-simulator/pull/29) scalony; testy CI przeszły.
- [ ] Sprawdzić stabilność i płynność na słabszym sprzęcie.
- [ ] Dodać lub poprawić dźwięki urządzeń, alarmów, maszyn i załogi.

**Cel:** stabilna grafika i płynna rozgrywka na docelowym sprzęcie.

### 7. Dalsza zawartość — niski priorytet
- [ ] Kolejne polskie okręty podwodne.
- [ ] Historyczne scenariusze i alternatywne kampanie.
- [ ] Edytor misji.
- [ ] Bardziej zaawansowane AI jednostek.
- [ ] Długie kampanie, wydarzenia losowe i narzędzia modowania.

### 8. Multiplayer — etap późniejszy
- [ ] Oddzielić logikę symulacji od prezentacji.
- [ ] Zaprojektować serwer autorytatywny i synchronizację stanu.
- [ ] Umożliwić kilku graczom obsługę różnych stanowisk na jednym okręcie.
- [ ] Dodać synchronizację kilku okrętów na wspólnej mapie.
- [ ] Obsłużyć rozłączenia, ponowne dołączanie i zapis sesji.

**Warunek rozpoczęcia:** tryb jednoosobowy jest stabilny, a podstawowe systemy okrętu są przetestowane.

## Znane ograniczenia i decyzje

- Samo przejście CI nie potwierdza działania myszy, kamery, animacji ani kolizji w runtime.
- Nie deklarujemy poprawy FPS bez pomiaru w uruchomionej grze.
- Widoczność jednostek z peryskopu nie jest obecnie zadaniem do naprawy.
- Brak ograniczenia szybkiego strzelania torpedami jest zamierzony.
- Nie rozpoczynamy multiplayera przed ustabilizowaniem trybu jednoosobowego.

## Najbliższa kolejność

1. Z-46 — integracja pomp ze schedulerem (Issue #58).
2. Z-47 — integracja napraw ze schedulerem (Issue #59).
3. Z-48 — integracja działa pokładowego ze schedulerem (Issue #60).
4. Wykonać ręczny test zintegrowanego `main` w zwykłym oknie gry (Issues #9 i #53).
5. Kontynuować poprawę wnętrza, GUI i interakcji na podstawie wyników testu.
6. Dopracować walkę, alarmy lotnicze i kampanię.
7. Pomiar wydajności i dalsza optymalizacja.
8. Rozbudowa zawartości — niski priorytet.
9. Multiplayer na samym końcu, po ustabilizowaniu trybu jednoosobowego.

## Kryterium gotowości do wydania

- Kampanię można rozpocząć, rozegrać i zapisać bez błędów krytycznych.
- Sterowanie pierwszoosobowe, kiosk i podstawowe stanowiska działają w runtime.
- Wnętrze jest przechodnie, a interakcje są czytelne.
- Uzbrojenie, załoga, nawigacja i systemy okrętowe współpracują.
- Zapis i odczyt zachowują stan kampanii.
- Testy automatyczne oraz testy ręczne przechodzą.
- Multiplayer, jeśli zostanie wydany, jest testowany oddzielnie.

**Priorytet: jakość, stabilność i działające mechaniki — nie liczba funkcji.**
