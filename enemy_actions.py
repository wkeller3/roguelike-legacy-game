# enemy_actions.py
"""What each enemy action does in combat. Which enemy uses what is in enemies.json."""
import random
from factories import TUNING

# What the player sees as the enemy's next move
LABELS = {
    "normal": "Attack",
    "wind_up": "Winding up",
    "vicious_bite": "VICIOUS BITE",
    "pickpocket": "Pick pocket",
    "guard": "Guard",
    "regrow": "Regrow",
    "guilt_trip": "Guilt trip",
    "reeling": "Reeling",
}


def describe(enemy, hit_chance):
    """Says plainly what the enemy's next move will do, and its answer."""
    rules = TUNING["enemy_actions"]
    regrown = int(enemy.max_health * rules["regrow_share"])
    return {
        "normal": f"{enemy.next_damage} damage, {hit_chance}% to hit.",
        "wind_up": "Prepares a huge bite for the turn after. "
        "Power Attack interrupts it.",
        "vicious_bite": f"{enemy.next_damage} damage, {hit_chance}% to hit. "
        "Defend to counter it.",
        "pickpocket": f"Steals up to {rules['pickpocket_gold'][1]} gold. "
        "Defend to counter it.",
        "guard": "Next turn, only a Power Attack will get through.",
        "regrow": f"Heals {regrown} health. Power Attack interrupts it.",
        "guilt_trip": f"Drains {rules['guilt_trip_stamina']} stamina. "
        "Defend to counter it.",
        "reeling": "Interrupted! It does nothing this turn.",
    }[enemy.next_action]


def _wind_up(combat, enemy, rules):
    return f"The {enemy.name} growls, preparing a vicious bite!"


def _guard(combat, enemy, rules):
    enemy.is_guarding = True
    return f"The {enemy.name} guards. Only a Power Attack gets through."


def _regrow(combat, enemy, rules):
    amount = int(enemy.max_health * rules["regrow_share"])
    enemy.health = min(enemy.max_health, enemy.health + amount)
    return f"The {enemy.name} regrows. It smells pleased."


def _pickpocket(combat, enemy, rules):
    if combat.player.is_defending:
        return f"You slap the {enemy.name}'s hand away."
    amount = min(combat.player.gold, random.randint(*rules["pickpocket_gold"]))
    if amount == 0:
        return f"The {enemy.name} finds only lint, and pities you."
    combat.player.gold -= amount
    enemy.stolen_gold += amount
    return f"The {enemy.name} steals {amount} gold! Kill it to get it back."


def _guilt_trip(combat, enemy, rules):
    if combat.player.is_defending:
        return "You pretend not to hear."
    combat.stamina = max(0, combat.stamina - rules["guilt_trip_stamina"])
    return "'You never visit my grave.' You lose stamina."


def _reeling(combat, enemy, rules):
    return f"The {enemy.name} reels, and does nothing."


_ACTIONS = {
    "reeling": _reeling,
    "wind_up": _wind_up,
    "guard": _guard,
    "regrow": _regrow,
    "pickpocket": _pickpocket,
    "guilt_trip": _guilt_trip,
}


def perform_special(action, combat):
    """Carries out a special action. Returns its message, or None for attacks."""
    if action not in _ACTIONS:
        return None
    return _ACTIONS[action](combat, combat.active_enemy, TUNING["enemy_actions"])
