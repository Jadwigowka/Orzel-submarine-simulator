# Orzeł – The Submarine Simulator

A Python/Arcade submarine simulator focused on Polish submarines and their crews.

## Demo mission

Leave port, sink both merchant ships and return to within 0.5 nautical miles of the port on the surface. The boat is lost when hull integrity reaches 0% or flooding reaches 100%.

- **Escorts** spot a surfaced boat from about 5 nm, and a submerged one only at short range; running slow and below 60 m makes you harder to hear. An active ping reveals you from about 10 nm. Escorts use guns against a surfaced boat and depth charges against a submerged one, then search your last known position. Difficulty changes their range and damage.
- **Merchants** run away when they see you on the surface.
- **Port** is a safe zone (1.5 nm). Stop on the surface within 0.5 nm, stop the engines and press `B` to open the naval-base menu. Repairs, supplies and torpedoes cost money; sinking ships earns it.
- Press `X` to cycle time acceleration through x1, x5, x20, x60, x120, x240 and x360. It returns to x1 when you are detected or attacked.

## Current prototype

The game contains an experimental 3D exterior renderer and an early 3D interior prototype. The interior has first-person movement and a separate walkable surface-deck mode built from procedural geometry:

- First-person mode: walk through the submarine and inspect stations.
- Cutaway mode: inspect the open hull and operate selected stations.

The interior is procedural and currently represents a generic early prototype. It is not yet a historically exact reconstruction of every Polish submarine. Compartment dimensions, equipment placement and ship-specific layouts still need research and validation.

## Exterior navigation and movement

| Key / input | Action |
|---|---|
| `G` | Start / stop engines |
| `V` | Switch diesel / electric propulsion mode |
| `W` / `S` | Increase / decrease the engine telegraph by one step |
| `1`–`4` / `0` | Set telegraph level / stop |
| `Z` | Toggle reverse gear; set the telegraph again after switching |
| `A` / `D` or left / right | Turn port / starboard |
| `Q` / `E` | Change the ballast setting (target depth in 1 m steps) |
| `H` | Toggle passive sonar |
| `J` | Send active sonar ping (reveals your position) |
| `T` | Select the next detected, unsunk target |
| `U` | Arm / secure the torpedo tubes |
| `Space` | Fire: use the intercept solution for a selected detected target; otherwise fire straight along the active tube |
| `C` | Fire the deck gun when surfaced and aligned with a detected target |
| `M` | Open / close the tactical map |
| Map left-click | Place a waypoint |
| `P` | Engage / disengage autopilot |
| `X` | Cycle time acceleration x1 / x5 / x20 / x60 / x120 / x240 / x360 |
| `F6` / `F7` | Skip 1 / 6 hours when stopped and no immediate threat or torpedo is active |
| `B` | Open naval-base management when safely docked |
| `L` | Open the campaign journal |
| `I` / `K` | Enter the interior / enter the kiosk from outside |
| `R` | Reset the active camera |
| `F1` / `F5` / `Esc` | Help / save / pause menu |

The 3D submarine now follows the campaign's map position and turns its bow toward the movement direction. Fixed navigation buoys and a surface wake provide visible motion references. The engine state must be `PRACUJĄ` before selecting a speed level. Pressing `G` starts the engines and engages the first ahead setting; pressing it again stops the engines.

## Submarine resources and condition

The first resource-simulation layer is integrated into the mission loop. Ballast input changes the tank setting, and depth responds gradually instead of jumping instantly:

- Fuel is consumed by diesel propulsion while surfaced.
- Batteries are consumed by electric propulsion and whenever the boat moves submerged; surfaced diesel operation charges them slowly.
- Oxygen decreases while submerged and recovers on the surface. At zero oxygen, crew morale begins to fall.
- Hull integrity and flooding are tracked independently. Pumps slowly reduce flooding; flooding above 50% pulls the boat down. Below 100 m the hull takes damage.
- `Q` lowers and `E` raises the shared ballast target. The bow and stern tanks fill or drain gradually; their average actual level controls depth, while their difference produces a simplified trim. The navigation compartment has a clickable ballast station with separate bow/stern controls and live trim telemetry.
- At the ballast station, `R` starts a faster dive from the surface, `B` starts an emergency compressed-air blow while submerged, and `H` stops the current operation. Emergency blowing drains both tanks quickly and consumes the compressed-air reserve; the reserve recharges slowly at a port with the engines running.
- Normal ballast controls and quick diving depend on hydraulic condition and electrical supply. At the surface, running diesel engines can power the hydraulic system; submerged operation requires battery power. The new `Hydraulika` maintenance item wears slightly during normal operation, can be damaged by hits to the navigation compartment and can be repaired with the ship's repair system. A hydraulic or power failure blocks normal ballast commands, while emergency compressed-air blow remains available.
- These rates, wear values and resource costs are gameplay abstractions, not verified historical specifications for ORP Orzeł.
- Fuel, battery, oxygen, hull integrity, flooding, morale, ballast settings, compressed air and propulsion mode are saved with the campaign.
- Press `V` to select diesel or electric propulsion. This is a prototype-level resource model, not yet a historically calibrated engine-room simulation.

