# game_context.py
from hero import Hero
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

        # Optional: place the child in town/home
        if self.game_map:
            # choose safe spawn coords (e.g., town coords) - implement as needed
            self.game_map.current_room_coords = (0, 0)
