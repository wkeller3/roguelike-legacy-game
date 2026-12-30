# Design

Everything here is a proposal until its status says otherwise. Status: `idea` -> `prototyped` -> `done`.

**One-liner:** a turn-based roguelike where your family has seven generations to break its curse, and every death is a choice about who carries on.

**Tone:** darkly funny. The family's doom is treated as a mild inconvenience. Jokes live in epitaphs, trait text, dialogue and the chronicle, and never hide information the player needs.

## Pillars (3 max)
1. **Every death is a decision.** You pick an heir from children you know, and no child is simply the best one.
2. **Blood changes how you play.** A trait changes which actions make sense, not just a percentage.
3. **The curse ends.** A saga has a clock, a final boss, and an ending, win or lose.

A feature that serves none of these is out of scope.

## What makes this one different
- *Rogue Legacy* already does "die, pick one of three random heirs". Heirs there are dealt to you. Here you **made** them: you chose the spouse and you earned each child.
- *Mewgenics* already does deep breeding across a large roster. Here there is **one line**, one hero at a time, with a fixed end.
- The hook to protect: your own dead ancestors are the final boss.

## Core loop
- **Every 30 seconds:** read the enemy's intent, then choose an action your blood makes better or worse.
- **Every 5 minutes (one expedition):** go deeper for a Seal, or turn back alive. Coming home alive is what gives you children.
- **Every generation:** court, marry, raise children, die or retire, pick the heir.
- **Every saga (up to 7 generations):** break the Seals, then face the Curse.

## Mechanics

### Expeditions and children
- Rules:
  - Marry in town. From then on, **each time you return alive, a child is born**, up to 4.
  - A return only brings a child if you cleared at least 3 rooms. This stops door-hopping for children.
  - A hero gets at most 4 expeditions, then must retire, once there is an heir. A childless hero keeps going until they have one or die.
  - Death: choose an heir from the living children, who starts with The Good Kitchen Knife. No children means the saga ends.
  - Coming home after clearing at least 1 room heals fully and uses up an expedition.
  - Retiring: same choice, but the heir also gets the hero's gold and chosen heirloom. On death, the heir gets half the gold and no heirloom.
- Why: this ties combat to genetics. Turning back buys a wider choice of heir; pushing on buys progress.
- Tuning values: child cap, expedition cap, minimum rooms, gold kept on death.
- Status: prototyped

### Inheritance
- Rules:
  - Each stat is **two alleles, 1-10 each**. The stat is their sum (2-20).
  - A child takes one random allele from each parent. 8% of inherited alleles mutate by 1 or 2.
  - Traits also have two slots. A **dominant** trait shows with one copy; a **recessive** trait needs two, so it can skip a generation.
  - The heir and spouse screens show alleles, so a player can plan. Carried recessives appear as "carrier" once any relative has shown the trait.
- Why alleles: averaging the parents, as the first prototype did, gave siblings who were nearly the same. In a simulation of the rule above with 3 children, all-identical siblings almost never happened (0.015%), and in 83% of families no child was best or tied in every stat.
- Growth: always picking the highest total among 3 spouses and 3 children took the average stat from 6 to about 10.8 over 7 generations, flattening after generation 4. Breaking Seals should therefore unlock better suitors.
- Tuning values: allele ranges, mutation rate and size, suitor ranges per Seal.
- Status: prototyped. All carried recessives are shown for now, not just ones seen in the family

### Traits
- Rules: every trait has an upside and a cost, and changes a decision. An heir shows at most 3.
- First set, enough to test the idea:

| Trait | Type | Upside | Cost |
|---|---|---|---|
| Brave | dominant | +50% damage below 30% health | Cannot flee |
| Cautious | dominant | Defend blocks 80% instead of 50% | Power Attack costs 1 more stamina |
| Avaricious | dominant | Double gold | Cannot leave a room while enemies in it are alive |
| Bloodthirsty | recessive | Heal 20% of damage dealt | Potions do nothing |
| Second Sight | recessive | See enemy intent two turns ahead | -15% max health |
| Curse-touched | recessive | Opens blood doors | Enemies hit you for +15% |

- Each trait also gives one move, usable **once per fight**. An heir with several traits gets up to 3 moves:
  - Brave, **Reckless Charge:** a Power Attack on every enemy that cannot miss. Costs 10% of max health.
  - Cautious, **Play Dead:** every enemy loses its turn.
  - Avaricious, **Bribe:** pay one enemy to leave, with no loot. Not bosses.
  - Bloodthirsty, **Frenzy:** two Power Attacks on one enemy, for no stamina.
  - Second Sight, **Foresee:** nothing hits you this turn, and every enemy ends up off balance.
- The founder picks one trait at character creation. Recessive ones start with two copies, so they show.
- Tuning values: `trait_moves` in `tuning.json`.
- Status: prototyped, except Curse-touched (needs blood doors) and the 3-trait limit on heirs