The mission HUD displays fuel, battery, oxygen, morale, hull condition, flooding and propulsion mode. Compartment-level leaks, repair teams and detailed ballast tanks remain future integration work.

## Sonar and contact tracking

The prototype now simulates four moving surface contacts: merchant ships and escorts. Their positions, courses and speeds advance with mission time.

- Press `H` to toggle passive sonar. It detects nearby contacts according to their acoustic signature and your own machinery/speed noise.
- Press `J` to send an active sonar ping. It can reveal contacts at longer range, but also makes your submarine detectable for a short period.
- Detected contacts appear on the tactical map. Merchant contacts are green; escorts are red. Their heading vectors are shown.
- Contact confidence builds while a target is detected and decays when contact is lost.
- Sonar mode and contact tracks are stored in the campaign save.

This is a gameplay prototype, not a historically calibrated acoustic propagation model. It does not yet include bearing-only tracking, hydrophone operator stations, sea-state effects, or thermal layers.

## Torpedo attack prototype

Detected sonar contacts can be selected and attacked, but a sonar lock is not required for every shot:

- Press `T` to cycle through currently detected, unsunk contacts.
- Press `U` to arm the torpedo tubes; press it again to secure them.
- With a detected target selected, `Space` launches a torpedo using the intercept solution for that target.
- With no valid target selected, `Space` launches a straight-running torpedo: from the forward station it follows the submarine's heading; from the aft station it follows the opposite course. The shot does not need sonar detection or a target lock.
- The firing check uses the selected boat's forward/rear launcher availability. A boat without aft tubes cannot fire astern.
- Torpedoes run straight at 40 knots for up to 13.3 nm and do not home. They can hit any vessel on their path, not only the selected contact. A target that changes course can be missed.
- Ammunition is deducted at launch. Active torpedoes and the selected target are saved with the campaign.
- The tactical map shows the selected target with a gold ring and torpedoes as yellow markers.

This is an initial combat loop. It does not yet model depth settings, magnetic/contact fuzes, dud probability, countermeasures, or target damage gradations.

## Tactical navigation map

Press `M` to open the full-screen chart. Left-click inside the chart to place or replace the active waypoint. Press `P` to engage/disengage the autopilot; engines must be running. The autopilot turns toward the waypoint, advances at the current telegraph setting and stops on arrival. If speed is zero, set a low ahead setting before engaging the autopilot. The waypoint and autopilot state are included in campaign saves.

The current chart is a local coordinate plotting surface, not a historically georeferenced North Sea map. Its grid is measured in nautical miles. The map uses the prototype's internal world axes.

## Exterior camera controls

| Key / input | Action |
|---|---|
| Mouse | Orbit the exterior camera |
| Mouse wheel | Zoom in / out |
| `R` | Reset the active camera |

If a 3D draw call fails, the game logs the error and returns to the 2.5D compatibility view instead of leaving the frame blank.

## Interior and deck controls

| Key / input | Action |
|---|---|
| `I` | Enter or leave the submarine interior |
| `WASD` / arrows | Walk through compartments and on the surfaced deck |
| `Shift` | Run |
| Mouse | Look around in first-person mode |
| `F` | Use a nearby hatch or station |
| `O` | Walk automatically to the hatch / deck access |
| `TAB` | Open or close the ship inventory |
| Inventory `1`–`4` | Use medkit / repair kit / equip VIS / reload VIS |
| `P` | Enter the optical periscope view when raised |
| Periscope right-click | Release / recapture the cursor; while released, click the on-screen arm and fire controls |
| `R` | Reset the active interior camera; on deck with VIS equipped, reload |
| `O` | Walk automatically to a nearby hatch or deck access |
| Deck gun | Walk to the forward deck gun, press `F` to take the station, `T` to select a detected target and `Space` to fire |
| Deck VIS | Equip it from inventory; left-click or `Space` to fire, `R` to reload |
| Deck hatch | On the surface, use `F` beside the deck hatch to return to the kiosk |

