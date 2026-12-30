"""Tests for event rooms and the minimap."""

from unittest import mock

import pygame

from events import EVENTS, mutate, success_chance
from factories import ITEM_TEMPLATES
from gamemap import GameMap
from room import Room
from states import create_state
from tests.helpers import GameTestCase, key, make_hero


class EventTests(GameTestCase):
    def test_every_choice_works_out_and_fits(self):
        for event_id, event in EVENTS.items():
            for index, choice in enumerate(event["choices"]):
                for roll in (1, 100):  # Best and worst luck
                    player = make_hero(strength=5, luck=5)
                    player.restore()
                    player.gold = 50
                    self.game.context.start_new_family(player)
                    room = Room(800, 600, "event", event_id=event_id)
                    self.game.context.game_map = GameMap(800, 600, 9, 11, "WEST")
                    self.game.state_stack = [create_state("EXPLORING", self.game)]
                    self.game.push_state("EVENT", room=room)
                    state = self.game.get_active_state()
                    state.draw(self.game.virtual_screen)
                    self.assertEqual(len(state.option_rects), 3)
                    bottom = max(rect.bottom for _, rect in state.option_rects)
                    self.assertLess(bottom, state.RECT.bottom - 28)
                    with mock.patch("events.random.randint", return_value=roll):
                        state.handle_events(key(pygame.K_1 + index))
                    state.draw(self.game.virtual_screen)
                    self.assertTrue(room.is_cleared)
                    self.assertGreaterEqual(player.health, 1)
                    self.assertGreaterEqual(player.gold, 0)
                    state.handle_events(key(pygame.K_SPACE))
                    self.assertEqual(len(self.game.state_stack), 1)

    def test_every_event_has_a_safe_way_out(self):
        for event_id, event in EVENTS.items():
            safe = [c for c in event["choices"] if not {"cost", "stat"} & set(c)]
            self.assertTrue(safe, event_id)

    def test_stats_improve_the_odds(self):
        choice = {"stat": "luck"}
        weak, strong = make_hero(luck=2), make_hero(luck=12)
        self.assertLess(success_chance(weak, choice), success_chance(strong, choice))

    def test_mutation_raises_the_weaker_allele(self):
        hero = make_hero()
        hero.genome["strength"].alleles = (8, 2)
        hero.restore()
        before = hero.max_health
        mutate(hero, "strength", 3)
        self.assertEqual(sorted(hero.genome["strength"].alleles), [5, 8])
        self.assertEqual(hero.max_health, before + 12)
        self.assertEqual(hero.health, hero.max_health)

    def test_cannot_choose_what_you_cannot_afford(self):
        room = Room(800, 600, "event", event_id="coin_fountain")
        self.game.state_stack = [create_state("TOWN", self.game)]
        self.game.push_state("EVENT", room=room)
        self.game.get_active_state().handle_events(key(pygame.K_1))
        self.assertTrue(room.has_event)

    def test_waiting_events_are_saved_and_finished_ones_are_not(self):
        game_map = GameMap(800, 600, 9, 11, "WEST")
        events = [r for r in game_map.rooms.values() if r.has_event]
        self.assertEqual(len(events), 3)
        self.assertEqual(game_map.count_cleared_rooms(), 0)
        events[0].finish_event()
        loaded = GameMap(800, 600, map_data=game_map.to_dict())
        self.assertEqual(sum(r.has_event for r in loaded.rooms.values()), 2)
        self.assertEqual(loaded.count_cleared_rooms(), 1)


class GiftTests(GameTestCase):
    def test_long_bags_scroll_and_escape_gives_nothing(self):
        player = self.game.context.player
        player.inventory = list(ITEM_TEMPLATES.values()) * 2
        town = create_state("TOWN", self.game)
        town.nearby_npc = self.game.context.get_npcs("Town")[-1]
        self.game.state_stack = [town]
        town.handle_events(key(pygame.K_g))
        menu = self.game.get_active_state()
        for _ in range(len(ITEM_TEMPLATES) - 1):
            menu.handle_events(key(pygame.K_DOWN))
            menu.draw(self.game.virtual_screen)
            self.assertIn(menu.selected, [i for i, _ in menu.option_rects])
            self.assertLess(menu.option_rects[-1][1].bottom, menu.RECT.bottom - 28)
        menu.handle_events(key(pygame.K_ESCAPE))
        self.assertIs(self.game.get_active_state(), town)
        self.assertEqual(len(player.inventory), 2 * len(ITEM_TEMPLATES))


class MapTests(GameTestCase):
    def test_m_toggles_the_map_without_stopping_play(self):
        self.game.context.game_map = GameMap(800, 600, 9, 11, "WEST")
        state = create_state("EXPLORING", self.game)
        corner = pygame.Rect(610, 10, 180, 150)
        shown = self.picture(state, corner)
        state.handle_events(key(pygame.K_m))
        hidden = self.picture(state, corner)
        self.assertNotEqual(shown, hidden)
        # The choice is remembered after a fight rebuilds the screen
        again = create_state("EXPLORING", self.game)
        self.assertEqual(self.picture(again, corner), hidden)

    def picture(self, state, rect):
        state.draw(self.game.virtual_screen)
        return pygame.image.tobytes(self.game.virtual_screen.subsurface(rect), "RGB")
