# hero.py

import pygame
import constants as C
from entity import BaseEntity
from factories import ITEM_TEMPLATES, GENE_TEMPLATES, TUNING
from gene import breed_genomes, genome_from_dict, genome_to_dict


# Make the Hero class a Pygame Sprite for 2D game object functionality.
class Hero(BaseEntity):
    """
    Represents the hero, now as a movable sprite.
    Inherits from BaseEntity.
    """

    def __init__(self, first_name, family_name, pos_x, pos_y):
        # Use the full name for the base entity
        super().__init__(name=f"{first_name} {family_name}", pos_x=pos_x, pos_y=pos_y)

        # --- Visual Representation (The Sprite's "image" and "rect") ---
        # Instead of loading an image file, we create a simple square surface.
        self.image = pygame.Surface((32, 32))  # A 32x32 pixel square
        self.image.fill(C.BLUE)  # Hero is blue

        # --- To use a real image file later ---
        # 1. Make sure your image (e.g., 'hero.png') is in the same folder.
        # 2. Comment out the two lines above.
        # 3. Uncomment the line below.
        # self.image = pygame.image.load('hero.png').convert_alpha()

        # A "rect" is a rectangle that represents the sprite's position and size.
        # It's essential for movement, drawing, and collision detection.
        self.rect = self.image.get_rect()
        self.rect.center = (pos_x, pos_y)  # Set the starting position

        # --- Game Data (Same as before) ---
        self.first_name = first_name
        self.family_name = family_name
        self.spouse = None

        # --- Start with base stats instead of randomizing ---
        # We will set these manually after creation
        self.health = C.PLAYER_STARTING_HEALTH
        self.max_health = C.PLAYER_STARTING_HEALTH
        self.gold = 0
        self.inventory = []
        # possible_traits = ["Brave", "Cautious", "Avaricious", "Kind", "Clever"]
        self.experience = 0
        self.children = []  # Heroes in waiting
        self.expeditions = 0

    def derive_max_health(self):
        """Max health from Strength and traits."""
        rules = TUNING["hero"]
        health = rules["base_health"] + (
            self.get_stat("strength") * rules["health_per_strength"]
        )
        return int(health * (1 + self.trait_effect("max_health_modifier")))

    def restore(self):
        """Recalculates max health and heals fully."""
        self.max_health = self.derive_max_health()
        self.health = self.max_health

    def equip(self, item_index):
        """Equips a weapon from the inventory, putting the old one in the bag."""
        new_weapon = self.inventory.pop(item_index)
        if self.equipped_weapon:
            self.inventory.append(self.equipped_weapon)
        self.equipped_weapon = new_weapon

    @property
    def max_stamina(self):
        steps = TUNING["combat"]["stamina_intelligence_steps"]
        bonus = sum(self.get_stat("intelligence") >= step for step in steps)
        return TUNING["combat"]["base_stamina"] + bonus

    @property
    def power_attack_cost(self):
        return TUNING["combat"]["power_attack_cost"] + self.trait_effect("power_cost")

    @classmethod
    def from_parents(cls, parent_a, parent_b, first_name, family_name):
        """Creates a child Hero. Parents need a .genome of gene_id -> Gene."""
        child = cls(
            first_name, family_name, C.INTERNAL_WIDTH / 2, C.INTERNAL_HEIGHT / 2
        )
        child.genome = breed_genomes(
            parent_a.genome, parent_b.genome, GENE_TEMPLATES, **TUNING["genetics"]
        )
        child.equipped_weapon = ITEM_TEMPLATES[TUNING["hero"]["heir_weapon"]]
        child.restore()
        return child

    def to_dict(self, current_room_coords=None):
        """Converts the hero's state to a dictionary for saving."""
        weapon_id = next(
            (
                w_id
                for w_id, w_obj in ITEM_TEMPLATES.items()
                if w_obj.name == self.equipped_weapon.name
            ),
            None,
        )
        return {
            "first_name": self.first_name,
            "family_name": self.family_name,
            "health": self.health,
            "max_health": self.max_health,
            "gold": self.gold,
            "experience": self.experience,
            "inventory": [item.item_id for item in self.inventory],
            "genome": genome_to_dict(self.genome),
            "equipped_weapon_id": weapon_id,
            "position": {
                "pos_in_room": self.rect.center,
                "room_coords": current_room_coords,
            },
            "spouse": self.spouse,
            "children": [child.to_dict() for child in self.children],
            "expeditions": self.expeditions,
        }

    @classmethod
    def from_dict(cls, data):
        """Creates a Hero instance from a dictionary of saved data."""
        player = cls(
            first_name=data["first_name"],
            family_name=data["family_name"],
            pos_x=data["position"]["pos_in_room"][0],
            pos_y=data["position"]["pos_in_room"][1],
        )
        player.health = data["health"]
        # Saves from before max_health was stored fall back to a sensible value
        player.max_health = data.get(
            "max_health", max(C.PLAYER_STARTING_HEALTH, player.health)
        )
        player.gold = data["gold"]
        player.experience = data["experience"]
        # --- Recreate the inventory from saved IDs ---
        player.inventory = []
        if "inventory" in data:
            for item_id in data["inventory"]:
                player.inventory.append(ITEM_TEMPLATES[item_id])
        player.genome = genome_from_dict(data.get("genome", {}), GENE_TEMPLATES)
        if data["equipped_weapon_id"]:
            player.equipped_weapon = ITEM_TEMPLATES[data["equipped_weapon_id"]]
        player.spouse = data.get("spouse", None)
        player.children = [cls.from_dict(c) for c in data.get("children", [])]
        player.expeditions = data.get("expeditions", 0)
        return player
