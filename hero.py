# hero.py

import copy
import pygame
import constants as C
from entity import BaseEntity
from factories import ITEM_TEMPLATES, GENE_TEMPLATES
from gene import StatGene, TraitGene
import copy
import random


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

    @classmethod
    def from_parents(
        cls,
        parent_a,
        parent_b,
        first_name,
        family_name,
        spawn_x,
        spawn_y,
        gene_templates,
    ):
        """
        Create a new Hero representing a child of two parent Hero/NPC genomes.
        parent_* .genome are expected to be dicts of gene_id -> Gene instances.
        """
        from gene import breed_genomes

        child = cls(
            first_name=first_name, family_name=family_name, pos_x=spawn_x, pos_y=spawn_y
        )

        # Breed genome
        child.genome = breed_genomes(parent_a.genome, parent_b.genome, gene_templates)

        # Derive basic stats from genome (for compatibility with older code that uses get_stat)
        # for example set health proportional to Strength + some baseline
        str_val = (
            child.genome.get("strength").value if "strength" in child.genome else 1
        )
        child.max_health = 60 + str_val * 5
        child.health = child.max_health

        # Give basic starter inventory: optionally inherit heirloom from parents
        child.inventory = []
        child.equipped_weapon = ITEM_TEMPLATES["fists"]  # Always start with fists
        # inherit equipped weapon chance
        if getattr(parent_a, "equipped_weapon", None) and random.random() < 0.25:
            child.inventory.append(parent_a.equipped_weapon)
        elif getattr(parent_b, "equipped_weapon", None) and random.random() < 0.15:
            child.inventory.append(parent_b.equipped_weapon)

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
        genome_ser = {}
        for gid, gene in self.genome.items():
            if isinstance(gene, StatGene):
                genome_ser[gid] = gene.value
            elif isinstance(gene, TraitGene):
                genome_ser[gid] = {"trait": True}
            else:
                genome_ser[gid] = getattr(gene, "value", None)
        return {
            "first_name": self.first_name,
            "family_name": self.family_name,
            "health": self.health,
            "gold": self.gold,
            "experience": self.experience,
            "inventory": [item.item_id for item in self.inventory],
            "genome": genome_ser,
            "equipped_weapon_id": weapon_id,
            "position": {
                "pos_in_room": self.rect.center,
                "room_coords": current_room_coords,
            },
            "spouse": self.spouse,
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
        player.gold = data["gold"]
        player.experience = data["experience"]
        # --- Recreate the inventory from saved IDs ---
        player.inventory = []
        if "inventory" in data:
            for item_id in data["inventory"]:
                player.inventory.append(ITEM_TEMPLATES[item_id])
        player.genome = {}
        if "genome" in data:
            for gid, val in data.get("genome", {}).items():
                tmpl = GENE_TEMPLATES.get(gid)
                if tmpl and isinstance(tmpl, StatGene):
                    player.genome[gid] = StatGene(
                        gid, tmpl.name, "stat", int(val), tmpl.min_value, tmpl.max_value
                    )
                elif tmpl and isinstance(tmpl, TraitGene) and isinstance(val, dict):
                    player.genome[gid] = TraitGene(
                        gid, tmpl.name, "trait", tmpl.description, tmpl.effects
                    )
        if data["equipped_weapon_id"]:
            player.equipped_weapon = ITEM_TEMPLATES[data["equipped_weapon_id"]]
        player.spouse = data.get("spouse", None)
        return player
