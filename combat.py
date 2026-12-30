# combat.py
"""Combat rules. No drawing or input here, so odds can be shown before acting."""
import random
from factories import TUNING

# Hit chance and damage changes for each kind of attack
HIT_MODIFIERS = {"power": -10, "vicious_bite": -5}
BITE_MULTIPLIER = 2.5

# Enemy moves with a right answer
COUNTERED_BY_DEFENDING = ("vicious_bite", "pickpocket", "guilt_trip")
INTERRUPTED_BY_POWER = ("wind_up", "regrow")


def attack_odds(attacker, defender, attack_type="normal"):
    """
    Works out an attack without rolling anything: its hit chance, damage range,
    and critical hit chance. What the player is shown and what happens both
    come from here.
    """
    rules = TUNING["combat"]
    weapon = attacker.equipped_weapon

    multiplier = 1.0
    if attack_type == "power":
        multiplier = weapon.power_multiplier
    elif attack_type == "vicious_bite":
        multiplier = BITE_MULTIPLIER
    if attacker.health < attacker.max_health * 0.3:
        multiplier *= 1 + attacker.trait_effect("low_health_damage_boost")

    hit = (
        rules["base_hit_chance"]
        + attacker.get_stat("dexterity") * rules["hit_per_dexterity"]
        - defender.get_stat("dexterity") * rules["dodge_per_dexterity"]
        + HIT_MODIFIERS.get(attack_type, 0)
    )
    crit = 0
    if attack_type == "normal":
        crit = round(weapon.crit_chance * 100) + attacker.get_stat("luck")

    # An enemy that has just been countered is wide open
    if getattr(defender, "off_balance", False):
        hit = 100
        multiplier *= rules["counter_multiplier"]

    bonus = attacker.weapon_bonus(weapon) + getattr(attacker, "damage_bonus", 0)
    low, high = (int((base + bonus) * multiplier) for base in weapon.base_damage)
    if getattr(defender, "is_guarding", False) and attack_type != "power":
        block = TUNING["enemy_actions"]["guard_block"]
        low, high = round(low * (1 - block)), round(high * (1 - block))
    return {
        "hit": max(5, min(100, hit)),
        "low": low,
        "high": high,
        "crit": max(0, min(100, crit)),
    }


def resolve_attack(
    attacker, defender, attack_type="normal", damage=None, always_hits=False
):
    """
    Rolls an attack. Enemies pass the damage they already announced, and never
    land critical hits, so what the player was shown is what they get.
    """
    odds = attack_odds(attacker, defender, attack_type)
    if not always_hits and random.randint(1, 100) > odds["hit"]:
        return {"type": "miss", "damage": 0, "message": f"{attacker.name} missed!"}

    announced = damage is not None
    if not announced:
        damage = random.randint(odds["low"], odds["high"])
    if not announced and random.randint(1, 100) <= odds["crit"]:
        damage = int(damage * attacker.equipped_weapon.crit_multiplier)
        message = f"Critical hit! {attacker.name} deals {damage} damage!"
        return {"type": "crit", "damage": damage, "message": message}
    return {
        "type": "hit",
        "damage": damage,
        "message": f"{attacker.name} deals {damage} damage.",
    }


def damage_after_defending(player, damage):
    """What a hit does to a player who is defending."""
    block = player.trait_effect("defend_block", TUNING["combat"]["defend_block"])
    return round(damage * (1 - block))