### Combat
- Principle: **no surprises.** The screen states exactly what each move will do before you choose it. It does not say which one is best: the choice is the game.
- Rules:
  - You fight **everyone in the room at once**, usually two enemies. Each acts every turn, so you cannot answer them all.
  - Attacks hit the enemy you aim at. Defend works against all of them.
  - Turn-based. Every enemy shows its next move and its exact damage. Enemies never land critical hits.
  - 3 stamina, refills 1 per turn. Clearing a room heals 35% of max health.
  - **Attack:** free.
  - **Power Attack:** 2 stamina, 1.5x damage, 10% less likely to hit. Breaks guards. If it lands, it **interrupts** a wind-up or regrowth and the enemy loses its turn.
  - **Defend:** blocks 50% and gains 1 extra stamina. **Counters** a bite, theft or guilt trip: the enemy is off balance, so the next attack cannot miss and does 1.5x damage.
  - **Potion:** uses the turn.
  - **Swap weapon:** 1 stamina, keeps the turn. Cycles through the bag.
  - **Flee:** every enemy takes its shown move first, then they recover fully while you are gone.
- What each stat does, one job each:
  - Strength: damage and max health
  - Dexterity: hit and dodge chance
  - Intelligence: potion strength and maximum stamina (+1 at 10, +1 at 16)
  - Luck: crit chance and loot rarity
- Status: prototyped

### Enemies
- Rules: each enemy has one trick, shown a turn ahead, with a clear answer. An enemy never repeats its trick twice running. Defending also stops theft and guilt trips.

| Enemy | Trick | Best answer |
|---|---|---|
| Goblin | Picks your pocket | Defend, or kill it to get the gold back |
| Orc | Winds up a vicious bite | Power Attack the wind-up, or Defend against the bite |
| Skeleton | Guards, blocking 75% | Power Attack ignores it |
| Ambitious Mould | Regrows 20% health | Power Attack interrupts it |
| Disappointed Ancestor | Guilt trip: drains 2 stamina | Defend ("You pretend not to hear") |
| Warden | Winds up and guards | Everything above |
| The Curse | All of it, except theft | Everything above |

- Tuning values: `enemies.json` for stats and how often each trick is used; `enemy_actions` in `tuning.json` for its strength.
- Status: prototyped. The three newest enemies and the Warden are coloured squares

### Weapons
- Rules: every weapon adds half of one stat to its damage, so the best weapon depends on who inherits. A specialist should always prefer the weapon for their stat.
  - Strength: Broadsword, Crude Axe (Power Attack does double damage), The Good Kitchen Knife
  - Dexterity: Twin Daggers, Rusty Dagger
  - Intelligence: Iron Staff
  - Luck: Lucky Horseshoe
- Status: prototyped

### Courtship
- Rules:
  - 3 suitors per generation, each with visible stats, one known trait, and one thing they want (a gift, a Seal broken, a room type cleared).
  - Suitors are generated once per generation and saved. Their genes never re-roll.
- Status: prototyped, with gifts as the only kind of want. Suitors come in three tiers: the better the genes, the harder to impress

### The dungeon
- Rules:
  - Full game: 5 depths of 9-11 rooms, new layout every expedition. The prototype has 3. Each depth ends with a **Warden** guarding a Seal.
  - Broken Seals belong to the family. Later generations can start at any depth already opened.
  - Each depth has one camp (heal, or keep the food for an heirloom upgrade) and one optional **blood door**, which only a certain trait can open.
- Status: prototyped with 3 Seals. Each Seal broken moves the family to a deeper, tougher dungeon and ends the expedition

### Event rooms
- Rules:
  - 3 rooms per dungeon hold an odd little choice instead of a fight. Each option shows its cost and its chance, which depends on one stat.
  - There is always a safe option. Events can hurt but never kill.
  - Some raise a stat for good by improving the hero's weaker allele, so children born afterwards can inherit it.
  - A finished event counts as a cleared room.
- Why: a pause between fights, and another place where an heir's genes matter.
- Tuning values: `events` in `tuning.json`; the events are in `events.json`.
- Status: prototyped with 8 events

### The curse and the ending
- Rules:
  - The saga lasts 7 generations. Each new generation adds one **curse mark**, a lasting rule change such as "camps heal half".
  - Breaking the 5th Seal opens the final fight, which can be fought by that hero or a better-prepared heir.
  - **The Curse wears your dead.** The boss has one phase for each of up to 3 ancestors, using their traits and weapon. The strong ancestor who carried you now stands in your way.
  - **Win:** the line is free. Show the family chronicle: the tree, how each ancestor died, who broke which Seal.
  - **Lose:** the last heir falls, or generation 7 ends. Same chronicle, darker epilogue.
  - After a win, start a new family with a heavier curse (one more starting mark each time).
- Tuning values: number of generations, Seals, marks.
- Status: prototyped as a stand-in: 7 generations and 3 Seals, the last held by the Curse, then a short chronicle. The Curse mentions your last ancestor but does not use their traits yet. No curse marks

### Heirlooms
- Rules: one item per family. It gains a small property from each hero who carried it, named after them ("Bob's Edge: +1 crit").
- Status: idea (prototype has a 25% chance to inherit the parent's weapon)

## Out of Scope (for now)
- Walkable overworld: replace it with a menu or door from town
- Quests, forging, player housing, vendors beyond one shop
- Hero classes and a separate powers system: traits already do this job
- Experience and levels: they compete with genetics as the way to grow
- DLC, cosmetics, seasonal events, multiplayer

## Open decisions (William to settle)
- Game name. The main menu currently says "Legacy of the Cursed".

## Settled
- Death with no children ends the saga. No cousins, no second chances.
- The tone is darkly funny.
