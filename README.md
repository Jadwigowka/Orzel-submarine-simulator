# Orzeł – The Submarine Simulator

A Python/Arcade submarine simulator focused on Polish submarines and their crews.

## Current prototype

The game contains an experimental 3D exterior renderer and an early 3D interior prototype. The interior has two camera modes built from the same compartment layout:

- First-person mode: walk through the submarine and inspect stations.
- Cutaway mode: inspect the open hull and operate selected stations.

The interior is procedural and currently represents a generic early prototype. It is not yet a historically exact reconstruction of every Polish submarine. Compartment dimensions, equipment placement and ship-specific layouts still need research and validation.

## Exterior navigation and movement

| Key / input | Action |
|---|---|
| `G` | Start / stop engines |
| `V` | Switch diesel / electric propulsion mode |
| `H` | Toggle passive sonar |
| `J` | Send active sonar ping (reveals your position) |
| `T` | Select the next detected target |
| `Space` | Fire a torpedo at the selected target |
| `1`–`4` | Set engine telegraph / speed level; the boat keeps moving ahead at this setting |
| `W` / `S` or up / down | Ahead (engages speed 1 from stop) / astern while held |
| `A` / `D` or left / right | Turn port / starboard |
| `0` | Stop |
| `Q` / `E` | Decrease / increase ballast setting; depth changes gradually |
| `M` | Open / close tactical map |
| Map left-click | Place waypoint |
| `P` | Engage / disengage autopilot |

The 3D submarine now follows the campaign's map position and turns its bow toward the movement direction. Fixed navigation buoys and a surface wake provide visible motion references. The engine state must be `PRACUJĄ` before selecting a speed level. Pressing `G` starts the engines and engages the first ahead setting; pressing it again stops the engines.

## Submarine resources and condition

The first resource-simulation layer is integrated into the mission loop. Ballast input changes the tank setting, and depth responds gradually instead of jumping instantly:

- Fuel is consumed by diesel propulsion while surfaced.
- Batteries are consumed by electric propulsion and whenever the boat moves submerged; surfaced diesel operation charges them slowly.
- Oxygen decreases over mission time. At zero oxygen, crew morale begins to fall.
- Hull integrity and flooding are tracked independently. Flooding slowly decreases while pumps have power, but can increase depth.
- `Q` reduces ballast and `E` increases it. Emptying ballast causes gradual surfacing; filling it causes gradual diving.
- Fuel, battery, oxygen, hull integrity, flooding, morale, ballast setting and propulsion mode are saved with the campaign.
- Press `V` to select diesel or electric propulsion. This is a prototype-level resource model, not yet a historically calibrated engine-room simulation.

The mission HUD displays fuel, battery, oxygen, morale, hull condition, flooding and propulsion mode. Damage can currently be applied by the simulation API; combat sources, compartment-level leaks, repair teams and detailed ballast tanks remain future integration work.

## Sonar and contact tracking

The prototype now simulates four moving surface contacts: merchant ships and escorts. Their positions, courses and speeds advance with mission time.

- Press `H` to toggle passive sonar. It detects nearby contacts according to their acoustic signature and your own machinery/speed noise.
- Press `J` to send an active sonar ping. It can reveal contacts at longer range, but also makes your submarine detectable for a short period.
- Detected contacts appear on the tactical map. Merchant contacts are green; escorts are red. Their heading vectors are shown.
- Contact confidence builds while a target is detected and decays when contact is lost.
- Sonar mode and contact tracks are stored in the campaign save.

This is a gameplay prototype, not a historically calibrated acoustic propagation model. It does not yet include bearing-only tracking, hydrophone operator stations, sea-state effects, thermal layers or enemy AI reactions to a ping.

## Torpedo attack prototype

Detected sonar contacts can be selected and attacked:

- Press `T` to cycle through currently detected, unsunk contacts.
- Press `Space` to launch a torpedo at the selected target.
- The firing check uses target range, relative bearing and the selected boat's forward/rear launcher availability.
- The torpedo gyro is set to the target's current bearing inside the selected launcher sector. It then runs straight at 40 knots and does not home onto the target. A hit is registered when it passes within 0.35 nautical miles of the moving contact.
- Ammunition is deducted at launch. Active torpedoes and the selected target are saved with the campaign.
- The tactical map shows the selected target with a gold ring and torpedoes as yellow markers.

This is an initial combat loop. It does not yet model torpedo gyroscope settings, depth settings, magnetic/contact fuzes, dud probability, countermeasures, target damage gradations or enemy evasive maneuvers. A straight-running torpedo can miss if the target changes course.

## Tactical navigation map

Press `M` to open the full-screen chart. Left-click inside the chart to place or replace the active waypoint. Press `P` to engage/disengage the autopilot; engines must be running. The autopilot turns toward the waypoint, advances at the current telegraph setting and stops on arrival. If speed is zero, set a low ahead setting before engaging the autopilot. The waypoint and autopilot state are included in campaign saves.

The current chart is a local coordinate plotting surface, not a historically georeferenced North Sea map. Its grid is measured in nautical miles. The map uses the prototype's internal world axes.

## Exterior camera controls

| Key / input | Action |
|---|---|
| Left mouse drag | Orbit the exterior camera |
| Mouse wheel | Zoom in / out |
| `R` | Reset the active camera |

If a 3D draw call fails, the game logs the error and returns to the 2.5D compatibility view instead of leaving the frame blank.

## Interior controls

| Key / input | Action |
|---|---|
| `I` | Enter or leave the interior |
| `TAB` | Switch first-person / cutaway |
| `WASD` / arrows | Walk in first-person mode |
| Left mouse drag | Look around / rotate cutaway |
| Mouse wheel | Zoom in cutaway |
| `F` | Interact with a nearby station |
| `R` | Reset the active interior camera |
| Cutaway `1`–`5` | Select navigation, periscope, engines, radio or torpedo station |

The engine room must be started before external throttle keys `1`–`4` can increase speed. Use `F` near the engine station in first-person mode, or select station 3 in cutaway mode and press `F`. The periscope can be raised or lowered at its station, or by selecting station 2 in cutaway mode.

## Historical commanders

The commander selector offers a preliminary list of documented commanders for selected boats. Commanders served during different periods, so the list is not a substitute for selecting a historically appropriate campaign date. ORP Ryś currently has no verified commander list in the selector; a custom name can be entered.

## Code architecture

The project is being separated into independently testable layers:

- `game_core.py`: campaign state, ship specifications, engine state and navigation simulation. It has no Arcade or OpenGL dependency.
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

Press `F5` during a mission to save; `LOAD GAME` in the main menu loads the autosave from `saves/autosave.json`. Saves are versioned and validated before being loaded.

The 3D renderers require a compatible OpenGL driver. Runtime testing on the target computer is still necessary.
