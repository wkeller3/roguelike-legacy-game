"""Regression tests for the Phase 1 fixes. Run from the repo root:
venv/bin/python -m unittest
"""

import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

import constants as C
import main
import states
from combat import resolve_attack
from factories import GENE_TEMPLATES, ITEM_TEMPLATES, create_enemy
from gamemap import GameMap
from gene import genome_from_dict, genome_to_dict
from hero import Hero
from states import create_state


def make_hero(**stats):
    hero = Hero("Bob", "Test", 100, 100)
    values = {"strength": 1, "dexterity": 1, "intelligence": 1, "luck": 1, **stats}
    hero.genome = genome_from_dict(values, GENE_TEMPLATES)
    hero.equipped_weapon = ITEM_TEMPLATES["broadsword"]
    return hero


def key(code, text=""):
    return pygame.event.Event(pygame.KEYDOWN, key=code, unicode=text, mod=0)


class Phase1Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        # Never touch the real save, settings, or the turn delay
        for patcher in (
            mock.patch.object(main, "SAVE_FILE", os.path.join(tmp.name, "save.json")),
            mock.patch.object(main.Game, "_save_settings"),
            mock.patch.object(C, "COMBAT_ENEMY_TURN_DELAY", 0),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.game = main.Game()
        self.game.context.player = make_hero()

    def start_combat(self):
        self.game.context.game_map = GameMap(800, 600, 6, 8, "WEST")
        self.game.context.active_enemy = create_enemy("orc", 0, 0)
        return create_state("COMBAT", self.game)

    def test_strength_raises_damage(self):
        enemy = create_enemy("goblin", 0, 0)
        with mock.patch(
            "combat.random.randint", side_effect=lambda lo, hi: hi if hi != 100 else 50
        ):
            weak = resolve_attack(make_hero(strength=1), enemy)["damage"]
            strong = resolve_attack(make_hero(strength=20), enemy)["damage"]
        self.assertEqual(strong - weak, 10)

    def test_typing_a_name(self):
        state = create_state(
            "CHAR_CREATION", self.game, initial_data=self.game.load_char_creation_data()
        )
        state.data["name_active"] = True
        for event in (
            key(pygame.K_LSHIFT),
            key(pygame.K_b, "B"),
            key(pygame.K_RETURN, "\r"),
            key(pygame.K_x, "x"),
            key(pygame.K_BACKSPACE, "\b"),
        ):
            state.handle_events(event)
        self.assertEqual(state.data["name"], "B")

    def test_debug_keys_are_gone(self):
        player = self.game.context.player
        player.health = 40
        state = create_state("TOWN", self.game)
        for code in (pygame.K_BACKSPACE, pygame.K_LSHIFT, pygame.K_RETURN):
            state.handle_events(key(code))
        self.assertEqual((player.health, player.gold), (40, 0))

    def test_player_can_defend_against_bite(self):
        combat = self.start_combat()
        enemy, player = combat.active_enemy, self.game.context.player
        enemy.next_action = "wind_up"
        combat.current_turn = "ENEMY"
        combat.update(0)
        self.assertEqual(combat.current_turn, "PLAYER")
        self.assertEqual(enemy.next_action, "vicious_bite")
        self.assertEqual(player.health, 100)
        combat.draw(self.game.virtual_screen)

        combat.handle_events(key(pygame.K_3))
        hit = {"type": "hit", "damage": 40, "message": "Bite!"}
        with mock.patch.object(states, "resolve_attack", return_value=hit) as attack:
            combat.update(0)
        self.assertEqual(attack.call_args.args[2], "vicious_bite")
        self.assertEqual(player.health, 80)
        self.assertNotEqual(enemy.next_action, "vicious_bite")

    def test_npcs_survive_leaving_town(self):
        first = create_state("TOWN", self.game).context.get_npcs("Town")
        second = create_state("TOWN", self.game).context.get_npcs("Town")
        self.assertIs(first, second)

    def test_goodbye_closes_dialogue(self):
        town = create_state("TOWN", self.game)
        emma = next(n for n in self.game.context.get_npcs("Town") if n.name == "Emma")
        town.dialogue_box.start_dialogue(emma)
        town.dialogue_box._select_choice(1)
        self.assertFalse(town.dialogue_box.is_active)

    def test_save_round_trip(self):
        context = self.game.context
        context.player.max_health = context.player.health = 150
        self.game.state_stack = [create_state("TOWN", self.game)]
        emma = next(n for n in context.get_npcs("Town") if n.name == "Emma")
        emma.relationship = 73
        emma.spouse = {"first_name": "Bob", "family_name": "Test"}
        genes = genome_to_dict(emma.genome)
        context.register_ancestor(make_hero())
        self.game.save_game_data()

        fresh = main.Game()
        fresh.load_and_start_from_save()
        loaded = next(n for n in fresh.context.get_npcs("Town") if n.name == "Emma")
        self.assertEqual(fresh.context.player.max_health, 150)
        self.assertEqual(len(fresh.context.family_tree), 1)
        self.assertEqual(loaded.relationship, 73)
        self.assertEqual(loaded.spouse, emma.spouse)
        self.assertEqual(genome_to_dict(loaded.genome), genes)

    def test_missing_or_corrupt_save_does_not_crash(self):
        self.game.state_stack = [create_state("MAIN_MENU", self.game)]
        self.game.load_and_start_from_save()
        with open(main.SAVE_FILE, "w") as f:
            f.write("{oops")
        self.game.load_and_start_from_save()
        self.assertIsInstance(self.game.get_active_state(), states.MainMenuState)

    def test_line_can_continue_past_second_generation(self):
        for generation in range(1, 4):
            context = self.game.context
            emma = next(n for n in context.get_npcs("Town") if n.name == "Emma")
            self.assertTrue(emma.accept_proposal(context.player))
            context.player.spouse = {"name": "Emma"}
            create_state("GAME_OVER", self.game)
            self.assertEqual(len(context.family_tree), generation)

    def test_dev_shortcut_starts(self):
        with mock.patch.object(main, "DEV_SKIP_CHAR_CREATION", True):
            self.game.setup_states()
        self.assertIsInstance(self.game.get_active_state(), states.TownState)


if __name__ == "__main__":
    unittest.main()
