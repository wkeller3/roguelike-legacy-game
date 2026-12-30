# Architecture

## Where things stand
- **Now:** pygame prototype in the repo root. It exists to find out whether the game is fun.
- **Later:** Godot 4 project in `godot/` (not created yet). Starts at roadmap Phase 3.

## pygame prototype
| File | Job |
|---|---|
| `main.py` | Window, main loop, state stack, save/load, character creation data |
| `states.py` | One class per screen: town, overworld, exploring, shop, menus |
| `combat_state.py` | The fight against everyone in a room: player moves, turn order, loot |
| `trait_moves.py` | The once-per-fight move each trait gives |
| `events.py`, `events.json` | Event-room rules; the events themselves |
| `choice_states.py` | Pop-up lists: events and gifts |
| `legacy_states.py`, `legacy_ui.py` | Death, heir choice and saga-end screens; person cards |
| `ui_elements.py` | Drawn widgets: buttons, dialogue, character sheet, shop, menus |
| `game_context.py` | Data shared between states: player, map, NPCs, family tree. Also the rules for expeditions, births and succession |
| `gene.py` | Gene classes and `breed_genomes` |
| `combat.py` | `attack_odds` (shown to the player) and `resolve_attack` (rolls them); which moves counter what |
| `combat_ui.py` | Combat screen, including the effect of every move |
| `enemy_actions.py` | What each enemy trick does, and its label on screen |
| `entity.py`, `hero.py`, `enemy.py`, `npc.py` | Characters. `NPC` does not inherit from `BaseEntity` |
| `gamemap.py`, `room.py`, `map_view.py` | Dungeon layout, room contents, corner minimap |
| `factories.py` | Loads JSON at import; builds items, genes, enemies |
| `tuning.json`, `flavor.json` | Balance numbers; names, jokes and epitaphs |
| other `*.json` | Enemies, items, genes, NPCs, vendors |

- `flip_state` clears the stack and builds a new state. `push_state` and `pop_state` are for overlays.
- Anything that must outlive a screen belongs in `GameContext`. States are rebuilt on every flip.
- `factories.py` opens JSON by relative path, so run the game from the repo root.

## Rule that makes the port cheap
Keep rules separate from drawing. Genes, combat and dungeon layout must not import pygame, touch sprites or read input. They take data and return data, which makes them easy to test, simulate and port.

## Planned Godot layout
```
godot/
  data/      enemies.json, items.json, genes.json, traits.json, tuning.json
  rules/     genome.gd, combat.gd, dungeon.gd   (no nodes, no input)
  state/     game_state.gd (autoload), save.gd
  scenes/    town/, dungeon/, combat/, heir_choice/, chronicle/, menus/
  tests/
```

## Port map
| pygame | Godot | Effort |
|---|---|---|
| `*.json` | `data/` | Copy; mostly unchanged |
| `gene.py`, `combat.py`, `events.py`, `gamemap.py` | `rules/` | Near line-by-line translation |
| `game_context.py`, save code | `state/` | Rewrite small; add a save version |
| `*states.py`, `combat_state.py` | One scene per screen | Rebuild |
| `ui_elements.py` | Control nodes and a theme | Drop; the engine provides this |
| `main.py` loop, scaling | Project settings | Drop |

## Port notes
- Godot parses every JSON number as a float. Convert stats and ids to `int` on load.
- Use one seeded `RandomNumberGenerator` per saga so bugs and balance runs can be repeated.
- Add Steam last, using GodotSteam. Pick the build that matches the engine version.
