# game_context.py
import json
import random
import pygame
from factories import FLAVOR, TUNING
from hero import Hero
from npc import NPC, create_suitors
from gamemap import GameMap


class GameContext:
    """
    A class to encapsulate all persistent data that needs to be passed
    between different game states.
    """

    def __init__(self):
        self.player: Hero = None
        self.game_map: GameMap = None

        # These are used for transitions to/from the overworld
        self.entry_direction: str = None
        self.exit_to_overworld_from: str = None
        self.overworld_entry_direction: str = None

        # This is used to pass the active enemy into combat
        self.active_enemy = None

        # Family / legacy info
        # A simple family tree list of ancestor summaries (append-only)
        self.family_tree = (
            []
        )  # each entry: {"first_name","family_name","generation","summary"}

        # NPCs by location. Kept here because states are rebuilt on every
        # transition, which would otherwise re-roll everyone's genes.
        self.npcs = {}

        self.fate = ""  # How the current hero's story ended
        self.saga_won = False
        self.seals = 0  # Broken by the whole family, and kept between generations
        self.fled_combat = False
        self.show_map = True
        self.notice = ""
        self.notice_until = 0

    def get_npcs(self, location):
        """Returns the NPCs for a location, creating them on first use."""
        if location not in self.npcs:
            self.npcs[location] = self._create_residents(location)
            if location == "Town":
                past_spouses = [
                    node["spouse"]["name"]
                    for node in self.family_tree
                    if node["spouse"]
                ]
                self.npcs[location] += create_suitors(past_spouses)
        return self.npcs[location]

    def _create_residents(self, location):
        """Creates the permanent NPCs listed in npcs.json."""
        with open("npcs.json", "r") as f:
            templates = json.load(f).get(location, [])
        return [NPC(template_data=t) for t in templates]

    def npcs_to_dict(self):
        return {loc: [n.to_dict() for n in npcs] for loc, npcs in self.npcs.items()}

    def load_npcs(self, data):
        """Restores NPCs from saved data, including generated suitors."""
        self.npcs = {}
        for location, saved_npcs in data.items():
            residents = {n.name: n for n in self._create_residents(location)}
            for saved in saved_npcs:
                npc = residents.get(saved["name"])
                if npc is None:
                    if "template" not in saved:
                        continue
                    npc = residents[saved["name"]] = NPC(saved["template"])
                npc.load_state(saved)
            self.npcs[location] = list(residents.values())

        # Older saves don't store suitors, so give a married hero their spouse
        town = self.get_npcs("Town")
        if not any(npc.npc_type == "suitor" for npc in town):
            town += create_suitors()
        if self.player.spouse and self.get_spouse() is None:
            suitor = next(npc for npc in town if npc.npc_type == "suitor")
            suitor.name = suitor.template_data["name"] = self.player.spouse["name"]
            suitor.spouse = {
                "first_name": self.player.first_name,
                "family_name": self.player.family_name,
            }

    def get_spouse(self):
        """Returns the player's spouse NPC, or None."""
        if not self.player.spouse:
            return None
        name = self.player.spouse["name"]
        return next((n for n in self.get_npcs("Town") if n.name == name), None)

    @property
    def generation(self):
        return len(self.family_tree) + 1

    def set_notice(self, text, seconds=5):
        """Shows a message at the top of the screen, whichever state is active."""
        self.notice = text
        self.notice_until = pygame.time.get_ticks() + seconds * 1000

    def can_continue(self):
        """True if a child may take over from the current hero."""
        has_time = self.generation < TUNING["saga"]["generations"]
        return bool(self.player.children) and has_time

    def must_retire(self):
        """Heroes only retire once there is somebody to hand the curse to."""
        limit = TUNING["expedition"]["max_expeditions"]
        return self.player.expeditions >= limit and self.can_continue()

    @property
    def depth(self):
        """How deep the next dungeon is."""
        return min(self.seals + 1, len(TUNING["depths"]))

    def break_seal(self):
        self.seals += 1
        self.saga_won = self.seals >= TUNING["saga"]["seals"]

    def finish_expedition(self, broke_seal=False):
        """The hero came home alive. Heals them, and may bring a child."""
        rules = TUNING["expedition"]
        cleared = self.game_map.count_cleared_rooms()
        if cleared == 0:
            return
        player = self.player
        player.expeditions += 1
        player.health = player.max_health
        spouse = self.get_spouse()
        if not broke_seal and cleared < rules["min_rooms_for_child"]:
            needed = rules["min_rooms_for_child"]
            self.set_notice(f"Home already? Clear {needed} rooms and it counts.")
        elif not spouse:
            self.set_notice("Home safe, to an empty house. Consider marriage.")
        elif len(player.children) >= rules["max_children"]:
            self.set_notice("Home safe. The house is full. Please stop.")
        else:
            child = self._add_child(spouse)
            birth = random.choice(FLAVOR["births"])
            self.set_notice(birth.format(child=child.first_name))
        if broke_seal:
            left = TUNING["saga"]["seals"] - self.seals
            news = f"Seal broken! {left} to go. The dungeon takes it personally."
            self.set_notice(f"{news} {self.notice}", 9)

    def _add_child(self, spouse):
        taken = {child.first_name for child in self.player.children}
        taken.add(self.player.first_name)
        taken.update(node["first_name"] for node in self.family_tree)
        name = random.choice([n for n in FLAVOR["child_names"] if n not in taken])
        child = Hero.from_parents(self.player, spouse, name, self.player.family_name)
        self.player.children.append(child)
        return child

    def start_new_family(self, player):
        """Clears everything left over from a previous family."""
        self.__init__()
        self.player = player

    def register_ancestor(self, hero_obj: Hero, generation=None):
        """Add a snapshot of a hero to the family tree."""
        node = {
            "first_name": hero_obj.first_name,
            "family_name": hero_obj.family_name,
            "generation": (
                generation if generation is not None else len(self.family_tree) + 1
            ),
            "health": hero_obj.max_health,
            "gold": hero_obj.gold,
            "spouse": hero_obj.spouse,
            "experience": hero_obj.experience,
            "fate": self.fate,
        }
        self.family_tree.append(node)

    def continue_as(self, heir, retired):
        """Hands the family over to an heir. Retiring passes on more than dying."""
        parent = self.player
        if retired:
            self.fate = random.choice(FLAVOR["retirements"])
            heir.gold = parent.gold
            heir.equipped_weapon = parent.equipped_weapon
        else:
            kept = TUNING["expedition"]["gold_kept_on_death"]
            heir.gold = int(parent.gold * kept)
        self.register_ancestor(parent)
        self.player = heir
        self.game_map = None
        self.active_enemy = None
        self.entry_direction = None
        # A new generation meets new townsfolk and new suitors
        self.npcs = {}
