# Raport QA — 27.12.2026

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
