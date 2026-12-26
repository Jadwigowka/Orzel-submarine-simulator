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


### 10.4 Reprodukcja planu generalnego w „Naszych Sygnałach” (1988)

W numerze 162 czasopisma „Nasze Sygnały” (maj–sierpień 1988), udostępnionym cyfrowo przez Muzeum Marynarki Wojennej, znajduje się reprodukcja opisana jako **„PLAN GENERALNY ORŁA”**. Zawiera widok boczny i rzut z góry okrętu, z oznaczeniami pomieszczeń literami A–N i wyposażenia numerami 1–16.

Źródło: „Nasze Sygnały”, nr 162, 1988, strona z planem generalnym (PDF, strona 12): https://muzeummw.pl/wp-content/uploads/2022/11/NS-162-1988.5-8.pdf#page=12

Legenda rysunku pozwala potwierdzić rozróżnienie następujących elementów:
- **8 — zbiorniki balastowe**;
- **9 — drzwi wodoszczelne w grodziach**;
- **10 — butle sprężonego powietrza**;
- **11 — zbiorniki wyrównawcze**;
- **12 — odwietrzniki balastów**;
- **15 — dziobowe stery zanurzenia**.

Legenda pomieszczeń wskazuje m.in. przedział silników elektrycznych, przedział silników Diesla, szyb wentylacyjny i działka przeciwlotnicze, centralę pomocniczą i główną, pomieszczenia oficerskie, pomieszczenia podoficerskie/załogi, dziobowy i rufowy przedział torpedowy oraz baterie akumulatorów.

**Nie utożsamiać oznaczeń A–N z ośmioma przedziałami wodoszczelnymi.** Są to etykiety pomieszczeń/obszarów na rysunku; historyczny podział na osiem przedziałów wodoszczelnych jest osobną informacją z opracowania Muzeum Historycznego w Lubinie. Rysunek jest źródłem do lokalizacji urządzeń, ale dostępny tekst OCR nie pozwala bezpiecznie odczytać wszystkich szczegółów legendy, numerów zbiorników, pojemności ani przebiegu instalacji hydraulicznej.

Ten sam numer „Naszych Sygnałów” zawiera relację o wyjściu ORP „Orzeł” z Tallinna: po wejściu na skałę załoga opróżniła przednie balasty i napełniła tylne, aby zwolnić dziób. Jest to bezpośredni przykład użycia różnych grup balastowych do korekty trymu. Nie podaje jednak pojemności zbiorników ani kompletnej procedury ich obsługi.

**Konsekwencje dla implementacji:**
1. Oddzielić przedziały wodoszczelne kadłuba od zbiorników balastowych i wyrównawczych.
2. Model balastu powinien rozróżniać co najmniej grupy dziobowe i rufowe; samo `ballast_level` nie wystarcza do odwzorowania korekty trymu.
3. Nie wprowadzać do gry pojemności ani przepływów, których nie da się odczytać z wiarygodnego rysunku lub dokumentacji.
4. Przed implementacją uzyskać skan o wysokiej rozdzielczości i zweryfikować numery/położenie zbiorników z Działem Historyczno-Naukowym Muzeum Marynarki Wojennej.

### 12.10 Audyt paliwa, wody, żywności i zbiorników — korekta i nowe dane źródłowe

Żywność już jest symulowana. Nie należy dodawać drugiego licznika racji ani dublować mechaniki głodu.

**Stan obecnego kodu:**
- game_core.py: paliwo, akumulatory, tlen i balast są pojedynczymi wartościami procentowymi (fuel_percent, battery_percent, oxygen_percent, ballast_level). Nie ma fizycznych zbiorników paliwa, wody słodkiej ani oddzielnych zbiorników balastowych/trymowych.
- damage_model.py: woda zalewająca jest modelowana w sześciu sekcjach kadłuba. To model uszkodzeń, a nie zbiorniki balastowe okrętu.
- campaign_management.py: supplies["food"] jest inicjalizowane na 75 racji; można kupować żywność po 10 racji, z limitem 300. Podczas rejsu licznik zużywa racje co godzinę symulacji, w ilości zależnej od liczby członków załogi; niedobór obniża morale.
- ship_inventory.py: żywność nie należy do DEFAULT_INVENTORY; osobny licznik supplies["food"] jest jednak już faktycznym magazynem racji.
- campaign_management.py: nie ma roli kucharza w SAILOR_ROLES; brak zadania przygotowania posiłku i interaktywnego stanowiska kuchni w submarine_interior.py.
- game_core.py: zużycie paliwa zależy od pracy i obciążenia silników, ale jest to abstrakcyjny procent. Tankowanie w porcie przywraca 100%, bez objętości i podziału na zbiorniki.

**Dane historyczne — wtórne opracowanie specyfikacji i kontraktu stoczniowego:**
- Paliwo: siedem zbiorników miało mieścić 76,5 m³ oleju napędowego; dwa zbiorniki balastowe (nr II i III) mogły być używane jako rezerwowe zbiorniki paliwa. To samo omówienie odnotowuje rozbieżności: specyfikacja zawiera 67,5 m³ i 130,5 m³ dla dodatkowych zbiorników, a kontrakt ma potwierdzać 67,5 oraz 123,5 tony zapasu. Wartości i jednostki są niespójne — nie wybierać jednej liczby bez sprawdzenia skanów.
- Woda słodka: omówienie planów stoczniowych podaje dwa zbiorniki wody pitnej o pojemności 3,7 m³ i 1,4 m³ oraz zbiornik wody użytkowej 4,6 m³.
- Hydraulika: źródło opisuje hydrauliczne sterowanie klapami odwietrzników zbiorników balastowych i włazów, z możliwością ręcznej obsługi awaryjnej; pompy hydrauliczne miały wykorzystywać sprężone powietrze.
- Dwa zbiorniki balastowe mogły być wykorzystywane jako rezerwowe zbiorniki paliwa. Ich funkcja zależała więc od konfiguracji.

Źródło: Fundacja „Odnaleźć Orła”, sekcje „Autonomiczność”, „Głębokość zanurzenia” i „Uzbrojenie”, https://santiodnalezcorla.pl/specyfikacja-techniczna-i-uzbrojenie-orp-orzel/. Dane pozostają wtórnym omówieniem do czasu weryfikacji skanów dokumentów.

**Wnioski projektowe:**
1. Kuchnia ma korzystać z istniejącego supplies["food"]. Nie dodawać drugiego licznika racji ani nowego systemu głodu.
2. Rozdzielić paliwo, wodę pitną, wodę użytkową, główny balast, trym, kompensację i zalanie awaryjne. Nie łączyć ich pod jednym ballast_level ani pod średnim zalaniem kadłuba.
3. Zbiorniki powinny mieć ID, potwierdzoną pojemność, aktualną zawartość, rodzaj medium, położenie, zawory i stan uszkodzenia.
4. Głębokość, trym dziobowy/rufowy i przechył to odrębne wyniki rozkładu masy i sterowania.
5. Hydraulika i sterowanie awaryjne ręczne powinny być modelowane jako system sterowania mechanizmami.
6. Nie wpisywać jeszcze pojemności do kodu. Najpierw pozyskać skan specyfikacji/kontraktu i czytelny plan zbiorników.

**Korekta zakresu kuchni:** przyszłe zadanie powinno dodać rolę kucharza, stanowisko i procedurę przygotowania posiłku, ale korzystać z istniejącego zapasu supplies["food"] i istniejącego zegara oraz mechaniki niedoboru racji. Nie dublować automatycznego wydawania racji.

**Doprecyzowanie kwerendy MMW:** oficjalna procedura wymaga kierowania próśb o kwerendę, kopie materiałów i konsultacje mailowo do kierownika Działu Historyczno-Naukowego. Formularz zgłoszenia archiwalnego wskazuje możliwość zaproponowania terminu kwerendy w siedzibie MMW w piątki, w godzinach 8:00–15:00. Oficjalny kontakt do kierownika działu: Wirginia Węglińska, 58 620 13 81, wew. 35. Źródła: https://muzeummw.pl/archiwum/ ; https://muzeummw.pl/kontakt/ ; https://muzeummw.pl/wp-content/themes/understrap-child/download/archiwum/Zgloszenie.pdf. Nie wysłano jeszcze zapytania.

### 12.11 UBOAT — przełożenie konkretnych rozwiązań na ORP „Orzeł”

Analiza oficjalnego archiwum dzienników deweloperskich PlayWay/Deep Water Studio, zwłaszcza aktualizacji z grudnia i września 2017 r., pozwala wskazać rozwiązania mechaniczne, a nie tylko wizualne. Źródło: https://playway.com/games-news/uboat-1783845973.

| Rozwiązanie UBOAT | Stan/ograniczenie Orła | Wniosek dla Orła |
|---|---|---|
| Ręczny hydrofon z regulacją częstotliwości i dźwiękiem podwodnym | Istnieją podstawy nasłuchu pasywnego i aktywnego; historyczny typ urządzenia Orła pozostaje nieustalony. | Dodać ręczny obrót/namiary, sygnaturę i poziom pewności kontaktu oraz wpływ hałasu własnego. Nie dodawać strojenia częstotliwości bez źródeł. |
| Animowane ładowanie i konserwacja torped | Ręczne przenoszenie torpedy przez marynarza jest już wdrożone w Z-12. | Zachować animację i przenieść ją pod wspólny system zadań Z-14 dopiero przez adapter i testy regresji. Rozszerzenie 12 rur pozostaje Z-17. |
| Ręczne i automatyczne sterowanie sterami głębokości | Orzeł miał hydrauliczne sterowanie mechanizmami i możliwość obsługi awaryjnej. | Zbudować interaktywne koło/elementy sterowania oraz tryb automatyczny. Nie kopiować niemieckiego układu urządzeń. |
| Wiele metod wykrywania i kontakty pośrednie | Kod ma obserwację, sonar pasywny/aktywny i łączność; dokładny model historycznego wyposażenia jest nieznany. | Rozwijać niepewność kontaktów: namiar, szacowany dystans/typ/rozmiar, jakość sygnału i aktualność meldunku. Nie wprowadzać radaru jako wyposażenia Orła w 1939 r. bez dowodu. |
| Czynniki wpływające na hydrofon/sonar | Kod uwzględnia hałas własny, hałas kontaktu, umiejętności sonarzysty i czas ujawnienia po aktywnym impulsie. | Rozszerzać istniejący model, nie tworzyć drugiego. |
| Izolowanie zalanych przedziałów | Obecny model ma sześć sekcji; historyczny Orzeł miał osiem przedziałów wodoszczelnych. | Najpierw migracja do historycznego układu 8 przedziałów, potem zamykanie grodzi i lokalne pompy. |
| Skażenie po zalaniu akumulatorów | UBOAT modeluje chlor przy zalaniu baterii typu U-Boota; chemia i instalacja Orła wymagają potwierdzenia. | Nie kopiować mechaniki chloru bez źródeł o akumulatorach Orła. |
| Magazyn z pojemnością, żywność, amunicja i części | Orzeł ma magazyn przedmiotów i oddzielny, działający licznik racji. | Docelowo wspólny limit masy/objętości i odzysk z wraków; zachować supplies["food"]. |
| Manualne i automatyczne działa, różne typy amunicji | Działo pokładowe ma być obsługiwane przez fizyczne elementy w świecie gry. | Interakcje przez celownik, mechanizmy i przyciski na stanowisku; nie tworzyć abstrakcyjnego menu strzelania. |
| Animacje życia załogi i obserwacji | Orzeł ma ruch marynarzy i interakcje, ale ogólny system zadań jest niepełny. | Najpierw spójny model zadań/rezerwacji, potem animacje odpoczynku, obserwacji i pracy. |
| Żywy świat: statki, patrole, eskorta i reakcje | Orzeł ma światową symulację, ale zachowania jednostek są ograniczone. | Rozwijać reakcje w istniejącym world_simulation.py, nie tworzyć drugiej symulacji flot. |

