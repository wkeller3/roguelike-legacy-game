# enemy.py
import copy
import pygame
import random
import math
import constants as C
from entity import BaseEntity
from factories import GENE_TEMPLATES


class Enemy(BaseEntity):
    """
    A generic Enemy class that is configured using a data template.
    All enemies share this same class and logic.
    """

    def __init__(self, pos_x, pos_y, template_data, weapon):
        super().__init__(name=template_data["name"], pos_x=pos_x, pos_y=pos_y)

        sprite_filename = template_data.get("sprite")

        # Appearance
        # --- Load image from file if it exists ---
        if sprite_filename:
            loaded_image = pygame.image.load(sprite_filename).convert_alpha()
            self.image = pygame.transform.scale(loaded_image, C.SPRITE_SIZE)
        else:
            # Fallback to the colored square
            self.image = pygame.Surface((32, 32))
            self.image.fill(tuple(template_data["color"]))
        self.rect = self.image.get_rect(center=(pos_x, pos_y))

        # Stats with random variation
        self.health = random.randint(*template_data["health_range"])
        self.max_health = self.health
        # Populate genome from template
        stat_template = template_data.get("stats", {})
        for stat_id, value_range in stat_template.items():
            gene_template = GENE_TEMPLATES[stat_id.lower()]
            new_gene = copy.deepcopy(gene_template)
            new_gene.value = random.randint(*value_range)
            self.genome[stat_id.lower()] = new_gene
        self.speed = random.uniform(*template_data["speed_range"])
        self.sight_radius = template_data["sight_radius"]
        self.chase_radius = self.sight_radius + 50
        self.gold_drop_range = template_data.get("gold_drop_range", [1, 1])
        self.item_drops = template_data.get("item_drops", [])

        # Equipment
        self.equipped_weapon = weapon

        # Shared AI and Combat State
        self.state = "WANDERING"
        self.is_charging_attack = False
        self.next_action = "normal"
        self.wander_direction = self.get_random_direction()
        self.wander_timer = 0
        self.wander_duration = random.randint(60, 180)

    def get_random_direction(self):
        angle = random.uniform(0, 2 * math.pi)
        return (math.cos(angle), math.sin(angle))

    def choose_next_action(self):
        """Commits to the next combat action, so the player can see it coming."""
        if self.is_charging_attack:
            self.next_action = "vicious_bite"
        elif random.random() < C.ENEMY_WIND_UP_CHANCE:
            self.next_action = "wind_up"
        else:
            self.next_action = "normal"

    def update_ai(self, player, screen_width, screen_height):
        # ... (This entire method is unchanged) ...
        dist_to_player = math.hypot(
            self.rect.centerx - player.rect.centerx,
            self.rect.centery - player.rect.centery,
        )
        if self.state == "WANDERING":
            if dist_to_player < self.sight_radius:
                self.state = "CHASING"
                return
            self.wander_timer += 1
            if self.wander_timer >= self.wander_duration:
                self.wander_direction = self.get_random_direction()
                self.wander_timer = 0
                self.wander_duration = random.randint(60, 180)
            dx = self.wander_direction[0] * self.speed
            dy = self.wander_direction[1] * self.speed
            self.move(dx, dy, screen_width, screen_height)
        elif self.state == "CHASING":
            if dist_to_player > self.chase_radius:
                self.state = "WANDERING"
                return
            dx = player.rect.centerx - self.rect.centerx
            dy = player.rect.centery - self.rect.centery
            norm = math.hypot(dx, dy)
            if norm > 0:
                dx /= norm
                dy /= norm
            self.move(dx * self.speed, dy * self.speed, screen_width, screen_height)

    # def move(self, dx, dy, screen_width, screen_height):
    #     self.rect.x += dx
    #     self.rect.y += dy
    #     if self.rect.left < 0:
    #         self.rect.left = 0
    #     if self.rect.right > screen_width:
    #         self.rect.right = screen_width
    #     if self.rect.top < 0:
    #         self.rect.top = 0
    #     if self.rect.bottom > screen_height:
    #         self.rect.bottom = screen_height

    def to_dict(self):
        """Converts the enemy's current state to a dictionary."""
        return {
            "type": self.name.lower(),
            "health": self.health,
            "rect_center": self.rect.center,
        }
