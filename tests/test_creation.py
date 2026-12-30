"""Plays through the character creation screen with real clicks."""

import pygame

from states import create_state
from tests.helpers import GameTestCase, key


class CreationTests(GameTestCase):
    def click(self, state, rect):
        event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center)
        state.handle_events(event)

    def test_every_trait_can_be_picked_and_later_input_is_ignored(self):
        for picked in range(5):
            data = self.game.load_char_creation_data()
            state = create_state("CHAR_CREATION", self.game, initial_data=data)
            ui = data["ui_elements"]
            for box, letter in (("name_box", "B"), ("family_name_box", "T")):
                self.click(state, ui[box])
                state.handle_events(key(pygame.K_b, letter))
            while data["points_to_spend"]:
                self.click(state, ui["strength_plus"].rect)
            for _ in range(picked):
                self.click(state, state.trait_rect)
            trait = state.traits[picked]
            state.update(0)
            self.click(state, ui["done_button"].rect)
            hero = self.game.context.player
            strength = hero.get_stat("strength")

            # The rest of the frame's input still arrives before the screen changes
            pos = ui["done_button"].rect.center
            state.handle_events(pygame.event.Event(pygame.MOUSEMOTION, pos=pos))
            self.click(state, ui["strength_minus"].rect)
            self.click(state, ui["done_button"].rect)
            state.draw(self.game.virtual_screen)

            self.assertEqual(state.next_state, "TOWN")
            self.assertIs(self.game.context.player, hero)
            self.assertEqual(hero.get_stat("strength"), strength)
            self.assertTrue(hero.has_trait(trait.gene_id))
