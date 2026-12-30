# npc.py
import pygame
import constants as C
import random
from factories import FLAVOR, GENE_TEMPLATES, ITEM_TEMPLATES, TUNING
from gene import (
    StatGene,
    TraitGene,
    genome_from_dict,
    genome_to_dict,
    make_stat,
    make_trait,
)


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

        # Kept so generated suitors can be rebuilt from a save
        self.template_data = template_data
        self.wants = template_data.get("wants")
        allele_range = template_data.get("alleles", [1, 5])
        self.genome = {
            gene_id: make_stat(tmpl, [random.randint(*allele_range) for _ in range(2)])
            for gene_id, tmpl in GENE_TEMPLATES.items()
            if isinstance(tmpl, StatGene)
        }
        if self.npc_type == "suitor":
            trait = random.choice(
                [t for t in GENE_TEMPLATES.values() if isinstance(t, TraitGene)]
            )
            copies = 1 if trait.dominant else random.randint(1, 2)
            self.genome[trait.gene_id] = make_trait(trait, copies)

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
        if item.item_id == self.wants:
            base_bump += TUNING["courtship"]["wanted_gift_bonus"]

        # Random small variance
        delta = base_bump + random.randint(-1, 2)
        self.relationship = max(0, min(100, self.relationship + delta))

        # NPC accepts the gift (could add rejection logic later)
        return True, delta

    def can_receive_proposal(self):
        """Return True if NPC would accept a marriage proposal based on current relationship."""
        return (
            self.npc_type == "suitor"
            and self.spouse is None
            and self.relationship >= TUNING["courtship"]["marriage_threshold"]
        )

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
            "template": self.template_data,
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


def create_suitors(excluded_names=()):
    """Creates one suitor per tier: the better the genes, the harder to impress."""
    rules = TUNING["courtship"]
    names = [n for n in FLAVOR["suitor_names"] if n not in excluded_names]
    names = random.sample(names, len(rules["tiers"]))
    moods = ("eager", "choosy", "picky")
    suitors = []
    for name, tier, pos, mood in zip(names, rules["tiers"], rules["positions"], moods):
        wants = random.choice(rules["wants"])
        quip = random.choice(FLAVOR["suitor_quips"][mood])
        gift_name = ITEM_TEMPLATES[wants].name
        dialogue = {
            "start": {
                "text": quip,
                "choices": [
                    {"text": "What would win you over?", "target": "wants"},
                    {"text": "Lovely. Goodbye.", "target": None},
                ],
            },
            "wants": {
                "text": f"A {gift_name}. Don't ask why.",
                "choices": [{"text": "I wasn't going to.", "target": None}],
            },
        }
        suitors.append(
            NPC(
                {
                    "name": name,
                    "pos": pos,
                    "sprite": "assets/villager.png",
                    "npc_type": "suitor",
                    "starting_relationship": tier["relationship"],
                    "alleles": tier["alleles"],
                    "wants": wants,
                    "dialogue_nodes": dialogue,
                }
            )
        )
    return suitors
