# Untitled Legacy Roguelike

A turn-based roguelike where a cursed family has seven generations to break its curse, and every death means choosing which child carries on. PC, aimed at Steam. The tone is darkly funny.

## Current phase
Phase 2 of `docs/roadmap.md`: the prototype is built and needs playtesting against the gate. **Do not start the Godot port until the Phase 2 gate passes.** Update this section when the phase changes.

## Stack
- Prototype: Python 3.13 + pygame 2.6, in the repo root
  - Run from the repo root: `venv/bin/python main.py`
  - Format: `venv/bin/black .`
  - Test: `venv/bin/python -m unittest` (tests live in `tests/`)
- Target: Godot 4.7 / GDScript, in `godot/` (not created yet)
  - Run: `/Applications/Godot.app/Contents/MacOS/Godot --path godot`

## Conventions
- One script per scene/entity; keep files under ~300 lines when possible. `states.py` and `ui_elements.py` are already over; don't split them unless asked.
- Rules (genes, combat, dungeon layout) take data and return data. No drawing, input or sprites in them.
- Gameplay tuning values live in data files, never hardcoded in logic: `tuning.json` in the root now, `godot/data/` later.
- Gene and stat ids are lowercase (`"strength"`, not `"Strength"`).
- State that must survive a screen change goes in `GameContext`, and into the save file.
- Prefer small, playable increments: each change should leave the game runnable.

## Checking your work
- For a rules change, run a quick simulation or test and report the numbers.
- For a screen change, start the game. If you can't check it visually, say so.
- Running the game writes `settings.json` and `savegame.json`. Don't overwrite the user's save; test in a copy.

## Don't
- Don't read or modify `assets/` binaries; ask if an asset change is needed.
- Don't add dependencies/plugins without asking.
- Don't refactor beyond the task.
- Don't build anything listed under "Out of Scope" in `docs/design.md`.
- Don't settle an item under "Open decisions" yourself; ask.

## Docs (read only when relevant)
- `docs/design.md` - mechanics and pillars; read before adding or changing mechanics
- `docs/roadmap.md` - phases and gates; read when choosing what to do next
- `docs/architecture.md` - code map and port plan; read before structural work
- `docs/gotchas.md` - known bugs and quirks; read before touching combat, saves or inheritance

## Docs upkeep
- When a mechanic's status or rules change, update that entry in `docs/design.md`. Edit only that section.
- When a roadmap item is finished and checked, tick it.
- When you fix a bug listed in `docs/gotchas.md`, remove its line.
- When a fix required non-obvious engine knowledge, append one line to `docs/gotchas.md`.