**Kolejność rekomendowana:** Z-14 (zadania i rezerwacje) → Z-17 (12 wyrzutni) → migracja 8 przedziałów → hydrofon → hydraulika i sterowanie → działa i dalsze animacje → logistyka. UBOAT jest grą o Type VII C; jego urządzenia, wnętrze, radary, uzbrojenie i procedury nie są automatycznie zgodne z Orłem. Wnioski dotyczą wzorców interakcji i jakości symulacji.

### 12.12 Materiały muzealne o wnętrzu — co można, a czego nie można odtworzyć

Publikacja Muzeum Historycznego w Lubinie „ORP Orzeł nie powrócił” zawiera fotografie i opis ekspozycji wnętrza. Autor wyraźnie opisuje ją jednak jako **wiernie odtworzone wnętrze przygotowane na potrzeby filmu**, a nie zachowany oryginalny środek okrętu. To dokumentacja scenografii i interpretacji historycznej, nie dowód na dokładny rozkład każdego urządzenia.

- Wystawa prezentowała kolejno wnętrze dziobowego przedziału załogowego, przedział urządzeń pomocniczych z centralą oraz przedział silników wysokoprężnych połączony z rufowym torpedowym.
- W opisie ekspozycji wymieniono kabiny oficerskie, kambuz (kuchnię okrętową), mesy i kabinę radiooperatora. Potwierdza to nazwy i funkcje, nie dokładne wymiary i położenie.
- Publikacja pokazuje centralę jako stanowisko kierowania okrętem. Przesunięcie dźwigni lub obrót pokrętła wpływały na położenie okrętu, np. zejście głębiej przez zwiększenie ilości wody w zbiornikach balastowych.
- Wystawa prezentowała grodzie wodoszczelne z lukami i włazami oraz system łączności między przedziałami.
- Fotografie obejmują aranżację kabiny radiowo-nasłuchowej; to aranżacja ekspozycyjna, nie potwierdzone oryginalne stanowisko.

Publikacja pokazuje też tabliczkę urządzenia łączności z nazwami punktów/stanowisk: centrala steru, sterownia, centrala bojowa, centrala kontroli, maszynownia, rufa, tylne kwatery, przednie kwatery, magazyn torped, dziób i kiosk (numeracja 1–12 pomija 8). To materiał do nazwania punktów łączności i nawigacji NPC, ale **nie jest to wykaz ośmiu przedziałów wodoszczelnych**.

Źródło: Muzeum Historyczne w Lubinie, „ORP Orzeł nie powrócił”, strony 12–19 i 30–47: https://www.bibliotekamiedziowa.pl/Content/7193/08_MH_2023_ORZEL_NIE_POWROCIL_1.pdf. Podgląd stron w wysokiej rozdzielczości nie powiódł się w tej sesji.

**Konsekwencje:** rozwijać funkcjonalne punkty centrali/sterowni, centrali bojowej, kabiny radiooperatora, kambuzu, mes, przedziałów torpedowych i maszynowni; dźwignie i pokrętła powinny być interaktywnymi elementami świata gry. Nie kopiować scenografii filmu 1:1 jako „oryginalnego wnętrza”.

### 12.13 Audyt aktualnej interakcji 3D — różnica między modelem a rzeczywistą obsługą

Przegląd main.py, submarine_interior.py, interior_layout.py, crew_movement.py i ship_commands.py pokazuje, że Orzeł ma podstawę do interakcji w świecie 3D, ale nie jest to jeszcze pełny system fizycznych manipulatorów.

**Co już istnieje:**
- Modele 3D stanowiska sterowego, telegrafu maszynowego, stołu nawigacyjnego, hydrofonów, pulpitu min, kolumny peryskopu, radiostacji, szafy broni i kuchni.
- STATIONS zawiera punkty sterowania: stanowisko sterowe, peryskop, pulpit maszynowy, radiostację, wyrzutnie dziobowe/rufowe, miny, magazyn broni, stół nawigacyjny, hydrofony, sterowanie w kiosku, peryskop bojowy, włazy i działo pokładowe.
- Gracz może dojść do stanowiska, spojrzeć na nie i użyć F; część paneli jest rzutowana na ekran na podstawie rzeczywistej kamery.
- Sterowanie okrętem z centrali jest powiązane ze stanowiskiem helm_control: W/S reguluje napęd, A/D kurs. W kiosku istnieje osobny punkt sterowania.
- Działo pokładowe ma model 3D, ruch lufy i odrzut; przeładowanie torpedy ma animację marynarza i torpedy.
- Wnętrze pokazuje do ośmiu modeli marynarzy jednocześnie, z czterema fazami chodu.

**Co nadal jest uproszczone:**
- Kierowanie okrętem jest aktywowane przez stanowisko, ale komendy nadal pochodzą z klawiatury; model koła/telegrafu nie jest zestawem niezależnych, klikalnych manipulatorów z animowanym położeniem.
- Kuchnia ma geometrię 3D, ale nie ma wpisu w STATIONS ani komendy gotowania.
- Hydrofony mają model i punkt STATIONS, lecz brak pełnej ręcznej obsługi analogowej i procedury meldunku.
- System załogi ma listę spacerujących postaci i pojedyncze pole torpedo_reload_task. Nie ma ogólnego rejestru zadań, kolejek, rezerwacji stanowisk, przerwań, wznowień ani priorytetów.

**Wniosek:** nie przebudowywać od zera wnętrza ani interakcji. Rozszerzać istniejące STATIONS, projekcję paneli i ship_commands. Dla steru i telegrafu dodać niezależne interakcje z fizycznymi manipulatorami; klawiatura może pozostać alternatywą. Kuchnię dodać jako STATION i zadanie Z-14. Hydrofon rozbudować jako stanowisko z fizycznym kierunkiem nasłuchu i meldunkiem. Z-14 powinno zastępować wyspecjalizowane taski etapowo, zachowując testy regresji.

### 12.14 Praktyka patrolowa Orła: trym, hydrofony i woda słodka

„Nasze Sygnały” nr 162 zawierają przedruk raportu brytyjskiego zastępcy szefa wywiadu morskiego z 21 października 1939 r., sporządzonego po wizycie na ORP „Orzeł” i rozmowach z oficerami. To relacja współczesna wydarzeniom, ale część opisu opiera się na opowiadaniu załogi, a tekst ma późniejsze przypisy Jerzego Pertka. Nie jest to oryginalny dziennik okrętowy.

1. **Korekta trymu w Tallinnie:** po wejściu na skałę załoga opróżniła przednie zbiorniki balastowe i napełniła wodą tylne, po czym cofając, zwolniła dziób. To praktyczny dowód niezależnej obsługi grup dziobowych i rufowych; brak danych o ilości wody i czasie operacji.
2. **Przedmuchanie balastów:** podczas przejścia przez płytki rejon Falsterbo załoga przedmuchała pozostałe zbiorniki balastowe sprężonym powietrzem. To tryb awaryjny uzyskania dodatniej pływalności, nie zwykła regulacja głębokości.
3. **Hydrofony i cisza:** załoga podejrzewała, że została wykryta przez hydrofony. Okręt położył się na dnie i przez około 20 godzin słyszał nad sobą ten sam szum śrub. To wspiera mechanikę niepewnego kontaktu akustycznego i rozpoznawania dźwięku śrub, ale nie potwierdza regulacji częstotliwości ani modelu hydrofonu.
4. **Woda słodka i wyparownik:** pod koniec bałtyckiego patrolu odnotowano poważny brak wody słodkiej; załoga miała przez około tydzień nie mieć wody nawet do mycia i herbaty. Według raportu wyparownik działał tylko wtedy, gdy diesle pracowały z prędkością co najmniej 12 węzłów; załoga unikała takiej prędkości, aby oszczędzać paliwo. To sprzęga wodę, produkcję wody, pracę diesli i oszczędzanie paliwa.

Źródło: „Nasze Sygnały”, nr 162 (maj–sierpień 1988), s. 2–7, przedruk raportu z 21.10.1939 r. i przypisy Jerzego Pertka: https://muzeummw.pl/wp-content/uploads/2022/11/NS-162-1988.5-8.pdf#page=12.

**Kandydaty na przyszłe mechaniki (do zatwierdzenia):** niezależne napełnianie/opróżnianie grup dziobowych i rufowych; osobny przedmuch awaryjny sprężonym powietrzem; kontakt hydrofoniczny z niepewnym namiarami i możliwością ciszy/położenia się na dnie; zapas wody słodkiej i wyparownik z warunkami pracy powiązanymi z silnikami Diesla i paliwem; kuchnia korzystająca z istniejących racji i zapasu wody.

### 12.15 Audyt fizyki zanurzenia — obecny model kontra sterowanie Orła

Dodatkowy przegląd game_core.py i ship_commands.py wykazał, że obecne zanurzanie jest bardzo uproszczone:
- ship_commands._depth_step() zmienia jeden ballast_level; 1 punkt procentowy odpowiada 2 m zadanej głębokości.
- game_core.advance_systems() wylicza target_depth bezpośrednio z ballast_level (plus dodatkowy wpływ ciężkiego zalania), a następnie przesuwa depth w stronę celu z ograniczeniem 1,2 m na sekundę.
- Ten ruch nie zależy od prędkości okrętu, kąta dziobowych/rufowych sterów zanurzenia ani od hydrodynamicznego działania sterów. Okręt może więc w tym modelu zmieniać głębokość bez prędkości przez samą zmianę procentu balastu.
- Nie ma osobnego trymu dziobowego/rufowego ani przechyłu. Brakuje niezależnego stanu zbiorników balastowych, wyrównawczych i sprężonego powietrza.
- Model historyczny wskazuje hydrauliczne sterowanie sterami zanurzenia, zaworami balastów i peryskopami. „Nasze Sygnały” opisują rzeczywiste użycie przednich i tylnych grup balastowych do korekty trymu oraz awaryjne przedmuchanie balastów sprężonym powietrzem.

