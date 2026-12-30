"""Tests for the family loop: inheritance, children, heirs and the ending."""

from unittest import mock

import pygame

import main
from factories import GENE_TEMPLATES, ITEM_TEMPLATES, TUNING
from gamemap import GameMap
from gene import breed_genomes, make_stat, make_trait
from states import create_state
from tests.helpers import GameTestCase, find_suitor, key, make_hero


def breed(a, b):
    return breed_genomes(a, b, GENE_TEMPLATES, 0, 0)


class InheritanceTests(GameTestCase):
    def test_child_gets_one_allele_from_each_parent(self):
        tmpl = GENE_TEMPLATES["strength"]
        a = {"strength": make_stat(tmpl, (1, 2))}
        b = {"strength": make_stat(tmpl, (8, 9))}
        for _ in range(50):
            alleles = breed(a, b)["strength"].alleles
            self.assertIn(alleles[0], (1, 2))
            self.assertIn(alleles[1], (8, 9))

    def test_recessive_trait_skips_a_generation(self):
        tmpl = GENE_TEMPLATES["bloodthirsty"]
        full = {"bloodthirsty": make_trait(tmpl, 2)}
        carrier = breed(full, {})
        self.assertFalse(carrier["bloodthirsty"].is_expressed)
        self.assertTrue(breed(full, full)["bloodthirsty"].is_expressed)
        hero = make_hero()
        hero.genome.update(carrier)
        self.assertFalse(hero.has_trait("bloodthirsty"))
        self.assertEqual(hero.trait_effect("life_steal"), 0)


