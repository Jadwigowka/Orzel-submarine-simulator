# Raport QA — historia audytów z 27.12.2026


> **Uwaga — aktualność:** sekcje poniżej opisują wcześniejsze audyty historyczne. Ich statusy PR i numery workflow zostały zastąpione przez najnowszy audyt końcowy na końcu pliku. W szczególności nie należy traktować dawnych SHA, liczników ahead/behind ani wyników CI jako bieżących.

Repozytorium: `Jadwigowka/Orzel-submarine-simulator`  
Branch bazowy: `main`  
Commit bazowy audytu: `44f015e959ecf46acbef132a5ddc31f8049d1dba` (merge PR #65)  
Rola: AI-5 — testy, audyt i kontrola jakości.

## Podsumowanie

| Obszar | Commit / PR | Wynik |
|---|---|---|
| Z-46 — pompy | PR #65, merge `44f015e` | CI PASS; zgodność starego zapisu pokryta testem migracji bez schedulera |
| Z-11 — nawigacja NPC | PR #62, head `51934ea` | CI PASS na starym base; gałąź 1 commit za aktualnym main; brak wywołań nowych helperów w `submarine_interior.py` |
| Z-42 — ręczny TDC | PR #63, head `09d7f38`, merge ref `2308a78` | CI FAIL: 13 failures + 2 errors w Python tests; 11 failures + 1 error w Python checks |
| Z-01 / QA runtime | Issues #9 i #53 | NOT TESTED — wymagany zwykły runtime graficzny |

## PR #65 — Z-46, integracja pomp

**Status:** scalony do `main` jako `44f015e959ecf46acbef132a5ddc31f8049d1dba`.

GitHub Actions po scaleniu:
- Python tests: run [#642](https://github.com/Jadwigowka/Orzel-submarine-simulator/actions/runs/52031397367) — PASS.
- Python checks: run [#733](https://github.com/Jadwigowka/Orzel-submarine-simulator/actions/runs/52031397348) — PASS.
- W jobie testowym zakończyły się powodzeniem: instalacja Arcade, kompilacja plików Python, środowisko headless/software OpenGL i pełny zestaw testów jednostkowych.

### Kompatybilność starszych zapisów

Test `PumpCrewIntegrationTests.test_old_campaign_without_scheduler_migrates_lazily` potwierdza, że kampania bez pola `crew_tasks` może wejść w nowy przepływ, utworzyć scheduler leniwie i nadal odpompowywać wodę mechanicznie. Test przechodzi w CI PR #65 oraz po scaleniu.

Zakres tego testu jest ograniczony: buduje obiekt `GameData` bez `crew_tasks`, a nie wczytuje historycznego pliku zapisu z każdej wcześniejszej wersji. Nie należy utożsamiać go z pełną walidacją wszystkich archiwalnych zapisów. Brak ręcznego testu runtime.

## PR #62 — Z-11, nawigacja NPC

Head: `51934ea465a96e1d249b283ac8a3ce5fde3af8de`.

CI dla head:
- Python checks run #732 — PASS.
- Python tests run #641 — PASS.

Synchronizacja:
- względem base PR `89d7c9572aa4dd3acb8ef74050baaa1273c3f298`: 3 ahead / 0 behind;
- względem main po scaleniu PR #65 (`44f015e`): 3 ahead / 1 behind.
- PR pozostaje otwarty i wymaga aktualizacji z main oraz ponownego CI.

### Luka integracyjna

Diff PR #62 zmienia `crew_movement.py` i testy. Nowe funkcje `create_station_movement_task` oraz `advance_station_movement_task` nie mają wywołań w `submarine_interior.py`. Testy sprawdzają helpery i geometrię tras bezpośrednio, ale nie dowodzą, że działająca gra faktycznie zleca marynarzowi przejście do stanowiska. To ograniczenie blokuje uznanie funkcji za zintegrowaną mechanikę runtime. Autor PR został poproszony o integrację wywołań lub zmianę zakresu i wydzielenie follow-upu.

## PR #63 — Z-42, ręczny TDC i raport kontaktu

Head: `09d7f38acaa7fe69de48a5bc0a00524ba4e43caf`.  
Merge ref sprawdzony przez CI: `2308a788f394d3d8a59bc59b6340db1ff5f3ec50`.

### CI — FAIL

Python tests run [#639](https://github.com/Jadwigowka/Orzel-submarine-simulator/actions/runs/52013045413):
- 414 testów;
- 13 failures;
- 2 errors.

Python checks run [#730](https://github.com/Jadwigowka/Orzel-submarine-simulator/actions/runs/52013045411):
- 414 testów;
- 11 failures;
- 1 error.

Główne niepowodzenia:
- `test_torpedo_leads_moving_target`;
- `test_firing_range_matches_torpedo_run`;
- `test_large_simulation_step_does_not_skip_a_nearby_target`;
- `test_rear_torpedo_launcher_can_engage_astern_target`;
- `test_select_and_fire_torpedo`;
- `test_torpedo_does_not_hit_target_37_metres_off_course`;
- `test_torpedo_gyro_is_set_to_target_bearing`;
- `test_torpedo_hits_stationary_target`;
- `test_sonar_and_torpedo_stations_control_the_real_systems`;
- `test_full_attack_through_the_periscope`;
- `test_aft_launcher_fires_only_into_rear_sector`;
- `test_aft_launcher_rejects_forward_target`;
- `test_torpedo_needs_armed_tubes`.

Część dotychczasowych testów i ścieżek GUI nie tworzy raportu obserwacji, a nowa logika odmawia strzału bez raportu TDC. Nie należy usuwać wymogu raportu tylko po to, aby stare testy przeszły; fixture'y i rzeczywista ścieżka obserwacji/strzału muszą zostać dostosowane i przetestowane.

Błędy:
- `test_rear_torpedo_station_has_its_own_full_control_panel`: `IndexError: list index out of range`, ponieważ nie utworzono torpedy przed odczytem ostatniego elementu.
- `test_tdc_state_and_contact_report_survive_save_round_trip`: `KeyError: 'report_range_nm'` po `from_dict(to_dict(data))`.

### Zapis i odczyt raportów kontaktu

`save_system.from_dict()` rekonstruuje `sonar_contacts` przez jawny zestaw pól. Nowe pola raportu `report_*` nie są obecnie kopiowane do oczyszczonego kontaktu. W konsekwencji test round-trip w PR #63 nie przechodzi. Należy rozszerzyć walidację/serializację o opcjonalne pola raportu z walidacją wartości; pola te muszą być opcjonalne, aby stare zapisy nadal działały.

### Starzenie danych TDC

- `advance_manual_tdc_age(data, delta_time)` jest wywoływane przy każdym `advance_sonar`, przed warunkiem wczesnego powrotu skanowania. Wiek ręcznych danych rośnie więc także pomiędzy pełnymi skanami sonaru.
- Test `TorpedoTdcIntegrationTests.test_manual_tdc_data_ages_and_is_rejected_when_stale` sprawdza próg po 601 sekundach.
- Brakuje testów: wielu ułamkowych kroków czasu, zerowego kroku, dokładnej granicy 600.0 s, zapisu/odczytu po częściowym starzeniu, starzenia przy utracie kontaktu oraz kampanii z brakującym lub nieprawidłowym `campaign_state`.
- `record_observation()` resetuje wiek raportu do zera za każdym razem, gdy kontakt pozostaje wykryty podczas skanu. Należy potwierdzić, że każdy taki skan jest traktowany jako nowa obserwacja; osobny test powinien potwierdzić, że raport starzeje się po utracie wykrycia.
- `manual_tdc_solution()` może przejść na `contact_report()`, gdy nie ma pasujących danych ręcznych, mimo że tryb wywołania domyślnie preferuje dane ręczne. Należy jednoznacznie ustalić i przetestować, czy tryb MANUAL ma odmawiać strzału bez wpisu `tdc_manual` dla wybranego kontaktu.

## Ostrzeżenia CI

W logach PR #63:
- Arcade `PerformanceWarning`: `draw_text` jest kosztowny; ostrzeżenie dotyczy istniejącego renderowania tekstu.
- Arcade `UserWarning`: `Container size is 0` podczas testu zmiany widoku/kursora.
- Node `punycode` DeprecationWarning i ostrzeżenie o wymuszonym Node.js 24 dla akcji opartych o Node 20 — ostrzeżenia środowiska CI, nie bezpośrednie błędy Pythona.

Ostrzeżenia Arcade wymagają osobnego sprawdzenia GUI/runtime; nie są dowodem awarii samego TDC. Nie należy ich ukrywać bez zbadania przyczyny.

## Test ręczny Z-01 / Issue #9 i #53

Oba Issues pozostają otwarte. Nie wykonano testu gry w zwykłym oknie graficznym. CI headless, testy jednostkowe i kompilacja nie zaliczają checklisty ręcznej. Do czasu rzeczywistego uruchomienia gry status pozostaje **NOT TESTED**.

## Działania przekazane autorom

- PR #62: poproszono o synchronizację z main (1 commit behind) oraz podłączenie helperów do rzeczywistego cyklu aktualizacji wnętrza albo rozdzielenie zadania.
- PR #63: przekazano listę niepowodzeń CI, błąd serializacji pól raportu, luki testów starzenia i niejednoznaczność trybu MANUAL.

## Zasady statusów QA

- **PASS** — test uruchomiony na wskazanym commicie i zakończony sukcesem.
- **FAIL** — test uruchomiony i wykazał błąd.
- **NOT TESTED** — nie wykonano wymaganej czynności; nie zastępować wynikiem CI.
- CI i ręczny test runtime raportować osobno.


---

# Aktualizacja audytu — 27.12.2026, 11:24 CET

**Aktualny `main`:** `c40608bf26d21b0e23bf3fd5bd099601d85f2e10`  
**Zakres:** otwarte PR #62, #63, #72; CI; porównania branchy; regresje; Issues #9, #53, #58–#60.  
**Wynik CI dla aktualnego main:** Python checks run #771 — PASS; Python tests run #680 — PASS.

## Aktualny stan PR

| PR | Head | Porównanie z main | Python checks | Python tests | Decyzja QA |
|---|---|---:|---|---|---|
| #62 Z-11 NPC | `50fdfe47ee1d3c1b7f78f0b6c7d4ed7068c8121a` | 17 ahead / 10 behind | FAIL — 3 errors | PASS — 429 tests | Blokada: synchronizacja i środowisko testów |
| #63 Z-42 TDC | `dd16e76252f42938b8a203e8c4eb02978ea3cb42` | 22 ahead / 10 behind | FAIL — 9 failures + 5 errors | FAIL — 11 failures + 6 errors | Blokada funkcjonalna i regresje strzału |
| #72 Z-47 naprawy | `2831dc756c57389d89cc894dca71d7f83b422b29` | 25 ahead / 10 behind | PASS — 425 tests, 43 skipped | PASS — 425 tests | Warunkowo najlepszy kandydat po synchronizacji i uzupełnieniu testu |

Wszystkie trzy branche mają wspólny merge-base `2b2be4803eef0378ba8ab4e7ac0d983214238f69`. Aktualny main zawiera 10 commitów więcej niż ten merge-base. Opisy PR deklarujące 0 behind lub synchronizację z wcześniejszym SHA są nieaktualne. Żaden PR nie został scalony podczas tego audytu.

## PR #62 — Z-11, nawigacja NPC

Porównanie wykazuje zmiany w `crew_movement.py`, `interior_layout.py`, `submarine_interior.py` i testach nawigacji. W przeciwieństwie do wcześniejszego audytu, branch zawiera już rzeczywiste podłączenie: `queue_crew_to_station()`, dispatch zadań schedulera i aktualizację ruchu przez `_update_crew_station_tasks()` w rendererze wnętrza. Testy integracyjne obejmują dispatch, dojście do stanowiska, rezerwację po przybyciu i odtworzenie zajętego stanowiska po wczytaniu.

**CI:**
- Python tests run #678 — PASS; 429 testów.
- Python checks run #769 — FAIL; 429 testów, 3 errors.
- Wszystkie trzy błędy pochodzą z testów renderera i mają tę samą przyczynę: `ImportError: cannot import name 'gl' from 'arcade'` podczas importu `submarine_interior.py`. Workflow Python tests instaluje Arcade 3.3.3 i przechodzi; Python checks uruchamia testy bez tego samego zestawu zależności. Testy integracyjne nie powinny być wyciszane ani automatycznie pomijane — należy ujednolicić środowisko CI albo odizolować zależność renderera w teście.

**Status:** integracja runtime jest obecna w branchu, ale nie jest zatwierdzona. Wymagana synchronizacja z main, naprawa testu/środowiska i ponowne oba workflow. Ręczny runtime GUI: NOT TESTED.

## PR #63 — Z-42, ręczny TDC i raporty kontaktów

Zmiany obejmują `game_core.py`, `save_system.py`, `torpedo_tdc.py` i testy. Main również zmienił `game_core.py) po merge-base, więc istnieje bezpośrednie nakładanie się pliku; przed synchronizacją należy sprawdzić hunk po hunku, zwłaszcza integrację alarmu/aktualizacji sonaru. Nie ma podstaw, by zakładać konflikt tekstowy, ale konflikt semantyczny jest możliwy.

**CI:**
- Python checks run #763 — FAIL; 432 testy, 9 failures + 5 errors.
- Python tests run #672 — FAIL; 432 testy, 11 failures + 6 errors.

**Potwierdzone blokery:**
1. Pięć testów TDC kończy się błędem, bo wywołują `execute(data, "tdc_manual_data", ...)`, a `ship_commands.py` nie rejestruje komendy `tdc_manual_data` w `COMMANDS`. Brakuje publicznego wejścia komendowego do deklarowanej ręcznej obsługi TDC albo testy opisują nieistniejący kontrakt.
2. Nadal nie przechodzą regresyjne testy ataku torpedowego i GUI, m.in. `test_torpedo_leads_moving_target`, `test_firing_range_matches_torpedo_run`, `test_select_and_fire_torpedo`, `test_torpedo_needs_armed_tubes`, `test_sonar_and_torpedo_stations_control_the_real_systems` i `test_full_attack_through_the_periscope`. Wspólny objaw: strzał odrzucony z powodu braku aktualnego raportu obserwacji.
3. `save_system.py` na branchu zawiera już jawne pola `report_*` w allowliście serializacji. Jednak test round-trip w obecnym CI zatrzymuje się wcześniej na brakującej komendzie, zatem zachowanie zapisu/odczytu wymaga ponownego potwierdzenia po naprawie.

Nie wolno usuwać wymogu świeżego raportu TDC tylko po to, aby stare testy strzału przeszły. Należy poprawić fixture'y i rzeczywisty przepływ obserwacja → raport → rozwiązanie → strzał oraz dodać/utrzymać testy MANUAL bez pomiaru, starzenia i round-trip. Wymagana synchronizacja z main i oba zielone workflow. GUI ręczne: NOT TESTED.

## PR #72 — Z-47, naprawy przez scheduler

Zmiany branchu obejmują `campaign_management.py`, `repair_system.py`, testy kampanii, napraw i ekwipunku. Aktualny main nie modyfikuje tych samych plików po merge-base, więc nie wykryto bezpośredniego nakładania się ścieżek z PR #62 ani #63. Istnieje jednak wspólny kontrakt semantyczny: wszystkie mechaniki korzystają z `campaign_state["crew_tasks"]` i rezerwacji jednego `CrewTaskScheduler`.

**CI dla head `2831dc756c57389d89cc894dca71d7f83b422b29`:**
- Python checks run #761 — PASS; 425 testów, 43 skipped.
- Python tests run #670 — PASS; 425 testów.

Inspekcja kodu potwierdza, że `advance_repair_tasks()` jest wywoływane na końcu `advance_crew()`, a `on_update()` widoku portu deleguje aktualizację do `advance_crew()` zamiast osobno wywoływać updater napraw. Jednak opis PR deklaruje test `test_port_update_advances_repair_once_per_frame`, którego nie ma w `tests/test_repair_system.py` ani w wynikach wyszukiwania repozytorium. Należy dodać test rzeczywistej ścieżki aktualizacji portu i potwierdzić dokładnie jeden krok postępu na klatkę. Dodatkowo po synchronizacji potrzebny jest test współdzielenia rezerwacji z zadaniami pomp i nawigacji NPC.

**Status:** najlepszy kandydat do pierwszego scalania dopiero po synchronizacji z main, uzupełnieniu brakującego testu portu i ponownym PASS obu workflow. Ręczny runtime GUI: NOT TESTED.

## Konflikty i ryzyko integracyjne między pracownikami

- **Bezpośrednie nakładanie plików między PR-ami #62, #63, #72:** nie wykryto w listach zmian branchy.
- **PR #63 vs aktualny main:** oba zmieniają `game_core.py`. Wymagany ręczny przegląd nakładających się fragmentów po synchronizacji.
- **PR #62 vs aktualny main:** nie ma wspólnej zmienionej ścieżki z 10 commitami main po merge-base, ale testy zależą od instalacji Arcade w CI.
- **PR #72 vs aktualny main:** brak wspólnych zmienionych ścieżek w porównaniu od merge-base; pozostaje ryzyko semantyczne w schedulerze, rezerwacjach i obsłudze alarmu.
- **PR #62 ↔ PR #72:** oba wykorzystują scheduler i rezerwacje marynarzy. Po połączeniu należy sprawdzić, czy NPC przy stanowisku i marynarz naprawiający system nie mogą być przydzieleni równolegle.
- **PR #63 ↔ PR #72:** brak bezpośredniego współdzielenia plików; oba jednak korzystają z kampanii i zapisu stanu. Wymagany pełny zestaw regresyjny po obu merge.

## Issues — zgodność z aktualnym stanem

- **#9 — runtime kiosk/włazy/drabinki/kolizje:** OPEN, zgodnie ze stanem. Nadal wymaga rzeczywistego testu w zwykłym oknie gry; nie zamykać na podstawie CI.
- **#53 — ręczny test całej zintegrowanej gry:** OPEN, zgodnie ze stanem. Checklistę należy wykonać na aktualnym main po zakończeniu integracji PR-ów; nie zamykać na podstawie headów branchy.
- **#58 — pompy:** CLOSED jako completed. Zgodne ze scalonym PR #65 i zielonym CI po scaleniu.
- **#59 — naprawy:** OPEN, odpowiada PR #72. Zamknąć automatycznie dopiero po scaleniu i spełnieniu kryteriów; obecnie branch jest 10 commits behind.
- **#60 — działo pokładowe:** OPEN, nie ma wskazanego aktywnego PR w zakresie tego audytu. Pozostaje zależne od ustabilizowania pomp i napraw.

Nie zmieniono stanu żadnego Issue. Nie zamknięto żadnego zadania wymagającego ręcznego testu.

## Zalecana kolejność scalania

1. **PR #72** — po aktualizacji z main, dodaniu testu port update exactly-once i ponownym PASS obu workflow. Najmniejszy obecnie potwierdzony blok ryzyka; brak bezpośredniego konfliktu plików z main.
2. **PR #62** — po synchronizacji, naprawie błędu importu Arcade w Python checks i potwierdzeniu trzech testów integracyjnych runtime. Następnie wykonać testy współdziałania rezerwacji z naprawami z #72.
3. **PR #63** — na końcu, po dodaniu brakującej komendy TDC, naprawie przepływu raportu obserwacji i wszystkich regresji ataku, walidacji save/load oraz pełnym zielonym CI. To obecnie największy bloker funkcjonalny.

Ta kolejność jest rekomendacją, nie zgodą na automatyczne scalanie. Każdy PR pozostaje otwarty i draft do osobnego review. Nie scalono żadnego PR.

## Testy ręczne

Issues #9 i #53 pozostają **NOT TESTED**. Ten audyt nie uruchamiał gry w normalnym środowisku graficznym. Testy CI (w tym headless/Xvfb) nie zastępują ręcznego sprawdzenia wejścia do kiosku, włazów, drabinek, kamery, peryskopu, sterowania, przeładunku, balastu, napraw, alarmów i zapisu kampanii.


---

# Audyt końcowy przed integracją — 27.12.2026

**Repozytorium:** `Jadwigowka/Orzel-submarine-simulator`  
**Aktualny `main`:** `c40608bf26d21b0e23bf3fd5bd099601d85f2e10`  
**Workflow `main`:** Python checks #771 — PASS; Python tests #680 — PASS.  
**Zakres:** PR #62, #63, #72, #73 oraz dodatkowa kontrola wpływu PR #74 na wspólny scheduler.  
**Zasady:** brak merge; brak deklaracji wykonania ręcznych testów GUI.

## Stan branchy i CI

| PR | Aktualny HEAD | Porównanie z main | Python checks | Python tests | Decyzja |
|---|---|---:|---|---|---|
| #62 Z-11 NPC | `fa7a380aa0905b7d95a13481494377c24dd550b7` | 23 ahead / 0 behind | #786 — IN PROGRESS | #695 — IN PROGRESS | **BLOCKED** |
| #63 Z-42 TDC | `80074ffe6cefe49bbe0cc382db357cd0a6e9a619` | 17 ahead / 0 behind | #783 — IN PROGRESS | #692 — IN PROGRESS | **BLOCKED** |
| #72 Z-47 naprawy | `4e9a0148e8c6ee984e4f42d222a899b6af866e3f` | 27 ahead / 0 behind | #775 — PASS | #684 — PASS | **BLOCKED** |
| #73 dokumentacja QA | `59bdcae0d8d6adbd1283ee1998e3c5610c3be077` | 1 ahead / 0 behind | #779 — PASS | #688 — PASS | **BLOCKED** — raport wymaga tej aktualizacji; CI trzeba ponowić po commicie |
| #74 scheduler reconciliation (kontrola dodatkowa) | `3bd18a7c48c81e924ee95dc303b47eb4a400e248` | 2 ahead / 0 behind | #785 — IN PROGRESS | #694 — IN PROGRESS | **BLOCKED** |

Wszystkie cztery wskazane PR-y #62, #63, #72 i #73 mają merge-base równy aktualnemu `main`. Nie są już behind. W żadnym z nich nie wykonano merge.

## PR #62 — Z-11, nawigacja NPC

**Potwierdzone:**
- Runtime wnętrza jest podłączony: `queue_crew_to_station()`, dispatch zadań oraz `_update_crew_station_tasks()` są obecne w `submarine_interior.py`.
- Testy integracyjne wywołują `SubmarineInteriorRenderer.update()` i sprawdzają dispatch, dojście, rezerwację oraz odtworzenie zajętego stanowiska.
- Workflow `Python checks` instaluje teraz `arcade==3.3.3`; oba workflow dla aktualnego HEAD zostały uruchomione i pozostają w toku.

**Bloker funkcjonalny:** `create_station_movement_task()` wybiera wyłącznie marynarzy znajdujących się już na poziomie stanowiska. `advance_station_movement_task()` anuluje trasę, jeżeli poziom marynarza się zmieni. Docstring helpera wprost pozostawia przejścia między poziomami osobnemu systemowi drabinek/włazów. Obecne testy ustawiają marynarza od razu na poziomie celu; nie dowodzą przejścia z poziomu 0 do kiosku ani na pokład. Załoga jest inicjalizowana na poziomie 0.

**Wymagane:** dodać rzeczywiste planowanie przejścia przez drabinki/włazy albo jawnie ograniczyć zakres i rozdzielić funkcję na follow-up. Dodać test integracyjny startujący z poziomu 0 i kończący przy stanowisku na innym poziomie. Poczekać na PASS obu bieżących workflow.  
**Ręczny runtime GUI:** NOT TESTED.

## PR #63 — Z-42, ręczny TDC i raporty kontaktów

**Potwierdzone zmiany na aktualnym branchu:**
- `tdc_manual_data` jest zarejestrowane w `COMMANDS` i dozwolone dla dziobowego oraz rufowego stanowiska torpedowego.
- Testy obejmują kontrakt komendy, odmowę strzału w MANUAL bez ręcznego pomiaru, zapis/odczyt raportu kontaktu, starzenie raportu, brak `campaign_state`, dokładną granicę 600 s i pustą listę torped.
- Branch jest oparty na aktualnym `main`; porównanie wykazuje 17 commits ahead / 0 behind.
- Python checks #783 i Python tests #692 nadal są IN PROGRESS. Nie ma jeszcze aktualnego wyniku PASS ani FAIL.

**Ryzyko przeglądu:** TDC zmienia `game_core.py`, `save_system.py`, `ship_commands.py` i logikę torped. Nie wykryto bezpośredniego nakładania plików z #62 ani #72, ale trzeba ocenić przepływ obserwacja → raport → rozwiązanie → strzał, zachowanie MANUAL i kompatybilność starych zapisów. Nie osłabiać wymogu aktualnego raportu obserwacji, aby przepuścić stare fixture'y.

**Wymagane:** oba bieżące workflow muszą zakończyć się PASS; po ich zakończeniu przejrzeć logi i wyniki testów, zwłaszcza atak torpedowy, GUI, serializację i ręczny TDC.  
**Ręczny runtime GUI:** NOT TESTED.

## PR #72 — Z-47, naprawy przez scheduler

**Potwierdzone:**
- Aktualny HEAD jest oparty na `main`, 27 commits ahead / 0 behind.
- Python checks #775 i Python tests #684 zakończyły się PASS.
- `advance_repair_tasks()` jest wywoływane z `advance_crew()`; widok portu deleguje update do `advance_crew()`, bez widocznego drugiego wywołania updatera napraw.
- Testy obejmują alarm, zachowanie postępu, zapis/odczyt, kwalifikacje oraz rezerwacje pochodzące z innych zadań schedulera.

**Bloker:** opis PR deklaruje `test_port_update_advances_repair_once_per_frame` i `test_port_update_invokes_repair_advancement_once`, ale żaden z tych testów nie występuje w aktualnym `tests/test_repair_system.py`. Testy obecne na branchu sprawdzają adapter i scheduler, nie rzeczywisty `on_update` portu ani dokładnie jeden krok postępu na klatkę.

**Ryzyko wspólnego schedulera:** PR #74 wykrywa osierocone rezerwacje, gdy `GameData.crew` zostaje zastąpione nowym słownikiem. Aktualny `main` w `_restore_reservations()` nie czyści istniejącej mapy rezerwacji przed rekonstrukcją. To może blokować dostępność marynarzy po zmianie składu i dotyczy semantycznie zarówno napraw (#72), jak i nawigacji NPC (#62). Poprawka jest w osobnym PR #74 i jej CI pozostaje w toku.

**Wymagane:** dodać test rzeczywistego update portu exactly-once; zweryfikować współpracę z poprawką #74 i z nawigacją NPC; ponowić CI #72 po zmianach integracyjnych.  
**Ręczny runtime GUI:** NOT TESTED.

## PR #73 — dokumentacja QA

- Branch: `docs/qa-audit-2026-12-27-current`, 1 ahead / 0 behind.
- Poprzedni head miał oba workflow PASS (#779, #688).
- Raport w tej gałęzi zawierał nieaktualny snapshot #62/#63/#72 (stare heady, stare liczniki behind i stare wyniki CI).
- Niniejsza aktualizacja zastępuje statusy historyczne i dodaje bieżące heady, CI, bloker cross-level NPC, brak testu portu oraz wpływ PR #74.
- Po commicie tej aktualizacji wymagane jest ponowne CI dokumentacyjnego PR.

**Decyzja:** BLOCKED do czasu commitu i zielonego CI na nowym HEAD.

## Konflikty bezpośrednie i semantyczne

1. **Bezpośrednie pliki:** porównania branchy z aktualnym main nie wskazują konfliktu merge; #62, #63 i #72 zmieniają odrębne pliki względem siebie.
2. **#62 ↔ #72:** wspólny `CrewTaskScheduler`, rezerwacje i przydział marynarzy. Należy sprawdzić, czy NPC zmierzający do stanowiska nie jest równolegle przydzielany do naprawy.
3. **#74 ↔ #62/#72:** naprawa czyszczenia osieroconych rezerwacji zmienia wspólny scheduler. Do czasu potwierdzenia CI #74 nie należy zakładać, że problem jest rozwiązany.
4. **#63 ↔ #72:** brak wspólnych zmienionych plików, ale obie funkcje korzystają ze stanu kampanii i zapisu. Wymagany test regresyjny zapisu po integracji.
5. **#63 ↔ main:** branch bazuje na bieżącym main, więc wcześniejszy alarm o 10 commits behind i dawnym merge-base jest nieaktualny. Pozostaje review semantyczne zmian TDC w `game_core.py`.

## Weryfikacja raportów pracowników

- **AI-1 / PR #63:** brakująca komenda `tdc_manual_data` jest już zarejestrowana; testy kontraktu i MANUAL bez pomiaru istnieją. CI dla nowego HEAD nadal w toku, więc naprawa nie jest jeszcze potwierdzona zielonym wynikiem.
- **AI-2 / PR #72:** synchronizacja z main i oba workflow PASS są potwierdzone. Deklarowane testy exactly-once portu nie występują w aktualnym pliku testowym; raport pracownika wyprzedza rzeczywisty stan testów.
- **AI-3 / PR #62:** synchronizacja z main, runtime wiring i instalacja Arcade w checks są obecne. Nadal brak nawigacji między poziomami; testy nie pokrywają drabinek/włazów z poziomu startowego załogi.
- **AI-4 / PR #70:** globalna reakcja załogi na alarm została scalona do main. PR #72 dodaje własną obsługę alarmu napraw. Wspólny scheduler wymaga jednak dodatkowej ochrony przed osieroconymi rezerwacjami, co zgłasza PR #74.

## Testy ręczne i Issues

- Issues #9 i #53 pozostają OPEN i **NOT TESTED**. Audyt nie uruchamiał gry w normalnym oknie graficznym.
- CI headless, testy jednostkowe i kompilacja nie zastępują ręcznego sprawdzenia kiosku, włazów, drabinek, kamery, peryskopu, sterowania, przeładunku, balastu, napraw, alarmów i zapisu kampanii.
- Nie zmieniono statusu Issues.

## Decyzja końcowa

- **PR #62 — BLOCKED**
- **PR #63 — BLOCKED**
- **PR #72 — BLOCKED**
- **PR #73 — BLOCKED** do ponownego CI po aktualizacji dokumentacji.
- **PR #74 — BLOCKED** do zakończenia obu workflow.

**READY FOR REVIEW:** żaden PR na tym snapshotie.  
**READY FOR MERGE:** żaden PR.  
Nie wykonano merge żadnego PR.


---

# Audyt niezależny — aktualizacja po poleceniach Issues (27.12.2026, 11:06)

Ten rozdział **zastępuje wcześniejszy snapshot audytu końcowego** powyżej. W szczególności aktualizuje HEAD-y, CI i werdykty #62/#63/#72/#73/#74. Starsze sekcje zachowano wyłącznie jako historię audytów.

**Repo:** `Jadwigowka/Orzel-submarine-simulator`  
**Main:** `c40608bf26d21b0e23bf3fd5bd099601d85f2e10`  
**Main CI:** Python checks #771 PASS; Python tests #680 PASS.  
**Merge:** nie wykonano.

## Bieżące HEAD-y, compare i workflow

| PR | HEAD | Compare z main | Python checks | Python tests | Werdykt |
|---|---|---:|---|---|---|
| #62 Z-11 NPC | `29e469236637b7fe40770185d09b039ef95d7884` | 27 ahead / 0 behind | #793 — IN PROGRESS | #702 — IN PROGRESS | **BLOCKED** |
| #63 Z-42 TDC | `1c03a74fde81042468d04a29153072fccdc69a8f` | 18 ahead / 0 behind | #789 — IN PROGRESS | #698 — IN PROGRESS | **BLOCKED** |
| #72 Z-47 naprawy | `551618563af83fb29cc9195bb6f6fc0119ed2711` | 28 ahead / 0 behind | #788 — IN PROGRESS | #697 — IN PROGRESS | **BLOCKED** do zakończenia CI |
| #73 dokumentacja | `fd77ee5e28dee8fa09c620661f30c821c7fceeb4` | 2 ahead / 0 behind | #787 — PASS | #696 — PASS | **BLOCKED** do nowego commitu i CI |
| #74 scheduler reconciliation | `3bd18a7c48c81e924ee95dc303b47eb4a400e248` | 2 ahead / 0 behind | #785 — PASS | #694 — PASS | **BLOCKED** — brak wymaganych testów mieszanych |

Wszystkie branche bazują na aktualnym `main`; nie są behind. Numery workflow powyżej odnoszą się do dokładnie wskazanych HEAD-ów, nie do starszych commitów.

## PR #62 — Z-11, nawigacja NPC

Nowszy HEAD zawiera już trasowanie między poziomami:
- `create_station_movement_task()` buduje segmenty marszu i animowane przejścia przez drabinkę oraz właz;
- `advance_station_movement_task()` aktualizuje pozycję płynnie i zmienia poziom dopiero po zakończeniu przejścia;
- testy pokrywają przejście poziom 0 → kiosk → pokład, powrót z pokładu, brak teleportacji, kolizje i zmianę poziomu;
- runtime renderer ma test dispatchu i ukończenia zadania na stanowisku, ale test pełnej trasy między poziomami jest obecnie testem helpera, nie pełnym testem renderera.

**Werdykt: BLOCKED** — PR pozostaje Draft, a oba workflow dla HEAD #702/#793 są w toku. Po PASS CI i oznaczeniu PR jako Ready można przeprowadzić ponowne review. Ręczny runtime GUI nadal NOT TESTED.

## PR #63 — Z-42, ręczny TDC

**Potwierdzone:**
- `tdc_manual_data` jest w publicznym dispatcherze i waliduje komplet pól wejściowych;
- testy potwierdzają osobną obsługę dziobowej/rufowej wyrzutni, zalewanie, uzbrajanie, pusty magazyn, wiek raportu, save/load nowego zapisu i brak resetu wieku/confidence przy odczycie;
- AUTO korzysta z raportu obserwacji, a MANUAL z jawnie zapisanych parametrów;
- testy dla starszych kontaktów bez raportu potwierdzają bezpieczny brak rozwiązania.

**Blokery niezależnego review AI-5:**
1. W `ship_commands._torpedo_fire()`, jeśli wybrany kontakt przestaje być wykryty lub selekcja zostaje wyczyszczona, `selected_contact` jest `None` i kod przechodzi do `fire_torpedo_straight()`. Dotyczy to również MANUAL. W MANUAL brak aktywnego kontaktu/ręcznego pomiaru musi zwracać odmowę, a nie uruchamiać uproszczony strzał prosty.
2. `manual_tdc_solution()` indeksuje wymagane klucze `tdc_manual` bez walidacji. `_clean_campaign_state()` nie waliduje tego obiektu; częściowy lub uszkodzony zapis może spowodować `KeyError` przy strzale. Potrzebna walidacja lub defensywne odrzucenie oraz test uszkodzonego zapisu.
3. Brak testu starej kampanii bez `report_*`, `tdc_mode` i `tdc_manual`. Kod używa domyślnego AUTO i pól raportu jako opcjonalnych, ale migrację trzeba utrwalić testem.
4. Nie znaleziono publicznej komendy przełączającej MANUAL z powrotem na AUTO. Jeśli przełącznik ma być realizowany w osobnym PR GUI, trzeba wskazać tę ścieżkę i pokryć ją testem.

**Werdykt: BLOCKED.** CI #789/#698 jest w toku, ale nawet zielone workflow nie usuwają błędu fallbacku MANUAL. Konkretne ustalenia zgłoszono w komentarzach PR #63 przez AI-1, AI-4 i AI-5.

## PR #72 — Z-47, naprawy i scheduler

Nowy HEAD dodaje dwie ważne regresje integracyjne:
- `test_repair_respects_actual_pump_task_reservation` uruchamia rzeczywisty `advance_systems()` i potwierdza, że mechanik zarezerwowany przez pompę nie zostaje przypisany do naprawy; naprawa rusza po zwolnieniu rezerwacji;
- `test_global_air_alarm_interrupts_pump_and_repair_once` uruchamia zadanie pompy i naprawy, potwierdza jedno przerwanie każdego zadania, zachowanie postępu i zwolnienie rezerwacji.

Wcześniej potwierdzone:
- exactly-once przez rzeczywisty `PortManagementView.on_update`: asercja postępu równego pojedynczemu `delta_time × efficiency` oraz test pojedynczego wywołania adaptera;
- alarm, wznowienie, zapis/odczyt, stare kampanie bez `crew_tasks`;
- anulowanie po alarmie oddaje pieniądze i zestaw dokładnie raz;
- `resources_reserved` zapobiega ponownemu pobraniu kosztu przy wznowieniu.

**Werdykt: BLOCKED wyłącznie do zakończenia CI #788/#697 na aktualnym HEAD.** Po PASS: READY FOR REVIEW. Nie znaleziono blokera w aktualnym kodzie. Po integracji #74 należy wykonać ponowny test połączonego schedulera. Ręczny runtime GUI pozostaje NOT TESTED.

## PR #74 — uzgadnianie rezerwacji po zmianie składu

Kod `_restore_reservations()` czyści starą mapę i odtwarza tylko aktywne, jednoznaczne przydziały dla obecnych i kwalifikowanych członków załogi. Przydział do nieobecnego członka lub duplikat jest cofany do `queued`. CI #785/#694 — PASS.

**Luka testowa:** jedyny nowy test sprawdza pojedyncze zadanie, którego marynarz został usunięty. Nie sprawdza:
- zachowania poprawnej rezerwacji innego aktywnego zadania, gdy druga rezerwacja jest osierocona;
- dwóch aktywnych zadań z tym samym `assigned_crew_id` i deterministycznego pozostawienia tylko jednej rezerwacji;
- zachowania rezerwowanych pieniędzy/zestawów naprawy po requeue i ponownym przydziale;
- rzeczywistych zadań pump/repair/station_movement w scenariuszu podmiany składu.

**Werdykt: BLOCKED** do dodania testów mieszanych. Komentarz QA został opublikowany w PR #74. Nie edytowano branchy #62 ani #72.

## Konflikty i integracja

- **Bezpośrednie konflikty plików:** brak bezpośredniego nakładania się plików pomiędzy #63, #72 i #74.
- **#62 ↔ #74:** nawigacja NPC korzysta z tego samego obiektu schedulera; po podmianie składu zadania aktywnego marynarza mogą wrócić do kolejki. Potrzebne jest potwierdzenie zachowania ruchu NPC po zmianie składu w zintegrowanym runtime.
- **#72 ↔ #74:** zadania napraw po utracie marynarza wracają do kolejki; `resources_reserved` powinno pozostać ustawione, aby wznowienie z nowym marynarzem nie pobrało zasobów ponownie. Brakuje testu tej dokładnej kombinacji w PR #74.
- **Pompy ↔ naprawy:** nowy test #72 potwierdza użycie rzeczywistego adaptera pomp i wspólnej rezerwacji.
- **Alarm:** nowy test #72 potwierdza, że globalny alarm lotniczy przerywa pompę i naprawę raz na zadanie, bez utraty postępu.
- **#63 ↔ torpedy:** uzbrajanie, zalewanie, wybór wyrzutni i zużycie magazynu są pokryte testami; pozostaje krytyczny fallback MANUAL przy utracie wykrycia.

## Review i ograniczenia

GitHub nie pozwolił wysłać formalnego review `REQUEST_CHANGES` ani `APPROVE`, ponieważ połączone konto jest autorem tych PR-ów (`Can not request changes on your own pull request`). Wnioski i konkretne blokery zostały więc zapisane jako komentarze konwersacji PR #63, #72 i #74. Formalne zatwierdzenie przez innego reviewera pozostaje wymagane.

## Testy ręczne

Issues #9 i #53 pozostają OPEN i **NOT TESTED**. Nie uruchomiono gry w zwykłym oknie graficznym. CI/Xvfb nie zastępuje testu myszy, kamery, kiosku, włazów, drabinek i pełnej kampanii.

## Decyzja na tym snapshotie

- **PR #62 — BLOCKED** (Draft + CI w toku; nowa implementacja przejść między poziomami wymaga zielonego CI).
- **PR #63 — BLOCKED** (MANUAL może ominąć TDC po utracie kontaktu; walidacja uszkodzonego zapisu).
- **PR #72 — BLOCKED** do PASS obu workflow na aktualnym HEAD; następnie READY FOR REVIEW.
- **PR #73 — BLOCKED** do commitu tej aktualizacji i ponownego PASS obu workflow.
- **PR #74 — BLOCKED** do uzupełnienia testów zachowania poprawnych i zdublowanych rezerwacji.

**READY FOR REVIEW:** żaden PR na tym snapshotie.  
**READY FOR MERGE:** żaden PR.  
Nie wykonano merge żadnego PR ani nie oznaczono ręcznych testów jako wykonanych.

---

# OSTATECZNY AUDYT INTEGRACYJNY — 27.12.2026, 12:10 CET

Ten rozdział jest nadrzędny wobec wszystkich wcześniejszych snapshotów w tym pliku. Starsze SHA, numery workflow i werdykty zachowano wyłącznie jako historię. Audyt wykonano na podstawie aktualnych branchy, diffów, kodu źródłowego, testów, workflow i formalnych review.

## Punkt odniesienia

- Repozytorium: `Jadwigowka/Orzel-submarine-simulator`
- Aktualny `main`: `c40608bf26d21b0e23bf3fd5bd099601d85f2e10`
- Porównania wszystkich branchy wykonano względem `main`; każdy ma merge-base równy temu SHA.
- CI aktualnego `main`: Python checks #771 PASS; Python tests #680 PASS.
- Żaden PR nie został scalony podczas audytu.

## Zbiorcze wyniki

| PR | HEAD | Zmiany względem main | Ahead / behind | Python checks | Python tests | Werdykt QA |
|---|---|---|---:|---|---|---|
| #62 — Z-11 nawigacja NPC | `31a5078b8de587b8328bd681be46d09cde522ee0` | 6 plików: workflow, ruch załogi, layout, renderer, 2 pliki testów | 28 / 0 | #796 PASS | #705 PASS | READY FOR REVIEW |
| #63 — Z-42 ręczny TDC | `f3bf904b06cf06fd9ff587ea0930fd6b1736e9ab` | 9 plików: core, zapis, dispatcher, model TDC, testy | 26 / 0 | #799 PASS | #708 PASS | READY FOR REVIEW |
| #72 — Z-47 naprawy | `2935c79f9948ae4a2cc36a9871df8c728021a8f4` | 5 plików: kampania, system napraw, 3 pliki testów | 29 / 0 | #795 PASS | #704 PASS | READY FOR REVIEW |
| #74 — uzgadnianie rezerwacji | `3bd18a7c48c81e924ee95dc303b47eb4a400e248` | 2 pliki: scheduler i test pomp | 2 / 0 | #785 PASS | #694 PASS | BLOCKED |
| #73 — ten raport QA | bieżący HEAD PR #73 (autorytatywny w nagłówku PR) | 1 plik: `docs/RAPORT_QA.md` | bieżący compare w PR | bieżące checks PR #73 | bieżące checks PR #73 | BLOCKED do potwierdzenia aktualnych checks |

Wszystkie wartości ahead/behind pochodzą z porównania commitów, a nie z opisów PR. Dla #62, #63, #72 i #74 numery workflow dotyczą dokładnie wskazanych SHA. PR #73 jest samym nośnikiem tego raportu, dlatego jego własny SHA, compare i wyniki CI są celowo odsyłane do bieżącego nagłówka PR i zakładki Checks zamiast utrwalać samoodnoszący się, szybko nieaktualny snapshot.

## PR #62 — Z-11, nawigacja NPC

**Zweryfikowane w kodzie:**
- `create_station_movement_task()` buduje segmenty marszu A* oraz odrębne segmenty przejścia przez łączniki `ladder` i `hatch`.
- `advance_station_movement_task()` interpoluje pozycję podczas przejścia; poziom NPC zmienia się dopiero po zakończeniu segmentu. Nie ma natychmiastowego przestawienia pozycji na docelowy poziom.
- Odcinki marszu sprawdzają kolizje przez `interior_layout._segment_is_free()`; ruch uwzględnia innych marynarzy na tym samym poziomie.
- `submarine_interior.py` podłącza planowanie i postęp zadania do aktualizacji renderera, odtwarza zajęte stanowiska i trwające przejście po odczycie stanu schedulera.
- Testy obejmują trasę z poziomu 0 do kiosku i pokładu oraz powrót, segmenty przejścia, brak teleportacji, kolizje, rezerwacje i odtworzenie przejścia po save/load. Testy runtime wywołują `SubmarineInteriorRenderer.update()`.
- Workflow `Python checks` instaluje Arcade 3.3.3, więc testy renderera nie są pomijane z powodu brakującej zależności.

**Wynik:** oba workflow PASS (#796/#705), branch 28 ahead / 0 behind. Wcześniejszy błąd starej asercji dla marynarza na innym poziomie został usunięty przez zastąpienie testami nowego kontraktu oraz osobnym testem nieobsługiwanych poziomów.

**Werdykt: READY FOR REVIEW.** PR nadal jest Draft; autor powinien oznaczyć go jako Ready for review i uzyskać niezależne review. Nie wykonano ręcznego testu gry w zwykłym oknie graficznym — Issues #9 i #53 pozostają NOT TESTED.

## PR #63 — Z-42, ręczny TDC i raporty kontaktów

**Zweryfikowane w kodzie:**
- Publiczny dispatcher rejestruje `tdc_manual_data`; komenda wymaga aktywnego wykrytego kontaktu i waliduje wszystkie cztery pola pomiaru.
- W `ship_commands._torpedo_fire()` tryb MANUAL ma jawny guard przed wyborem wyrzutni i przed ścieżką `fire_torpedo_straight()`. Brak wykrytego/aktywnego kontaktu albo brak poprawnego ręcznego rozwiązania zwraca odmowę.
- Testy publicznego `execute()` obejmują utratę wykrycia i wyczyszczenie selekcji; w obu przypadkach nie powstaje torpeda i nie jest zużywana amunicja.
- `manual_tdc_solution()` sprawdza typ i komplet wymaganych kluczy oraz bezpiecznie zwraca `None` dla niekompletnych lub nieprawidłowych danych zamiast indeksować brakujący klucz.
- `save_system._clean_campaign_state()` usuwa nieprawidłowy fragment `tdc_manual`; test ładuje uszkodzony zapis, potwierdza odrzucenie danych i bezpieczny brak rozwiązania.
- Zachowano kontrole zalania, uzbrojenia, sektorów, niezależnej dziobowej/rufowej wyrzutni i zużycia magazynu.
- Raporty obserwacji i ręczne pomiary starzeją się wraz z czasem symulacji; odczyt rozwiązania nie zeruje wieku ani confidence.

**Pozostałe ryzyko / uwaga review:** nie znaleziono publicznej komendy przełączającej MANUAL z powrotem na AUTO. W tym PR ręczne wprowadzenie danych ustawia tryb MANUAL, ale dispatcher nie oferuje jawnego powrotu do AUTO. Należy potwierdzić, czy przełącznik jest dostarczany przez osobną ścieżkę UI; jeżeli nie, dodać jawny rozkaz i test. Brakuje również osobnego testu pełnej migracji starej kampanii pozbawionej jednocześnie pól `report_*`, `tdc_mode` i `tdc_manual`; istnieją testy kontaktu bez raportu i uszkodzonego zapisu TDC.

**Wynik:** oba workflow PASS (#799/#708), branch 26 ahead / 0 behind.

**Werdykt: READY FOR REVIEW**, z obowiązkowym sprawdzeniem przez reviewera ścieżki powrotu do AUTO i zgodności starszych zapisów. Nie oznacza to READY FOR MERGE. PR nadal jest Draft. Ręczny test GUI pozostaje NOT TESTED.

## PR #72 — Z-47, naprawy i scheduler

**Zweryfikowane w kodzie i testach:**
- `campaign_management.advance_crew()` wywołuje `advance_repair_tasks()` w jednym miejscu. `PortManagementView.on_update()` deleguje do `advance_crew()` i nie uruchamia drugiego updatera napraw.
- `tests/test_campaign_management.py` zawiera `test_port_update_advances_repair_once_per_frame` (sprawdza dokładnie jeden krok `delta_time × efficiency`) oraz `test_port_update_invokes_repair_advancement_once` (sprawdza pojedyncze wywołanie).
- `test_repair_respects_actual_pump_task_reservation` uruchamia rzeczywisty `advance_systems()` i potwierdza, że mechanik zarezerwowany do pompy nie zostaje przydzielony do naprawy.
- `test_global_air_alarm_interrupts_pump_and_repair_once` sprawdza dokładnie jedno przerwanie pompy i naprawy, zachowanie postępu i zwolnienie rezerwacji.
- `resources_reserved` chroni przed ponownym pobraniem pieniędzy i zestawów przy wznowieniu; anulowanie zwraca zasoby. Test obejmuje również zapis/odczyt i stare kampanie bez stanu schedulera.
- Naprawa jest stosowana po zakończeniu pracy; `completion_applied` chroni przed ponownym zastosowaniem efektu.

**Wynik:** oba workflow PASS (#795/#704), branch 29 ahead / 0 behind. Wcześniejszy błąd `NameError: patch` został usunięty przez import `unittest.mock.patch`; bieżące workflow potwierdzają naprawę.

**Werdykt: READY FOR REVIEW.** Nie znaleziono aktualnego blokera funkcjonalnego w zakresie PR. Wymagane niezależne formalne review oraz test integracyjny po połączeniu z PR #74. Ręczny test GUI pozostaje NOT TESTED.

## PR #74 — uzgadnianie rezerwacji po zmianie składu

**Zweryfikowane w kodzie:**
- `_restore_reservations()` czyści starą mapę rezerwacji i odtwarza przydziały aktywnych zadań tylko dla obecnych i kwalifikowanych członków załogi.
- Zadanie przypisane do nieobecnego członka albo do marynarza już zarezerwowanego przez wcześniejsze aktywne zadanie wraca do `queued`, a jego `assigned_crew_id` jest czyszczone.
- Iteracja po kolejności zadań zapewnia deterministyczne zachowanie przy duplikacie: pierwsze kwalifikowane zadanie zachowuje rezerwację, kolejne wraca do kolejki.

**Blokery testowe:**
1. Jedyny nowy test sprawdza pojedynczą osieroconą rezerwację po usunięciu marynarza.
2. Brakuje testu, w którym osierocona rezerwacja jest usuwana, a inna poprawna rezerwacja aktywnego zadania pozostaje zachowana.
3. Brakuje testu dwóch aktywnych zadań przypisanych do tego samego marynarza.
4. Brakuje testów zmiany składu podczas aktywnej pompy i naprawy, w tym potwierdzenia, że po requeue nie dochodzi do ponownego pobrania już zarezerwowanych pieniędzy/zestawów ani do podwójnej rezerwacji. Brakuje także sprawdzenia zadania ruchu NPC w takim scenariuszu.

**Wynik:** oba workflow PASS (#785/#694), branch 2 ahead / 0 behind.

**Werdykt: BLOCKED.** Kod wygląda poprawnie w podstawowym przypadku, ale wymagane testy mieszanych rezerwacji i integracji nie istnieją. Poprzedni komentarz QA #8118797966 oraz najnowsze polecenie menedżera #8119763186 pozostają nierozwiązane. AI-5 nie modyfikował tego brancha.

## Formalne reviews i approvals

Dla PR #62, #63, #72 i #74 API GitHub zwróciło pustą listę formalnych reviews; brak formalnych APPROVE i brak approvals. Nie ma również otwartych inline review threads w tych czterech PR-ach. Komentarze konwersacji zawierają ustalenia QA, ale nie są formalnym zatwierdzeniem review.

Połączone konto jest autorem PR-ów, więc próba wystawienia przez nie formalnego APPROVE lub REQUEST_CHANGES jest niedozwolona przez GitHub. Każdy PR wymagający akceptacji musi otrzymać review od innego uprawnionego konta.

## Konflikty i kolejność integracji

- Porównania z aktualnym `main` wykazują 0 commits behind dla każdego badanego PR; nie wykryto rozjazdu bazowego.
- PR #62 i #72 współdzielą semantykę rezerwacji `CrewTaskScheduler`: marynarz idący do stanowiska nie może być jednocześnie przypisany do naprawy/pompy.
- PR #74 wpływa na oba powyższe systemy; przed scaleniem #74 należy uzupełnić testy, a po jego integracji ponownie uruchomić testy #62 i #72.
- PR #63 ma odrębny zakres plików, ale należy sprawdzić ręczny przełącznik AUTO/MANUAL oraz starsze zapisy.
- Rekomendowana kolejność: najpierw niezależne review i ewentualna integracja #72; następnie #62; potem #63. PR #74 pozostaje zablokowany do uzupełnienia testów, a jego integracja powinna nastąpić przed końcowym wspólnym testem #62/#72. Nie scalać na podstawie samego zielonego CI.

## Testy ręczne i Issues

- Issues #9 i #53: OPEN / NOT TESTED.
- Nie uruchomiono gry w zwykłym oknie graficznym i nie wykonano ręcznego testu myszy, kamery, drabinek, włazów, peryskopu ani pełnej kampanii.
- CI i testy headless nie zastępują ręcznego testu GUI.
- Nie zmieniono stanu Issues i nie scalono żadnego PR.

## Końcowa rekomendacja

- **#62 — READY FOR REVIEW** (PR nadal Draft; autor powinien oznaczyć Ready i uzyskać formalny review).
- **#63 — READY FOR REVIEW** (wymaga omówienia przełączania MANUAL → AUTO i testu pełnej migracji starego zapisu; PR nadal Draft).
- **#72 — READY FOR REVIEW** (oba workflow PASS; formalne review wymagane).
- **#74 — READY FOR REVIEW** (brak wymaganych testów mieszanych rezerwacji i integracji).
- **#73 — READY FOR REVIEW do potwierdzenia obu workflow na aktualnym HEAD; źródłem prawdy są bieżące checks PR #73.**

---

# RAPORT KOŃCOWY — AUDYT INTEGRACYJNY I KONTROLA ZGODNOŚCI

**Data:** 27.12.2026  
**Repozytorium:** Jadwigowka/Orzel-submarine-simulator  
**Audytor:** AI-5 — niezależne QA i integracja  
**Zakres:** PR #62, #63, #72, #74; dokumentacja PR #73.  
**Tryb:** kontrola kodu i historii bez edycji branchy pracowników, bez merge i bez zmian Issues.

> Niniejszy rozdział jest nadrzędnym snapshotem audytu. Wcześniejsze sekcje pozostają historią kontroli. Jeżeli zawierają inne SHA, CI lub werdykty, obowiązuje poniższy stan.

## 1. Kryteria audytu

Każdy PR sprawdzono w pięciu wymiarach:
1. Aktualny HEAD, diff i zmienione pliki.
2. Porównanie z aktualnym main, ahead/behind i merge-base.
3. Oba workflow CI na dokładnym SHA.
4. Kod i testy regresyjne względem wymagań oraz wcześniejszych uwag QA.
5. Formalne reviews, approvals, status Draft/Ready oraz ograniczenia testów ręcznych.

Znaczenie werdyktów:
- **READY FOR REVIEW** — nie stwierdzono aktualnego blokera uniemożliwiającego niezależne review; nie oznacza zgody na merge.
- **BLOCKED** — istnieje konkretna nierozwiązana luka funkcjonalna, testowa lub procesowa.
- **READY FOR MERGE** — wymaga pozytywnego niezależnego review i spełnienia ochrony gałęzi. W tym audycie nie przyznano tego statusu żadnemu PR.

## 2. Punkt odniesienia i stan zbiorczy

**Aktualny main:** c40608bf26d21b0e23bf3fd5bd099601d85f2e10

Porównanie GitHub dla każdego badanego PR zwróciło ten sam base commit i merge-base, równy powyższemu SHA. Wszystkie badane branche mają 0 commits behind.

| PR | HEAD | Ahead / behind | Zmienione pliki | Python checks | Python tests | Werdykt |
|---|---|---:|---:|---|---|---|
| #62 — Z-11 NPC | 31a5078b8de587b8328bd681be46d09cde522ee0 | 28 / 0 | 6 | #796 PASS | #705 PASS | READY FOR REVIEW |
| #63 — Z-42 TDC | f3bf904b06cf06fd9ff587ea0930fd6b1736e9ab | 26 / 0 | 9 | #799 PASS | #708 PASS | READY FOR REVIEW |
| #72 — Z-47 naprawy | 2935c79f9948ae4a2cc36a9871df8c728021a8f4 | 29 / 0 | 5 | #795 PASS | #704 PASS | READY FOR REVIEW |
| #74 — scheduler | 3bd18a7c48c81e924ee95dc303b47eb4a400e248 | 2 / 0 | 2 | #785 PASS | #694 PASS | BLOCKED |
| #73 — raport QA | d3be50a5377279bccbf07170aaf17a298299a753 | 5 / 0 | 1 | #801 PASS | #710 PASS | Wymaga nowego CI po tej aktualizacji |

Numery workflow dla PR #62/#63/#72/#74 odnoszą się do dokładnych SHA z tabeli. Dla PR #73 #801 i #710 zakończyły się sukcesem na poprzednim HEAD d3be50a. Niniejsza aktualizacja tworzy nowy commit, dlatego oba workflow muszą zostać ponownie uruchomione i sprawdzone na nowym HEAD.

## 3. PR #62 — Z-11: nawigacja NPC

**Branch:** feat/crew-station-path-navigation  
**HEAD:** 31a5078b8de587b8328bd681be46d09cde522ee0  
**Compare:** 28 ahead / 0 behind.

### Diff
- .github/workflows/python-syntax.yml
- crew_movement.py
- interior_layout.py
- submarine_interior.py
- tests/test_crew_movement.py
- tests/test_crew_station_navigation.py

### Kontrola implementacji
- create_station_movement_task() buduje trasę z segmentów marszu oraz przejść pionowych.
- Drabinki i włazy są odrębnymi, czasowymi segmentami trasy.
- advance_station_movement_task() interpoluje pozycję; poziom zmienia się dopiero po zakończeniu segmentu przejścia.
- Marsz poziomy korzysta z A* i kontroli kolizji.
- SubmarineInteriorRenderer.update() wywołuje _update_crew_station_tasks(); mechanizm jest podłączony do runtime, a nie tylko testowany jako helper.
- Renderer obsługuje dispatch, postęp zadań, zajętość stanowisk i odtwarzanie stanu po odczycie schedulera.

### Testy
Potwierdzono testy:
- poziom 0 → kiosk → pokład i trasa powrotna;
- segmenty przejścia przez drabinki/włazy;
- brak teleportacji i ograniczenie maksymalnego kroku pozycji;
- poziom zmienia się dopiero po zakończeniu animacji;
- brak kolizji na trasie;
- rezerwacja marynarza i stanowiska;
- zapis/odczyt w trakcie przejścia;
- dispatch i ukończenie zadania przez aktualizację renderera.

### CI i decyzja
- Python checks #796 — PASS.
- Python tests #705 — PASS.
- Poprzedni błąd importu Arcade w workflow checks został rozwiązany przez ujednolicenie zależności CI.
- Poprzednia nieaktualna asercja zakładająca brak obsługi innych poziomów została zastąpiona testami nowego kontraktu wielopoziomowego.

**Werdykt: READY FOR REVIEW.** Nie stwierdzono aktualnego blokera kodowego w zakresie Z-11. PR nadal jest Draft. Autor powinien oznaczyć go jako Ready for review i uzyskać niezależne formalne review. Ręczny test gry pozostaje NOT TESTED.

## 4. PR #63 — Z-42: ręczny TDC i raporty kontaktów

**Branch:** feat/manual-torpedo-data-computer  
**HEAD:** f3bf904b06cf06fd9ff587ea0930fd6b1736e9ab  
**Compare:** 26 ahead / 0 behind.

### Diff
- game_core.py
- save_system.py
- ship_commands.py
- tests/test_combat_ai.py
- tests/test_game_core.py
- tests/test_runtime_gui.py
- tests/test_ship_commands.py
- tests/test_torpedo_tdc.py
- torpedo_tdc.py

### Kontrola implementacji
- Publiczny dispatcher rejestruje tdc_manual_data.
- Handler waliduje payload, aktywny wykryty kontakt oraz cztery pola pomiarowe: namiar, odległość, kurs i prędkość.
- Wprowadzenie ręcznych danych ustawia tryb MANUAL.
- _torpedo_fire() ma osobną ścieżkę MANUAL. Brak wykrytego kontaktu lub zgodnego ręcznego rozwiązania zwraca odmowę przed ścieżką strzału prostego.
- AUTO bazuje na raporcie obserwacji, a nie na ukrytych bieżących danych celu.
- Zachowano kontrole zalania, uzbrojenia, gotowości wyrzutni, magazynu oraz odrębną obsługę dziobowych i rufowych wyrzutni.
- manual_tdc_solution() odrzuca niekompletne dane bez indeksowania brakujących kluczy.
- save_system._clean_campaign_state() waliduje tdc_manual i usuwa uszkodzony fragment zapisu.

### Testy
Potwierdzono:
- MANUAL odmawia strzału po utracie wykrycia kontaktu;
- MANUAL odmawia strzału po wyczyszczeniu selekcji;
- MANUAL nie zastępuje ręcznego pomiaru automatycznym raportem;
- niekompletny payload komendy jest odrzucany;
- uszkodzony zapis bez wymaganego pola prędkości jest czyszczony podczas from_dict();
- zapis/odczyt zachowuje tryb, pomiar i raport kontaktu;
- starszy zapis bez tdc_mode i tdc_manual pozostaje ładowalny;
- odczyt rozwiązania nie zeruje wieku ani confidence raportu.

**Korekta wcześniejszego raportu:** test test_legacy_save_without_tdc_fields_remains_loadable istnieje. Wcześniejsza informacja o jego braku była nieaktualna. Nie potwierdzono natomiast osobnego testu kontaktów pozbawionych jednocześnie wszystkich pól report_*.

### Pozostała uwaga projektowa
W aktualnym ship_commands.py nie znaleziono publicznej komendy przełączającej MANUAL z powrotem na AUTO. Ręczne wprowadzenie danych ustawia MANUAL, ale dispatcher nie oferuje jawnego resetu trybu. Należy potwierdzić, czy powrót do AUTO jest obsługiwany przez osobny interfejs lub PR. Jeżeli nie, potrzebna jest jawna operacja i test.

To uwaga do review kompletności interfejsu. Nie jest to ponownie wykryty błąd awaryjnego strzału MANUAL ani błąd obsługi uszkodzonego zapisu — oba poprzednie blokery są usunięte.

### CI i decyzja
- Python checks #799 — PASS.
- Python tests #708 — PASS.

**Werdykt: READY FOR REVIEW.** Wymagane niezależne review, rozstrzygnięcie powrotu MANUAL → AUTO i ewentualne rozszerzenie testów migracji kontaktów. PR nadal jest Draft. Nie jest READY FOR MERGE.

## 5. PR #72 — Z-47: integracja napraw ze schedulerem

**Branch:** feat/z47-repair-scheduler-integration  
**HEAD:** 2935c79f9948ae4a2cc36a9871df8c728021a8f4  
**Compare:** 29 ahead / 0 behind.

### Diff
- campaign_management.py
- repair_system.py
- tests/test_campaign_management.py
- tests/test_repair_system.py
- tests/test_ship_inventory.py

### Kontrola implementacji
- Naprawy korzystają ze wspólnego CrewTaskScheduler.
- advance_crew() jest wspólnym wejściem aktualizacji załogi i napraw.
- PortManagementView.on_update() wywołuje advance_crew(); nie uruchamia drugiego niezależnego kroku napraw.
- resources_reserved chroni przed ponownym pobraniem kosztu przy wznowieniu.
- Nieudane przypisanie i anulowanie mają ścieżkę zwrotu zasobów.
- completion_applied zapobiega wielokrotnemu zastosowaniu efektu naprawy.
- Alarm globalny przerywa zadania napraw i pomp, zachowując postęp oraz zwalniając rezerwacje.

### Testy
Potwierdzono:
- test_port_update_advances_repair_once_per_frame — dokładny postęp delta_time × efficiency;
- test_port_update_invokes_repair_advancement_once — pojedyncze wywołanie updatera;
- test_repair_respects_actual_pump_task_reservation — rezerwacja mechanika przez pompę blokuje równoległą naprawę;
- test_global_air_alarm_interrupts_pump_and_repair_once — pojedyncze przerwanie obu zadań;
- testy zachowania postępu, zwalniania rezerwacji, wznowienia i zwrotu zasobów;
- testy starszej kampanii bez stanu schedulera.

### CI i decyzja
- Python checks #795 — PASS.
- Python tests #704 — PASS.
- Wcześniejszy NameError: patch został naprawiony przez import unittest.mock.patch.

**Werdykt: READY FOR REVIEW.** Nie stwierdzono aktualnego blokera funkcjonalnego w zakresie PR #72. Wymagane niezależne formalne review. Przed końcową integracją należy ponownie sprawdzić interakcję z PR #74, ponieważ oba zakresy dotykają wspólnego schedulera.

## 6. PR #74 — uzgadnianie rezerwacji po zmianie składu

**Branch:** test/crew-scheduler-roster-reconciliation  
**HEAD:** 3bd18a7c48c81e924ee95dc303b47eb4a400e248  
**Compare:** 2 ahead / 0 behind.

### Diff
- crew_task_scheduler.py
- tests/test_pump_system.py

### Kontrola implementacji
_restore_reservations():
- czyści mapę starych rezerwacji;
- przechodzi po aktywnych zadaniach;
- odtwarza rezerwację tylko dla obecnych i kwalifikowanych członków załogi;
- cofa zadanie do queued i usuwa assigned_crew_id, gdy członek załogi zniknął, nie kwalifikuje się lub jest już zarezerwowany;
- rozstrzyga konflikt deterministycznie według kolejności zadań.

W podstawowym scenariuszu usunięcia członka załogi kod jest logicznie spójny.

### Blokery testowe
Jedyny nowy test test_replacing_crew_roster_reconciles_scheduler_reservations sprawdza pojedyncze aktywne zadanie i usunięcie przypisanego marynarza. Brakuje testów:
1. Usunięcie osieroconej rezerwacji przy jednoczesnym zachowaniu innej poprawnej rezerwacji.
2. Dwóch aktywnych zadań wskazujących tego samego marynarza — tylko jedno może zachować przydział.
3. Zmiany składu podczas aktywnej pompy — bez osieroconej rezerwacji, podwójnego postępu i ponownego pobrania zasobów.
4. Zmiany składu podczas aktywnej naprawy — bez ponownego pobrania pieniędzy/zestawów i bez podwójnego przydziału.
5. Współistnienia zadania ruchu NPC z zadaniami napraw/pomp po zmianie składu.

Brak tych testów nie dowodzi, że implementacja jest błędna. Oznacza jednak, że nie ma wystarczających dowodów regresyjnych dla zakresu zadania.

### CI i decyzja
- Python checks #785 — PASS.
- Python tests #694 — PASS.

**Werdykt: BLOCKED.** Oczekuje na realizację polecenia menedżera #8119763186 oraz zamknięcie uwag QA #8118797966. AI-5 nie modyfikował brancha #74.

## 7. PR #73 — raport QA

**Branch:** docs/qa-audit-2026-12-27-current  
**HEAD przed niniejszą aktualizacją:** d3be50a5377279bccbf07170aaf17a298299a753  
**Compare przed aktualizacją:** 5 ahead / 0 behind.

Na tym SHA potwierdzono:
- Python checks #801 — PASS;
- Python tests #710 — PASS.

Niniejszy commit zmienia wyłącznie docs/RAPORT_QA.md. Nowy HEAD PR #73 wymaga własnych przebiegów obu workflow. Wyników #801/#710 nie należy przepisywać jako wyników nowego commita.

**Werdykt: BLOCKED do czasu PASS obu workflow na nowym HEAD.**

## 8. Formalne reviews i approvals

Ponownie pobrano formalne reviews oraz inline review threads dla PR #62, #63, #72 i #74.

| PR | Formalne reviews | APPROVE | REQUEST_CHANGES | Inline threads |
|---|---:|---:|---:|---:|
| #62 | 0 | 0 | 0 | 0 |
| #63 | 0 | 0 | 0 | 0 |
| #72 | 0 | 0 | 0 | 0 |
| #74 | 0 | 0 | 0 | 0 |

Komentarze konwersacji zawierają uwagi QA i polecenia, ale nie są formalnymi reviews ani approvals. Niezależne zatwierdzenie musi pochodzić od innego uprawnionego reviewera.

Aktualne statusy:
- #62 — Draft;
- #63 — Draft;
- #72 — Ready for review;
- #74 — Ready for review;
- #73 — Draft.

Nie wystawiono formalnego APPROVE ani REQUEST_CHANGES.

## 9. Zależności i ryzyka integracyjne

### #62 ↔ #72 ↔ #74
Te PR-y współdzielą kontrakt rezerwacji marynarzy:
- #62 rezerwuje marynarza podczas nawigacji do stanowiska i utrzymuje zajętość stanowiska;
- #72 rezerwuje marynarzy podczas napraw i respektuje rezerwacje pomp;
- #74 uzgadnia mapę rezerwacji po zmianie składu.

Największe ryzyko integracyjne to utrata poprawnej rezerwacji lub pozostawienie zadania z nieprawidłowym przypisaniem po zmianie składu. Dlatego #74 nie może być uznany za gotowy na podstawie pojedynczego testu usunięcia marynarza.

### #63
TDC jest względnie odseparowany od schedulera, ale dotyka game_core.py, serializacji kampanii i publicznego dispatchera rozkazów. Po niezależnym review należy potwierdzić kontrakt MANUAL/AUTO oraz migrację starszych kontaktów.

### Konflikty
- Porównania branchy nie wykazały żadnego z PR jako behind.
- Nie stwierdzono konfliktu bazowego.
- Ryzyko #62/#72/#74 jest przede wszystkim semantyczne — wspólny scheduler i rezerwacje — a nie potwierdzony konflikt tekstowy.
- Nie wykonano próbnego merge; raport nie deklaruje braku konfliktów po rzeczywistym połączeniu.

## 10. Testy ręczne i Issues

- Issue #9 — OPEN; ręczny test runtime pozostaje NOT TESTED.
- Issue #53 — OPEN; ręczny test zintegrowanej gry pozostaje NOT TESTED.
- Nie uruchomiono gry w normalnym oknie graficznym.
- Nie potwierdzono ręcznie zachowania myszy, animacji NPC w rzeczywistym renderingu, przejść drabinkami/włazami, peryskopu, sterowania ani pełnej kampanii.
- CI headless/Xvfb nie zastępuje ręcznego testu GUI.
- Issues #58–#60 nie były modyfikowane.

## 11. Rekomendacja integracyjna i decyzja końcowa

1. **#72** — dopuścić do niezależnego review; po approval wykonać testy wspólnego schedulera.
2. **#62** — dopuścić do niezależnego review; po integracji #72 ponownie sprawdzić współdzielenie rezerwacji.
3. **#63** — dopuścić do niezależnego review z obowiązkowym rozstrzygnięciem MANUAL → AUTO i zgodności starszych zapisów.
4. **#74** — nie integrować przed dodaniem testów mieszanych rezerwacji i zmian składu podczas pompy/naprawy.
5. **#73** — oczekiwać na oba workflow na końcowym HEAD dokumentacji.

### Ostateczne statusy QA
- **#62 — READY FOR REVIEW**
- **#63 — READY FOR REVIEW**
- **#72 — READY FOR REVIEW**
- **#74 — BLOCKED**
- **#73 — BLOCKED do zakończenia CI na końcowym HEAD**

**READY FOR MERGE: 0 PR-ów.**

Nie wykonano merge. Nie ominięto branch protection. Nie zmieniono branchy pracowników. Nie zamknięto Issues wymagających testu ręcznego.


---

# Aktualizacja menedżerska — 27.12.2026, 12:39 CET

**Źródło polecenia:** komentarz menedżera w PR #73: https://github.com/Jadwigowka/Orzel-submarine-simulator/pull/73#issuecomment-8120514173

**Punkt odniesienia:** `main` = `c40608bf26d21b0e23bf3fd5bd099601d85f2e10`. Poniższe dane zostały odczytane ponownie z GitHub; zastępują wcześniejsze snapshoty w tym raporcie.

## Aktualny stan PR i CI

| PR | HEAD | Ahead / behind | Python checks | Python tests | Werdykt QA |
|---|---|---:|---|---|---|
| #62 — Z-11 NPC | `31a5078b8de587b8328bd681be46d09cde522ee0` | 28 / 0 | #52105238384 — PASS | #52105238428 — PASS | READY FOR REVIEW |
| #63 — Z-42 TDC | `89f2865e6bdc8cbc81575503ee0d9439401a60ef` | 28 / 0 | #52108652353 — PASS | #52108652377 — PASS | READY FOR REVIEW |
| #72 — Z-47 naprawy | `2935c79f9948ae4a2cc36a9871df8c728021a8f4` | 29 / 0 | #52105230997 — PASS | #52105230925 — PASS | READY FOR REVIEW |
| #74 — scheduler reconciliation | `3bd18a7c48c81e924ee95dc303b47eb4a400e248` | 2 / 0 | #52096360169 — PASS | #52096360217 — PASS | BLOCKED |
| #73 — raport QA | `f3ca87ae5b899163c4a2a69e8472aedaeb93a476` | 7 / 0 | #52108254124 — PASS | #52108254126 — PASS | Wymaga ponownego CI po tej aktualizacji |

Wszystkie porównania używają tego samego base i merge-base: `c40608bf26d21b0e23bf3fd5bd099601d85f2e10`. Żaden z branchy nie jest behind.

## Korekty i potwierdzenia

- **PR #63:** bieżący HEAD to `89f2865e6bdc8cbc81575503ee0d9439401a60ef`; oba workflow PASS na tym dokładnym SHA. Poprzedni SHA `f3bf904...` jest historyczny i nie może być prezentowany jako aktualny. Kod i testy obejmują zabezpieczenie MANUAL przy utracie wykrycia/wyboru kontaktu, walidację uszkodzonego pomiaru i starszy zapis bez pól TDC. Pozostaje do omówienia kompletność jawnego przełączania MANUAL → AUTO.
- **PR #62:** oba workflow PASS na HEAD `31a5078...`; trasy wielopoziomowe, drabinki/włazy i integracja renderera są obecne w aktualnym opisie i patchu. Nadal wymaga formalnego, niezależnego review.
- **PR #72:** oba workflow PASS na HEAD `2935c79...`; potwierdzone exactly-once aktualizacje portu, współdzielenie rezerwacji z pompami oraz reakcja na alarm. Nadal wymaga formalnego, niezależnego review.
- **PR #74:** oba workflow PASS na HEAD `3bd18a7...`. Kod czyści i odtwarza rezerwacje po zmianie składu, ale zakres regresji pozostaje niepełny: brakuje testów zachowania innej poprawnej rezerwacji przy sprzątaniu osieroconej, konfliktu dwóch aktywnych zadań o tego samego marynarza oraz zmian składu podczas aktywnych pomp/napraw z kontrolą braku ponownego pobrania zasobów. **BLOCKED** do uzupełnienia testów i niezależnego review.
- **PR #74 — opis:** uzupełniono opis PR o dokładny HEAD, compare 2/0 i wyniki obu workflow PASS.
- **Formalne review:** API GitHub zwraca 0 formalnych reviews dla każdego z PR #62/#63/#72/#74; brak APPROVE i REQUEST_CHANGES. Nie ma otwartych inline review threads. Komentarze QA nie są formalnymi approvals.
- **Issues #9 i #53:** nadal OPEN; ręczny test w normalnym GUI pozostaje NOT TESTED. Nie wolno zastępować go wynikiem CI.

## Decyzja QA

- **#62 — READY FOR REVIEW**; formalne niezależne review wymagane.
- **#63 — READY FOR REVIEW**; formalne niezależne review wymagane, do omówienia jawny powrót MANUAL → AUTO.
- **#72 — READY FOR REVIEW**; formalne niezależne review wymagane.
- **#74 — BLOCKED**; brakujące testy mieszanych rezerwacji i scenariuszy pomp/napraw po zmianie składu.
- **#73 — BLOCKED do czasu PASS obu workflow na nowym HEAD dokumentacji.**

**READY FOR MERGE: 0.** Nie wykonano merge, nie zmieniono branchy pracowników i nie zamknięto Issues wymagających testu GUI.


---

# Niezależne przeglądy AI-5 — uzupełnienie 27.12.2026, 12:45 CET

To uzupełnienie zastępuje wcześniejsze werdykty #63 i #72 w poprzednim snapshotcie raportu. Przeglądy wykonano na dokładnych SHA wskazanych poniżej. GitHub nie pozwolił na REQUEST_CHANGES/APPROVE, ponieważ konto audytujące jest autorem tych PR; opublikowano formalne review typu COMMENT. Nie są to approvals.

## PR #63 — TDC ręczny

- HEAD: `89f2865e6bdc8cbc81575503ee0d9439401a60ef`; compare: 28 ahead / 0 behind.
- CI: Python checks #52108652353 PASS; Python tests #52108652377 PASS.
- Review AI-5: COMMENTED, review #6521334096.
- Potwierdzono: MANUAL blokuje strzał po utracie wykrycia/selekcji; brak przejścia do strzału prostego; `fire_torpedo()` dodatkowo wymaga aktywnego wykrytego celu. AUTO korzysta z raportu obserwacji, a helper rozwiązania nie czyta ukrytego kursu/prędkości/pozycji celu. Odczyt raportu nie resetuje wieku; testy obejmują starzenie, sanitację i starsze zapisy.
- **Blocker 1:** brak dostępnej ścieżki MANUAL → AUTO. Jedyną komendą TDC jest `tdc_manual_data`, która ustawia MANUAL; nie ma komendy/akcji powrotu do AUTO. Po wejściu w MANUAL tryb pozostaje aktywny.
- **Blocker 2:** `torpedo_tdc._finite()` akceptuje bool przez `float(True/False)`; setter może zapisać bool jako prawidłowe liczby, omijając walidację typu. Sanitizer nie naprawia tego, ponieważ bool jest już zamieniony na float.
- **Werdykt: BLOCKED** do jawnego powrotu MANUAL → AUTO i odrzucania bool w walidatorze wraz z testami. Test GUI/runtime: NOT TESTED.

## PR #72 — naprawy i wspólny scheduler

- HEAD: `2935c79f9948ae4a2cc36a9871df8c728021a8f4`; compare: 29 ahead / 0 behind.
- CI: Python checks #52105230997 PASS; Python tests #52105230925 PASS.
- Review AI-5: COMMENTED, review #6521330097.
- Potwierdzono testy exactly-once portu, alarmu lotniczego, pauzy/wznowienia, rezerwacji pompy istniejącej przed naprawą, zwrotu zasobów po anulowaniu, save/load i migracji starszych kampanii.
- **Blocker:** odwrócona kolejność przydziału nie jest obsłużona. `advance_crew()` uruchamia `advance_repair_tasks()` przed `advance_systems()` w pętli rejsu. Jeśli jedyny mechanik rozpocznie naprawę, a dopiero potem pojawi się zalanie, później utworzone zadanie pompy (priorytet 80) nie może przejąć marynarza zarezerwowanego przez naprawę (priorytet 60). Scheduler nie wykonuje preempcji. Obecny test sprawdza tylko sytuację odwrotną — pompa rezerwuje mechanika przed zleceniem naprawy.
- **Werdykt: BLOCKED** do obsługi priorytetu krytycznej pompy oraz testu regresyjnego naprawa → nowe zalanie → pompa przejmuje mechanika; naprawa zachowuje postęp i zasoby. Test GUI/runtime: NOT TESTED.

## PR #62 — nawigacja NPC

- HEAD: `31a5078b8de587b8328bd681be46d09cde522ee0`; compare: 28 ahead / 0 behind; CI PASS/PASS.
- Kontrola AI-5 wykazała błąd w `advance_station_movement_task()`: `delta_time` jest przekazywany do `_advance_station_walk_segment()` jako dystans zamiast przeliczenia przez `task["speed"]`. Ruch poziomy ma zatem efektywnie 1 jednostkę/s niezależnie od prędkości zapisanej w zadaniu.
- Menedżer zlecił AI-2 poprawę wyłącznie na branchu PR #62 i test proporcjonalności prędkości. AI-5 nie modyfikował tego brancha.
- **Werdykt: BLOCKED** do poprawki i regresji; formalne review nadal 0. Test GUI/runtime: NOT TESTED.

## PR #74 — uzgadnianie rezerwacji schedulera

- HEAD: `3bd18a7c48c81e924ee95dc303b47eb4a400e248`; compare: 2 ahead / 0 behind; CI PASS/PASS.
- Formalne review AI-3: COMMENTED, review #6521313216; wynik BLOCKED.
- Kod czyszczenia i odtwarzania rezerwacji jest logicznie uzasadniony, ale nadal brakuje regresji mieszanych rezerwacji, konfliktu dwóch aktywnych zadań jednego marynarza i zmiany składu podczas aktywnych napraw/pomp.
- **Werdykt: BLOCKED** do testów wskazanych w review AI-3 i niezależnej akceptacji.

## PR #73 — status dokumentacji

- Poprzedni HEAD: `a00ef5fc6d83bda3d1e6ff5ef2d6bfaa90ffbeaa`; compare 8 ahead / 0 behind.
- CI na tym SHA było IN PROGRESS; nie przypisuj tych wyników kolejnemu commitowi.
- Po niniejszej aktualizacji wymagane jest nowe CI na końcowym HEAD.
- Formalne review dokumentacji: wymagane.

## Zbiorcza decyzja QA

| PR | Werdykt po niezależnej kontroli |
|---|---|
| #62 | BLOCKED — błąd prędkości ruchu NPC |
| #63 | BLOCKED — brak MANUAL → AUTO i bool w walidacji TDC |
| #72 | BLOCKED — brak preempcji naprawy przez krytyczną pompę |
| #74 | BLOCKED — brakujące testy mieszanych rezerwacji |
| #73 | BLOCKED do PASS/PASS na nowym HEAD i niezależnego review |

**READY FOR MERGE: 0.** Żadnego PR nie scalono. Issues #9/#53 nadal wymagają ręcznego testu GUI.
