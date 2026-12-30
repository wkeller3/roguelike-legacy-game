"""Tests that combat does what it says, and that every counter pays off."""

from unittest import mock

import pygame

import combat_ui
from combat import attack_odds, resolve_attack
from factories import ITEM_TEMPLATES
from tests.helpers import GameTestCase, key


class CombatRuleTests(GameTestCase):
    def setUp(self):
        super().setUp()
        self.player = self.game.context.player
        self.combat = self.start_combat()
        self.enemy = self.combat.active_enemy

    def always_hit(self):
        """Rolls the lowest number, which always hits."""
        return mock.patch("combat.random.randint", side_effect=lambda low, high: low)

    def test_outcomes_match_what_was_shown(self):
        for kind in ("normal", "power"):
            odds = attack_odds(self.player, self.enemy, kind)
            results = [
                resolve_attack(self.player, self.enemy, kind) for _ in range(3000)
            ]
            hits = [r["damage"] for r in results if r["type"] == "hit"]
            self.assertEqual((min(hits), max(hits)), (odds["low"], odds["high"]))
            misses = sum(r["type"] == "miss" for r in results) / len(results)
            self.assertAlmostEqual(1 - misses, odds["hit"] / 100, delta=0.04)

    def test_enemy_deals_exactly_the_announced_damage(self):
        for defending in (False, True):
            self.player.health = 100
            self.enemy.next_action, self.enemy.next_damage = "normal", 12
            self.player.is_defending = defending
            with self.always_hit():
                self.combat._take_enemy_turn()
            self.assertEqual(self.player.health, 94 if defending else 88)

    def test_power_attack_interrupts_the_wind_up_and_the_bite(self):
        self.enemy.health = self.enemy.max_health = 500
        self.enemy.next_action = "wind_up"
        self.enemy.following_action = "vicious_bite"
        with self.always_hit():
            self.combat.handle_events(key(pygame.K_2))
        self.assertEqual(self.enemy.next_action, "reeling")
        self.assertNotEqual(self.enemy.following_action, "vicious_bite")
        self.combat.update(0)
        self.assertEqual(self.player.health, self.player.max_health)

    def test_defending_counters_tricks(self):
        for action in ("vicious_bite", "pickpocket", "guilt_trip"):
            self.enemy.off_balance = False
            self.enemy.next_action = action
            self.player.is_defending = True
            before = attack_odds(self.player, self.enemy)
            self.combat._take_enemy_turn()
            after = attack_odds(self.player, self.enemy)
            self.assertEqual(after["hit"], 100)
            self.assertGreater(after["low"], before["low"])
        self.combat.current_turn = "PLAYER"
        self.combat.handle_events(key(pygame.K_1))
        self.assertFalse(self.enemy.off_balance)  # One attack only

    def test_potion_heals_and_uses_the_turn(self):
        potion = ITEM_TEMPLATES["healing_potion"]
        self.player.inventory = [ITEM_TEMPLATES["goblin_ear"], potion]
        self.combat.handle_events(key(pygame.K_4))  # Already at full health
        self.assertEqual(self.combat.current_turn, "PLAYER")
        self.player.health = 10
        shown = self.combat.potion_healing(potion)
        self.combat.handle_events(key(pygame.K_4))
        self.assertEqual(self.player.health, 10 + shown)
        self.assertEqual(self.combat.count_potions(), 0)
        self.assertEqual(self.combat.current_turn, "ENEMY")

    def test_swapping_costs_stamina_and_cycles(self):
        self.player.inventory = [
            ITEM_TEMPLATES["iron_staff"],
            ITEM_TEMPLATES["twin_daggers"],
        ]
        seen = []
        for _ in range(4):
            self.combat.handle_events(key(pygame.K_5))
            seen.append(self.player.equipped_weapon.item_id)
        # The fourth swap fails: no stamina left
        expected = ["iron_staff", "twin_daggers", "broadsword", "broadsword"]
        self.assertEqual(seen, expected)
        self.assertEqual(self.combat.current_turn, "PLAYER")
        self.assertEqual(len(self.player.inventory), 2)

    def test_fled_enemies_recover(self):
        self.enemy.health = 1
        self.enemy.next_action = "wind_up"
        self.combat.handle_events(key(pygame.K_6))
        self.assertEqual(self.enemy.health, self.enemy.max_health)

    def test_clearing_a_room_reports_the_healing(self):
        room = self.combat.current_room
        room.enemies.empty()
        room.enemies.add(self.enemy)
        self.player.health = 10
        self.enemy.health = 0
        self.combat.update(0)
        healed = self.player.health - 10
        self.assertGreater(healed, 0)
        self.assertTrue(any(f"+{healed} health" in m for m in self.combat.combat_log))

    def test_every_situation_can_be_drawn_and_fits(self):
        font = pygame.font.Font(None, 22)
        self.player.inventory = [
            ITEM_TEMPLATES["healing_potion"],
            ITEM_TEMPLATES["kitchen_knife"],
        ]
        self.player.health = 20
        for action in combat_ui.LABELS:
            self.enemy.next_action = action
            self.combat.draw(self.game.virtual_screen)
            description = combat_ui.describe(self.enemy, 100)
            self.assertLessEqual(len(combat_ui.wrap_text(description, font, 350)), 2)
            for label, effect, _, _ in combat_ui.build_menu(self.combat):
                right = combat_ui.MENU_X + 30 + font.size(effect)[0]
                self.assertLessEqual(right, 800, f"{label}: {effect}")