class FamilyTests(GameTestCase):
    def setUp(self):
        super().setUp()
        self.context = self.game.context
        self.player = self.context.player

    def marry(self):
        suitor = find_suitor(self.context)
        self.assertTrue(suitor.accept_proposal(self.context.player))
        self.context.player.spouse = {"name": suitor.name}
        return suitor

    def explore(self, cleared):
        self.context.game_map = GameMap(800, 600, 6, 8, "WEST")
        for room in list(self.context.game_map.rooms.values())[:cleared]:
            room.is_cleared = True
        self.context.finish_expedition()

    def test_safe_return_brings_a_child(self):
        self.explore(3)
        self.assertEqual(self.player.children, [])  # Not married yet
        self.marry()
        self.player.health = 5
        self.explore(3)
        self.assertEqual(len(self.player.children), 1)
        self.assertEqual(self.player.health, self.player.max_health)

    def test_door_hopping_earns_nothing(self):
        self.marry()
        self.player.health = 5
        self.explore(0)
        self.assertEqual((self.player.expeditions, self.player.health), (0, 5))
        self.explore(1)
        self.assertEqual((self.player.expeditions, len(self.player.children)), (1, 0))

    def die(self):
        self.player = self.context.player
        self.player.health = 0
        state = create_state("GAME_OVER", self.game)
        state.draw(self.game.virtual_screen)
        state.handle_events(key(pygame.K_SPACE))
        return state.next_state

    def test_childless_death_ends_the_saga(self):
        self.assertEqual(self.die(), "SAGA_END")
        end = create_state("SAGA_END", self.game)
        end.draw(self.game.virtual_screen)
        self.assertEqual(len(self.context.family_tree), 1)

    def test_death_lets_you_choose_an_heir(self):
        self.marry()
        self.explore(3)
        self.explore(3)
        self.player.gold = 101
        chosen = self.player.children[1]
        self.assertEqual(self.die(), "HEIR_CHOICE")
        choice = create_state("HEIR_CHOICE", self.game)
        choice.draw(self.game.virtual_screen)
        choice.handle_events(key(pygame.K_ESCAPE))  # Death can't be cancelled
        self.assertFalse(choice.done)
        choice.handle_events(key(pygame.K_2))
        choice.handle_events(key(pygame.K_RETURN))
        self.assertIs(self.context.player, chosen)
        self.assertEqual(chosen.gold, 50)
        self.assertEqual(chosen.equipped_weapon.item_id, "kitchen_knife")
        self.assertEqual(self.context.generation, 2)

    def test_retiring_passes_on_more(self):
        self.marry()
        self.explore(3)
        self.player.gold = 101
        choice = create_state("HEIR_CHOICE", self.game)
        choice.handle_events(key(pygame.K_RETURN))
        self.assertEqual(self.context.player.gold, 101)
        self.assertEqual(self.context.player.equipped_weapon.item_id, "broadsword")

    def test_last_expedition_forces_retirement(self):
        self.marry()
        for _ in range(TUNING["expedition"]["max_expeditions"]):
            self.assertFalse(self.context.must_retire())
            self.explore(3)
        self.assertTrue(self.context.must_retire())
        self.assertFalse(create_state("HEIR_CHOICE", self.game).can_cancel)

    def test_seven_generations_then_the_end(self):
        for generation in range(1, 8):
            self.player = self.context.player
            self.assertEqual(self.context.generation, generation)
            self.marry()
            self.explore(3)
            expected = "HEIR_CHOICE" if generation < 7 else "SAGA_END"
            self.assertEqual(self.die(), expected)
            if generation < 7:
                choice = create_state("HEIR_CHOICE", self.game)
                choice.handle_events(key(pygame.K_RETURN))

    def test_only_suitors_marry(self):
        for npc in self.context.get_npcs("Town"):
            npc.relationship = 100
            self.assertEqual(npc.can_receive_proposal(), npc.npc_type == "suitor")

    def test_choosing_a_gift(self):
        town = create_state("TOWN", self.game)
        suitor = find_suitor(self.context)
        suitor.wants, suitor.relationship = "goblin_ear", 25
        town.nearby_npc = suitor
        self.player.inventory = [ITEM_TEMPLATES[i] for i in ("crude_axe", "goblin_ear")]
        self.game.state_stack = [town]
        town.handle_events(key(pygame.K_g))
        menu = self.game.get_active_state()
        menu.draw(self.game.virtual_screen)
        menu.handle_events(key(pygame.K_2))  # The second kind of item
        self.assertIs(self.game.get_active_state(), town)
        self.assertGreaterEqual(suitor.relationship, 55)
        self.assertEqual([i.item_id for i in self.player.inventory], ["crude_axe"])
        town.draw(self.game.virtual_screen)

    def test_family_survives_a_save(self):
        suitor = self.marry()
        self.explore(3)
        self.game.state_stack = [create_state("TOWN", self.game)]
        self.game.save_game_data()
        fresh = main.Game()
        fresh.load_and_start_from_save()
        self.assertEqual(fresh.context.get_spouse().name, suitor.name)
        child, loaded = self.player.children[0], fresh.context.player.children[0]
        self.assertEqual(loaded.to_dict(), child.to_dict())
        self.assertEqual(fresh.context.player.expeditions, 1)

    def test_old_married_save_gets_its_spouse(self):
        self.player.spouse = {"name": "Emma"}
        self.context.load_npcs({})
        self.assertEqual(self.context.get_spouse().name, "Emma")
        self.explore(3)
        self.assertEqual(len(self.player.children), 1)


