# item.py


class Item:
    """A base class for all items."""

    def __init__(self, item_id, name, value):
        self.item_id = item_id
        self.name = name
        self.value = value


class Weapon(Item):
    """A subclass of Item for equippable weapons."""

    def __init__(
        self,
        item_id,
        name,
        value,
        base_damage,
        crit_chance,
        crit_multiplier,
        scales_with="strength",
        power_multiplier=1.5,
    ):
        super().__init__(item_id, name, value)
        self.base_damage = base_damage
        self.crit_chance = crit_chance
        self.crit_multiplier = crit_multiplier
        self.scales_with = scales_with  # The stat that adds damage
        self.power_multiplier = power_multiplier


class Consumable(Item):
    """A subclass of Item for usable items like potions."""

    def __init__(self, item_id, name, value, effect):
        super().__init__(item_id, name, value)
        self.effect = effect

    def healing_for(self, target, heal_per_intelligence=0):
        """How much health this restores, before the cap at full health."""
        bonus = target.get_stat("intelligence") * heal_per_intelligence
        return self.effect.get("heal_amount", 0) + bonus

    def use(self, target, heal_per_intelligence=0):
        """Applies the item's effect to a target."""
        if self.effect.get("heal_amount"):
            if target.trait_effect("potions_useless"):
                return False
            amount = self.healing_for(target, heal_per_intelligence)
            target.health = min(target.max_health, target.health + amount)
            return True  # Indicates the item was successfully used
        return False
