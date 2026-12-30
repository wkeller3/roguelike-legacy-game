# Gotchas
<!-- One line per lesson. Add when Claude or you hit something non-obvious. -->

## Lessons
- `get_stat` hides typos by returning 0. In Godot, fail loudly on an unknown stat id.
- States are rebuilt on every `flip_state`. Anything random created in a state's `__init__` re-rolls each visit, so keep it in `GameContext`.
- pygame turns the stop signal from `timeout` into a QUIT event, so a script that ignores events never stops. Use `timeout -k 2 60` and a time limit inside the script.
- `legacy_states.py` adds its screens to `STATE_MAP` when imported, because `states.py` importing it would be circular. `main.py` must keep that import.