**Wniosek:** nie wystarczy zastąpić ballast_level dwoma suwakami. Docelowy model powinien rozdzielić:
1. stery zanurzenia dziobowe i rufowe — położenie/awaria oraz siła zależna od prędkości;
2. zbiorniki balastowe — zawartość wody i zawory odpowietrzające/odwietrzniki;
3. zbiorniki wyrównawcze/trymowe — korekta położenia wzdłużnego i poprzecznego;
4. sprężone powietrze — ograniczony zasób do przedmuchiwania, szczególnie w sytuacji awaryjnej;
5. wynik fizyczny — głębokość, trym i przechył wynikające z masy, wyporu, prędkości i sterów.

**Bezpieczna kolejność:** najpierw projekt danych zbiorników i migracji zapisów; następnie osobny model trymu i sterów; dopiero potem zmiana dynamiki głębokości. Nie zmieniać obecnego modelu depth/ballast bez testów zapisów kampanii, zanurzania, wynurzania, zalania i sterowania.

**Doprecyzowanie obsługi działa i animacji GUI po sprawdzeniu main.py:**
- Działo pokładowe już ma tryb „OBSŁUGA BEZ MENU”: A/D obraca lufę, W/S reguluje elewację, T wybiera cel, spacja strzela. Model 3D lufy reaguje na bearing/elevation i odrzut. Nie należy opisywać tego jako osobnego menu, którego trzeba dopiero usunąć.
- Nadal są to komendy klawiaturowe, nie manipulowanie fizycznym kołem/pokrętłem w świecie 3D. Dalsza poprawa powinna dodać klikane/animowane manipulatory, zachowując klawiaturę jako alternatywę.
- Ogólny pulpit stanowiska jest już zakotwiczony w świecie gry naprzeciw urządzenia; łącznik i obrys pulsują, a wykryte kontakty mają podświetlenie hover i można je kliknąć. To istniejący wzorzec GUI do rozwijania, a nie funkcja do pisania od zera.

### 12.16 Nawigacja bez map i wiarygodność informacji radiowych — materiał z patrolu 1939

Raport z 21 października 1939 r. w „Naszych Sygnałach” opisuje również ograniczenia nawigacji ORP „Orzeł”:
- W Tallinnie zabrano okrętowi wszystkie mapy morskie, ale pozostały Spis Latarń oraz niemieckie tablice nawigacyjne (Nautische Tafeln).
- Oficerowie sporządzili własne mapy Bałtyku i Sundu na podstawie pozycji geograficznych świateł nawigacyjnych, znajomości geografii i dostępnych tablic.
- Według raportu podczas długiego przejścia w zanurzeniu błąd zliczonej pozycji mógł osiągnąć 15 mil lub więcej, m.in. z powodu prądów i braku bieżących obserwacji. Tekst nie doprecyzowuje jednostki „mil”, więc nie należy automatycznie zapisywać tej wartości jako 15 Mm.
- Załoga odbierała wiadomości radiowe po polsku. Jedna z nich powtarzała niemiecki fałszywy komunikat o zamordowaniu estońskich strażników; wiadomość wpłynęła na decyzję załogi o zmianie zamiaru.

**Stan kodu:** advance_navigation() oblicza pozycję geograficzną bezpośrednio z kursu, prędkości i czasu, po czym zapisuje dokładne współrzędne. W tej funkcji nie ma dryfu prądów, błędu zliczenia ani rozdzielenia pozycji rzeczywistej od szacowanej. Mapa może więc pokazywać pozycję bardziej precyzyjną, niż pozwalałaby na to historyczna nawigacja podwodna.

**Stan meldunków radiowych:** world_simulation.advance_radio() już generuje przybliżone meldunki o niektórych niewykrytych statkach handlowych co 20 minut, pod warunkiem włączonej i sprawnej radiostacji oraz anteny na powierzchni. Współrzędne meldunku dostają niezależny losowy błąd od −0,7 do +0,7 Mm na każdej osi; maksymalny błąd odległościowy wynosi więc około 0,99 Mm (√(0,7² + 0,7²)). Raport zapisuje x/y/minutę/tekst. Brakuje jednak nadawcy, źródła, wiarygodności, terminu ważności i historii potwierdzeń/sprostowań. To znaczy, że nie trzeba pisać systemu meldunków od zera; należy rozszerzyć istniejący mechanizm o metadane i aktualność informacji.

**Wniosek projektowy (opcjonalny tryb realizmu):**
1. Rozdzielić rzeczywistą pozycję świata od pozycji szacowanej przez załogę.
2. W zanurzeniu zwiększać niepewność pozycji w czasie, zależnie od czasu bez obserwacji, prądów i błędu kursu/prędkości.
3. Aktualizować pozycję szacowaną po obserwacji świateł/brzegu, pomiarach głębokości, wynurzeniu i poprawkach nawigatora.
4. Spis świateł, tablice nawigacyjne i mapa powinny być przedmiotami/źródłami informacji; utrata mapy nie musi oznaczać całkowitej utraty nawigacji.
5. Meldunki radiowe powinny mieć nadawcę, czas, obszar, datę ważności i poziom wiarygodności. Nie każdy odebrany komunikat jest prawdziwy ani aktualny.
6. Zachować czytelną mapę strategiczną; nie ukrywać pozycji bez jasnego interfejsu szacowanej pozycji i stopnia niepewności.

Źródło: „Nasze Sygnały”, nr 162 (maj–sierpień 1988), s. 2–7, przedruk raportu brytyjskiego wywiadu morskiego z 21.10.1939 r. i przypisy Jerzego Pertka: https://muzeummw.pl/wp-content/uploads/2022/11/NS-162-1988.5-8.pdf#page=12. To relacja współczesna wydarzeniom, ale część opisu pochodzi z rozmów z załogą; nie jest to dziennik nawigacyjny.

**Uwaga dotycząca torped:** ten sam raport podaje, że po zabraniu przez Estończyków 14 torped na okręcie pozostały cztery w aparatach i dwie zapasowe. Jest to stan po konfiskacie w Tallinnie, a nie standardowa konfiguracja początkowa patrolu. Wspiera jednak potrzebę rozróżnienia torped w wyrzutniach i w magazynie oraz zachowania bilansu amunicji.

### 12.17 Sprzęt hydroakustyczny Orła — hierarchia źródeł i nierozstrzygnięte modele

Porównanie publikacji Muzeum Marynarki Wojennej, IPN i dyskusji technicznych wymaga rozdzielenia kilku różnych funkcji urządzeń. Nie należy traktować słów „hydrofon”, „hydrolokator”, „echosonda”, „dalmierz podwodny” i „oscylator łączności” jako synonimów.

**Ustalenia o wysokiej pewności:**
- Broszura IPN opisuje marynarzy „podsłuchowców” obsługujących hydrofony podczas patrolu Orła. Współczesny przypis wyjaśnia ich rolę jako pasywny nasłuch dźwięków innych jednostek.
- „Nasze Sygnały” nr 166 (1990) podaje dla ORP „Orzeł” „hydrolokator (typ ?)” — autor nie znał lub nie podał typu urządzenia. Publikacja podaje też 12 wyrzutni torpedowych, w tym 4 dziobowe, 4 rufowe i dwie podwójne wyrzutnie obrotowe.
- „Biuletyn Historyczny Muzeum Marynarki Wojennej” nr 14 (1995) stwierdza, że „Orzeł” i „Sęp” miały echosondy Atlas-Werke oraz podwodne dalmierze i goniometry pochodzące z przemysłu holenderskiego. Ten fragment nie podaje modeli ani szczegółowego zakresu funkcji.
- Ta sama publikacja rozróżnia wyposażenie „Orła” i „Sępa” od innych okrętów: opisuje francuskie hydrofony na jednostkach budowanych w stoczniach angielskich i na ORP „Gryf”, ale nie przypisuje ich wprost Orłowi.

**Hipotezy o niższej pewności — nie wpisywać do specyfikacji gry:**
- Dyskusja na Forum Okrętów Wojennych z 2014 r. próbuje odtworzyć zestaw wyposażenia na podstawie wykazów ORP „Sęp” z 1948 r. i porównań z planami. Wymienia m.in. Atlas-Werke 60W (echosonda), Atlas-Werke G.M. 320 B (oscylator), SCAM Peryter / Langevin-Florisson (urządzenie ultradźwiękowe) i Atlas-Werke Multispot (szumonamiernik).
- Autorzy dyskusji zaznaczają niepewność, a część danych dotyczy „Sępa” po wojnie. Nie jest to wystarczający dowód, że każdy z tych modeli był na „Orle” w 1939 r.
- Wtórne strony internetowe powtarzają nazwy Peryter i Atlas Multispot, ale nie zastępują dokumentacji stoczniowej lub wykazu wyposażenia „Orła”.

**Rozdzielenie funkcji dla przyszłego modelu:**
1. Pasywny szumonamiernik/hydrofony — odbiór dźwięków śrub i innych źródeł, namiar i sygnatura akustyczna; obsługiwany przez podsłuchowców.
2. Aktywne urządzenie echonamierzające/dalmierz podwodny — wysyłanie sygnału i analiza echa; model i parametry wymagają potwierdzenia.
3. Echosonda pionowa — pomiar głębokości pod kilem; nie jest tym samym co wykrywanie statków.
4. Oscylator podwodny — łączność akustyczna z inną jednostką; nie jest sonarem ani hydrofonem.
5. Goniometr/dalmierz podwodny — nie utożsamiać automatycznie z pasywnym hydrofonem bez sprawdzenia terminologii oryginalnego dokumentu.

**Konsekwencja dla kodu:** obecny model gry ma pasywny nasłuch i aktywny impuls, ale nie ma osobnych urządzeń echosondy głębokościowej ani łączności oscylatorowej. Nie należy teraz zmieniać ich nazw na Peryter/Multispot ani dodawać historycznych zasięgów i częstotliwości. Najpierw trzeba uzyskać pierwotny wykaz wyposażenia, rysunki urządzeń lub dokumentację producentów. Do tego czasu używać nazw funkcjonalnych: „hydrofony”, „nasłuch pasywny”, „impuls aktywny”, „pomiar głębokości”.

**Źródła:**
- IPN, „ORP Orzeł”, opis podsłuchowców i hydrofonów: https://edukacja.ipn.gov.pl/download/210/539507/ORPOrzelBROSZApoprawionaPL.pdf.
- „Nasze Sygnały”, nr 166 (1990), s. 36, „O.R.P. Orzeł”: https://muzeummw.pl/wp-content/uploads/2022/11/NS-166-1990.1-6.pdf#page=36.
- Muzeum Marynarki Wojennej, „Biuletyn Historyczny” nr 14 (1995), fragment o wyposażeniu „Orła” i „Sępa”: https://muzeummw.pl/wp-content/uploads/2020/07/NR_14_1995.pdf#page=73.
- Forum Okrętów Wojennych, dyskusja „Szumonamierniki na okrętach II RP”, 2014 — wyłącznie jako trop badawczy, nie źródło rozstrzygające: https://www.fow.pl/forum/viewtopic.php?start=16&t=7851.

### 12.18 Korespondencja adm. Czernickiego — mocniejszy trop, ale nie dowód instalacji na Orle

Dyskusja na Forum Okrętów Wojennych z października 2014 r. przytacza fragment pisma adm. Czernickiego do kmdr. Rymszewicza oraz odpowiedź z brytyjskiej Admiralicji. Nie udało się w tej sesji dotrzeć do oryginału pisma w archiwum, więc cytat traktuję jako reprodukcję wtórną, ale wskazuje konkretny kierunek kwerendy.

