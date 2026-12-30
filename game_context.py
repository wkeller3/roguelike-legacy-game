# game_context.py
import json
from hero import Hero
from npc import NPC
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

    def get_npcs(self, location):
        """Returns the NPCs for a location, creating them on first use."""
        if location not in self.npcs:
            with open("npcs.json", "r") as f:
                templates = json.load(f).get(location, [])
            self.npcs[location] = [NPC(template_data=t) for t in templates]
        return self.npcs[location]

    def npcs_to_dict(self):
        return {loc: [n.to_dict() for n in npcs] for loc, npcs in self.npcs.items()}

    def load_npcs(self, data):
        """Restores NPCs from saved data. Unknown names are ignored."""
        self.npcs = {}
        for location, saved_npcs in data.items():
            saved_by_name = {saved["name"]: saved for saved in saved_npcs}
            for npc in self.get_npcs(location):
                if npc.name in saved_by_name:
                    npc.load_state(saved_by_name[npc.name])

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
        }
        self.family_tree.append(node)

    def add_child_and_continue(self, child_hero: Hero):
        """
        Called when a child is created and the player should continue as that child.
        This will register the previous player as ancestor, swap context.player, and
        perform any bookkeeping (like moving to home/town).
        """
        # register current player as ancestor
        if self.player:
            self.register_ancestor(self.player)

        # set the new player
        self.player = child_hero

        # A new generation meets new townsfolk. Without this, the only suitor
        # stays married to the late parent and the line could never continue.
        self.npcs = {}

        # Optional: place the child in town/home
        if self.game_map:
            # choose safe spawn coords (e.g., town coords) - implement as needed
            self.game_map.current_room_coords = (0, 0)
