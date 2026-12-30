# npc.py
import pygame
import constants as C
import random
from factories import GENE_TEMPLATES, ITEM_TEMPLATES
from gene import StatGene, TraitGene, genome_from_dict, genome_to_dict


class NPC(pygame.sprite.Sprite):
    """
    A generic NPC class that is configured using a data template.
    """

    def __init__(self, template_data):
        super().__init__()

        # Configure from the data dictionary
        self.name = template_data["name"]
        pos = tuple(template_data["pos"])
        sprite_filename = template_data.get("sprite")
        # --- Load the entire node structure ---
        self.dialogue_nodes = template_data.get("dialogue_nodes", {})

        self.npc_type = template_data.get("npc_type", "dialogue")
        self.vendor_id = template_data.get("vendor_id", None)

        # Visual representation
        # --- Load image from file if it exists ---
        if sprite_filename:
            # .convert_alpha() is important for handling transparency
            loaded_image = pygame.image.load(sprite_filename).convert_alpha()
            self.image = pygame.transform.scale(loaded_image, C.SPRITE_SIZE)
        else:
            # Fallback to the colored square if no sprite is defined
            self.image = pygame.Surface((32, 32))
            self.image.fill(C.YELLOW)
        self.rect = self.image.get_rect(center=pos)

        self.inventory = []
        # Relationship score with the player (0-100). Start neutral.
        self.relationship = template_data.get("starting_relationship", 25)

        # If NPC is a potential partner, whether they are married and to whom (store name/id)
        self.spouse = None

        # Initialize genome with random stats and traits
        self.genome = {}

        # Add random stats (all NPCs get stats)
        for gene_id, tmpl in GENE_TEMPLATES.items():
            if isinstance(tmpl, StatGene):
                # Generate a random value between min and max
                value = random.randint(tmpl.min_value, tmpl.max_value)
                self.genome[gene_id] = StatGene(
                    gene_id, tmpl.name, "stat", value, tmpl.min_value, tmpl.max_value
                )
            elif isinstance(tmpl, TraitGene):
                # 10% chance for each trait
                if random.random() < 0.10:
                    self.genome[gene_id] = TraitGene(
                        gene_id,
                        tmpl.name,
                        "trait",
                        tmpl.description,
                        tmpl.effects.copy(),  # Make a copy of effects
                    )

        # Villager NPCs get better stats than generic NPCs
        if template_data.get("npc_type") == "villager":
            # Boost their stats a bit (especially for marriage candidates)
            for gene_id, gene in self.genome.items():
                if isinstance(gene, StatGene):
                    # Ensure villagers have at least average stats
                    min_val = max(gene.value, (gene.min_value + gene.max_value) // 2)
                    gene.value = random.randint(min_val, gene.max_value)

        # Store metadata about genes for UI/debug
        self.gene_metadata = {
            "npc_type": template_data.get("npc_type", "generic"),
            "generation": 1,
        }

    def give_gift(self, item):
        """
        Player gives an item to the NPC. Returns a tuple (accepted: bool, delta_relationship: int).
        Simple logic: higher value items increase relationship more; some items get special bonus.
        """
        # Basic value-based relationship bump
        value = getattr(item, "value", 1)
        base_bump = min(20, max(1, value // 10))

        # NPC type / trait hooks could modify the bump. Keep simple for now.
        if item.item_id == "healing_potion":
            base_bump += 2  # people like potions

        # Random small variance
        delta = base_bump + random.randint(-1, 2)
        self.relationship = max(0, min(100, self.relationship + delta))

        # NPC accepts the gift (could add rejection logic later)
        return True, delta

    def can_receive_proposal(self):
        """Return True if NPC would accept a marriage proposal based on current relationship."""
        # Threshold can be tuned; could include quests / reputation requirements
        return self.relationship >= 60 and self.spouse is None

    def accept_proposal(self, player):
        """
        Process a proposal from the player.
        If accepted, set spouse links and return True.
        """
        if self.can_receive_proposal():
            self.spouse = {
                "first_name": player.first_name,
                "family_name": player.family_name,
            }
            # Mark acceptance; player's code should set player.spouse too
            return True
        return False

    def to_dict(self):
        """Serialize the NPC state that must survive a save."""
        return {
            "name": self.name,
            "relationship": self.relationship,
            "spouse": self.spouse,
            "genome": genome_to_dict(self.genome),
            "inventory": [item.item_id for item in self.inventory],
        }

    def load_state(self, data):
        """Restore NPC runtime fields from saved state dict."""
        self.relationship = data.get("relationship", self.relationship)
        self.spouse = data.get("spouse", self.spouse)
        if "genome" in data:
            self.genome = genome_from_dict(data["genome"], GENE_TEMPLATES)
        self.inventory = [ITEM_TEMPLATES[i_id] for i_id in data.get("inventory", [])]