W cytowanym piśmie Czernicki prosił o ustalenie, jakich urządzeń brytyjska marynarka używa do podsłuchu i łączności podwodnej. Wymieniono trzy klasy:
1. Oscylatory do łączności podwodnej: 2100 okresów/s, około 100 liter/min i zasięg około 15 Mm.
2. Stacje ultradźwiękowe do sondażu poziomego/detekcji i łączności podwodnej kluczem oraz telefonicznie; oczekiwano dokładności namiaru około 1°, nasłuchu szumów jednostek w ruchu co najmniej 2000 m, sondażu poziomego co najmniej 1000 m i łączności kluczem około 5000 m.
3. Wielomikrofonowe aparaty podsłuchowe (multispoty), z dokładnością namiaru 1–2° i zasięgiem 4–6 km.

Według cytowanej odpowiedzi brytyjskiej:
- producent oscylatorów nie został ujawniony, ponieważ urządzenia wytwarzano dla Admiralicji i były tajne;
- stacje ultradźwiękowe do sondowania dostarczała francuska firma SCAM;
- w odniesieniu do multispotów Brytyjczycy nie podali własnego dostawcy, ale wspomnieli o próbach niemieckich aparatów Atlas-Werke.

**Ograniczenie interpretacji:** pismo dotyczy rozpoznania rynku i parametrów urządzeń, nie jest wykazem wyposażenia ORP „Orzeł” ani protokołem odbioru. Forum dyskutuje, czy podobne rozwiązania zastosowano na okrętach typu Orzeł, a część rekonstrukcji opiera na planie i danych ORP „Sęp” z 1948 r. To cenna hipoteza badawcza, ale nie potwierdzenie modeli na Orle w 1939 r.

**Co można bezpiecznie wykorzystać w projekcie już teraz:**
- historycznie uzasadnione są odrębne funkcje: pasywny nasłuch wielomikrofonowy, aktywne sondowanie/detekcja, pomiar głębokości i łączność akustyczna;
- parametry z pisma Czernickiego są wymaganiami/benchmarkiem z korespondencji, nie zmierzonymi osiągami sprzętu Orła;
- nie przenosić do gry 15 Mm, 2 km, 1 km, 5 km, 4–6 km ani dokładności 1° jako parametrów urządzeń Orła bez potwierdzenia ich montażu i warunków pomiaru;
- następna kwerenda powinna dotrzeć do oryginalnego pisma Czernickiego, odpowiedzi Admiralicji oraz rysunku z oznaczeniami 78, 81, 98 i 99, a następnie porównać je z planem generalnym i dokumentacją stoczniową.

Źródło cytatu i dalszej dyskusji: Forum Okrętów Wojennych, „Szumonamierniki na okrętach II RP”, posty z 15–19.10.2014 r.: https://www.fow.pl/forum/viewtopic.php?start=16&t=7851. Oryginał korespondencji nie został tu niezależnie zweryfikowany.

### 12.19 Konkretna sygnatura archiwalna do dalszej kwerendy

„Biuletyn Historyczny Muzeum Marynarki Wojennej” nr 14 (1995), w przypisie do informacji o wyposażeniu „Orła” i „Sępa”, wskazuje relację S. Rymszewicza „Organizacja Służby Technicznej KMW”, przechowywaną w Muzeum Marynarki Wojennej pod sygnaturą **48, s. 18**. Inna publikacja identyfikuje tę samą relację pełniejszym tytułem: „Organizacja służby technicznej w Kierownictwie Marynarki Wojennej w Warszawie w latach 1938–1939”, sygn. 48, s. 10–11. To bardziej konkretny cel kwerendy niż ogólna prośba o „materiały o hydrofonach”.

Wniosek do MMW powinien poprosić o:
1. możliwość wglądu lub kopię stron 10–11 i 18 relacji S. Rymszewicza, sygn. 48;
2. wskazanie dokumentów źródłowych dla zdania o echosondach Atlas-Werke i podwodnych dalmierzach/goniometrach holenderskich;
3. weryfikację, czy dokumentacja stoczniowa zawiera wykaz urządzeń oznaczonych na planie numerami 78, 81, 98 i 99;
4. wskazanie, czy zachowała się korespondencja adm. Czernickiego z kmdr. Rymszewiczem dotycząca sprzętu podsłuchu i łączności podwodnej.

Nie wysłano jeszcze zapytania. Nie zakładamy, że wszystkie wskazane dokumenty są dostępne ani że sygnatura 48 zawiera pełną specyfikację.

### 12.20 Oryginalne mapy Mariana Mokrskiego — dostępna kopia cyfrowa w MMW

Nowe źródło rozstrzyga, że nie trzeba czekać wyłącznie na dostęp do oryginału w Londynie:
- „Nautologia” nr 159 (2022), s. 55, podaje, że oryginał mapy por. Mariana Mokrskiego znajduje się w Instytucie Polskim i Muzeum im. gen. Sikorskiego w Londynie, a Muzeum Marynarki Wojennej w Gdyni posiada **dokładną elektroniczną kopię tej mapy**.
- Publikacja rozróżnia trzy opracowania Mokrskiego: Mapę nr 1 „Bałtyk i Cieśniny Duńskie”, mapę Sundu w większej skali oraz szkic przejścia przez Cieśniny Bałtyckie, który nie był naniesiony na siatkę kartograficzną.
- Wystawowa reprodukcja mapy nr 1 w zbiorach PISM ma w tytule skalę 1:1 500 000 i dopisek, że głębokości podano w metrach i domysłach. Nie traktować głębokości na tej mapie jako dokładnej batymetrii.
- Współczesna rekonstrukcja Janusza Adrianka z 2021 r. jest osobnym opracowaniem, a nie oryginałem Mokrskiego. Artykuł w „Nautologii” opisuje jego dwie ręcznie wykonane mapy Bałtyku i Sundu oraz metodę odtworzenia siatki. W części publikacji pojawia się skala 1:500 000 dla mapy rekonstrukcyjnej; nie należy jej mylić ze skalą oryginalnej Mapy nr 1.
- Oficjalna strona PISM podaje, że czytelnia archiwum jest zamknięta od 15 listopada 2026 r. do 1 marca 2027 r. MMW z kopią cyfrową jest więc pierwszą drogą pozyskania materiału; PISM pozostaje alternatywą po otwarciu czytelni.

**Wniosek do dalszej kwerendy MMW:** prosić nie tylko o ogólny plan okrętu, ale także o wysokorozdzielczą kopię elektroniczną wszystkich trzech opracowań Mokrskiego, ze szczególnym uwzględnieniem Mapy nr 1, mapy Sundu i szkicu przejścia Cieśnin Bałtyckich. Poprosić o informację, czy kopia może być wykorzystana jako materiał referencyjny do prywatnego projektu gry oraz jakie warunki obowiązują przy publikacji reprodukcji.

**Zastosowanie w Orle:**
1. Odtworzyć trasę Tallin–Rosyth na podstawie oryginalnych punktów, świateł, pław, opisów i szkicu Sundu.
2. Użyć mapy jako źródła do ręcznej nawigacji i systemu pozycji szacowanej, a nie tylko jako dekoracyjnej tekstury.
3. Porównać mapę Mokrskiego z rekonstrukcją Adrianka i współczesnymi mapami batymetrycznymi; oznaczyć miejsca, gdzie głębokości na oryginale były szacowane.
4. Nie kopiować cyfrowej reprodukcji do gry bez sprawdzenia praw do wykorzystania. Na potrzeby gry można opracować własną mapę na podstawie zweryfikowanych danych i uzyskać zgodę na ewentualne użycie oryginalnego skanu.

Źródła:
- C. Dyrcz, „Współcześnie odtworzone mapy przejścia ORP „Orzeł” z Tallinna do Rosyth w pracy inżynierskiej”, „Nautologia” nr 159 (2022), s. 54–58: https://nautologia.pl/wp-content/uploads/2024/09/Nautologia_159_2022.pdf.
- PISM, cyfrowa prezentacja zbiorów, strony 58–59: https://pism.org.uk/wp-content/uploads/2024/04/IPMS_EKSPONATY_SPREADS_LR.pdf.
- PISM, informacja o zamknięciu czytelni: https://pism.org.uk/pl/.
- AMW, artykuł o rekonstrukcji mapy Janusza Adrianka: https://old.amw.gdynia.pl/index.php/ar/o-nas/aktualnosci/item/3899-historyczna-mapa-wojennego-przejscia-orp-orzel-z-tallina-do-rosyth-wspolczesnie-odtworzona-w-pracy-inzynierskiej.
### 12.21 UBOAT: kolejka rozkazów, obsada stanowisk i kontrola uszkodzeń

Przegląd oficjalnych dzienników deweloperskich UBOAT z 2021–2024 r. ujawnia kilka rozwiązań istotniejszych niż sama animacja marynarzy:

**Rozwiązania potwierdzone w UBOAT:**
- Marynarze reagują na przecieki i próbują je tymczasowo ograniczać, podczas gdy oficerowie zajmują się naprawą.
- Załoga może ustawiać skrzynie, aby dosięgnąć trudno dostępnego miejsca naprawy.
- Istnieje rozkaz awaryjnego zamknięcia wszystkich włazów.
- Nad postacią wyświetla się ikona aktualnie wykonywanej czynności.
- Zadanie rutynowego nasłuchu hydrofonowego ma widoczny pasek postępu przypisany do portretu radiotelegrafisty.
- Przy rozkazie ładowania torpedy można rozdzielić samo ładowanie od wcześniejszej konserwacji torpedy.
- System kolejkowania rozkazów musi uwzględniać odpoczynek oficera: po przebudzeniu oficer powinien wrócić do oczekującego rozkazu, a nie bezterminowo pozostać przy zadaniu rutynowym.
- Zadania wymagające tej samej przestrzeni nie mogą wykonywać się równocześnie, np. ładowanie dwóch rur lub ładowanie i konserwacja torped w tym samym miejscu.

Źródła: oficjalny dziennik B129 Dev Diary #4 z 21.03.2021 (przecieki, zamykanie włazów, ikony czynności, animacja i sprężone powietrze torped); oficjalny patch 2024.1 Patch 20 z 10.11.2024 (postęp nasłuchu, ładowanie/konserwacja torped, kolejka rozkazów); patch 2024.1 Patch 7 z 13.08.2024 (blokada równoczesnych zadań korzystających z tej samej przestrzeni): https://store.steampowered.com/news/posts/?appids=494840&enddate=1617541306&feed=steam_community_announcements ; https://store.steampowered.com/news/posts/?appids=494840&enddate=1731963465&feed=steam_community_announcements ; https://store.steampowered.com/news/posts/?appids=494840&enddate=1725532602&feed=steam_community_announcements.

