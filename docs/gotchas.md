# Gotchas
<!-- One line per lesson. Add when Claude or you hit something non-obvious. -->

## Lessons
- `get_stat` hides typos by returning 0. In Godot, fail loudly on an unknown stat id.
- States are rebuilt on every `flip_state`. Anything random created in a state's `__init__` re-rolls each visit, so keep it in `GameContext`.
- pygame turns the stop signal from `timeout` into a QUIT event, so a script that ignores events never stops. Use `timeout -k 2 60` and a time limit inside the script.
- `legacy_states.py`, `combat_state.py` and `choice_states.py` add their screens to `STATE_MAP` when imported, because `states.py` importing them would be circular. `main.py` must keep those imports.
- Simulations must set `game_map.current_room_coords` before each fight. Combat takes its enemies from the current room, so otherwise they are fought one at a time and everything looks too easy.
