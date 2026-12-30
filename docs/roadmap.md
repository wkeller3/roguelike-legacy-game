# Roadmap

Work top to bottom. Do not start a phase until the gate before it passes.

## Phase 1: Make the genetics real (pygame)
Finished. Regression tests are in `tests/test_phase1.py`.
- [x] Use lowercase stat ids in `combat.py` so Strength and Dexterity work
- [x] Remove the debug keys from `BaseState.handle_events` (they also crash character creation)
- [x] Give the player a turn between an enemy's wind-up and its bite (`CombatState.update`)
- [x] Show the enemy's next action on the combat screen
- [x] Store NPCs in `GameContext` so spouses keep their genes and relationship between town visits
- [x] Save `max_health`, `family_tree` and NPC state; fix loading when there is no save file
- [x] Cut the dungeon to 6-8 rooms

**Done when:** a 20 Strength hero clearly wins more fights than a 1 Strength hero, and you can type a capital letter in your name.

## Phase 2: Test the fun (still pygame, still ugly)
- [x] Replace averaging with two-allele inheritance in `gene.py`
- [x] Child born on each safe return
- [x] Death screen, then an heir-choice screen showing stats, alleles and traits side by side
- [x] Three suitors with visible genes
- [x] Five of the six traits from `design.md`, with their costs (Curse-touched waits for blood doors)
- [x] Stamina and fleeing
- [x] One Warden and one Seal as a stand-in ending
- [x] A trick for every enemy, and a weapon for every stat, so an heir's genes change how they fight
- [x] First playtest fixes (William): show what every move does, counters that pay off, potions and weapon swaps in fights, 3 Seals instead of 1

- [x] Second playtest fixes (William): fight the whole room at once, trait moves, event rooms, gift menu, corner minimap

Content is now frozen until the gate passes, except for fixes to problems found in playtests.

First playtest: combat was unclear and not much fun, and the game was won easily in generation 2.

Second playtest: too quick, with too much running around and button mashing.

Balance check with simulated players, 200 sagas each: a patient one that uses counters won about 28%, mostly in generations 4-7; one that rushes every boss won 7%.

Chance of clearing four ordinary rooms, then the same plus the boss (60 tries each, so roughly +/-12 points):

| Depth | Only Attack | Power Attack when possible | Uses counters |
|---|---|---|---|
| 1 | 73%, 0% | 80%, 0% | 88%, 58% |
| 2 | 85%, 0% | 98%, 2% | 100%, 45% |
| 3 | 43%, 0% | 58%, 0% | 62%, 13% |

Mashing still gets through most ordinary rooms at depths 1 and 2. Watch for this in playtests.

**Gate:** watch 5 people play without helping them. Move on if at least 3:
- hesitate or talk aloud at the heir screen,
- can say why they picked that heir, and
- start another generation without being asked.

If not, change the heir decision and test again. Do not add content, art or features to fix it.

## Phase 3: Move to Godot
Order and file mapping are in `architecture.md`.
- [ ] Create the project in `godot/`; copy the JSON into `godot/data/`
- [ ] Port rules first (genes, combat, dungeon layout), with tests
- [ ] Port screens: combat, heir choice, town, dungeon, menus
- [ ] Saves with a version number
- [ ] Controller input and window scaling from the start

**Gate:** a full saga is playable in Godot with everything Phase 2 had. Then archive the pygame code.

## Phase 4: One polished slice
- [ ] Choose an art style and replace all temporary art (see Release)
- [ ] Depth 1 finished: enemies, Warden, camp, blood door, sound, hit feedback
- [ ] The full ending: the Curse fight with ancestors, and the family chronicle

**Gate:** strangers finish the slice and ask for more. Screenshots make sense without explanation.

## Phase 5: Steam page and demo
- [ ] Settle the name, capsule art, trailer (lead with the heir choice and the ancestor boss)
- [ ] Publish the store page early to collect wishlists
- [ ] Release the slice as a demo

## Phase 6: Content and release
- [ ] Depths 2-5, about 20 traits, curse marks, heavier-curse replays
- [ ] Balance using simulated sagas as well as playtests
- [ ] Achievements and cloud saves
- [ ] Launch

## Release notes to self
- **Art must be replaced.** The current sprites come from 2-Minute Tabletop, whose site describes them as CC BY-NC 4.0 (non-commercial). Do not sell a build containing them.
- Steam charges $100 per game, returned after $1,000 in adjusted gross revenue. There is a 30-day wait between paying and being able to release.
- Check Steamworks for current store-page and AI-content disclosure rules before Phase 5.