**Stan Orła po audycie kodu:**
- `crew_movement.py` ma zwykły spacer marynarzy oraz dedykowany `torpedo_reload_task` z fazami: dojście do magazynu, pobranie torpedy, transport, umieszczenie.
- `submarine_interior.py` może zarezerwować jednego marynarza na czas przeładunku. Jest to pojedyncze pole zadania, a nie wspólny scheduler.
- `advance_crew_walkers` pomija zarezerwowanego marynarza, ale pozostali marynarze chodzą patrolowo po korytarzu. Nie ma globalnej kolejki zadań, rezerwacji przestrzeni/stanowisk, priorytetów, przerywania alarmem ani wznowienia po odpoczynku.
- `damage_model.py` śledzi zalanie w sekcjach i przepływ wody, ale nie ma ogólnego przydzielania marynarzy do tymczasowego ograniczania przecieków, zamykania grodzi ani wspólnego systemu zadań pomp/napraw.
- Stanowisko hydrofonu istnieje, lecz nie ma zadania wachty hydrofonowej z przypisanym marynarzem i postępem.
- PR #40 (Z-40, Issue #13) jest aktualnym, otwartym szkicem implementacji dwóch abstrakcyjnych zbiorników dziobowego/rufowego, uproszczonego trymu i awaryjnego przedmuchu. Nie jest jeszcze częścią `main`; jego autorzy oznaczają szybkości, koszt powietrza i zużycie hydrauliki jako parametry balansu, nie dane historyczne. PR #20 został zamknięty bez scalania i zastąpiony PR #40. Dwa zbiorniki są fundamentem sterowania, nie pełnym modelem wszystkich historycznych zbiorników Orła.

**Przełożenie na Orła — wykorzystać istniejące Issue #14 / Z-41, nie tworzyć kolejnego systemu:**
1. Wspólny format zadania: ID, typ, cel, wymagane kwalifikacje, przypisany marynarz, stan, priorytet, postęp, zasoby i zajmowana przestrzeń.
2. Stany: `pending → assigned → travelling → working → completed`; dodatkowo `paused`, `interrupted` i `failed`. Każde przejście ma warunki i bezpieczny punkt zapisu.
3. Rezerwacje: jeden marynarz nie może mieć dwóch zadań; stanowisko i wąska przestrzeń robocza również mogą być zarezerwowane przez jedno zadanie. Zwalniać je po sukcesie, przerwaniu i błędzie.
4. Priorytety alarmowe: awaria, pożar i zalanie mogą przerwać zadanie rutynowe; po alarmie wznowić je tylko, jeśli cel i warunki nadal istnieją.
5. Widoczność: ikona czynności nad marynarzem, pasek postępu na stanowisku/portrecie, jawny komunikat o braku wolnego personelu lub zablokowanym dostępie.
6. Pierwsze adaptery: przeładunek torped (bez zmiany jego obecnego przebiegu), wachty hydrofonowe, obsługa działa, zamykanie grodzi, ograniczanie przecieków, pompowanie i naprawy.
7. Działo nadal ma być obsługiwane przez fizyczne elementy świata gry; system rozkazów przydziela obsadę i animuje czynności, nie zastępuje stanowiska osobnym menu.

**Historyczne zastrzeżenia:**
- Rozkaz zamknięcia wszystkich włazów i ustawianie skrzyń są wzorcami rozgrywki UBOAT; dla Orła trzeba odwzorować polskie rozmieszczenie włazów, grodzi i wyposażenia.
- UBOAT zużywa sprężone powietrze przy wystrzale torped. Dla historycznego ORP „Orzeł” źródła wtórne wskazują jednak aparat strzału dyskretnego ŁS, którego zadaniem było niedopuszczenie do powstania pęcherzy zdradzających pozycję. Nie przenosić do Orła liczbowego kosztu, pojemności ani sposobu sterowania sprężonym powietrzem z UBOAT; najpierw ustalić konstrukcję i działanie aparatu ŁS/ŁŚ. Nie zakładać też, że aparat działał bez udziału sprężonego powietrza — źródła potwierdzają efekt, nie szczegóły mechanizmu.
- Automatyczny cykl zanurzenia i wynurzenia na rutynowy nasłuch hydrofonowy nie powinien być kopiowany bez potwierdzenia historycznego i dopasowania do warunków Orła. Potwierdzona jest obsługa hydrofonów przez podsłuchowców, nie automatyczny program.

**Wniosek:** najważniejszą luką Orła nie jest liczba animacji, lecz brak wspólnego systemu zadań. Issue #14 / Z-41 już opisuje właściwy zakres; nie dodawać osobnego równoległego frameworka. Z-15 powinno korzystać z tego samego schedulera do reakcji na awarie i zalania.

### 12.22 UBOAT 2025.1: uszkodzenia statków i zachowanie po trafieniu

Aktualizacja UBOAT 2025.1 (20.01.2025) rozszerzyła symulację uszkodzeń statków nawodnych. Oficjalny changelog wymienia osobne obszary: maszynownie, magazyny amunicji, kotłownie, ładownie, pasy pancerne i ochronę przeciwtorpedową. Dodał też rzeczywiste przedziały kadłuba do danych statków, różną jakość wykonania jednostek, aktywną kontrolę uszkodzeń przez załogi NPC (łatanie mniejszych przestrzelin i pompowanie), stany grodzi i zależne od alarmu/damage control zamykanie ich. Przebicie grodzi przez ciśnienie ma być słyszalne przez hydrofon. Changelog zaznacza też, że w aktualizacji poprawiano balans i skuteczność tych mechanik.

Źródło: oficjalny changelog UBOAT 2025.1, 20.01.2025: https://store.steampowered.com/news/posts/?appids=494840&enddate=1737739186&feed=steam_community_announcements.

**Stan Orła po audycie kodu:**
- Kontakty statków w `game_core.py` mają głównie pozycję, kurs, prędkość, typ, wykrycie, pewność i pojedyncze `hull_percent`/ `sunk`.
- Trafienie torpedą w `advance_torpedoes()` natychmiast wywołuje `sink_contact()`: statek jest zatapiany bez modelowania miejsca trafienia, zalewania lub postępującej utraty pływalności.
- Trafienie z działa w `fire_deck_gun()` odejmuje stałe 30 punktów procentowych kadłuba. Brak stref trafienia, pożarów, maszynowni, magazynów amunicji i napraw NPC.
- `damage_model.py` dotyczy uszkodzeń własnego okrętu podwodnego, nie statków będących celami. Jego sześć sekcji nie jest modelem przedziałów przeciwnika.
- `combat_ai.py` nakłada na Orła uproszczone uszkodzenia od ostrzału i bomb głębinowych, przypisując je do sekcji własnego kadłuba. Nie symuluje załóg wrogich statków usuwających szkody.

**Proponowany etapowy model celów nawodnych:**
1. Wspólny stan uszkodzeń per jednostka: przedziały/sekcje, integralność, zalanie, pożar, stan napędu i sterowania; typy jednostek mogą mieć różną szczegółowość.
2. Trafienie ma pozycję i typ obrażeń. Torpeda nie zatapia automatycznie każdego celu; powoduje uszkodzenia i zalanie, a zatonięcie wynika z utraty pływalności/stabilności albo krytycznego zdarzenia.
3. Działo zadaje mniejsze, lokalne uszkodzenia. Dopiero trafienie w odpowiedni obszar może unieruchomić napęd, wywołać pożar lub uszkodzić magazyn.
4. Grodzie i pompy powinny spowalniać zatapianie, a stan alarmu określać gotowość załogi do reakcji. Na początek wystarczy uproszczony model kilku klas statków.
5. Utrata napędu, sterowania lub łączności wpływa na zachowanie kontaktu w świecie: prędkość, kurs, możliwość alarmowania eskorty i ucieczki.
6. Zapis zdarzeń musi rozróżniać: trafienie, uszkodzenie krytyczne, pożar, utratę napędu, opuszczenie statku i zatonięcie.

**Priorytet i ograniczenia:**
- To osobny etap po stabilizacji nawigacji, balastu i Z-41; nie łączyć go z migracją własnych ośmiu przedziałów Orła.
- Nie kopiować bezpośrednio typów przedziałów Type VII C. Dla statków handlowych i eskort należy tworzyć modele zależne od klasy i tylko w zakresie potrzebnym rozgrywce.
- Nie należy implementować wszystkich typów ładunków i pancerza naraz. Pierwszy testowalny etap to lokalne uszkodzenia, zalanie, utrata napędu i stopniowe tonięcie.

### 12.23 Historyczny aparat strzału dyskretnego ŁS — ważna różnica względem UBOAT

W opracowaniach wtórnych dotyczących typu „Orzeł” pojawia się **aparat strzału dyskretnego**. Opracowanie Andrzeja Makowskiego podaje nazwę ŁS i stwierdza, że wszystkie polskie okręty podwodne miały urządzenie umożliwiające strzelanie z zanurzenia bez tworzenia pęcherzy powietrznych zdradzających pozycję. Opracowanie ORP „Orzeł” podaje wariant zapisu ŁŚ i twierdzi, że aparat znajdował się przy każdej z 12 wyrzutni. To mocna podstawa, by uznać samą funkcję za historyczną, ale nie opisuje jeszcze konstrukcji. W źródłach wtórnych występuje rozbieżna pisownia **ŁS / ŁŚ**; do czasu odnalezienia dokumentacji technicznej zachowujemy oba warianty zamiast arbitralnie wybierać jeden.

Źródła:
- Fundacja „Odnaleźć Orła”, „Specyfikacja techniczna i uzbrojenie ORP Orzeł” — omawia zachowaną specyfikację i kontrakt oraz wymienia aparat strzału dyskretnego: https://santiodnalezcorla.pl/specyfikacja-techniczna-i-uzbrojenie-orp-orzel/.
- Andrzej Makowski, „Dywizjon okrętów podwodnych Polskiej Marynarki Wojennej w kampanii wrześniowej. Ocena operacyjno-taktycznego użycia”, opracowanie naukowe w repozytorium UAM: https://repozytorium.amu.edu.pl/server/api/core/bitstreams/4526ab35-bf18-491e-81e0-73b67fd36285/content.


**Dodatkowa uwaga źródłowa:** artykuł o typie „Orzeł” odsyła w sprawie aparatu do A. Makowskiego, s. 65–67. Makowski w przypisie 42 podaje jako podstawy W. Benedyczaka, „Morska broń minowa Polskiej Marynarki Wojennej w 1939 roku”, oraz A. Komorowskiego, „Broń torpedowa” (1995), s. 32–33. To wskazuje konkretne publikacje do dalszego sprawdzenia. Osobne opracowanie o typie „Wilk” podaje dostarczenie urządzeń ŁS z Francji w listopadzie 1938 r.; nie przenosić tej daty automatycznie na ORP „Orzeł”, którego wyposażenie i harmonogram odbioru były inne.

**Ograniczenia źródeł:** dostępne tu opisy potwierdzają istnienie i funkcję aparatu, ale nie opisują dostatecznie jego budowy, przebiegu cyklu, bilansu powietrza ani sposobu odzyskiwania pęcherzy. Nie należy dopowiadać, że działał identycznie jak urządzenie z UBOAT ani jak współczesny ORP „Orzeł”. Artykuł prasowy opisujący procedurę strzału na współczesnym ORP „Orzeł” dotyczy jednostki typu Kilo, a nie okrętu z 1939 r.; nie jest źródłem do rekonstrukcji historycznego mechanizmu.

