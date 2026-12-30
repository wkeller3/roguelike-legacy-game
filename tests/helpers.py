"""Shared setup for the tests."""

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


def find_suitor(context):
    """The first suitor is always the easiest to marry."""
    return next(n for n in context.get_npcs("Town") if n.npc_type == "suitor")


def key(code, text=""):
    return pygame.event.Event(pygame.KEYDOWN, key=code, unicode=text, mod=0)


class GameTestCase(unittest.TestCase):
    """Starts a game that never touches the real save or settings."""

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
