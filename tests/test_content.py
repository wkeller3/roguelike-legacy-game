"""Tests for enemy tricks, stat-based weapons and long inventories."""

from unittest import mock

import pygame

from enemy_actions import LABELS
from factories import ENEMY_TEMPLATES, ITEM_TEMPLATES, create_enemy
from room import Room
from states import create_state
from tests.helpers import GameTestCase, key, make_hero

HIT = {"type": "hit", "damage": 20}


class EnemyTrickTests(GameTestCase):
    def setUp(self):
        super().setUp()
        self.player = self.game.context.player
        self.combat = self.start_combat()
        self.enemy = self.combat.active_enemy

    def enemy_does(self, action, defending=False):
        self.enemy.next_action = action
        self.player.is_defending = defending
        self.combat._take_enemy_turn()

    def attack(self, code):
        with mock.patch("states.resolve_attack", return_value={**HIT, "message": ""}):
            self.combat.current_turn = "PLAYER"
            before = self.enemy.health
            self.combat.handle_events(key(code))
            return before - self.enemy.health

    def test_guard_stops_attacks_but_not_power_attacks(self):
        self.enemy.health = self.enemy.max_health = 500
        self.enemy_does("guard")
        self.assertEqual(self.attack(pygame.K_1), 5)
        self.assertEqual(self.attack(pygame.K_2), 20)
        self.enemy_does("normal")
        self.assertEqual(self.attack(pygame.K_1), 20)

    def test_stolen_gold_comes_back(self):
        self.player.gold = 100
        self.enemy_does("pickpocket", defending=True)
        self.assertEqual(self.player.gold, 100)
        self.enemy_does("pickpocket")
        self.assertLess(self.player.gold, 100)
        self.enemy.health, self.enemy.gold_drop_range = 0, [0, 0]
        with mock.patch("states.random.randint", return_value=0):
            self.combat.update(0)
        self.assertEqual(self.player.gold, 100)

    def test_regrow_stops_at_full_health(self):
        self.enemy.max_health, self.enemy.health = 100, 50
        self.enemy_does("regrow")
        self.assertEqual(self.enemy.health, 70)
        self.enemy.health = 95
        self.enemy_does("regrow")
        self.assertEqual(self.enemy.health, 100)

    def test_guilt_trip_drains_stamina_unless_defending(self):
        self.combat.stamina = 3
        self.enemy_does("guilt_trip", defending=True)
        self.assertEqual(self.combat.stamina, 3)
        self.enemy_does("guilt_trip")
        self.assertEqual(self.combat.stamina, 1)

    def test_every_enemy_can_fight_and_be_saved(self):
        for type_id, template in ENEMY_TEMPLATES.items():
            for action in template["special_actions"]:
                self.assertIn(action, LABELS)
            enemy = create_enemy(type_id, 400, 300)
            enemy.stolen_gold = 7
            room = Room(800, 600, saved_enemies=[enemy.to_dict()])
            loaded = next(iter(room.enemies))
            self.assertEqual(loaded.to_dict(), enemy.to_dict())
            self.game.context.active_enemy = enemy
            create_state("COMBAT", self.game).draw(self.game.virtual_screen)


class WeaponTests(GameTestCase):
    def test_each_stat_has_a_weapon(self):
        for stat, weapon_id in {
            "strength": "broadsword",
            "dexterity": "twin_daggers",
            "intelligence": "iron_staff",
            "luck": "lucky_horseshoe",
        }.items():
            weapon = ITEM_TEMPLATES[weapon_id]
            self.assertEqual(make_hero(**{stat: 20}).weapon_bonus(weapon), 10)
            self.assertEqual(make_hero(**{stat: 1}).weapon_bonus(weapon), 0)


class InventoryTests(GameTestCase):
    def test_long_inventory_can_be_sold_by_scrolling(self):
        player = self.game.context.player
        player.inventory = [ITEM_TEMPLATES["goblin_ear"]] * 12
        player.inventory.append(ITEM_TEMPLATES["crude_axe"])
        self.game.state_stack = [create_state("TOWN", self.game)]
        vendor = next(
            n for n in self.game.context.get_npcs("Town") if n.npc_type == "vendor"
        )
        self.game.push_state("SHOP", vendor=vendor)
        shop = self.game.get_active_state()
        for _ in range(10):
            shop.handle_events(key(pygame.K_DOWN))
            shop.draw(self.game.virtual_screen)
        button = shop.shop_ui.sell_buttons[-1]
        self.assertTrue(shop.shop_ui.rect.contains(button.rect))
        shop.handle_events(
            pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=button.rect.center, button=1)
        )
        self.assertNotIn(ITEM_TEMPLATES["crude_axe"], player.inventory)