**Stan kodu Orła:**
- `fire_torpedo()` i `fire_torpedo_straight()` tworzą torpedę i zmniejszają zapas amunicji.
- Nie ma kosztu sprężonego powietrza, śladu pęcherzy ani stanu aparatu ŁS.
- Nie ma więc jeszcze modelu historycznej dyskrecji strzału, ale też nie ma uzasadnienia, by zastępować go ogólnym zużyciem powietrza z UBOAT.

**Wniosek projektowy:**
1. W interfejsie wyrzutni uwzględnić przygotowanie aparatu ŁS jako osobny stan/procedurę, jeśli potwierdzi to dokumentacja.
2. Modelować efekt taktyczny: standardowy strzał z zanurzenia nie powinien automatycznie zdradzać pozycji przez pęcherze, jeżeli aparat jest sprawny i użyty.
3. Uszkodzenie aparatu powinno być osobnym skutkiem trafienia lub awarii dopiero po ustaleniu jego konstrukcji i lokalizacji.
4. Nie ustalać jeszcze zużycia sprężonego powietrza, pojemności zbiorników ani czasu cyklu.
5. Zapytać MMW o opis aparatu ŁS, jego schemat, producenta i powiązanie z torpedowymi wyrzutniami typu „Orzeł”.

To istotna różnica historyczna: UBOAT może być wzorcem tego, jak zasób wpływa na procedurę strzału, ale w Orle trzeba odwzorować polski aparat dyskretnego strzału, a nie kopiować koszt zasobu z Type VII C.

### 12.24 Przegląd aktualnego szkicu Z-40 — co rzeczywiście daje model dwóch zbiorników

Przejrzałem aktualny kod PR #40 / Issue #13, a nie tylko jego opis. To ważne, ponieważ PR #20 został zamknięty bez scalania, a PR #40 jest jego następcą.

**Co implementuje szkic PR #40:**
- `ballast_model.py` utrzymuje dwa wirtualne zbiorniki: dziobowy i rufowy, osobne nastawy, stopniowe napełnianie/opróżnianie, szybkie zanurzenie i awaryjny przedmuch.
- Średnia poziomów zbiorników daje docelową głębokość: 1 punkt procentowy odpowiada 2 m. Różnica poziomów daje umowny kąt trymu ograniczony do ±8°.
- `end_depths()` wylicza głębokość dziobu i rufy do prezentacji. Nie jest to jeszcze model hydrodynamiczny.
- `advance_systems()` używa stałych szybkości głębokości: 1,2 m/s normalnie, 2,4 m/s przy szybkim zanurzeniu i 3,0 m/s podczas awaryjnego przedmuchu.
- W zwykłym balastowaniu uczestniczą stan hydrauliki i dostępność zasilania; przedmuch awaryjny działa bez hydrauliki i zasilania elektrycznego.
- Zapas sprężonego powietrza jest uzupełniany w porcie przy pracujących silnikach. Koszty i szybkości są parametrami balansu.

**Czego PR #40 jeszcze nie modeluje:**
- Nie ma pojemności w m³, masy wody, wyporu ani rzeczywistej geometrii zbiorników.
- Dwa zbiorniki nie odwzorowują wszystkich historycznych zbiorników głównych, wyrównawczych, trymowych i kompensacyjnych.
- Nie ma kąta i pracy dziobowych/rufowych sterów zanurzenia ani zależności ich skuteczności od prędkości.
- Głębokość zmienia się według stałej szybkości, niezależnie od prędkości okrętu.
- Nie ma przechyłu poprzecznego, niezależnego balastu lewej/prawej burty ani awarii/rozszczelnienia konkretnego zbiornika.
- Trym jest uproszczonym wynikiem różnicy procentów, nie obliczeniem środka ciężkości i wyporu.

**Status walidacji:** PR #40 ma zielone workflowy dla swojego aktualnego HEAD i testy modelu/migracji, ale pozostaje szkicem. Nie wykonano ręcznego testu pełnej gry. Gałąź wymaga aktualizacji względem nowszego `main` przed scaleniem; nie traktować jej kodu jako już wdrożonego.

**Ocena:** to sensowny etap pośredni — lepszy od jednego `ballast_level`, bo wprowadza niezależny trym dziobowy/rufowy i awaryjny przedmuch. Nie należy jednak nazywać go pełną symulacją balastu ORP „Orzeł” ani uznawać za zakończenie Z-40. Kolejny etap wymaga sterów zanurzenia zależnych od prędkości i osobnego, historycznie zweryfikowanego schematu zbiorników. Nie blokować przy tym stabilizacji podstawowego modelu.

### 12.25 UBOAT: zbiornik impulsowy i tłumik pęcherzy — dwa osobne elementy procedury

Dokumentacja techniczna Type VII C dostępna w U-Boat Archive opisuje wyrzutnię torpedową zasilaną sprężonym powietrzem:
- torpedę wypycha impuls z powietrznego zbiornika impulsowego;
- podana w instrukcji pojemność zbiornika impulsowego wynosi 220 litrów;
- wyrzutnia ma osobny tłumik/suppressor, którego zadaniem jest zapobieganie powstawaniu pęcherzy zdradzających pozycję okrętu.

Źródło: U-Boat Type VIIC, *Ship Information*, s. 49, rozdział Armament, instrukcja techniczna: https://uboatarchive.net/Manual/Manual.htm. Dodatkowo oficjalny B129 Dev Diary #4 UBOAT potwierdza, że w grze odpalenie torpedy zużywa zapas sprężonego powietrza: https://store.steampowered.com/news/posts/?appids=494840&enddate=1623183279&feed=steam_community_announcements.

Uzupełniająco, Jak P. Mallmann Showell w *German Navy Handbook 1939–1945* opisuje niemieckie rozwiązanie, w którym powietrze użyte do wyrzucenia torpedy jest odprowadzane do wnętrza okrętu, aby nie wypływało na powierzchnię w postaci pęcherzy; autor zaznacza, że zwiększa to ciśnienie wewnątrz U-Boota. To możliwa analogia techniczna do idei aparatu ŁS/ŁŚ, ale nie dowód, że polski aparat działał identycznie. Źródło: https://www.academia.edu/25008130/German_Navy_Handbook, rozdział „Naval Weaponry”, fragment o wyrzutniach torpedowych.

**Znaczenie dla analizy Orła:**
- To pokazuje, że koszt sprężonego powietrza i ograniczenie pęcherzy są odrębnymi, choć powiązanymi elementami systemu.
- Historyczny aparat ŁS/ŁŚ w ORP „Orzeł” miał ten sam cel taktyczny — brak pęcherzy na powierzchni — ale dostępne źródła nie pokazują, czy używał zbiornika impulsowego, odzyskiwał powietrze do wnętrza okrętu, miał własną komorę tłumiącą, czy stosował inne rozwiązanie.
- Nie przenosić do Orła wartości 220 l z Type VII C. Nie ma podstaw, by uznać, że polski aparat miał tę samą konstrukcję lub pojemność. Niemiecki opis odprowadzania powietrza do wnętrza kadłuba warto potraktować jako hipotezę do sprawdzenia w dokumentach francuskich/holenderskich, nie jako gotowy opis ŁS/ŁŚ.
- Najbezpieczniejszy projekt przyszłej mechaniki rozdziela: stan gotowości wyrzutni, stan aparatu ŁS/ŁŚ (sprawny/uszkodzony), zasób powietrza (dopiero po potwierdzeniu) oraz widoczność śladu pęcherzy.
- Jeżeli aparat jest sprawny, strzał z zanurzenia powinien pozostać dyskretny. Jeżeli jest uszkodzony lub nieprzygotowany, można rozważyć ślad pęcherzy i ryzyko wykrycia — po ustaleniu realnego sposobu awarii.


**Dwie analogie techniczne — wyłącznie do postawienia pytań, nie do przenoszenia danych:**
- Muzeum francuskiego okrętu podwodnego *Espadon* opisuje butlę sprężonego powietrza używaną do wyrzucania torped oraz oddzielny „avaleur de bulles” (pochłaniacz pęcherzy). To pokazuje, że zbiornik wyrzutowy i urządzenie dyskretnego strzału mogą być dwoma odrębnymi podsystemami. *Espadon* jest jednak jednostką powojenną: https://www.saint-nazaire-musees.com/liste-ressources/visite-360/poste-torpilles-sous-marin-espadon-360/.
- Artykuł o współczesnym ORP „Orzeł” typu Kilo opisuje zasysanie pęcherzy do wnętrza okrętu. To także późniejsza konstrukcja, więc może służyć wyłącznie jako analogia działania, nie dowód dla jednostki z 1939 r.: https://szczecin.wyborcza.pl/szczecin/56,34939,11891160,Jak_wyglada_wewnatrz_najwiekszy_polksi_okret_podwodny_.html.

W zapytaniu do MMW warto więc pytać konkretnie o francuski aparat ŁS/ŁŚ: czy był pochłaniaczem pęcherzy, czy odprowadzał powietrze do wnętrza, czy miał własną komorę/butlę i jak był połączony z wyrzutnią. Nie zakładać, że mechanizm z *Espadona* lub współczesnego Kilo jest identyczny.

To ważna korekta wobec uproszczonego wniosku: nie chodzi o to, że Orzeł na pewno nie zużywał powietrza. Chodzi o to, że jego aparat dyskretnego strzału musi być rozpoznany jako osobny historyczny system, a nie zastąpiony niemieckim modelem Type VII C.

### 12.26 Archiwalne materiały nawigacyjne i plan roboczy ORP „Orzeł” — dostęp do źródeł

Udało się ustalić dokładniejszy stan zachowanych materiałów, co zmienia plan dalszej kwerendy:

**Mapy nawigacyjne Mariana Mokrskiego:**
- Mapę nr 1 „Bałtyk i Cieśniny Duńskie” wykonano w skali 1:500 000.
- Mokrski przygotował ponadto mapę Sundu w większej podziałce oraz szkic przejścia Cieśnin Bałtyckich/Kattegatu, który nie był naniesiony na siatkę kartograficzną.
- Oryginał Mapy nr 1 znajduje się w Instytucie Polskim i Muzeum im. gen. Sikorskiego w Londynie. Muzeum Marynarki Wojennej w Gdyni posiada jej dokładną kopię elektroniczną.
- Raport Czesława Dyrcza w „Nautologii” nr 159 (2022), s. 54–58, publikuje reprodukcję Mapy nr 1 oraz szkicu Sundu i opisuje metodę odtworzenia. Potwierdza też, że Mokrski używał Spisu Latarń i tablic nawigacyjnych, a jego trzy nakresy należy rozróżniać.
- Praca inżynierska Janusza Adrianka odtwarza mapę Bałtyku i mapę Sundu współczesnymi danymi. Jest użyteczna do analizy metody i trasy, ale nie jest oryginalnym źródłem z 1939 r.; zawiera więcej świateł i inne dane hydrograficzne.

