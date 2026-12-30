# trait_moves.py
"""One special combat move per trait, usable once per fight."""
from combat import attack_odds
from factories import TUNING

MAX_TRAIT_MOVES = 3


class TraitMove:
    def __init__(self, name, describe, use, is_available=None):
        self.name = name
        self.describe = describe
        self.use = use
        self.is_available = is_available or (lambda combat: True)


def _rules():
    return TUNING["trait_moves"]


def _charge_text(combat):
    odds = attack_odds(combat.player, combat.active_enemy, "power")
    cost = int(combat.player.max_health * _rules()["charge_health"])
    return f"{odds['low']}-{odds['high']} to everyone, can't miss. Costs {cost} health"


def _charge(combat):
    cost = int(combat.player.max_health * _rules()["charge_health"])
    combat.player.health = max(1, combat.player.health - cost)
    combat.log("You charge at everything, screaming.")
    for enemy in list(combat.enemies):
        combat.strike(enemy, "power", always_hits=True)


def _play_dead(combat):
    combat.log("You play dead. It runs in the family.")
    for enemy in combat.enemies:
        enemy.interrupt()
    combat.gain_stamina(_rules()["play_dead_stamina"])


def _bribe_cost(combat):
    return _rules()["bribe_gold"] * combat.active_enemy.depth


def _bribe(combat):
    enemy = combat.active_enemy
    combat.player.gold -= _bribe_cost(combat)
    combat.log(f"The {enemy.name} counts the gold and takes the day off.")
    combat.dismiss(enemy)


def _can_bribe(combat):
    affordable = combat.player.gold >= _bribe_cost(combat)
    return affordable and not combat.active_enemy.is_boss


def _frenzy(combat):
    enemy = combat.active_enemy
    combat.log("You see red. Mostly yours, soon theirs.")
    for _ in range(_rules()["frenzy_hits"]):
        if enemy.health > 0:
            combat.strike(enemy, "power")


def _frenzy_text(combat):
    odds = attack_odds(combat.player, combat.active_enemy, "power")
    hits = _rules()["frenzy_hits"]
    return (
        f"{hits} hits of {odds['low']}-{odds['high']}, {odds['hit']}% each. No stamina"
    )


def _foresee(combat):
    combat.log("You have already seen this bit.")
    combat.foreseen = True


TRAIT_MOVES = {
    "brave": TraitMove("Reckless Charge", _charge_text, _charge),
    "cautious": TraitMove(
        "Play Dead",
        lambda c: f"Every enemy loses its turn. +{_rules()['play_dead_stamina'] + 1} stamina",
        _play_dead,
    ),
    "avaricious": TraitMove(
        "Bribe",
        lambda c: f"Pay {_bribe_cost(c)} gold: target leaves. Not bosses",
        _bribe,
        _can_bribe,
    ),
    "bloodthirsty": TraitMove("Frenzy", _frenzy_text, _frenzy),
    "second_sight": TraitMove(
        "Foresee",
        lambda c: "Nothing hits you this turn. Everyone ends up off balance",
        _foresee,
    ),
}


def moves_for(player):
    """The moves a hero's active traits give them, limited to the keys 7 to 9."""
    moves = [(t, m) for t, m in TRAIT_MOVES.items() if player.has_trait(t)]
    return moves[:MAX_TRAIT_MOVES]
