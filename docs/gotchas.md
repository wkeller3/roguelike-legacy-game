# Gotchas
<!-- One line per lesson. Add when Claude or you hit something non-obvious. -->

## pygame prototype: known bugs (remove each line when fixed)
- Power Attack always beats Attack on average (about 10.3 vs 9.2 damage for a starting hero), so there is no real choice.
- `breed_genomes` averages parents with a 5% mutation of 1. Three siblings had identical stats in 54% of simulated families.
- `GameOverState` with a spouse creates one "Jr." and leaves on the next frame, so there is no death screen and no heir choice. Gold is lost and the heir equips fists.

## Lessons
- `get_stat` hides typos by returning 0. In Godot, fail loudly on an unknown stat id.
- States are rebuilt on every `flip_state`. Anything random created in a state's `__init__` re-rolls each visit, so keep it in `GameContext`.