The deck hatch is unavailable while submerged. Once surfaced, the hatch animation moves the player onto a separate walkable deck scene; it does not switch to the exterior orbit camera. The deck gun can fire only at a detected surface target within its operating range.
## Historical commanders

The commander selector offers a preliminary list of documented commanders for selected boats. Commanders served during different periods, so the list is not a substitute for selecting a historically appropriate campaign date. ORP Ryś currently has no verified commander list in the selector; a custom name can be entered.

## Code architecture

The project is being separated into independently testable layers:

- `game_core.py`: campaign state, ship specifications, engine state and navigation simulation. It has no Arcade or OpenGL dependency.
- `combat_ai.py`: enemy behaviour, port service and mission objectives.
- `ship_models.py`: procedural 3D models of ships and the port.
- `historical_data.py`: commander reference data.
- `save_system.py`: versioned JSON saves with validation and atomic file replacement.
- `main.py`: Arcade window, menus, UI and input handling.
- `submarine_3d.py`: exterior 3D rendering.
- `submarine_interior.py`: interior 3D rendering.
- `tests/`: automated tests for the simulation core.

Run the logic tests without opening the game window:

```bash
python3 -m unittest discover -s tests -v
```

The automated tests cover ship configuration, launcher totals, commander compatibility, engine state, basic navigation, resource consumption, damage bounds, sonar detection, moving contacts, torpedo firing/impact and save-file validation. They do not yet test Arcade UI events, OpenGL rendering, asset loading or full mission flow.

## Development and validation

The project uses Python and Arcade. A GitHub Actions workflow compiles the Python sources with Python 3.10 on pushes and pull requests. This checks syntax only; it does not verify graphics rendering, OpenGL compatibility or gameplay behavior.

Run locally:

```bash
python3 main.py
```

Press `F5` during a mission to save; `WCZYTAJ GRĘ` (load game) in the main menu loads the autosave from `saves/autosave.json`. Saves are versioned and validated before being loaded.

The 3D renderers require a compatible OpenGL driver. Runtime testing on the target computer is still necessary.


## Campaign management and naval base

When the submarine is stopped, surfaced and within 0.5 nm of its home port, press `B` to open the naval-base management screen. The base has five sections:

- **Crew:** an initial roster of sailors and officers, recruitment, officer vacancies, promotions and dismissals. Crew members have rank, post, salary, skill, morale, fatigue and health.
- **Supplies:** food, spare parts, medical kits and torpedo replenishment.
- **Workshop:** repairs for the hull and flooding, plus fuel, batteries, oxygen and individual ship systems. System condition and specialist crew affect speed, sonar, navigation and torpedo operation.
- **Orders:** choose a convoy attack, patrol or reconnaissance contract, read its briefing and explicitly confirm departure.
- **Reports:** completed missions, rewards, crew count and hull condition.

The crew simulation consumes food over mission time, increases fatigue at sea and restores it in port. Poor provisioning and exhaustion reduce morale; medical kits treat the most injured crew member. Crew members can be assigned to different posts, promoted and dismissed. Specialist officers and ratings contribute to navigation, sonar, engine and torpedo performance. A sortie also settles a proportional crew-payroll charge.

Patrol contracts require three hours of simulated patrol time and a return to port. Reconnaissance contracts require at least two detected contacts and a return to port. The original convoy contract retains its merchant-ship objective. Successful missions add their contract reward and a report to the campaign journal.

The campaign state, crew roster, supplies, maintenance, selected contract and mission history are included in the existing JSON save. Older version-1 saves remain readable; missing campaign fields are initialized when the campaign is opened.

## Ship selection improvements

The ship selector now presents crew and officer capacity, surface and submerged speed, forward and aft launchers, magazine capacity and a short operational profile for each available boat. The figures come from the existing ship specifications in `game_core.py`; they are not intended to replace historical source verification.
