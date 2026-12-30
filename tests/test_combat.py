"""Tests that combat does what it says, and that every counter pays off."""

from unittest import mock

import pygame

import combat_ui
from combat import attack_odds, resolve_attack
from factories import GENE_TEMPLATES, ITEM_TEMPLATES, create_enemy
from gamemap import GameMap
from gene import make_trait
from states import create_state
from tests.helpers import GameTestCase, key, make_hero
from trait_moves import TRAIT_MOVES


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
        fonts = combat_ui.CombatFonts()
        self.player.inventory = [
            ITEM_TEMPLATES["healing_potion"],
            ITEM_TEMPLATES["kitchen_knife"],
        ]
        for trait_id in ("cautious", "bloodthirsty", "second_sight"):
            self.player.genome[trait_id] = make_trait(GENE_TEMPLATES[trait_id], 2)
        self.player.health = 20
        self.combat.enemies = [
            create_enemy(t, 0, 0) for t in ("ancestor", "orc", "orc")
        ]
        width = combat_ui.card_rects(3)[0].width - 18
        for enemy in self.combat.enemies:
            self.assertLessEqual(fonts.small.size(enemy.name)[0], width)
        for action in combat_ui.LABELS:
            for enemy in self.combat.enemies:
                enemy.next_action = action
            self.combat.draw(self.game.virtual_screen)
            text = combat_ui.describe(self.combat.active_enemy, 100)
            lines = combat_ui.wrap_text(text, fonts.small, width)
            self.assertLessEqual(len(lines), 5)
            menu = combat_ui.build_menu(self.combat)
            self.assertLessEqual(len(menu), 2 * combat_ui.MENU_ROWS)
            for label, effect, _ in menu:
                size = fonts.small.size(effect)[0]
                self.assertLessEqual(size, combat_ui.MENU_COLUMN - 28, effect)


class GroupFightTests(GameTestCase):
    def setUp(self):
        super().setUp()
        self.player = self.game.context.player
        self.player.max_health = self.player.health = 200
        self.game.context.game_map = GameMap(800, 600, 6, 8, "WEST")
        self.room = self.game.context.game_map.get_current_room()
        for enemy in list(self.room.enemies):
            enemy.kill()
        for kind in ("orc", "goblin"):
            enemy = create_enemy(kind, 400, 300)
            self.room.enemies.add(enemy)
        self.game.context.active_enemy = next(iter(self.room.enemies))
        self.combat = create_state("COMBAT", self.game)
        for enemy in self.combat.enemies:
            enemy.next_action, enemy.next_damage = "normal", 10

    def finish_enemy_turn(self):
        while self.combat.current_turn == "ENEMY":
            self.combat.update(0)

    def add_trait(self, trait_id):
        self.player.genome[trait_id] = make_trait(GENE_TEMPLATES[trait_id], 2)

    def test_everyone_in_the_room_fights(self):
        self.assertEqual(len(self.combat.enemies), 2)
        with mock.patch("combat.random.randint", side_effect=lambda low, high: low):
            self.combat.handle_events(key(pygame.K_3))
            self.finish_enemy_turn()
        self.assertEqual(self.player.health, 190)  # Two blocked hits of 5

    def test_aiming_picks_the_target(self):
        first, second = self.combat.enemies
        self.combat.handle_events(key(pygame.K_RIGHT))
        self.assertIs(self.combat.active_enemy, second)
        self.combat.handle_events(key(pygame.K_RIGHT))
        self.assertIs(self.combat.active_enemy, first)

    def test_fight_goes_on_until_everyone_is_down(self):
        self.combat.enemies[0].health = 0
        self.combat.update(0)
        self.assertEqual((self.combat.phase, len(self.combat.enemies)), ("ACTIVE", 1))
        self.combat.enemies[0].health = 0
        self.combat.update(0)
        self.assertEqual(self.combat.phase, "VICTORY")
        self.assertTrue(self.room.is_cleared)

    def test_trait_moves_work_once_per_fight(self):
        for enemy in self.combat.enemies:
            enemy.health = enemy.max_health = 5000
        self.player.gold = 1000
        for trait_id in TRAIT_MOVES:
            self.player.genome = make_hero().genome
            self.add_trait(trait_id)
            self.combat.current_turn = "PLAYER"
            self.combat.handle_events(key(pygame.K_7))
            self.assertEqual(self.combat.current_turn, "ENEMY", trait_id)
            self.finish_enemy_turn()
            self.combat.handle_events(key(pygame.K_7))
            self.assertEqual(self.combat.current_turn, "PLAYER", trait_id)
            self.combat.draw(self.game.virtual_screen)

    def test_reckless_charge_hits_everyone(self):
        self.add_trait("brave")
        before = [e.health for e in self.combat.enemies]
        self.combat.handle_events(key(pygame.K_7))
        after = [e.health for e in self.combat.enemies]
        self.assertTrue(all(b > a for b, a in zip(before, after)))

    def test_foresee_avoids_everything(self):
        self.add_trait("second_sight")
        self.combat.handle_events(key(pygame.K_7))
        self.finish_enemy_turn()
        self.assertEqual(self.player.health, 200)
        self.assertTrue(all(e.off_balance for e in self.combat.enemies))

    def test_bribe_removes_one_enemy_but_never_a_boss(self):
        self.add_trait("avaricious")
        self.player.gold = 30
        self.combat.handle_events(key(pygame.K_7))
        self.assertEqual((len(self.combat.enemies), self.player.gold), (1, 0))
        self.player.gold = 999
        self.combat.used_moves.clear()
        self.combat.enemies = [create_enemy("warden", 0, 0)]
        self.combat.current_turn = "PLAYER"
        self.combat.handle_events(key(pygame.K_7))
        self.assertEqual(self.player.gold, 999)
