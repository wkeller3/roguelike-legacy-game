# room.py
import pygame
import random
from factories import TUNING, create_enemy, get_available_enemy_types


class Room:
    """
    A class that represents a single room in the game. It holds and manages
    all the sprites and data for that specific area.
    """

    def __init__(self, width, height, room_type="dungeon", saved_enemies=None, depth=1):
        self.depth = depth
        self.width = width
        self.height = height

        # These sprite groups will contain all the objects in this room
        self.all_sprites = pygame.sprite.Group()
        self.enemies = pygame.sprite.Group()
        self.npcs = pygame.sprite.Group()
        self.loot = pygame.sprite.Group()  # For later use
        self.is_cleared = False

        # --- Handle both random spawning and loading ---
        if saved_enemies is not None:  # Note: Check for None, as an empty list is valid
            self.spawn_from_save(saved_enemies)
        elif room_type == "dungeon":
            self.spawn_enemies()
        elif room_type == "warden":
            boss_type = TUNING["depths"][depth - 1]["boss"]
            boss = create_enemy(boss_type, self.width // 2, self.height // 2, depth)
            self.all_sprites.add(boss)
            self.enemies.add(boss)

        if not self.enemies:
            self.is_cleared = True

    def add_sprite(self, sprite):
        """A helper method to add a sprite to the all_sprites group."""
        self.all_sprites.add(sprite)

    def spawn_enemies(self):
        """Create a random number and type of enemies using the new factory system."""

        num_enemies = random.randint(*TUNING["rooms"]["enemies_per_room"])
        available_enemy_types = get_available_enemy_types()

        for _ in range(num_enemies):
            # Stay clear of the edges, where the player walks in
            x = random.randint(180, self.width - 180)
            y = random.randint(160, self.height - 160)

            # Choose a random enemy type (e.g., "goblin" or "orc")
            enemy_type = random.choice(available_enemy_types)

            # Use the single factory function to create the enemy
            enemy = create_enemy(enemy_type, x, y, self.depth)

            self.all_sprites.add(enemy)
            self.enemies.add(enemy)

    def spawn_from_save(self, saved_enemies):
        """Creates specific enemies from a list of saved data."""
        for enemy_data in saved_enemies:
            # Use the factory to create the base enemy
            enemy = create_enemy(
                enemy_data["type"],
                enemy_data["rect_center"][0],
                enemy_data["rect_center"][1],
                enemy_data.get("depth", 1),
            )
            # Restore its specific health
            enemy.health = enemy_data["health"]
            enemy.max_health = enemy_data.get(
                "max_health", max(enemy.max_health, enemy.health)
            )
            enemy.stolen_gold = enemy_data.get("stolen_gold", 0)
            self.all_sprites.add(enemy)
            self.enemies.add(enemy)

    def update(self, player):
        """Update all objects in the room."""
        # Update AI for all enemies in this room
        for enemy in self.enemies:
            enemy.update_ai(player, self.width, self.height)
        if not self.enemies:
            self.is_cleared = True

    def draw(self, screen):
        """Draw everything in the room."""
        # Draw all sprites at once
        self.all_sprites.draw(screen)

    def add_player(self, player):
        """Adds the player sprite to this room's sprite group."""
        self.all_sprites.add(player)

    def remove_player(self, player):
        """Removes the player sprite from this room's sprite group."""
        self.all_sprites.remove(player)

    def add_npc(self, npc):
        """Adds an NPC to the room's sprite groups."""
        self.all_sprites.add(npc)
        self.npcs.add(npc)

    def to_dict(self):
        """Converts the room's state to a dictionary."""
        return {
            "is_cleared": self.is_cleared,
            "enemies": [enemy.to_dict() for enemy in self.enemies],
        }
