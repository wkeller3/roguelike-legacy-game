"""Plays the real game with key presses: town, dungeon, fights, and home."""

import collections
import random
from unittest import mock

import pygame

from states import create_state
from tests.helpers import GameTestCase, find_suitor, key, make_hero

WALK = {
    (1, 0): pygame.K_RIGHT,
    (-1, 0): pygame.K_LEFT,
    (0, 1): pygame.K_DOWN,
    (0, -1): pygame.K_UP,
}


class PlaythroughTests(GameTestCase):
    def setUp(self):
        super().setUp()
        random.seed(11)
        self.held = collections.defaultdict(bool)
        patcher = mock.patch("pygame.key.get_pressed", return_value=self.held)
        patcher.start()
        self.addCleanup(patcher.stop)

    def step(self, press=None, walk=()):
        """One frame of the main loop."""
        self.held.clear()
        for direction in walk:
            self.held[WALK[direction]] = True
        state = self.game.get_active_state()
        if press:
            state.handle_events(key(press))
        state.update(1 / 60)
        if state.done:
            self.game.flip_state()
        self.game.get_active_state().draw(self.game.virtual_screen)
        return type(self.game.get_active_state()).__name__

    def walk_until(self, direction, target, limit=400):
        for _ in range(limit):
            if self.step(walk=[direction]) == target:
                return
        self.fail(f"Never reached {target}")

    def fight(self):
        for _ in range(500):
            won = self.game.get_active_state().phase == "VICTORY"
            press = pygame.K_SPACE if won else pygame.K_1
            if self.step(press=press) != "CombatState":
                return
        self.fail("The fight never ended")

    def clear_room(self):
        context = self.game.context
        room = context.game_map.get_current_room()
        if room.has_event:
            self.visit_event(room)
            return
        for _ in range(3000):
            enemies = context.game_map.get_current_room().enemies
            if not enemies:
                self.step()
                return
            me = context.player.rect
            it = next(iter(enemies)).rect
            walk = []
            if abs(it.centerx - me.centerx) > 5:
                walk.append((1 if it.centerx > me.centerx else -1, 0))
            if abs(it.centery - me.centery) > 5:
                walk.append((0, 1 if it.centery > me.centery else -1))
            if self.step(walk=walk) == "CombatState":
                self.fight()
        self.fail("The room was never cleared")

    def visit_event(self, room):
        for _ in range(400):
            me, it = self.game.context.player.rect, room.event_marker.rect
            walk = []
            if abs(it.centerx - me.centerx) > 5:
                walk.append((1 if it.centerx > me.centerx else -1, 0))
            if abs(it.centery - me.centery) > 5:
                walk.append((0, 1 if it.centery > me.centery else -1))
            if self.step(walk=walk) == "EventState":
                self.step(press=pygame.K_3)
                self.assertEqual(self.step(press=pygame.K_SPACE), "ExploringState")
                self.assertTrue(room.is_cleared)
                return
        self.fail("Never reached the event")

    def change_room(self, direction):
        game_map = self.game.context.game_map
        start = game_map.current_room_coords
        for _ in range(400):
            state = self.step(walk=[direction])
            if state == "CombatState":
                self.fight()
            elif state == "EventState":  # Walked into it on the way through
                self.step(press=pygame.K_3)
                self.step(press=pygame.K_SPACE)
            if game_map.current_room_coords != start:
                return
        self.fail("Never left the room")

    def test_expedition_and_home_with_a_child(self):
        context = self.game.context
        context.start_new_family(make_hero(strength=20, dexterity=20))
        player = context.player
        player.max_health = player.health = 5000
        suitor = find_suitor(context)
        suitor.accept_proposal(player)
        player.spouse = {"name": suitor.name}
        self.game.state_stack = [create_state("TOWN", self.game)]

        self.walk_until((1, 0), "OverworldState")
        self.walk_until((1, 0), "ExploringState")
        self.clear_room()
        path = []
        seen = {(0, 0)}
        while context.game_map.count_cleared_rooms() < 6:
            here = context.game_map.current_room_coords
            # Explore depth first, staying out of the Warden's room
            for step in WALK:
                there = (here[0] + step[0], here[1] + step[1])
                room = context.game_map.rooms.get(there)
                if room and there not in seen:
                    if not any(e.is_boss for e in room.enemies):
                        break
            else:
                self.change_room(tuple(-c for c in path.pop()))
                continue
            seen.add(there)
            path.append(step)
            self.change_room(step)
            self.clear_room()
        while path:
            self.change_room(tuple(-c for c in path.pop()))
        self.walk_until((-1, 0), "OverworldState")
        self.assertEqual(len(player.children), 1)
        self.walk_until((-1, 0), "TownState")

        self.assertEqual(self.step(press=pygame.K_r), "HeirChoiceState")
        self.assertEqual(self.step(press=pygame.K_RETURN), "TownState")
        self.assertEqual(context.generation, 2)
        self.assertEqual(context.player.expeditions, 0)
