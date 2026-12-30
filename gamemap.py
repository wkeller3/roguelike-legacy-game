# gamemap.py
import random
from events import EVENTS
from factories import TUNING
from room import Room


class GameMap:
    """
    Manages the collection of all rooms, now using procedural generation
    to create a unique dungeon layout.
    """

    def __init__(
        self,
        screen_width,
        screen_height,
        min_rooms=None,
        max_rooms=None,
        entry_direction=None,
        map_data=None,
        depth=1,
    ):
        """
        Args:
            min_rooms (int): Minimum number of rooms to generate.
            max_rooms (int): The maximum number of rooms to generate.
            screen_width (int): Pixel width of the screen.
            screen_height (int): Pixel height of the screen.
            entry_direction (str): The side from which the player enters ('NORTH', 'SOUTH', etc.)
        """
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.depth = depth
        self.rooms = {}
        self.explored_rooms = set()

        if map_data:
            # Load from existing data
            self.num_rooms = map_data["num_rooms"]
            self.entry_direction = map_data["entry_direction"]
            # Recreate the rooms using their saved states
            for coords_str, room_data in map_data["rooms"].items():
                coords = tuple(map(int, coords_str.strip("()").split(",")))
                self.rooms[coords] = Room(
                    screen_width,
                    screen_height,
                    saved_enemies=room_data["enemies"],
                    event_id=room_data.get("event"),
                )
            self.explored_rooms = {
                tuple(coords) for coords in map_data["explored_rooms"]
            }
        else:
            # Generate a new map
            self.num_rooms = random.randint(min_rooms, max_rooms)
            self.entry_direction = entry_direction
            self.current_room_coords = (0, 0)
            self._generate_dungeon()

    def _new_room(self, room_type="dungeon", event_id=None):
        return Room(
            self.screen_width,
            self.screen_height,
            room_type,
            depth=self.depth,
            event_id=event_id,
        )

    def _generate_dungeon(self):
        """
        Creates a dungeon, keeping the exit clear based on the entry direction
        and guaranteeing a path away from the entrance.
        """
        print("--- Generating new dungeon ---")

        # Determine the single forbidden tile for the exit
        exit_map = {"NORTH": (0, -1), "SOUTH": (0, 1), "WEST": (-1, 0), "EAST": (1, 0)}
        opposite_map = {
            "NORTH": (0, 1),
            "SOUTH": (0, -1),
            "WEST": (1, 0),
            "EAST": (-1, 0),
        }

        forbidden_tile = exit_map[self.entry_direction]

        # Create the starting room
        digger_x, digger_y = 0, 0
        self.rooms[(digger_x, digger_y)] = self._new_room()
        self.explored_rooms.add((digger_x, digger_y))
        num_rooms_created = 1

        # --- uarantee a path away from the entrance ---
        # Force the first step to be away from the entry direction
        first_step = opposite_map[self.entry_direction]
        digger_x += first_step[0]
        digger_y += first_step[1]
        self.rooms[(digger_x, digger_y)] = self._new_room()
        num_rooms_created += 1
        print(f"Created entrance corridor at ({digger_x}, {digger_y})")

        while num_rooms_created < self.num_rooms:
            directions = [(0, -1), (0, 1), (1, 0), (-1, 0)]
            (dx, dy) = random.choice(directions)

            new_x = digger_x + dx
            new_y = digger_y + dy

            # Check if the new spot is the single forbidden exit tile
            if (new_x, new_y) == forbidden_tile:
                continue

            if (new_x, new_y) not in self.rooms:
                self.rooms[(new_x, new_y)] = self._new_room()
                num_rooms_created += 1

            digger_x, digger_y = new_x, new_y

        # The Warden waits in the room furthest from the entrance
        warden_coords = max(self.rooms, key=lambda c: abs(c[0]) + abs(c[1]))
        self.rooms[warden_coords] = self._new_room("warden")

        # Some of the other rooms hold an event instead of a fight
        others = [c for c in self.rooms if c not in ((0, 0), warden_coords)]
        count = min(TUNING["rooms"]["events_per_dungeon"], len(others))
        event_ids = random.sample(list(EVENTS), count)
        for coords, event_id in zip(random.sample(others, count), event_ids):
            self.rooms[coords] = self._new_room("event", event_id)

        print(
            f"--- Dungeon generation complete! Created a dungeon with {self.num_rooms} rooms ---"
        )

    def get_current_room(self):
        """Returns the Room object for the player's current coordinates."""
        return self.rooms.get(self.current_room_coords)

    def move_to_room(self, dx, dy):
        """
        Updates the current room coordinates and returns the new room.
        Returns None if the move is out of bounds.
        """
        new_x = self.current_room_coords[0] + dx
        new_y = self.current_room_coords[1] + dy

        if (new_x, new_y) in self.rooms:
            self.current_room_coords = (new_x, new_y)
            return self.get_current_room()

        return None

    def count_cleared_rooms(self):
        return sum(room.is_cleared for room in self.rooms.values())

    def to_dict(self):
        """Converts the entire map state to a dictionary."""
        return {
            "num_rooms": self.num_rooms,
            "entry_direction": self.entry_direction,
            "rooms": {
                str(coords): room.to_dict() for coords, room in self.rooms.items()
            },
            "explored_rooms": [list(coords) for coords in self.explored_rooms],
        }
