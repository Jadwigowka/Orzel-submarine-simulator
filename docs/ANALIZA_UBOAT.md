# Audyt porównawczy UBOAT – Orzeł

**Status:** analiza rozpoczęta 26.12.2026; dokument roboczy.  
**Powiązane zadanie:** [Issue #11 – UBOAT jako wzorzec rozwoju Orła](https://github.com/Jadwigowka/Orzel-submarine-simulator/issues/11).  
**Repozytorium analizowane:** `Jadwigowka/Orzel-submarine-simulator`, gałąź `main`.  
**Cel:** wyciągnąć z UBOAT wzorce projektowe i przełożyć je na ograniczone, wykonalne zadania dla polskiego okrętu ORP Orzeł.

## 1. Źródła i ograniczenia analizy

Wykorzystane źródła publiczne:
- [UBOAT – karta gry na Steam](https://store.steampowered.com/app/494840/): aktualny opis gry i jej głównych systemów.
- [PlayWay – materiały i dzienniki deweloperskie UBOAT](https://playway.com/games-news/uboat-1783845973): opisy rozwiązań dotyczących załogi, hydrofonu, wykrywania, animacji, uszkodzeń, wyposażenia i kampanii.
- Kod Orła: `game_core.py`, `campaign_management.py`, `world_simulation.py`, `damage_model.py`, `crew_movement.py`, `submarine_interior.py`, `interior_layout.py`, `ship_inventory.py`, `torpedo_system.py`, `ship_commands.py`.

Materiały PlayWay zawierają również starsze dzienniki z okresu produkcji UBOAT. Traktujemy je jako opis rozwiązań i kierunku projektowego, nie jako gwarancję, że każdy szczegół działa identycznie w aktualnej wersji gry. Karta Steam jest źródłem aktualniejszego, ogólnego opisu.

Nie znaleziono publicznego, oficjalnego repozytorium źródłowego gry UBOAT. Analiza dotyczy więc publicznych materiałów producenta/wydawcy i obserwowalnych funkcji, a nie kodu źródłowego UBOAT. Nie kopiujemy kodu, assetów, modeli ani niemieckiej specyfiki historycznej.

## 2. Najważniejsze zasady projektowe UBOAT

1. **Załoga jest częścią sterowania.** Gracz może przydzielać ludzi do pracy albo samodzielnie obsługiwać wybrane stanowiska. Kondycja, zmęczenie i morale wpływają na skuteczność działań.
2. **Systemy są ze sobą powiązane.** Uszkodzenia, zalanie, akumulatory, tlen, zapasy, urządzenia i zachowanie załogi tworzą wspólny problem przetrwania.
3. **Wnętrze jest przestrzenią rozgrywki.** Urządzenia mają własne stanowiska, przyrządy i animacje. Załoga przemieszcza się po okręcie i wykonuje widoczne czynności.
4. **Informacja taktyczna jest niepewna.** Wykrycie nie zawsze oznacza natychmiastową identyfikację i dokładną pozycję. Znaczenie mają metoda wykrycia, hałas i warunki otoczenia.
5. **Kampania daje długoterminowy cel.** Rozkazy, oficerowie, budżet, wyposażenie i rozwój jednostki łączą pojedyncze patrole w większą karierę.
6. **Realizm ma wspierać decyzje, nie utrudniać obsługi.** Złożone mechaniki powinny być czytelne i możliwe do opanowania stopniowo.

## 3. Porównanie systemów

| Obszar | UBOAT – wzorzec | Orzeł – stan w kodzie | Najważniejsza luka |
|---|---|---|---|
| Załoga | Zarządzanie ludźmi, ich kondycją, pracą i morale; rozkazy lub osobista obsługa urządzeń. | Role, specjalizacje, oficerowie, umiejętności, zdrowie, morale, zmęczenie i wachty. | Brakuje ogólnego systemu zadań wykonywanych przez marynarzy. |
| Ruch i animacje | Załoga wykonuje wiele czynności: praca przy urządzeniach, odpoczynek, obserwacja i obsługa torped. | Marynarze poruszają się po korytarzu; istnieje fizyczna animacja ręcznego przeładunku torped. | Ruch jest jeszcze prosty; brak pełnego przydzielania zadań i animacji dla większości stanowisk. |
| Torpedy | Rozbudowana, animowana obsługa i przygotowanie torped. | Ręczne przeładowanie przez marynarza; zapas zmienia się po zakończeniu czynności. Wyrzutnie mają niezależne stany załadowania i zalania. | Podstawowa procedura już istnieje. Nie należy jej pisać od nowa; rozszerzać tylko o brakujące zachowania i integrację z zadaniami załogi. |
| Wnętrze | Szczegółowe przedziały, stanowiska, przyrządy i kiosk. | Proceduralne wnętrze 3D, sześć przedziałów, kiosk, pierwsza osoba, przekrój, stanowiska i część przyrządów. | Układ jest uproszczony i nie stanowi jeszcze historycznie zweryfikowanej rekonstrukcji Orła. |
| Uszkodzenia | Uszkodzenia wpływają na pracę okrętu; w materiałach deweloperskich opisano sekcje kadłuba i zamykanie uszkodzonych przedziałów. | Sześć przedziałów z integralnością, przeciekami i zalaniem; woda może przechodzić do sąsiednich sekcji. | Pompy są obecnie globalne, a nie przypisane do konkretnych przedziałów. Brakuje pełnej obsługi odcinania zalanych sekcji. |
| Balast i trym | Opis Steam wskazuje na wpływ balastu poszczególnych przedziałów na trym jednostki. | Jeden `ballast_level` określa głębokość docelową; ciężkie zalanie dodatkowo ściąga okręt w dół. | Brak osobnych zbiorników, trymu dziobowego/rufowego i przechyłu wynikającego z rozkładu wody. |
| Energia i tlen | Zarządzanie urządzeniami, akumulatorami i tlenem jako część przetrwania. | Paliwo, akumulatory i tlen są symulowane; zużycie zależy m.in. od napędu, zanurzenia i liczby członków załogi. | Brakuje pełniejszego powiązania zużycia energii i tlenu z konkretnymi urządzeniami, wentylacją i zachowaniem załogi. |
| Wykrywanie | Materiały deweloperskie opisują wykrywanie wzrokowe, akustyczne, aktywne, radiowe, radarowe i informacje od sojuszników; część kontaktów jest pośrednia. | Sonar pasywny i aktywny, obserwator/peryskop, szum własny, widoczność i meldunki radiowe. | Brak rozbudowanego hydrofonu ręcznego, namiaru radiowego, radaru/ostrzegania radarowego oraz kontaktów o niepewnej klasyfikacji i pozycji. |
| Radio | Odbiór meldunków, kierunek nadawcy, komunikacja z dowództwem i audycje wpływające na morale. | Radiostacja może odbierać meldunki wywiadowcze i generować kontakty. | Brak rozbudowanego dziennika transmisji, namierzania i zadań oficerskich przez radio. |
| Magazyn i logistyka | Zarządzanie żywnością, amunicją, częściami i wyposażeniem; odzyskiwanie zasobów z wraków. | Magazyn, żywność, amunicja, apteczki, narzędzia, zestawy naprawcze i zakupy w porcie. | Brakuje odzyskiwania zasobów z wraków oraz wspólnego limitu przestrzeni/masy ładunku. |
| Kampania i rozwój | Rozkazy, budżet, reputacja, ulepszenia i zadania oficerów w dowództwie. | Misje i zadania poboczne, budżet, porty, naprawy, zaopatrzenie, zatrudnianie i awansowanie załogi. | Brakuje długoterminowego systemu projektów oficerskich i drzewa ulepszeń. |
| Życie załogi | Odpoczynek, głód, morale, choroby i aktywności poprawiające nastrój. | Warty, zmęczenie, morale, zdrowie i losowe incydenty. | Brakuje widocznych aktywności odpoczynku i pełnego wpływu warunków życia na zachowanie załogi. |

## 4. Konkretne ustalenia w kodzie Orła

### 4.1 Załoga

- `campaign_management.py` tworzy marynarzy i oficerów, obsługuje role, specjalizacje, awanse, wachty, morale, zdrowie i zmęczenie.
- `world_simulation.py` aktualizuje zmęczenie zależnie od wachty, regenerację morale oraz losowe konflikty, urazy i choroby.
- `game_core.py` uwzględnia zdrowie i zmęczenie specjalistów przy obliczaniu efektywności nawigacji i napędu.
- `crew_movement.py` ma prosty ruch marynarzy po korytarzu oraz osobny przebieg przeładunku torpedy.
- `submarine_interior.py` wyświetla modele marynarzy i obsługuje animowany transport torpedy.

**Wniosek:** nie potrzeba kolejnego systemu statystyk załogi. Największą luką jest system zadań: wybór marynarza, cel, trasa, zajęcie stanowiska, wykonanie czynności, przerwanie i zwolnienie stanowiska.

### 4.2 Zalanie, uszkodzenia i balast

- `damage_model.py` utrzymuje sześć sekcji kadłuba, integralność, zalanie i tempo przecieku.
- Woda przechodzi między sąsiednimi przedziałami.
- `advance_compartment_flooding` przyjmuje jedną wartość `pump_rate`; ta sama ilość jest odejmowana w każdej sekcji.
- `game_core.py` oblicza głębokość z jednego poziomu balastu i globalnego zalania.

**Wniosek:** zadania śluz, odcinania wody, pomp i wentylatorów powinny rozszerzać istniejący model, a nie tworzyć drugi model zalania. Docelowo pompa musi być przypisana do przedziału, a zamknięta grodź powinna ograniczać przepływ wody. Model trymu wymaga osobnego projektu i danych historycznych dla Orła.

### 4.3 Wykrywanie i hydrofon

- `game_core.py` liczy zasięg sonaru pasywnego na podstawie hałasu kontaktu, hałasu własnego, umiejętności sonarzysty i stanu hydrofonów.
- Sonar aktywny ma osobny impuls i czas, w którym okręt może zostać wykryty.
- Obserwacja wzrokowa zależy od głębokości, peryskopu i widoczności.
- `world_simulation.py` generuje meldunki radiowe i uwzględnia pogodę oraz hałas.

**Wniosek:** podstawy już są. Najbardziej wartościowe rozszerzenie to manualne stanowisko hydrofonu z wyborem kierunku/częstotliwości i prezentacją niepewnego kontaktu. Nie dodawać od razu wszystkich historycznych systemów radarowych UBOAT do polskiego okrętu.

### 4.4 Kampania i magazyn

- `campaign_management.py` obsługuje misje, zadania poboczne, zatrudnianie, awanse, zakupy, naprawy i usługi portowe.
- `ship_inventory.py` przechowuje zasoby oraz obsługuje zużywanie i dodawanie przedmiotów.
- Obecne limity zakupów są limitami poszczególnych rodzajów zasobów, a nie wspólną fizyczną pojemnością ładowni.
- W planie Orła odzyskiwanie zasobów z wraków jest nadal niezrealizowane.

**Wniosek:** odzyskiwanie z wraków powinno korzystać z istniejącego magazynu i uwzględniać limit ładowności, czas postoju oraz ryzyko. Rozwój oficerów i badań należy odłożyć za podstawowe mechaniki patrolu.

## 5. Priorytety wdrożenia dla Orła

Kolejność uwzględnia obecny kod, wcześniejsze decyzje projektu i zależności techniczne.

### P0 – Zachować działające podstawy

- Nie zmieniać silnika: Python + Arcade 3.3.3.
- Nie przepisywać gry od zera.
- Zachować ręczne przeładowanie, niezależne wyrzutnie dziobowe/rufowe, zalewanie i uzbrajanie.
- Nie dodawać cooldownu ani limitu szybkiego strzelania torpedami.
- Zachować migrację starszych zapisów.

### P1 – Załoga wykonuje rzeczywiste zadania

- Rozwinąć `crew_movement.py` z prostego patrolowania do wspólnego systemu zadań.
- Dodać rezerwację stanowisk i zapobieganie przydzieleniu dwóch marynarzy do tej samej czynności.
- Umożliwić przerwanie, wznowienie i zmianę przydziału bez utraty lub podwójnego zużycia zasobów.
- Wykorzystać ten sam system do działa pokładowego, napraw, kuchni, pomp i alarmów.
- Zachować możliwość osobistego sterowania stanowiskiem.

### P2 – Lokalne sterowanie zalaniem

- Grodzie i śluzy z widocznym stanem otwarcia/zamknięcia.
- Odcinanie zalanych przedziałów.
- Pompy przypisane do konkretnego przedziału, z wymaganiami energii i obsługi.
- Wentylacja powiązana z warunkami w przedziałach.
- Testy przepływu wody, awarii pomp i zapisu/odczytu.

### P3 – Balast i trym

- Najpierw ustalić historyczny układ zbiorników balastowych i trymowych Orła.
- Zaprojektować osobny stan zbiorników zamiast zastępować obecny `ballast_level` bez migracji.
- Uwzględnić rozkład masy/wody, trym dziobowy i rufowy oraz przechył.
- Dopiero potem połączyć model z głębokością i uszkodzeniami.
- Nie kopiować parametrów Type VII C bez przeliczenia dla polskiego okrętu.

### P4 – Hydrofon i niepewność kontaktów

- Osobne stanowisko hydrofonu i czytelne wskaźniki.
- Ręczny wybór kierunku nasłuchu; częstotliwość tylko jeśli będzie uzasadniona modelem dźwięku.
- Kontakty o stopniowym poziomie pewności: namiar, przybliżony typ, szacowana odległość i prędkość.
- Wpływ prędkości własnej, silników, śrub, pogody i położenia na wykrywanie.
- Nie ujawniać graczowi dokładnych danych kontaktu, jeśli metoda wykrycia ich nie uzasadnia.

### P5 – Zaopatrzenie i odzyskiwanie z wraków

- Odzyskiwanie amunicji, części, paliwa i żywności.
- Ładowność jako wspólny limit masy lub miejsca.
- Czas operacji, widoczność okrętu i ryzyko wykrycia.
- Integracja z istniejącym magazynem i usługami portowymi.

### P6 – Oficerowie i rozwój kampanii

- Zadania oficerów dostępne przez radiostację lub port.
- Rozwój specjalizacji i projektów dopiero po ustabilizowaniu podstawowej pracy załogi.
- Ulepszenia zgodne z polskim okrętem i realiami kampanii Orła.
- Nie kopiować Kriegsmarine HQ ani niemieckich rang i nazw.

### P7 – Życie załogi i oprawa

- Animacje odpoczynku, posiłków, pracy i reakcji na alarm.
- Czytelne przyrządy, etykiety, oświetlenie i materiały wnętrza.
- Poprawiać wnętrze etapami, bez naruszania geometrii kolizji.
- Zachować wydajność na słabszym sprzęcie.

## 6. Proponowane powiązanie z istniejącym planem zadań

| Istniejące ID | Kierunek po analizie |
|---|---|
| Z-01 | Ręczne testy runtime przed dużymi zmianami wnętrza. |
| Z-04–Z-07 | Wnętrze, stanowiska, interakcje i animacje włazów. |
| Z-08–Z-09 | Grodzie, izolowanie przedziałów, pompy i wentylatory. |
| Z-11 | Nawigacja marynarzy i omijanie przeszkód. |
| Z-12 | Zadanie przeładunku jest już oznaczone jako wykonane; rozszerzać tylko po wykryciu konkretnej luki. |
| Z-13–Z-15 | Działko, przydziały stanowisk i reakcje załogi. |
| Z-17–Z-19 | Procedury torpedowe, wykrywanie, alarmy i lotnictwo. |
| Z-23–Z-25 | Odzyskiwanie zasobów, zaopatrzenie, czas i zapis kampanii. |

Nowe zadania dotyczące trymu i hydrofonu należy dodać do planu dopiero po ustaleniu wymagań historycznych i kontraktów między modułami.

## 7. Otwarte pytania wymagające źródeł historycznych

1. Jaki dokładnie był układ zbiorników balastowych i trymowych na ORP Orzeł?
2. Jakie urządzenia i procedury hydrofoniczne miał Orzeł w poszczególnych okresach służby?
3. Które stanowiska były obsługiwane stale, a które tylko podczas alarmu lub konkretnej czynności?
4. Jakie były rzeczywiste limity zapasów i możliwości uzupełniania na patrolu?
5. Które elementy wnętrza obecnego modelu odpowiadają historycznemu Orłowi, a które są wyłącznie uproszczeniem gry?

Nie wdrażać historycznie wątpliwych rozwiązań tylko dlatego, że występują w UBOAT.

## 8. Kryterium zakończenia analizy

- [x] Zidentyfikowano główne filary UBOAT na podstawie publicznych materiałów.
- [x] Porównano je z aktualnymi modułami Orła.
- [x] Wskazano istniejące mechaniki, luki i zależności.
- [ ] Zweryfikować historyczne dane dla Orła dotyczące balastu, trymu i hydrofonu.
- [ ] Uzgodnić kolejność P1–P7 z właścicielem projektu.
- [ ] Zaktualizować plan rozwoju o zaakceptowane, konkretne zadania.

**Wniosek końcowy:** największą wartością UBOAT dla Orła nie jest sama liczba funkcji ani wygląd niemieckiego okrętu. To połączenie załogi, stanowisk i systemów przetrwania w jeden spójny obieg rozgrywki. Orzeł ma już wiele podstaw; priorytetem jest połączenie ich w działające zadania załogi, lokalne zarządzanie zalaniem i wiarygodniejszą symulację, a nie równoczesne dodawanie wielu nowych ekranów.


## 9. Weryfikacja historyczna ORP „Orzeł” (26.12.2026)

Ta sekcja dotyczy ORP „Orzeł” zbudowanego w latach 1936–1938 i wprowadzonego do służby w 1939 r. Nie wolno mieszać go z okrętem ORP „Orzeł” projektu 877E/Kilo z 1986 r.

### 9.1 Kadłub i przedziały

Publikacja Muzeum Historycznego w Lubinie „ORP Orzeł nie powrócił” podaje, że okręt miał konstrukcję dwukadłubową: kadłub lekki otaczał kadłub ciśnieniowy. Kadłub ciśnieniowy był podzielony grodziami na **osiem przedziałów wodoszczelnych**:
1. dziobowy torpedowy (jednocześnie załogowy),
2. przedni akumulatorowy (pomieszczenie bosmańskie),
3. tylny akumulatorowy (pomieszczenie oficerskie),
4. centrala,
5. urządzeń pomocniczych,
6. silników wysokoprężnych,
7. silników elektrycznych,
8. rufowy torpedowy (jednocześnie załogowy).

Źródło: Muzeum Historyczne w Lubinie, *ORP „Orzeł” nie powrócił*, rozdział „Budowa ORP Orzeł i ORP Sęp”, strony 10–11 publikacji: https://www.bibliotekamiedziowa.pl/Content/7193/08_MH_2023_ORZEL_NIE_POWROCIL_1.pdf

**Konsekwencja dla kodu:** obecne sześć sekcji w `damage_model.py` jest uproszczeniem gry, a nie historycznym układem. Nie wolno bezpośrednio zmienić liczby sekcji na osiem w jednym kroku. Najpierw należy zaprojektować mapowanie obecnych zapisów kampanii na nowy układ, relacje sąsiedztwa, przepływ wody i lokalizację systemów. Potrzebne są testy migracji starych zapisów.

### 9.2 Wyrzutnie torpedowe

Ta sama publikacja muzealna opisuje:
- 8 stałych wyrzutni wewnętrznych: 4 dziobowe i 4 rufowe;
- 4 wyrzutnie zewnętrzne, obrotowe, pod pokładem lekkim, w parach przed i za kioskiem;
- łącznie 20 torped: 12 w wyrzutniach i 8 zapasowych (po 4 w przedziałach torpedowych).

Źródło: jak wyżej, strony 10–11 oraz tabela danych technicznych na stronach 20–21.

**Konsekwencja dla kodu:** aktualne grupy „dziób/rufa” są użytecznym uproszczeniem, ale nie odzwierciedlają czterech wyrzutni zewnętrznych. To potencjalna przyszła rozbudowa, nie powód do naruszenia działającego systemu ręcznego ładowania, zalewania i uzbrajania. Osobny projekt musi uwzględnić obrotowe wyrzutnie zewnętrzne i historyczne rozmieszczenie, jeśli zostanie wybrany tryb wiernej rekonstrukcji.

### 9.3 Balast, trym i pompowanie

Źródła IPN i opracowania historyczne potwierdzają hydrauliczne sterowanie zaworami zbiorników balastowych, sterami zanurzenia i innymi powierzchniami kontrolnymi. Dziennik patrolu opublikowany w materiałach Muzeum Historycznego w Lubinie dokumentuje również praktyczne zachowania związane z trymem: podczas awarii przeciekającej dławnicy wału woda gromadziła się na rufie, a załoga przenosiła ją wiadrami na dziób, aby utrzymać trym. Jest to mocny dowód, że rozkład wody i działania załogi miały znaczenie operacyjne.

Źródła:
- IPN, „Ostatni patrol ORP Orzeł”: https://archiwum.ipn.gov.pl/pl/historia-z-ipn/157430,Piotr-Milczanowski-Ostatni-patrol-ORP-Orzel.html
- Muzeum Historyczne w Lubinie, publikacja *ORP „Orzeł” nie powrócił*, dziennik patrolu, strony 66–67: https://www.bibliotekamiedziowa.pl/Content/7193/08_MH_2023_ORZEL_NIE_POWROCIL_1.pdf

**Czego jeszcze nie ustalono:** dostępne źródła w tej iteracji nie dają kompletnego schematu liczby, objętości i położenia wszystkich zbiorników balastowych i trymowych ani ich procedur obsługi. Nie należy wymyślać takich parametrów ani przenosić ich z niemieckiego Type VII. Model trymu w grze powinien pozostać uproszczony i jawnie oznaczony jako projektowa symulacja, dopóki nie zdobędziemy planów stoczniowych lub dokumentacji technicznej.

### 9.4 Hydroakustyka

IPN potwierdza, że „Orzeł” był wyposażony w nowoczesną aparaturę hydroakustyczną, ale w tym źródle nie podaje jej producenta ani modelu. Starsza publikacja w „Naszych Sygnałach” wymienia przy danych okrętu „hydrolokator (typ ?)” — znak zapytania jest istotny: autor nie identyfikuje urządzenia.

Źródła:
- IPN: https://archiwum.ipn.gov.pl/pl/historia-z-ipn/157430,Piotr-Milczanowski-Ostatni-patrol-ORP-Orzel.html
- „Nasze Sygnały”, nr 166, 1990, strona 36: https://muzeummw.pl/wp-content/uploads/2022/11/NS-166-1990.1-6.pdf

**Wniosek:** można zachować w Orle funkcjonalny system nasłuchu i hydroakustyki, ale nie należy podpisywać go konkretną nazwą urządzenia ani odtwarzać jego panelu jako historycznie dokładnego, dopóki model nie zostanie potwierdzony dokumentacją. Manualny hydrofon może być mechaniczną interpretacją rozgrywki, lecz wymaga wyraźnego oznaczenia jako uproszczenie, nie fakt historyczny.

### 9.5 Rozbieżności w źródłach

- Głębokość: źródła podają 80 m jako bezpieczną/testowaną wartość i ok. 100 m jako osiąganą/praktyczną lub maksymalną. Nie należy traktować tych liczb jako identycznej kategorii pomiarowej.
- Załoga: spotykane zestawienia różnią się liczbą członków załogi (60 lub 61) i podziałem na stopnie. W grze warto przyjąć jedną wartość dopiero po określeniu konkretnego okresu i źródła.
- Wyrzutnie: niektóre krótkie zestawienia pokazują tylko cztery dziobowe i cztery rufowe, ale opracowanie muzealne opisuje dodatkowe cztery zewnętrzne wyrzutnie obrotowe. Dla pełnej konfiguracji należy korzystać z bardziej szczegółowego opisu.

### 9.6 Zmiany priorytetów po weryfikacji

1. **Nie zwiększać teraz liczby przedziałów w kodzie.** Najpierw zaprojektować migrację 6 → 8 i sprawdzić wpływ na kolizje, przejścia, systemy oraz stare zapisy.
2. **Nie przebudowywać teraz systemu torped.** Obecny system pozostaje działający; przyszłe odwzorowanie czterech wyrzutni obrotowych wymaga osobnego zadania i testów.
3. **Dodać do dokumentacji historyczne zachowanie trymu**, ale nie zgadywać rozkładu zbiorników. Najpierw pozyskać rysunek techniczny lub dokumentację stoczniową.
4. **Nie przypisywać hydrofonowi niepotwierdzonego modelu.** W pierwszej kolejności poprawiać czytelność i logikę istniejącego stanowiska, bez fałszywych etykiet historycznych.



### 9.7 Dokładne zestawienie historycznego układu z `damage_model.py`

Bezpośredni odczyt `damage_model.py` z gałęzi `main` potwierdza sześć obecnych kluczy:
- `stern_electric` — rufowy przedział silników elektrycznych,
- `diesel_room` — maszynownia diesli,
- `petty_battery` — przedział akumulatorowy podoficerski,
- `control_room` — centrala,
- `officer_battery` — przedział akumulatorowy oficerski,
- `bow_torpedo` — dziobowy przedział torpedowy.

W porównaniu z ośmioma przedziałami z publikacji muzealnej brakuje wprost:
- przedziału urządzeń pomocniczych,
- rufowego przedziału torpedowego/załogowego.

Obecne `_ADJACENT` tworzy prosty łańcuch z kolejności `COMPARTMENT_KEYS`. `compartment_for_contact` przypisuje kierunki trafień tylko do czterech sekcji: dziobowej, rufowej elektrycznej, diesli i centrali. `advance_compartment_flooding` rozprowadza wodę między sąsiadami, a przekazana `pump_rate` jest odejmowana w każdej sekcji. To model uproszczony i nie odwzorowuje jeszcze ośmiu historycznych przedziałów ani lokalizacji pomp.

**Ważne:** nie wolno po prostu dodać dwóch wpisów do krotki `COMPARTMENTS`. Zmieniłoby to indeksowanie/średnie, bilans globalnego zalania, rozkład przepływu i znaczenie starych zapisów. Przed implementacją trzeba przygotować:
1. jawne mapowanie sześciu starych kluczy do ośmiu nowych;
2. migrację `campaign_state["compartment_damage"]` bez utraty integralności, zalania i przecieków;
3. historyczną kolejność i sąsiedztwo przedziałów;
4. osobną mapę kierunku trafienia na przedział;
5. lokalne pompy i grodzie jako osobny etap po migracji;
6. testy starych zapisów, przepływu wody, uszkodzeń, napraw i obliczania agregatów.

Do czasu przygotowania tego kontraktu obecny model sześciu sekcji pozostaje nietknięty.


## 10. Dalsza weryfikacja dokumentacji konstrukcyjnej i balastu

### 10.1 Oryginalny plan ogólny IPN

IPN udostępnia reprodukcję oryginalnego rysunku „GENERAL ARRANGEMENT ORZEL-SEP Z25”, opracowanego przez N.V. Nederlandsche Vereenigde Scheepsbouw-Bureaux. Rysunek jest opisany jako światłokopia planu wykonanego w Holandii pod koniec lat 30. i obejmuje:
- przekrój podłużny z pomieszczeniami, wyposażeniem i zbiornikami;
- rzut wnętrza z granicami przedziałów i urządzeniami;
- rzut zewnętrzny okrętu z pokładem i wyposażeniem.

Źródło: IPN, broszura *ORP Orzeł*, strony 42–43 publikacji (sekcja planu ogólnego): https://edukacja.ipn.gov.pl/download/210/539507/ORPOrzelBROSZApoprawionaPL.pdf

To jest najlepszy znaleziony dotąd materiał do dalszego odtworzenia rozmieszczenia. Sam opis OCR nie wystarcza do odczytania wszystkich numerów zbiorników i legendy; potrzebna jest analiza obrazu planu w wysokiej rozdzielczości albo dostęp do oryginału w Muzeum Marynarki Wojennej. Nie należy traktować ogólnego planu jako kompletnego schematu instalacji hydraulicznej.

### 10.2 Wstępne pojemności zbiorników — dane niepotwierdzone pierwotnym planem

Portal Dobroni publikuje zestawienie pojemności przypisywane ORP „Orzeł”:
- zbiorniki balastowe I–V: 65; 66; 64,5; 55; 50,5 m³;
- zbiorniki szybkiego zanurzenia: dziób 4 m³, śródokręcie 10 m³;
- zbiorniki trymowe: dziób 15 m³, rufa 10,5 m³;
- zbiorniki regulacyjne: prawy i lewy, pojemność podana jako 25 m³ (nie jest jasne, czy dla każdego, czy łącznie);
- zbiorniki kompensacyjne torpedowe: dziób 8 m³, rufa 7,7 m³.

Źródło wtórne: https://dobroni.pl/artykul/orp-orzel-n565721.amp

**Status wiarygodności: kandydat do weryfikacji, nie zatwierdzona specyfikacja.** Nie udało się potwierdzić tych liczb wprost w odczytanym tekście publikacji IPN ani w opisie muzealnym. W szczególności nie wiadomo, czy wszystkie pojemności odnoszą się do konfiguracji ORP „Orzeł”, czy częściowo do wspólnych danych projektu Orzeł/Sęp; nie wolno też automatycznie sumować ich jako jednego „poziomu balastu”.

Wnioski bezpieczne na tym etapie:
1. System powinien rozróżniać co najmniej funkcjonalnie zbiorniki głównego balastu, szybkiego zanurzenia, trymowe, regulacyjne i kompensacyjne.
2. Zbiorniki dziobowe i rufowe muszą wpływać na moment/trym, a nie tylko na jedną wartość głębokości.
3. Zbiorniki regulacyjne i kompensacyjne powinny mieć odrębne przeznaczenie od głównych zbiorników balastowych.
4. Wartości liczbowe pozostają nieaktywne w kodzie do czasu weryfikacji planu i dokumentacji technicznej.

### 10.3 Potwierdzenie praktycznej obsługi hydrofonów

Broszura IPN opisuje marynarzy obsługujących hydrofony jako „podsłuchowców” podczas patrolu ORP „Orzeł” w lutym 1940 r. i współcześnie wyjaśnia ich funkcję jako pasywne ustalanie położenia innych jednostek na podstawie dźwięków. To potwierdza historyczną obecność obsługi hydrofonów przez członków załogi, nawet jeśli dokładny typ urządzenia nadal nie jest ustalony.

Źródło: IPN, broszura *ORP Orzeł*, strona 45 publikacji (opis patrolu i przypis o hydrofonach): https://edukacja.ipn.gov.pl/download/210/539507/ORPOrzelBROSZApoprawionaPL.pdf

**Konsekwencja dla gry:** zadanie „obsługa hydrofonów” i przydział marynarza/podsłuchowca mają podstawę historyczną. Nadal nie należy tworzyć fikcyjnej nazwy modelu urządzenia ani udawać, że historyczny zestaw miał interfejs/parametry niemieckiego U-Boota.


## 11. Dodatkowy odczyt fotografii planu i praktyki hydrofonicznej

### 11.1 Fotografia planu udostępniona przez Gdynię

Odnaleziono dodatkową fotografię planu technicznego ORP „Orzeł” opublikowaną przez Urząd Miasta Gdyni w materiale o powrocie planów do Muzeum Marynarki Wojennej:
- artykuł: https://www.gdynia.pl/mieszkaniec/co-nowego,2774/plan-8222-orla-8221-powrocil-do-muzeum-marynarki-wojennej,459272
- fotografia planu: https://www.gdynia.pl/g2/2016_11/114290_file.jpg
- opis urzędu: plan ma format 188 × 68 cm; po konserwacji wrócił do Muzeum Marynarki Wojennej.
- dodatkowy opis prasowy podaje skalę 1:50 i wskazuje, że plan zawiera polskie i niderlandzkie opisy: https://www.trojmiasto.pl/historia/Plany-ORP-Orzel-w-Muzeum-Marynarki-Wojennej-n107373.html

Na dostępnej fotografii przekroju widać podpisy funkcjonalne dotyczące przestrzeni załogi i przedziałów torpedowych, pomieszczeń maszynowych oraz oznaczenia zbiorników, m.in. „FUEL OIL”, „FRESH WATER” i „BALLAST”. To ważne potwierdzenie, że rysunek rozróżnia różne funkcje zbiorników; nie jest to jednak wystarczająca podstawa do odtworzenia ich pełnej listy, numeracji, dokładnego położenia ani pojemności. Fotografia internetowa jest ograniczona rozdzielczością, a legenda i drobne oznaczenia pozostają nieczytelne.

**Poziom pewności:** wysoki dla istnienia oryginalnego planu i ogólnego rozmieszczenia pomieszczeń; umiarkowany dla odczytu pojedynczych dużych etykiet na fotografii; niski dla numerów, pojemności i szczegółowej identyfikacji każdego zbiornika. Nie wpisywać danych liczbowych do kodu. Następny krok badawczy to uzyskanie skanu w wysokiej rozdzielczości lub konsultacja planu w Muzeum Marynarki Wojennej.

**Realna droga do uzyskania lepszego materiału:** Muzeum Marynarki Wojennej publikuje procedurę udostępniania archiwaliów. Kwerendy, prośby o kopie i konsultacje należy kierować mailowo do kierownika Działu Historyczno-Naukowego; według opublikowanej procedury piątek jest dniem realizacji takich zapytań. Oficjalna strona kontaktowa wskazuje kierownika działu i telefon 58 620 13 81, wew. 35. Wniosek powinien dotyczyć cyfrowej fotografii/skanu planu w rozdzielczości pozwalającej odczytać metryczkę, legendę, numery zbiorników i przekroje, ewentualnie krótkiej konsultacji merytorycznej. Źródła: https://muzeummw.pl/archiwum/ oraz https://muzeummw.pl/kontakt/.

### 11.2 Co można wyciągnąć z historycznej obsługi hydrofonów

IPN opisuje marynarzy-podsłuchowców obsługujących hydrofony podczas patrolu w lutym 1940 r. (publikacja *ORP Orzeł*, strony 44–45): https://edukacja.ipn.gov.pl/download/210/539507/ORPOrzelBROSZApoprawionaPL.pdf#page=23. Uzupełniający artykuł WarHist przytacza relację Eryka Sopoćki z książki *Patrole Orła*: https://warhist.pl/ciekawostka/orp-orzel-i-jego-uszy-czyli-hydrofony/.

Z relacji przytoczonej przez WarHist wynikają konkretne zachowania operacyjne: obsługa przekazywała namiar jako zakres (przykładowo 212–215°), opisywała liczbę i charakter śrub, a hałas własnego napędu zakłócał nasłuch. Zmniejszenie prędkości, a czasem zatrzymanie maszyn, poprawiało warunki słuchania. Jest to źródło wtórne cytujące wspomnienia, dlatego te szczegóły należy traktować jako wiarygodny kierunek projektowy, ale nie jako kompletną specyfikację urządzenia.

**Wymagania projektowe dla przyszłego stanowiska hydrofonu (nie implementować w tej iteracji):**
1. Zadanie obsługi przydziela marynarza do stanowiska; nie tworzyć osobnego systemu statystyk załogi.
2. Meldunek powinien zawierać namiar lub przedział namiaru, opis sygnatury dźwiękowej i poziom pewności, nie automatycznie dokładną pozycję celu.
3. Hałas własnych śrub i napędu powinien pogarszać jakość nasłuchu; ograniczenie prędkości lub zatrzymanie napędu powinno ją poprawiać.
4. Raport hydrofonisty trafia do dowódcy/centrali jako meldunek załogi. Gracz powinien móc osobiście wejść w interakcję ze stanowiskiem.
5. Nie przypisywać urządzeniu niepotwierdzonego modelu, producenta ani parametrów.

To zadanie pozostaje po wdrożeniu wspólnego systemu zadań załogi oraz po priorytetach bieżących: oficerowie, kuchnia i zachowanie istniejącej procedury torpedowej. Nie zastępuje ani nie przepisuje już działającego przeładunku torped.

### 11.3 Wniosek po tej iteracji

Mamy już publiczną reprodukcję planu ogólnego IPN oraz dodatkową fotografię planu z zasobów prezentowanych przez Muzeum Marynarki Wojennej. Można rozpocząć projektowanie modelu przedziałów i kategorii zbiorników, ale nie ma jeszcze podstaw do zatwierdzenia pojemności. Hydrofon ma lepszy opis procedury użytkowania niż wcześniej: namiar, ocena sygnatury i wpływ hałasu własnego. Następny bezpieczny krok to uzyskanie skanu planu i przygotowanie specyfikacji systemu zadań załogi, bez ingerowania w obecny model uszkodzeń.


## 12. Audyt obecnej obsługi zadań załogi i kontrakt przyszłego systemu

### 12.1 Co już działa

Bezpośredni przegląd crew_movement.py, submarine_interior.py, ship_commands.py, main.py oraz tests/test_crew_movement.py pokazuje, że istnieje już wąski, działający wzorzec zadania:
- create_torpedo_reload_task wybiera najbliższego dostępnego w danym przebiegu marynarza i tworzy fazy to_storage → pickup → carry → insert → complete;
- submarine_interior.py rezerwuje wskazanego marynarza, wyłącza go z rutynowego chodzenia i aktualizuje animację;
- po ukończeniu wnętrze wysyła żądanie torpedo_reload_complete:<side>;
- main.py dopiero wtedy wywołuje execute() i zatwierdza przeładowanie w modelu torped;
- testy sprawdzają wybór marynarza, brak dostępnej załogi, rezerwację, fazy animacji oraz dojście do wyrzutni.

To dobry wzorzec atomowego zatwierdzania zasobu: sama animacja transportu nie dodaje torpedy do wyrzutni; stan zmienia się po zakończeniu zadania i walidacji komendy.

### 12.2 Ograniczenia obecnej implementacji

1. Zadanie jest specjalnie napisane tylko dla torped, nie ma wspólnego typu zadania ani wspólnego cyklu życia.
2. W danej chwili wnętrze przechowuje pojedyncze torpedo_reload_task; drugi przeładunek jest odrzucany, nawet jeśli dotyczyłby innej grupy wyrzutni.
3. Pracownik jest identyfikowany przez indeks walker_index, a nie trwałe ID marynarza. Lista widocznych postaci jest tworzona z pierwszych ośmiu wpisów załogi.
4. Wybór pracownika uwzględnia odległość od magazynu, ale nie rolę, specjalizację, zmęczenie, zdrowie, wachtę ani dostępność do innego zadania.
5. Rutynowy ruch NPC jest zasadniczo ruchem wzdłuż korytarza; nie jest ogólnym planowaniem tras do stanowisk w różnych przedziałach.
6. Stan zadania jest przechowywany w obiekcie widoku wnętrza, a nie w niezależnym modelu symulacji. Dla krótkiej animacji przeładunku jest to wystarczające; nie powinno być fundamentem wielominutowych rozkazów i zadań kampanii.
7. ship_commands.py ma już wspólny dispatcher execute() oraz STATION_COMMANDS, więc stanowiska i klawiatura mogą wydawać te same komendy. Nowy system zadań powinien korzystać z tej warstwy, a nie tworzyć alternatywne ścieżki sterowania.

### 12.3 Proponowany kontrakt systemu zadań (projekt, bez zmian kodu)

**Rozdzielenie odpowiedzialności:**
- crew_tasks.py — definicje zadań, walidacja, przydział pracowników, rezerwacje i przejścia stanów;
- crew_movement.py — ruch postaci po trasie i animacja chodzenia/niesienia przedmiotów, bez podejmowania decyzji o zasobach;
- interior_layout.py — autorytatywne punkty stanowisk, przejścia i drogi; NPC korzystają z tych samych ograniczeń przestrzennych co gracz;
- ship_commands.py — wspólny punkt wydawania komend z klawiatury, stanowisk i przyszłych źródeł sterowania;
- main.py/model kampanii — zatwierdzanie skutków zadania po jego prawidłowym zakończeniu;
- submarine_interior.py — wyłącznie prezentacja: animacja pracownika, narzędzi, postępu i komunikatów.

**Minimalny rekord zadania:** task_id, task_type, worker_ids, target_station, phase, progress, reserved_resources, created_at/kolejność, interrupt_reason. Pracownicy muszą być identyfikowani przez stabilne ID z GameData.crew, nie przez indeks listy modeli.

**Stany:** queued → assigned → moving → working → completed; dodatkowo paused, cancelled i failed. Każde przejście ma warunki wejścia/wyjścia. Nie wolno ponownie zatwierdzić skutku zadania po completed.

**Zasady przydziału i rezerwacji:**
- jeden marynarz nie może być równocześnie przydzielony do dwóch zadań wymagających ruchu/pracy;
- stanowisko i zasób (np. torpeda w magazynie, narzędzia, składniki kuchenne) muszą być rezerwowane przed rozpoczęciem;
- rezerwacja jest zwalniana po ukończeniu, anulowaniu lub błędzie;
- dobór uwzględnia wymagane kwalifikacje, zdrowie, zmęczenie, wachtę, odległość i priorytet rozkazu;
- zadania wieloosobowe (np. obsługa działa) wymagają listy pracowników i określonej minimalnej obsady.

**Zasady ruchu i przerwania:**
- trasa musi uwzględniać rzeczywiste przejścia, zamknięte grodzie, zalanie i niedostępne stanowiska;
- alarm, zalanie, pożar, uszkodzenie drogi lub rozkaz wyższego priorytetu może przerwać zadanie;
- przerwane zadanie nie może zużyć zasobów ani pozostawić zajętego stanowiska bez właściciela;
- wznowienie musi sprawdzić, czy cel i zasoby nadal istnieją.

**Zasady zatwierdzania skutków:**
- efekty w świecie gry zatwierdzane są dopiero po zakończeniu wymaganej pracy;
- animacja nie może sama zmieniać magazynu, amunicji, napraw ani stanu urządzenia;
- komenda końcowa ponownie waliduje warunki przez istniejący model/dispatcher;
- zapis kampanii musi zachować aktywne zadania albo bezpiecznie je anulować przy wczytaniu — decyzję trzeba ustalić przed implementacją.

### 12.4 Kolejność wdrażania zgodna z priorytetami projektu

1. Najpierw przygotować testowalny model zadania i rezerwacji, bez zmiany działającego przeładunku torped.
2. Podłączyć obecny przeładunek do nowego interfejsu jako pierwszy adapter; zachować dokładnie obecne fazy i zatwierdzanie torpedy na końcu.
3. Dodać zadanie kucharza/kuchni i oficerów dopiero po uzgodnieniu ich konkretnych czynności i wpływu na kampanię.
4. Dopiero później wykorzystać ten sam system do działa pokładowego, napraw, pomp, alarmów i hydrofonu.
5. Nie dodawać jeszcze równoległych zadań do działającej gry bez testów kolizji, rezerwacji i zapisu/odczytu.

### 12.5 Minimalny zestaw testów przed wdrożeniem

- brak pracownika o wymaganej roli lub kwalifikacji;
- ten sam pracownik nie zostaje przydzielony do dwóch zadań;
- dwa zadania nie rezerwują tej samej wyrzutni/stanowiska/torpedy;
- anulowanie i przerwanie zwalnia wszystkie rezerwacje;
- zamknięta grodź lub zalany przedział blokuje trasę;
- pracownik może wznowić zadanie po zmianie trasy;
- zadanie nie zatwierdza zasobu dwukrotnie po ponownym wywołaniu aktualizacji;
- zapis/odczyt zachowuje lub bezpiecznie anuluje aktywne zadanie;
- dotychczasowe testy przeładunku torped pozostają zielone i zachowanie w grze nie zmienia się.

**Decyzja architektoniczna:** nie przepisywać teraz crew_movement.py ani obsługi torped. Najpierw wydzielić model zadań i rezerwacji, a obecny przeładunek potraktować jako sprawdzony przypadek referencyjny. To ogranicza ryzyko regresji i tworzy wspólną podstawę dla kuchni, oficerów, działa i obsługi awarii.


### 12.6 Możliwa niezgodność kolejności i brakujących przedziałów

Zestawienie źródeł wskazuje na możliwą niezgodność, ale nie jest to prosta zamiana dwóch etykiet:

- publikacja Muzeum Historycznego w Lubinie podaje kolejność od dziobu: przedział torpedowy, przedni akumulatorowy (pomieszczenie bosmańskie), tylny akumulatorowy (pomieszczenie oficerskie), centrala, urządzenia pomocnicze, diesle, silniki elektryczne, rufowy torpedowy;
- interior_layout.py jawnie opisuje osie jako „+X to dziób”; wyrzutnie dziobowe są przy x=13.10, rufowe przy x=-13.10;
- obecny układ od rufy do dziobu to: silniki elektryczne, diesle, petty_battery, centrala, officer_battery, dziobowy przedział torpedowy;
- w obecnym układzie nie ma osobnego przedziału urządzeń pomocniczych ani rufowego przedziału torpedowego;
- officer_battery leży po dziobowej stronie centrali, co może odpowiadać historycznemu tylnemu przedziałowi akumulatorowemu oficerskiemu, ale między nim a dziobowym przedziałem torpedowym brakuje osobnego przedniego przedziału akumulatorowego bosmańskiego;
- petty_battery leży między maszynownią diesli a centralą, czyli w miejscu, w którym historyczny wykaz wymienia przedział urządzeń pomocniczych.

Możliwe wyjaśnienia: obecny model umieścił przedni przedział akumulatorowy w złym miejscu; nazwa petty_battery została przypisana do przestrzeni, która powinna być przedziałem urządzeń pomocniczych; albo uproszczony układ gry nie odwzorowuje dokładnie granic historycznych. Bez czytelnego planu nie da się rozstrzygnąć, które wyjaśnienie jest poprawne.

**Nie zamieniać automatycznie petty_battery i officer_battery.** Przed przebudową należy odczytać z planu granice i funkcje przedziałów, a następnie ustalić mapowanie obecnych zapisów kampanii. Trzeba również rozstrzygnąć, jak dodać brakujący przedział urządzeń pomocniczych, rufowy przedział torpedowy i przedni akumulatorowy bez zmiany znaczenia starych kluczy.

Źródła:
- Muzeum Historyczne w Lubinie, *ORP „Orzeł” nie powrócił*, strony 10–11: https://www.bibliotekamiedziowa.pl/Content/7193/08_MH_2023_ORZEL_NIE_POWROCIL_1.pdf
- interior_layout.py: opis osi +X jako dziobu oraz lista ROOMS i położenie wyrzutni.
- damage_model.py: definicja COMPARTMENTS i przedziały współrzędnych sekcji.


### 12.7 Audyt oficerów i kuchni — dwa priorytety projektu

**Oficerowie — stan obecny:**
- campaign_management.py definiuje sześć ról oficerskich: I oficer, nawigacyjny, mechanik, broni, łączności i wachtowy.
- Rekrutacja, zmiana roli i przydział wachty już istnieją; rekord członka załogi zawiera m.in. specialty, experience, skill, morale, fatigue i health.
- Nie ma jednak wspólnego systemu przydzielania oficerom aktywnych zadań, rezerwowania stanowisk ani nadzorowania wykonania czynności przez marynarzy.

**Wniosek:** nie tworzyć nowego systemu statystyk oficerów. Najpierw połączyć istniejące role/specjalizacje z systemem zadań: oficer powinien móc wydawać rozkaz, przydzielać ludzi, nadzorować stanowisko i wpływać na skuteczność przez istniejące umiejętności. Konkretne obowiązki trzeba przypisać do ról przed implementacją.

**Kuchnia — stan obecny:**
- interior_layout.py zawiera obiekt Solid("kuchnia", ...) w przestrzeni obecnie opisanej jako przedział podoficerski.
- W STATIONS nie ma stanowiska kuchni, więc obecnie kuchnia nie jest interaktywnym stanowiskiem.
- SAILOR_ROLES nie zawiera roli kucharza.
- Żywność nie znajduje się w ship_inventory.py/DEFAULT_INVENTORY, ale istnieje już jako supplies["food"] w campaign_management.py: można ją kupować w porcie, jest limit 300 racji i automatyczne zużycie zależne od liczby załogi co godzinę symulacji. Brak natomiast komendy przygotowania posiłku i roli kucharza.
- Załoga ma już parametry fatigue i morale, które można wykorzystać jako skutki posiłków bez dodawania nowego równoległego systemu potrzeb.

**Wymagania dla przyszłej kuchni:**
1. Dodać prawdziwe stanowisko kuchni do STATIONS i komendę przez istniejący ship_commands.execute().
2. Dodać racje/żywność do magazynu z migracją starszych zapisów i testami zużycia.
3. Wyznaczyć kucharza lub marynarza z odpowiednią rolą; przydział ma korzystać z systemu zadań i rezerwacji.
4. Przygotowanie posiłku ma być zadaniem z etapami dojścia, pracy i zakończenia; zapas żywności zmienia się tylko raz po prawidłowym zakończeniu.
5. Posiłek może wpływać na morale/zmęczenie, ale wartości i częstotliwość trzeba dobrać tak, by nie zamienić symulacji w mikrozarządzanie.
6. Nie przesuwać kuchni ani nie przebudowywać jej przedziału, dopóki nie zostanie rozstrzygnięte historyczne mapowanie pomieszczeń.

**Kolejność:** architektura zadań i rezerwacji → integracja obecnego przeładunku jako adaptera → kuchnia i oficerowie → pozostałe stanowiska (działo, naprawy, pompy, hydrofon). To odpowiada priorytetom projektu i nie narusza działającej procedury torpedowej.


### 12.8 Powiązanie z istniejącym podziałem zadań projektu

Audyt dokumentu docs/KOOPERACJA_AI.md wykazał, że wspólny system przydziałów i rozkazów załogi jest już objęty zadaniem **Z-14 — Przydziały stanowisk i rozkazy załogi** (AI-4, współpraca AI-2). Nie należy tworzyć drugiego, równoległego zadania o tym samym zakresie.

- **Z-12 — Fizyczne przeładowywanie torped przez marynarzy** jest już wykonane. Nie otwierać go ponownie tylko po to, by przepisać architekturę. Jego działająca procedura ma być testem regresji i wzorcem integracyjnym.
- **Z-14** powinno objąć wspólny model zadań, stabilne identyfikatory pracowników, przydziały, rezerwacje i rozkazy. AI-2 odpowiada za skutki w modelu symulacji, AI-4 za ruch i czynności NPC, AI-3 za interakcje i GUI, AI-5 za testy.
- **Kuchnia** nie ma obecnie osobnego zadania w tabeli Z-01–Z-39. Najpierw należy uzgodnić, czy będzie podzadaniem Z-14, czy osobnym numerowanym zadaniem. Nie dopisywać nowego numeru bez decyzji właściciela projektu.
- **Oficerowie** powinni być rozwinięci przez istniejące Z-14 oraz istniejące role i przydziały wacht, a nie przez duplikowanie systemu rekrutacji i statystyk.

To utrzymuje jeden system rozkazów i zgodność z zasadą jednego właściciela zadania.


### 12.9 Rzeczywista zgodność systemu torped z historycznym ORP „Orzeł”

Dodatkowy przegląd ShipSpec, torpedo_system.py, ship_commands.py i submarine_interior.py ujawnia lukę ważną dla dalszego rozwoju torped:

- SHIPS["orzel"] i SHIPS["sep"] ustawiają 4 wyrzutnie dziobowe, 4 rufowe, łącznie 8 wyrzutni oraz pojemność torpedową 20 sztuk.
- ensure_torpedo_state inicjalizuje wszystkie 8 wewnętrznych wyrzutni jako załadowane. tube_status oblicza więc 12 torped w zapasie.
- Źródło historyczne opisuje 8 stałych wyrzutni wewnętrznych + 4 zewnętrzne obrotowe (po dwie przed i za kioskiem), łącznie 12 wyrzutni i 20 torped: 12 w wyrzutniach, 8 zapasowych.
- torpedo_system.py rozróżnia tylko grupę dziobową i rufową; nie ma typu wyrzutni zewnętrznej ani stanu pojedynczego aparatu obrotowego.
- ship_commands.py przechowuje stan uzbrojenia globalnie w interior_systems["torpedoes"] jako UZBROJONE/ZABEZPIECZONE. Nie istnieje osobna flaga armed dla każdej wyrzutni.
- Załadunek i zalanie są liczone zbiorczo dla dziobu i rufy (bow_loaded/bow_flooded, stern_loaded/stern_flooded), a nie jako 12 niezależnych rekordów wyrzutni.
- Widok wnętrza i STATIONS pokazują wyłącznie grupę dziobową i rufową; zewnętrzne wyrzutnie obrotowe nie mają stanowisk ani modelu obsługi.

**Wniosek:** obecny PR #5 dostarczył działającą ręczną procedurę dla ośmiu wyrzutni wewnętrznych, ale nie odtwarza jeszcze historycznej konfiguracji 12 wyrzutni ORP „Orzeł”. W obecnym stanie startowym gra ma 8 załadowanych + 12 zapasowych, podczas gdy źródło historyczne podaje 12 załadowanych + 8 zapasowych. Uzbrojenie jest ponadto globalne, a nie per wyrzutnia.

**Wymagany zakres przyszłego Z-17 (nie implementować w tej iteracji):**
1. Reprezentować każdą wyrzutnię osobno ze stabilnym ID i typem: wewnętrzna dziobowa, wewnętrzna rufowa, zewnętrzna dziobowa lub zewnętrzna rufowa.
2. Dla każdej wyrzutni przechowywać osobno: załadowanie, zalanie/wyrównanie ciśnienia, uzbrojenie i gotowość do strzału; jedna załadowana torpeda oznacza maksymalnie jedną torpedę w danej wyrzutni.
3. Dodać cztery zewnętrzne aparaty obrotowe w historycznych grupach: dwa przed kioskiem i dwa za kioskiem. Szczegóły obrotu, blokad i sekwencji obsługi zatwierdzić dopiero po odczycie planu i dokumentacji.
4. Zachować łączny zapas 20 torped dla ORP „Orzeł” i „Sęp”: 12 w wyrzutniach, 8 w magazynie, jeśli źródła dla wybranego okresu kampanii nie wskazują innej konfiguracji.
5. Zachować ręczne ładowanie i zalewanie; wystrzał ma konsumować konkretną wyrzutnię, a nie tylko zmniejszać licznik grupy.
6. Przygotować migrację starych zapisów: dawne liczniki dziobu/rufy mapować na osiem wyrzutni wewnętrznych; dawny globalny stan uzbrojenia rozdzielić na wyrzutnie spełniające warunki załadowania i zalania. Nie zmieniać znaczenia istniejących zapisów bez testów.
7. Dodać testy dla wszystkich 12 wyrzutni, zapasu 20/8, niezależnego stanu, równoczesnych strzałów, braku zapasu i migracji zapisów.

Źródło Fundacji „Odnaleźć Orła” wspomina również o aparacie strzału dyskretnego, który miał ograniczać zdradzanie pozycji przez pęcherze powietrza podczas strzału podwodnego: https://santiodnalezcorla.pl/specyfikacja-techniczna-i-uzbrojenie-orp-orzel/. To osobna właściwość do dalszej weryfikacji, nie należy jej utożsamiać z zewnętrznymi wyrzutniami obrotowymi ani z nowymi zewnętrznymi zasobnikami torpedowymi UBOAT.

Uwaga o aktualnym modelu: licznik zalanych wyrzutni ogranicza liczbę możliwych strzałów w danej grupie, ale nie wskazuje konkretnej rury. Globalny stan UZBROJONE nie rozróżnia indywidualnych wyrzutni. Przyszły model powinien zachować tę ochronę przed strzałem z suchej/pustej wyrzutni, a jednocześnie przejść na identyfikatory poszczególnych aparatów.

To rozszerzenie należy do istniejącego **Z-17 — Czytelny stan magazynu, wyrzutni i procedur torpedowych**, a nie do ukończonego Z-12 (fizyczne przeładowywanie torped przez marynarzy). Z-12 pozostaje zakończone; obecna procedura manualnego przeładunku ma być zachowana jako baza.


### 12.10 Audyt paliwa, wody, żywności i zbiorników — korekta i nowe dane źródłowe

Ten audyt koryguje wcześniejsze uproszczenie dotyczące kuchni: **żywność już jest symulowana**. Nie należy dodawać drugiego licznika racji ani dublować mechaniki głodu.

**Stan obecnego kodu:**
- `game_core.py`: paliwo, akumulatory, tlen i balast są pojedynczymi wartościami procentowymi (`fuel_percent`, `battery_percent`, `oxygen_percent`, `ballast_level`). Nie ma fizycznych zbiorników paliwa, wody słodkiej ani oddzielnych zbiorników balastowych/trymowych.
- `damage_model.py`: woda zalewająca jest modelowana w sześciu sekcjach kadłuba. To model uszkodzeń, a nie zbiorniki balastowe okrętu.
- `campaign_management.py`: `supplies["food"]` jest inicjalizowane na 75 racji; można kupować żywność po 10 racji, z limitem 300. Podczas rejsu licznik zużywa racje co godzinę symulacji, w ilości zależnej od liczby członków załogi; niedobór obniża morale.
- `ship_inventory.py`: żywność nie należy do `DEFAULT_INVENTORY`; osobny licznik `supplies["food"]` jest jednak już faktycznym magazynem racji. Pozostałe przedmioty mają magazyn `ship_inventory`.
- `campaign_management.py`: nie ma roli kucharza w `SAILOR_ROLES`; brak zadania przygotowania posiłku i interaktywnego stanowiska kuchni w `submarine_interior.py`.
- `game_core.py`: zużycie paliwa zależy od pracy i obciążenia silników, ale jest to abstrakcyjny procent. Tankowanie w porcie przywraca 100%, bez objętości i podziału na zbiorniki.

**Nowe dane historyczne — źródło wtórne oparte na specyfikacji i kontrakcie stoczniowym:**
Fundacja „Odnaleźć Orła” przytacza dane z dokumentów konstrukcyjnych:
- Paliwo: siedem zbiorników miało mieścić 76,5 m³ oleju napędowego; dwa zbiorniki balastowe (nr II i III) mogły być używane jako rezerwowe zbiorniki paliwa. W tym samym omówieniu odnotowano rozbieżności: specyfikacja zawiera 67,5 m³ i 130,5 m³ dla dodatkowych zbiorników, a kontrakt ma potwierdzać 67,5 oraz 123,5 tony zapasu. To wewnętrznie niejednorodne wartości i jednostki — nie wybierać jednej liczby bez sprawdzenia skanów specyfikacji i kontraktu.
- Woda słodka: omówienie planów stoczniowych podaje dwa zbiorniki wody pitnej o pojemności 3,7 m³ i 1,4 m³ oraz zbiornik wody użytkowej 4,6 m³. Autor zaznacza, że zapas okazał się niewystarczający podczas przeprawy z Tallina do Wielkiej Brytanii.
- Hydraulika: źródło opisuje hydrauliczne sterowanie klapami odwietrzników zbiorników balastowych i włazów, z możliwością ręcznej obsługi awaryjnej; pompy hydrauliczne miały wykorzystywać sprężone powietrze.
- Była przewidziana możliwość wykorzystania dwóch zbiorników balastowych jako rezerwowych zbiorników paliwa. Oznacza to, że zbiornik ma funkcję zależną od konfiguracji, a nie zawsze jeden stały rodzaj medium.

Źródło: Fundacja „Odnaleźć Orła”, sekcje „Autonomiczność”, „Głębokość zanurzenia” i „Uzbrojenie”, https://santiodnalezcorla.pl/specyfikacja-techniczna-i-uzbrojenie-orp-orzel/ (dostęp 26.12.2026). Źródło przytacza specyfikację i kontrakt, ale powyższe wartości należy nadal traktować jako wtórne omówienie do czasu weryfikacji skanów dokumentów.

**Wnioski projektowe dla Orła:**
1. Kuchnia ma korzystać z istniejącego `supplies["food"]`. Nie dodawać drugiego licznika racji ani nowego systemu głodu. Zadanie kucharza może wpływać na morale, jakość posiłku lub regenerację, ale podstawowe zużycie racji już działa.
2. Przed wprowadzeniem fizycznych zbiorników należy rozdzielić w modelu zasoby: paliwo, wodę pitną, wodę użytkową, główny balast, trym, kompensację i zalanie awaryjne. Nie łączyć ich pod jednym `ballast_level` ani pod średnim zalaniem kadłuba.
3. Zbiorniki powinny mieć ID, pojemność (jeśli potwierdzona), aktualną zawartość, rodzaj medium, położenie wzdłużne/poprzeczne, zawory i stan uszkodzenia. Zbiornik rezerwowy musi umożliwiać zmianę funkcji tylko wtedy, gdy jest to historycznie uzasadnione.
4. Głębokość, trym dziobowy/rufowy i przechył to odrębne wyniki rozkładu masy i sterowania; nie zastępować ich jednym procentem balastu.
5. Hydraulika i sterowanie awaryjne ręczne powinny być modelowane jako system sterowania mechanizmami, nie jako dodatkowe zbiorniki.
6. Nie wpisywać jeszcze pojemności do kodu. Najpierw pozyskać skan specyfikacji/kontraktu i czytelny plan zbiorników; odnotować sprzeczności jednostek i wartości.

**Korekta zakresu kuchni:** przyszłe zadanie powinno dodać rolę kucharza, stanowisko i procedurę przygotowania posiłku, ale korzystać z istniejącego zapasu `supplies["food"]` oraz istniejącego zegara i mechaniki niedoboru racji. Zadanie nie powinno dublować automatycznego wydawania racji.