Źródła:
- Czesław Dyrcz, „Współcześnie odtworzone mapy przejścia ORP „Orzeł” z Tallinna do Rosyth w pracy inżynierskiej”, *Nautologia* 2022, nr 159, s. 54–58: https://nautologia.pl/wp-content/uploads/2024/09/Nautologia_159_2022.pdf#page=55.
- Akademia Marynarki Wojennej / Czesław Dyrcz, omówienie pracy Janusza Adrianka: https://old.amw.gdynia.pl/index.php/ar/o-nas/aktualnosci/item/3899-historyczna-mapa-wojennego-przejscia-orp-orzel-z-tallina-do-rosyth-wspolczesnie-odtworzona-w-pracy-inzynierskiej.
- MMW posiadające kopię Mapy nr 1: potwierdzenie w *Nautologii* 2022, s. 55.

**Plan techniczny w Muzeum Marynarki Wojennej:**
- MMW posiada światłokopię planu technicznego ORP „Orzeł”, nabytą od prywatnego kolekcjonera w 2011 r. Według wypowiedzi Lecha Trawickiego plan sporządzono w Holandii po zbudowaniu okrętu, pod koniec lat 30.; mógł służyć inżynierowi mechanikowi jako dokumentacja robocza i zawiera odręczne notatki/szkice.
- Źródła podają różne wymiary egzemplarza: Miasto Gdynia 188 × 68 cm, a Polska Zbrojna 160 × 70 cm. Nie rozstrzygnięto, czy wynika to z pomiaru arkusza, podłoża po konserwacji, czy z różnych kopii. Wymiary wymagają potwierdzenia przez MMW.
- Według wypowiedzi przedstawiciela MMW oryginalne kalki rysunkowe znajdują się w archiwum miejskim we Vlissingen; egzemplarz w Gdyni jest jedną ze światłokopii. To kieruje kwerendę do Zeeuws Archief i zespołu archiwalnego stoczni De Schelde.
- Nie rozstrzygnięto, czy egzemplarz MMW jest dokładnie tą samą wersją rysunku co reprodukcja „GENERAL ARRANGEMENT ORZEL-SEP Z25” w broszurze IPN. Trzeba porównać tabliczkę tytułową, legendę, numery rysunków i odręczne naniesienia; nie zakładać ani tożsamości, ani odrębności.

Źródła:
- Polska Zbrojna, „ORP „Orzeł” w detalach”, 19.11.2016 — światłokopia MMW, oryginalne kalki we Vlissingen, wymiar 160 × 70 cm: https://www.polska-zbrojna.pl/home/articleshow/21096.
- Miasto Gdynia, „Plan „Orła” powrócił do Muzeum Marynarki Wojennej” — wymiar 188 × 68 cm: https://www.gdynia.pl/mieszkaniec/co-nowego%2C2774/plan-8222-orla-8221-powrocil-do-muzeum-marynarki-wojennej%2C459272.

**Konsekwencje dla projektu:**
1. Poprosić MMW o reprodukcję Mapy nr 1, którą muzeum posiada elektronicznie, oraz o mapę Sundu i szkic Kattegatu.
2. Poprosić MMW o skan światłokopii planu i potwierdzenie wymiarów, numeru rysunku, tytułu oraz relacji do reprodukcji IPN.
3. Równolegle przeszukać Zeeuws Archief pod kątem oryginalnych kalek, rysunków wykonawczych, rewizyjnych i planów maszynowych ORP „Orzeł”.
4. Zachować rozróżnienie: oryginalne mapy i plany z epoki, późniejsza rekonstrukcja Adrianka i współczesna mapa strategiczna gry.
5. Docelowo historyczna mapa może być osobnym przedmiotem w kabinie nawigacyjnej. Jej szczegółowość i dostępne informacje powinny zależeć od tego, jakie mapy i pomoce nawigacyjne załoga faktycznie posiada.

**Uwaga:** nie pobrano jeszcze pliku elektronicznej kopii Mapy nr 1 ani reprodukcji planu MMW. Potwierdzono ich istnienie, ale rozbieżność wymiarów i relacja do oryginalnych kalek wymagają kwerendy.

### 12.27 Zeeuws Archief — możliwy dostęp do oryginalnych rysunków stoczni De Schelde

Zeeuws Archief w Middelburgu przechowuje rozległe archiwum Koninklijke Maatschappij De Schelde (KMS), stoczni, która zbudowała ORP „Orzeł”. Zespół obejmuje lata 1875–1970 i zachował dokumentację budowy ponad 400 jednostek, od zamówień i ofert po rysunki konstrukcyjne, maszynowe, kotłowe, a w części przypadków także projekty wnętrz. Archiwum jest wskazywane jako wyjątkowo kompletne na tle innych holenderskich stoczni.

**Najważniejsze zespoły/inwentarze:**
- **Toegang 7532 — Tekeningen marinescheepsbouw KMS, 1876–1970.** Rysunki budowy okrętów wojennych; według Zeeuws Archief są cyfrowo dostępne i objęte online inwentarzem. To pierwszy trop do oryginalnych kalek i rysunków ORP „Orzeł”.
- **Toegang 7506 — Machinefabriek en ketelmakerij KMS, 1876–1938 (1947).** Rysunki maszyn i kotłów, potencjalnie silników, pomp, hydrauliki i urządzeń pomocniczych; rysunki są cyfrowo dostępne.
- **Toegang 7542 — Bestekken van schepen, machines en ketels, 1881–1950.** Specyfikacje i kontrakty stoczniowe; część jest zdigitalizowana.
- **Toegang 7214 — archiwum dyrekcji KMS, 1875–1970.** Zamówienia, korespondencja, księgi i inne dokumenty zarządcze; część dokumentów jest cyfrowa.
- **Toegang 7533 — rysunki budownictwa cywilnego i handlowego**, potencjalnie mniej istotne dla Orła.

Źródła:
- Oficjalna wyszukiwarka Zeeuws Archief, „Koninklijke Maatschappij De Schelde”: https://www.zeeuwsarchief.nl/zoekgids/koninklijke-maatschappij-de-schelde/.
- Zespół 7532, „Tekeningen Marinescheepsbouw KMS, 1876–1970”, dataset Open Data Archieven: https://opendata.archieven.nl/dataset/A4687B9BF5AC43C5ADC516F80023CE33.
- Zespół 7542, „Bestekken van schepen en/of machines en ketels, 1881–1950”: https://opendata.archieven.nl/dataset/5E36CB92468E482AA20922C947B31398.

**Co już wiadomo i czego jeszcze nie wiadomo:**
- MMW wskazuje, że oryginalne kalki planu „Orła” są w archiwum miejskim we Vlissingen. Zeeuws Archief zarządza archiwum KMS i udostępnia inwentarz rysunków marynarki (7532), więc jest najbardziej prawdopodobnym miejscem do znalezienia tych kalek.
- Nie odnaleziono jeszcze konkretnego numeru inwentarzowego/rysunku „Orzel” w katalogu online. Nie wolno twierdzić, że rysunki są już pobrane lub zidentyfikowane.
- Dostępność cyfrowa nie oznacza, że każdy dokument można pobrać bez ograniczeń; zespół 7532 ma ograniczenia wskazane w metadanych. Trzeba sprawdzić konkretny rekord i warunki reprodukcji.

**Zalecana kwerenda do Zeeuws Archief:**
1. W zespole 7532 szukać nazw: „Orzel”, „Orzeł”, „Sep”, „Sęp”, „Polish Navy”, „Poolse onderzeeboot”, „onderzeeboot Orzel”, a także numeru projektu/rysunku „Z25”.
2. Ustalić, czy istnieją rysunki ogólne, przekroje, rysunki zbiorników, rysunki hydrauliki, wyrzutni torpedowych i aparatu ŁS/ŁŚ.
3. W zespole 7506 sprawdzić dokumentację Sulzer 6QD 42, pomp i maszyn pomocniczych, ale nie zakładać, że wszystkie rysunki dotyczą konkretnego egzemplarza Orła.
4. W zespole 7542 odszukać kontrakt/specyfikację z 29 stycznia 1936 r. oraz późniejsze rewizje i listy wyposażenia.
5. W zespole 7214 szukać korespondencji dotyczącej zmian projektowych, brakujących części i odbioru okrętu w 1938–1939 r.

**Kontakt archiwum:** Zeeuws Archief, Hofplein 16, 4331 CK Middelburg, info@zeeuwsarchief.nl, tel. +31 118 678 800. Nie wysłano jeszcze zapytania.

### 12.28 Pogoda i wykrywanie — UBOAT 2025–2026 kontra Orzeł

Oficjalne aktualizacje UBOAT rozszerzyły pogodę z warstwy wizualnej do systemu operacyjnego:
- UBOAT 2025.1 Patch 8 wprowadził ujemny wpływ złej pogody na hydrofony pasywne i sonary aktywne.
- UBOAT 2025.1 Patch 11 dodał rozkazy stałe załogi: automatyczne uruchamianie sprężarek, zmianę oświetlenia zależnie od trybu/nocy oraz zamykanie włazu zewnętrznego w deszczu i przy wzburzonym morzu. Patch 12 poprawił symulację napływu wody przez właz w zależności od fal.
- UBOAT 2026.1 dodał prognozy radiowe o stałych porach, odbierane i dekodowane przez radiotelegrafistę; prognoza pojawia się też na mapie. Mgła zależy od daty i regionu, widzialność ma więcej poziomów, a nie tylko „mgła/bez mgły”. Poprawiono fale, widoczność gwiazd i możliwość nawigacji astronomicznej oraz wprowadzono strefy czasowe.
Źródła: oficjalne changelogi UBOAT 2025.1 Patch 8 i 11/12 oraz 2026.1: https://store.steampowered.com/news/posts/?appids=494840&enddate=1740425182&feed=steam_community_announcements ; https://store.steampowered.com/news/posts/?appgroupname=UBOAT&appids=494840&enddate=1776936029&feed=steam_community_announcements.

**Polski kontekst historyczny prognoz radiowych:**
- „Kalendarz Morski” z 1932 r., w artykule „Służba ostrzegawcza na wybrzeżu polskiem”, opisuje Państwowy Instytut Meteorologiczny i jego Wydział Morski w Gdyni. Mapy pogody sporządzano trzy razy na dobę; prognozę na następny dzień przygotowywano o 10:45, a o 11:00 radiostacja gdyńska nadawała ją statkom znajdującym się na morzu. To współczesny wydarzeniom dowód, że w Polsce istniała radiowa usługa prognoz morskich przed wojną.
- Polska przystąpiła 4 czerwca 1934 r. do Konwencji SOLAS z 1929 r.; jej art. 35 przewidywał codzienne radiowe biuletyny meteorologiczne dla żeglugi. Jednak art. 2 ust. 4 wyłączał okręty wojenne z zakresu konwencji, więc nie dowodzi to obowiązku ani praktyki odbioru prognoz na ORP „Orzeł”.
- Wyciąg z dziennika korespondencyjnego ORP „Orzeł” z września 1939 r. odnotowuje problemy z odbiorem łączności, m.in. brak możliwości podniesienia masztu antenowego i zakłócenia. To pokazuje, że odbiór prognoz na patrolu nie mógł być gwarantowany.

