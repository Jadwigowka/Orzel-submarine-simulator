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
