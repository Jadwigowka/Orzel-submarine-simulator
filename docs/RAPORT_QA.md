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