Źródła:
- „Kalendarz Morski” 1932, „Służba ostrzegawcza na wybrzeżu polskiem”, s. 148–152: https://jbc.bj.uj.edu.pl/Content/962834/NDIGCZAS095771_1932_001.pdf#page=151.
- Oświadczenie rządowe z 3.09.1934 r. w sprawie przystąpienia Polski do Konwencji SOLAS 1929, art. 2 ust. 4 i art. 35: https://eli.gov.pl/api/acts/DU/1934/815/text/I/D19340815.pdf#page=32.
- Wyciąg z dziennika korespondencyjnego ORP „Orzeł”, archiwum PISM, MAR.A.V.9/5: https://pism.org.uk/img/archiwum/dokumenty/MAR/MAR_A_R5_9/MAR_A_R5_09_05.pdf#page=73.

**Stan pogody w Orle (main):**
- `world_simulation.py` ma pięć stanów: clear, cloudy, rain, fog, storm. Każdy ma jedną stałą widzialność, mnożnik prędkości, poziom hałasu i stan morza.
- Pogoda zmienia się losowo po 25–55 minutach czasu symulacji. Wagi zależą od godziny, ale nie od daty ani położenia geograficznego.
- Widzialność zależy od stanu pogody i pory dnia; światło dzienne jest osobno wyliczane.
- Mnożnik pogody wpływa na maksymalną prędkość. Hałas sztormu trafia do `world.noise_level`, przez co pośrednio skraca zasięg sonaru pasywnego.
- Wykrywanie wzrokowe wykorzystuje `visibility_nm` oraz stan peryskopu.
- Sonar aktywny wykrywa kontakt w stałym promieniu 18 Mm, gdy trwa impuls. W kodzie nie ma bezpośredniego mnożnika pogody/stan morza dla wykrywania aktywnego.
- `sea_state` jest przekazywany do shadera oceanu 3D i zmienia wygląd fal; nie wpływa obecnie na fizykę ruchu okrętu, celowanie działa, stabilność peryskopu, zalewanie włazu ani chorobę morską załogi.
- Nie ma prognoz radiowych, stopniowej widzialności, lokalnych stref klimatycznych ani nawigacji astronomicznej.

**Ocena i propozycja dla Orła:**
1. Zachować istniejące pięć klas jako bazę, ale przejść na ciągłe lub wielostopniowe wartości widzialności, wiatru, opadu i stanu morza; przejścia pogodowe powinny być stopniowe.
2. Dodać sezonowość i położenie geograficzne do prawdopodobieństwa pogody. Nie kopiować arktycznych rozkładów mgły UBOAT do Bałtyku.
3. Rozszerzyć wpływ sztormu na wykrywanie aktywne i pasywne, ale skalibrować go do istniejącego modelu hałasu Orła i nie dublować kar.
4. Rozważyć wpływ fal na pracę na pokładzie, działo, właz zewnętrzny i obsługę peryskopu. Każdy efekt powinien być dodany tylko wtedy, gdy jest widoczny i testowalny w grze.
5. Rozważyć prognozy radiowe jako meldunki z czasem nadania, okresem ważności, obszarem, źródłem i niepewnością. Polska służba radiowych prognoz morskich istniała przed wojną; trzeba jeszcze potwierdzić dostępność/odbiór na okręcie wojennym ORP „Orzeł” podczas patrolu 1939 r.
6. Nawigację astronomiczną rozważyć dopiero po potwierdzeniu dostępności sekstantu i procedur nawigatora na ORP „Orzeł”. Potwierdzone już są mapy Mokrskiego, Spis Latarń i Nautische Tafeln.
7. Nie kopiować niemieckiej strefy czasu z UBOAT. Dla kampanii 1939 należy najpierw ustalić, czy gra używa czasu okrętowego, lokalnego czy czasu dowództwa, a następnie spójnie oznaczać czas w dzienniku i radiogramach.

**Wniosek:** Orzeł ma już sensowną podstawę pogodową: widzialność, ograniczenie prędkości, hałas sztormu i wizualne fale. Największe luki to brak pogody zależnej od daty/regionu, brak prognoz i brak wpływu stanu morza na operacje pokładowe oraz sonar aktywny. Nie należy przepisywać systemu od zera.

### 12.29 Cichy bieg a dokładność nawigacji — potwierdzony przypadek z patrolu Orła

Dziennik patrolu ORP „Orzeł” z września 1939 r. dokumentuje bezpośredni kompromis pomiędzy ograniczeniem hałasu a możliwością określenia pozycji:
- 2 września, podczas zagrożenia przez jednostki poszukujące, zatrzymano przetwornice, aby zmniejszyć szmery. Okręt wykonywał zmienne kursy z małą prędkością na głębokości 60–75 m. Wpis zaznacza, że kursy prowadzono „bez żyra i bez kompasu”.
- 4 września zapisano, że z powodu zatrzymania żyrokompasu od 2 września nie ma pewnego miejsca, a pozycję trzeba określać sondowaniem. Tego dnia okręt wynurzył się przy Gotlandii, aby ustalić pozycję.
Źródło: wyciąg z dziennika korespondencyjnego ORP „Orzeł”, archiwum PISM, MAR.A.V.9/5, strony 57–60: https://pism.org.uk/img/archiwum/dokumenty/MAR/MAR_A_R5_9/MAR_A_R5_09_05.pdf#page=73.

**Stan kodu Orła:**
- `advance_navigation()` przesuwa rzeczywistą pozycję na podstawie kursu, prędkości i czasu, bez rozdzielenia pozycji rzeczywistej od szacowanej.
- Nie ma stanu żyrokompasu, kompasu magnetycznego, dokładności kursu ani narastającego błędu wskazań.
- W kodzie nie ma komendy wyłączania przetwornic/żyrokompasu dla ograniczenia hałasu.
- `world.noise_level` uwzględnia hałas silników, śrub, prędkość i pogodę, ale nie ma osobnego wkładu od przetwornic i urządzeń elektrycznych.
- Pozycja pozostaje dokładna nawet wtedy, gdy załoga musiałaby ograniczyć pracę urządzeń nawigacyjnych.

**Wniosek projektowy — cichy bieg powinien mieć koszt nawigacyjny:**
1. Wprowadzić stan zasilania żyrokompasu i dokładność jego wskazań. Po wyłączeniu urządzenia błąd kursu powinien narastać, a nie utrzymywać się na zerze.
2. Dodać osobny wkład hałasu przetwornic/urządzeń elektrycznych. Wyłączenie ich może obniżyć sygnaturę akustyczną, ale jednocześnie ogranicza dostęp do urządzeń zależnych od zasilania.
3. Rozdzielić pozycję rzeczywistą świata od pozycji szacowanej załogi. Tryb cichego biegu zwiększa niepewność pozycji w czasie.
4. Umożliwić poprawki nawigacyjne: namiar na światła/brzeg po wynurzeniu, obserwacja peryskopowa i sondowanie. Sondowanie daje ograniczoną poprawkę, zależną od mapy głębokości.
5. Nie dodawać od razu astronomicznej nawigacji z UBOAT 2026.1. Dla Orła potwierdzony jest historyczny problem z wyłączonym żyrokompasem i określaniem pozycji sondowaniem; sekstant i procedury obserwacji gwiazd wymagają osobnego źródła.

**Znaczenie dla rozgrywki:** wybór „cisza akustyczna” nie może być darmowym przełącznikiem. Gracz zyskuje mniejszą szansę wykrycia przez hydrofony, ale traci precyzję kursu i pozycji. Po długim cichym biegu musi odzyskać pozycję przez obserwację lub sondowanie. To bezpośrednio odtwarza opisany problem Orła z 2–4 września 1939 r.

### 12.30 Fale i peryskop — skutki pogody potwierdzone w dzienniku patrolu

Dziennik ORP „Orzeł” pokazuje, że stan morza wpływał na działania operacyjne, a nie tylko na widoczność:
- **9 września 1939 r.**: przy próbie działania w rejonie Öland fala zmusiła załogę do wyboru: zmniejszyć prędkość albo zawrócić. Okręt zawrócił; zapis zaznacza, że zmniejszenie prędkości oznaczałoby przerwę w ładowaniu akumulatorów. To bezpośredni przykład sprzężenia falowania, prędkości nawodnej, ładowania i planowania patrolu.
- **12 września 1939 r.**: zła pogoda uniemożliwiała zanurzenie peryskopowe. Okręt utrzymywał około 18 m głębokości, zamiast korzystać ze standardowej głębokości peryskopowej. W tym samym wpisie odnotowano świeżą pogodę między Ölandem a Gotlandem.
Źródło: wyciąg z dziennika korespondencyjnego ORP „Orzeł”, archiwum PISM, MAR.A.V.9/5, strony 64–65: https://pism.org.uk/img/archiwum/dokumenty/MAR/MAR_A_R5_9/MAR_A_R5_09_05.pdf#page=73.

**Stan kodu Orła:**
- `world_simulation.py` ma mnożnik prędkości zależny od pogody, a `current_max_speed()` wykorzystuje go do ograniczenia maksymalnej prędkości. To już częściowo odwzorowuje wpływ pogody na prędkość.
- Stan morza (`sea_state`) jest używany w shaderze oceanu 3D, ale nie wpływa bezpośrednio na decyzję o wynurzeniu, osiągnięcie głębokości peryskopowej, pracę działa na pokładzie ani możliwość ładowania akumulatorów.
- Widzialność i głębokość peryskopowa są sprawdzane, ale nie ma osobnego ograniczenia wynikającego z wysokości fal i ruchu okrętu.
- Ładowanie akumulatorów zależy od pracy diesli i stanu napędu; brak kosztu operacyjnego wynikającego z konieczności zmniejszenia prędkości lub zawrócenia z powodu fali.

**Wniosek projektowy:**
1. Oddzielić stan morza od widzialności i deszczu; wysoka fala nie musi oznaczać mgły, a dobra widzialność nie oznacza bezpiecznej pracy na pokładzie.
2. Przy wysokiej fali ograniczać bezpieczne użycie peryskopu na małej głębokości, szczególnie gdy okręt kołysze się blisko powierzchni.
3. Dodać wpływ falowania na celowanie i obsługę działa pokładowego, otwieranie włazów zewnętrznych oraz pracę załogi na pokładzie.
4. Uwzględnić, że zmniejszenie prędkości nawodnej w celu przetrwania fali wydłuża ładowanie akumulatorów lub przerywa ładowanie, a zawrócenie może zmienić trasę i sektor patrolu.
5. Nie dodawać losowych kar do wszystkich czynności. Każdy wpływ powinien zależeć od mierzalnego stanu morza, trybu okrętu i położenia urządzenia.

**Wniosek ogólny:** model pogody powinien łączyć fale, prędkość, ładowanie, peryskop i operacje pokładowe. Historyczny dziennik dostarcza konkretnych przykładów, więc nie trzeba wymyślać tych zależności na podstawie samego UBOAT.
