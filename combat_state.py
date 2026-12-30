# combat_state.py
"""Runs a fight against everyone in the room at once."""
import random
import pygame
import constants as C
from combat import (
    COUNTERED_BY_DEFENDING,
    INTERRUPTED_BY_POWER,
    damage_after_defending,
    resolve_attack,
)
from combat_ui import CombatFonts, draw_combat
from enemy_actions import perform_special
from factories import ITEM_TEMPLATES, TUNING
from item import Consumable, Weapon
from states import STATE_MAP, GameplayState, with_article
from trait_moves import moves_for

CONTINUE_KEYS = (pygame.K_SPACE, pygame.K_RETURN)


class CombatState(GameplayState):
    def __init__(self, game):
        super().__init__(game)
        self.fonts = CombatFonts()
        self.current_room = self.game_map.get_current_room()
        first = self.context.active_enemy
        others = [e for e in self.current_room.enemies if e is not first]
        in_room = first in self.current_room.enemies
        self.enemies = [first] + (others if in_room else [])
        self.target = 0
        for enemy in self.enemies:
            enemy.plan_combat()

        self.player.is_defending = False
        self.stamina = self.player.max_stamina
        self.used_moves = set()  # Trait moves already spent this fight
        self.foreseen = False
        self.waiting = []  # Enemies still to act this turn
        self.beat_boss = False
        self.current_turn = "PLAYER"
        self.phase = "ACTIVE"
        names = " and ".join(with_article(e.name) for e in self.enemies)
        self.combat_log = [f"You face {names}!"]

    @property
    def active_enemy(self):
        """The enemy the player is aiming at."""
        return self.enemies[self.target]

    def log(self, message):
        self.combat_log.append(message)

    # --- Player input ---

    def handle_events(self, event):
        super().handle_events(event)
        if event.type != pygame.KEYDOWN:
            return
        if self.phase == "VICTORY":
            # Not any key: mashing attack would skip the results
            if event.key in CONTINUE_KEYS:
                self._leave_victory()
        elif self.current_turn == "PLAYER":
            if event.key in (pygame.K_LEFT, pygame.K_a):
                self._aim(-1)
            elif event.key in (pygame.K_RIGHT, pygame.K_d, pygame.K_TAB):
                self._aim(1)
            else:
                self._choose_move(event.key)

    def _aim(self, step):
        self.target = (self.target + step) % len(self.enemies)

    def _choose_move(self, pressed):
        moves = [
            lambda: self._attack("normal"),
            self._power_attack,
            self._defend,
            self._drink_potion,
            self._swap_weapon,
            self._flee,
        ]
        for trait_id, move in moves_for(self.player):
            moves.append(lambda t=trait_id, m=move: self._use_trait_move(t, m))
        number = pressed - pygame.K_1
        if 0 <= number < len(moves):
            moves[number]()

    def strike(self, enemy, kind, always_hits=False):
        """One blow against one enemy."""
        result = resolve_attack(self.player, enemy, kind, always_hits=always_hits)
        self.log(f"{result['message']} ({enemy.name})")
        damage = result["damage"]
        enemy.health = max(0, enemy.health - damage)
        enemy.off_balance = False
        self._heal(int(damage * self.player.trait_effect("life_steal")))
        landed = result["type"] != "miss"
        if kind == "power" and landed and enemy.next_action in INTERRUPTED_BY_POWER:
            enemy.interrupt()
            self.log(f"You interrupt the {enemy.name}!")

    def _attack(self, kind):
        self.strike(self.active_enemy, kind)
        self._end_turn()

    def _power_attack(self):
        cost = self.player.power_attack_cost
        if self.stamina < cost:
            self.log("Too winded for heroics.")
            return
        self.stamina -= cost
        self._attack("power")

    def _defend(self):
        self.player.is_defending = True
        self.gain_stamina(1)
        self.log(f"{self.player.first_name} defends.")
        self._end_turn()

    def can_use_trait_move(self, trait_id, move):
        return trait_id not in self.used_moves and move.is_available(self)

    def _use_trait_move(self, trait_id, move):
        if not self.can_use_trait_move(trait_id, move):
            self.log(f"You can't use {move.name} now.")
            return
        self.used_moves.add(trait_id)
        move.use(self)
        self._end_turn()

    def find_potion(self):
        """The first healing potion in the bag, or None."""
        potions = (i for i in self.player.inventory if isinstance(i, Consumable))
        return next(potions, None)

    def count_potions(self):
        return sum(isinstance(i, Consumable) for i in self.player.inventory)

    def potion_healing(self, potion):
        """Health the potion would restore right now."""
        per_point = TUNING["hero"]["potion_heal_per_intelligence"]
        missing = self.player.max_health - self.player.health
        return min(missing, potion.healing_for(self.player, per_point))

    def can_drink(self):
        potion = self.find_potion()
        useless = self.player.trait_effect("potions_useless")
        return bool(potion) and not useless and self.potion_healing(potion) > 0

    def _drink_potion(self):
        if not self.can_drink():
            self.log("No potion would help right now.")
            return
        potion = self.find_potion()
        healing = self.potion_healing(potion)
        potion.use(self.player, TUNING["hero"]["potion_heal_per_intelligence"])
        self.player.inventory.remove(potion)
        self.log(f"You drink a potion: +{healing} health.")
        self._end_turn()

    def next_weapon(self):
        """The next weapon in the bag. Swapping repeatedly cycles through them."""
        weapons = (i for i in self.player.inventory if isinstance(i, Weapon))
        return next(weapons, None)

    def _swap_weapon(self):
        weapon = self.next_weapon()
        if not weapon or self.stamina < 1:
            self.log("You can't swap weapons right now.")
            return
        self.stamina -= 1
        self.player.equip(self.player.inventory.index(weapon))
        self.log(f"You switch to the {weapon.name}.")

    def _flee(self):
        """Escapes, after every enemy makes the move it had planned."""
        if self.player.trait_effect("cannot_flee"):
            self.log("Too brave to flee. Also too brave to think.")
            return
        self._take_enemy_turn()
        if self.player.health > 0:
            for enemy in self.enemies:
                enemy.health = enemy.max_health
            self.context.fled_combat = True
            self.context.set_notice("A tactical retreat. Very fast. Some screaming.", 3)
            self.done = True
            self.next_state = "EXPLORING"

    def _heal(self, amount):
        self.player.health = min(self.player.max_health, self.player.health + amount)

    def gain_stamina(self, amount):
        self.stamina = min(self.player.max_stamina, self.stamina + amount)

    # --- Turn order ---

    def _end_turn(self):
        self._remove_defeated()
        self.waiting = list(self.enemies)
        self.current_turn = "ENEMY"

    def update(self, dt):
        if self.phase == "VICTORY":
            return
        if self.player.health <= 0:
            self.done = True
            self.next_state = "GAME_OVER"
            return
        self._remove_defeated()
        if not self.enemies:
            self._win()
        elif self.current_turn == "ENEMY":
            # One enemy per frame, with a pause, so each move can be followed
            if self.waiting:
                pygame.time.wait(C.COMBAT_ENEMY_TURN_DELAY)
                self._act(self.waiting.pop(0))
            else:
                self._start_player_turn()

    def _start_player_turn(self):
        self.player.is_defending = False
        self.foreseen = False
        self.gain_stamina(1)
        self.current_turn = "PLAYER"

    def _take_enemy_turn(self):
        """Every enemy acts at once, without pauses."""
        for enemy in list(self.enemies):
            self._act(enemy)
        self.player.is_defending = False
        self.foreseen = False

    def _act(self, enemy):
        """Carries out the move an enemy was showing, then plans another."""
        action = enemy.next_action
        enemy.is_guarding = False
        if self.foreseen:
            enemy.off_balance = True
            self.log(f"You step around the {enemy.name}. It is off balance.")
        else:
            message = perform_special(action, self, enemy)
            if message:
                self.log(message)
            else:
                self._resolve_enemy_attack(enemy, action)
            if self.player.is_defending and action in COUNTERED_BY_DEFENDING:
                enemy.off_balance = True
                self.log(f"Countered! The {enemy.name} is off balance.")
        enemy.advance_plan()

    def _resolve_enemy_attack(self, enemy, attack_type):
        """Applies an enemy attack to the player, including any defense."""
        damage = enemy.next_damage
        result = resolve_attack(enemy, self.player, attack_type, damage)
        damage_taken = result["damage"]
        message = result["message"]
        if self.player.is_defending and damage_taken > 0:
            damage_taken = damage_after_defending(self.player, damage_taken)
            message += f" You block all but {damage_taken}."
        self.log(message)
        self.player.health = max(0, self.player.health - damage_taken)

    # --- Winning ---

    def dismiss(self, enemy):
        """Takes an enemy out of the fight and the room, without any loot."""
        self.enemies.remove(enemy)
        enemy.kill()
        self.target = max(0, min(self.target, len(self.enemies) - 1))

    def _remove_defeated(self):
        for enemy in [e for e in self.enemies if e.health <= 0]:
            self._collect_loot(enemy)
            self.beat_boss = self.beat_boss or enemy.is_boss
            self.dismiss(enemy)

    def _collect_loot(self, enemy):
        gold = random.randint(*enemy.gold_drop_range)
        gold = int(gold * (1 + self.player.trait_effect("gold_find_modifier")))
        self.player.gold += gold + enemy.stolen_gold
        returned = " and your stolen gold" if enemy.stolen_gold else ""
        self.log(f"The {enemy.name} is defeated! You find {gold} gold{returned}.")
        self.player.experience += enemy.max_health

        luck = self.player.get_stat("luck")
        luck_bonus = 1 + luck * TUNING["combat"]["loot_bonus_per_luck"]
        for drop in enemy.item_drops:
            if random.random() < drop["drop_chance"] * luck_bonus:
                item = ITEM_TEMPLATES[drop["item_id"]]
                self.player.inventory.append(item)
                self.log(f"You find {with_article(item.name)}!")

    def _win(self):
        self.phase = "VICTORY"
        if not self.current_room.enemies:
            gold = random.randint(*TUNING["rooms"]["clear_gold"])
            self.player.gold += gold
            self.current_room.is_cleared = True
            before = self.player.health
            share = TUNING["combat"]["room_clear_heal"]
            self._heal(int(self.player.max_health * share))
            healed = self.player.health - before
            self.log(f"Room cleared: you rest, +{healed} health, +{gold} gold.")
        if self.beat_boss:
            self.context.break_seal()

    def _leave_victory(self):
        self.done = True
        if self.context.saga_won:
            self.next_state = "SAGA_END"
        elif self.beat_boss:
            # Breaking a Seal ends the expedition, with no walk home
            self.context.exit_to_overworld_from = "Dungeon"
            self.context.overworld_entry_direction = self.game_map.entry_direction
            self.context.finish_expedition(broke_seal=True)
            retire = self.context.must_retire()
            self.next_state = "HEIR_CHOICE" if retire else "OVERWORLD"
        else:
            self.next_state = "EXPLORING"

    def draw(self, screen):
        draw_combat(screen, self, self.fonts)


# Registered here because states.py cannot import this file without a cycle
STATE_MAP["COMBAT"] = CombatState
