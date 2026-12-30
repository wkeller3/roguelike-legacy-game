# events.py
"""Rules for event rooms. No drawing here. The events themselves are in events.json."""
import json
import random
from factories import ITEM_TEMPLATES, TUNING
from gene import MAX_ALLELE, MIN_ALLELE, clamp

with open("events.json", "r") as f:
    EVENTS = json.load(f)


def success_chance(player, choice):
    """Percent chance of a choice working out. Choices without a stat always do."""
    if "stat" not in choice:
        return 100
    rules = TUNING["events"]
    chance = rules["base_chance"] + (
        player.get_stat(choice["stat"]) * rules["chance_per_stat"]
    )
    return clamp(chance, rules["min_chance"], rules["max_chance"])


def can_choose(player, choice):
    return player.gold >= choice.get("cost", 0)


def mutate(player, stat, amount):
    """Improves the weaker allele, so children born later may inherit it."""
    gene = player.genome[stat]
    weak, strong = sorted(gene.alleles)
    gene.alleles = (clamp(weak + amount, MIN_ALLELE, MAX_ALLELE), strong)
    gained = player.derive_max_health() - player.max_health
    if gained > 0:
        player.max_health += gained
        player.health += gained


def change_health(player, share):
    """Changes health by a share of the maximum. Events never kill."""
    amount = int(player.max_health * share)
    before = player.health
    player.health = clamp(player.health + amount, 1, player.max_health)
    return player.health - before


def resolve(player, choice):
    """Applies a choice. Returns (story text, list of plain-words results)."""
    player.gold -= choice.get("cost", 0)
    results = []
    if "cost_health" in choice:
        results.append(f"{change_health(player, -choice['cost_health'])} health")

    worked = random.randint(1, 100) <= success_chance(player, choice)
    outcome = choice["success"] if worked else choice["failure"]
    if "mutate" in outcome:
        stat, amount = outcome["mutate"]["stat"], outcome["mutate"]["amount"]
        before = player.get_stat(stat)
        mutate(player, stat, amount)
        gained = player.get_stat(stat) - before
        results.append(f"+{gained} {stat.capitalize()}, and it can be inherited")
    if "health" in outcome:
        change = change_health(player, outcome["health"])
        results.append(f"{change:+} health")
    if "gold" in outcome:
        change = max(outcome["gold"], -player.gold)
        player.gold += change
        results.append(f"{change:+} gold")
    if "item" in outcome:
        item = ITEM_TEMPLATES[outcome["item"]]
        player.inventory.append(item)
        results.append(f"You get: {item.name}")
    return outcome["text"], results
