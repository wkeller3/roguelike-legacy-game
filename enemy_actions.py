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
}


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


_ACTIONS = {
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