class CombatTests(GameTestCase):
    def setUp(self):
        super().setUp()
        self.player = self.game.context.player

    def add_trait(self, trait_id):
        self.player.genome[trait_id] = make_trait(GENE_TEMPLATES[trait_id], 2)

    def test_power_attack_costs_stamina(self):
        combat = self.start_combat()
        combat.active_enemy.health = 10**6
        combat.stamina = 1
        combat.handle_events(key(pygame.K_2))
        self.assertEqual(combat.current_turn, "PLAYER")
        combat.stamina = 2
        combat.handle_events(key(pygame.K_2))
        self.assertEqual((combat.stamina, combat.current_turn), (0, "ENEMY"))

    def test_fleeing_moves_player_clear(self):
        combat = self.start_combat()
        self.game.context.active_enemy.next_action = "wind_up"
        combat.handle_events(key(pygame.K_6))
        self.assertEqual((combat.done, combat.next_state), (True, "EXPLORING"))
        self.assertEqual(self.player.health, self.player.max_health)
        exploring = create_state("EXPLORING", self.game)
        hits = pygame.sprite.spritecollide(
            self.player, exploring.current_room.enemies, False
        )
        self.assertEqual(hits, [])

    def test_brave_cannot_flee(self):
        self.add_trait("brave")
        combat = self.start_combat()
        combat.handle_events(key(pygame.K_6))
        self.assertFalse(combat.done)

    def test_greedy_hero_stays_until_room_is_clear(self):
        self.add_trait("avaricious")
        self.start_combat()
        exploring = create_state("EXPLORING", self.game)
        room = exploring.current_room
        for enemy in room.enemies:
            enemy.speed = 0
        self.player.rect.right = 800
        exploring.update(0)
        self.assertIs(exploring.current_room, room)
        for enemy in list(room.enemies):
            enemy.kill()
        self.player.rect.right = 800
        exploring.update(0)
        self.assertIsNot(exploring.current_room, room)

    def test_bloodthirsty_heals_and_ignores_potions(self):
        self.add_trait("bloodthirsty")
        combat = self.start_combat()
        self.player.health = 10
        self.assertFalse(ITEM_TEMPLATES["healing_potion"].use(self.player))
        hit = {"type": "hit", "damage": 20, "message": "Hit"}
        with mock.patch("combat_state.resolve_attack", return_value=hit):
            combat.handle_events(key(pygame.K_1))
        self.assertEqual(self.player.health, 14)

    def test_second_sight_costs_health(self):
        before = self.player.derive_max_health()
        self.add_trait("second_sight")
        self.assertEqual(self.player.derive_max_health(), int(before * 0.85))
        self.start_combat().draw(self.game.virtual_screen)

    def test_every_dungeon_has_one_warden(self):
        for _ in range(20):
            rooms = GameMap(800, 600, 6, 8, "WEST").rooms
            bosses = [c for c, r in rooms.items() for e in r.enemies if e.is_boss]
            self.assertEqual(len(bosses), 1)
            self.assertNotEqual(bosses[0], (0, 0))

    def beat_boss(self):
        context = self.game.context
        context.game_map = GameMap(800, 600, 6, 8, "WEST", depth=context.depth)
        rooms = context.game_map.rooms
        coords, boss = next(
            (c, e) for c, r in rooms.items() for e in r.enemies if e.is_boss
        )
        context.game_map.current_room_coords = coords
        context.active_enemy = boss
        combat = create_state("COMBAT", self.game)
        boss.health = 0
        combat.update(0)
        combat.handle_events(key(pygame.K_SPACE))
        return boss, combat.next_state

    def test_three_seals_win_the_saga(self):
        healths = []
        for name, state in (
            ("Warden", "OVERWORLD"),
            ("Warden", "OVERWORLD"),
            ("Curse", "SAGA_END"),
        ):
            boss, next_state = self.beat_boss()
            self.assertEqual((boss.name, next_state), (name, state))
            healths.append(boss.max_health)
        self.assertEqual(healths, sorted(set(healths)))  # Each one is tougher
        self.assertEqual(self.player.expeditions, 2)
        end = create_state("SAGA_END", self.game)
        end.draw(self.game.virtual_screen)
        self.assertTrue(end.won)

    def test_seals_and_depth_survive_a_save(self):
        self.beat_boss()
        self.start_combat()
        context = self.game.context
        context.game_map = GameMap(800, 600, 6, 8, "WEST", depth=context.depth)
        before = context.game_map.to_dict()
        self.game.state_stack = [create_state("EXPLORING", self.game)]
        self.game.save_game_data()
        fresh = main.Game()
        fresh.load_and_start_from_save()
        self.assertEqual(fresh.context.seals, 1)
        self.assertEqual(fresh.context.game_map.to_dict(), before)
