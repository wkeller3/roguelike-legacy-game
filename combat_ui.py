# combat_ui.py
"""Draws combat, including what every available move will do."""
import pygame
import constants as C
from combat import (
    COUNTERED_BY_DEFENDING,
    INTERRUPTED_BY_POWER,
    attack_odds,
    damage_after_defending,
)
from enemy_actions import LABELS, describe
from legacy_ui import draw_centered
from ui_elements import wrap_text

PANEL_TOP = 335
MENU_X = 385
LOG_WIDTH = MENU_X - 40


def describe_attack(combat, kind):
    odds = attack_odds(combat.player, combat.active_enemy, kind)
    text = f"{odds['low']}-{odds['high']} damage, {odds['hit']}% to hit"
    if odds["crit"]:
        text += f", {odds['crit']}% crit"
    return text


def build_menu(combat):
    """Returns (label, effect, is_available, is_recommended) for each move."""
    player, enemy = combat.player, combat.active_enemy
    action = enemy.next_action
    cost = player.power_attack_cost

    power_text = describe_attack(combat, "power")
    interrupts = action in INTERRUPTED_BY_POWER
    if interrupts:
        power_text += ". Interrupts!"

    counters = action in COUNTERED_BY_DEFENDING
    if action in ("normal", "vicious_bite"):
        reduced = damage_after_defending(player, enemy.next_damage)
        defend_text = f"Take {reduced} instead of {enemy.next_damage}. +2 stamina"
    else:
        defend_text = "+2 stamina"
    if counters:
        defend_text += ". Counters!"

    potion = combat.find_potion()
    potion_text = "None left"
    if potion and player.trait_effect("potions_useless"):
        potion_text = "Bloodthirsty: potions do nothing"
    elif potion:
        potion_text = f"+{combat.potion_healing(potion)} health. Uses your turn"

    weapon = combat.next_weapon()
    swap_text = "No other weapon"
    if weapon:
        bonus = player.weapon_bonus(weapon)
        low, high = (base + bonus for base in weapon.base_damage)
        swap_text = f"To {weapon.name}, {low}-{high}. 1 stamina, free turn"

    can_flee = not player.trait_effect("cannot_flee")
    flee_text = "Enemy moves first, then heals up while you're gone"
    return [
        ("[1] Attack", describe_attack(combat, "normal"), True, False),
        (
            f"[2] Power Attack ({cost} stamina)",
            power_text,
            combat.stamina >= cost,
            interrupts or enemy.is_guarding,
        ),
        ("[3] Defend", defend_text, True, counters),
        (
            f"[4] Potion (have {combat.count_potions()})",
            potion_text,
            combat.can_drink(),
            False,
        ),
        ("[5] Swap weapon", swap_text, bool(weapon) and combat.stamina >= 1, False),
        ("[6] Flee", flee_text if can_flee else "Too brave", can_flee, False),
    ]


def draw_bar(screen, font, rect, value, maximum, color, label):
    pygame.draw.rect(screen, (120, 120, 120), rect)
    filled = rect.copy()
    filled.width = int(rect.width * max(0, value) / max(1, maximum))
    pygame.draw.rect(screen, color, filled)
    text = font.render(f"{label} {value}/{maximum}", True, C.BLACK)
    screen.blit(text, text.get_rect(center=rect.center))


def draw_combatants(screen, combat, font, font_big):
    player, enemy = combat.player, combat.active_enemy
    weapon = player.equipped_weapon
    screen.blit(font_big.render(player.first_name, True, C.WHITE), (20, 15))
    bar = pygame.Rect(20, 45, 250, 22)
    draw_bar(screen, font, bar, player.health, player.max_health, C.GREEN, "Health")
    bar = pygame.Rect(20, 72, 250, 22)
    draw_bar(screen, font, bar, combat.stamina, player.max_stamina, C.BLUE, "Stamina")
    screen.blit(font.render(weapon.name, True, C.GRAY), (20, 100))
    screen.blit(font.render(f"Gold {player.gold}", True, C.GOLD), (20, 122))

    x = C.INTERNAL_WIDTH - 390
    if combat.phase != "ACTIVE":
        return
    screen.blit(font_big.render(enemy.name, True, C.WHITE), (x, 15))
    bar = pygame.Rect(x, 45, 370, 22)
    draw_bar(screen, font, bar, enemy.health, enemy.max_health, C.RED, "Health")
    y = 74
    for active, text in (
        (enemy.is_guarding, "GUARDING: only Power Attack gets through"),
        (enemy.off_balance, "OFF BALANCE: your next attack can't miss, +50%"),
    ):
        if active:
            screen.blit(font.render(text, True, C.GOLD), (x, y))
            y += 22

    box = pygame.Rect(x, y + 4, 370, 84)
    pygame.draw.rect(screen, (45, 25, 25), box)
    pygame.draw.rect(screen, C.RED, box, 1)
    title = font_big.render(f"Next: {LABELS[enemy.next_action]}", True, C.YELLOW)
    screen.blit(title, (x + 10, box.y + 8))
    odds = attack_odds(enemy, player, enemy.next_action)
    lines = wrap_text(describe(enemy, odds["hit"]), font, box.width - 20)
    for i, line in enumerate(lines[:2]):
        screen.blit(font.render(line, True, C.WHITE), (x + 10, box.y + 36 + i * 20))
    if player.has_trait("second_sight"):
        then = f"Then: {LABELS[enemy.following_action]}"
        screen.blit(font.render(then, True, C.GRAY), (x, box.bottom + 5))


def draw_log(screen, combat, font):
    """The latest messages, newest at the bottom."""
    lines = []
    for message in combat.combat_log[-8:]:
        lines.append([])
        lines[-1] = wrap_text(message, font, LOG_WIDTH)
    newest = len(lines) - 1
    flat = [(text, i == newest) for i, group in enumerate(lines) for text in group]
    for i, (text, is_new) in enumerate(flat[-11:]):
        color = C.WHITE if is_new else C.GRAY
        screen.blit(font.render(text, True, color), (20, PANEL_TOP + 12 + i * 22))


def draw_menu(screen, combat, font, font_big):
    y = PANEL_TOP + 10
    for label, effect, available, recommended in build_menu(combat):
        color = C.WHITE if available else (95, 95, 95)
        if available and recommended:
            color = C.GOLD
        screen.blit(font_big.render(label, True, color), (MENU_X, y))
        effect_color = C.GRAY if available else (95, 95, 95)
        screen.blit(font.render(effect, True, effect_color), (MENU_X + 30, y + 20))
        y += 42


def draw_combat(screen, combat, font, font_big, font_title):
    screen.fill((15, 12, 18))
    panel = pygame.Rect(0, PANEL_TOP, C.INTERNAL_WIDTH, C.INTERNAL_HEIGHT - PANEL_TOP)
    pygame.draw.rect(screen, (20, 20, 28), panel)
    draw_combatants(screen, combat, font, font_big)
    if combat.phase == "ACTIVE":
        sprite = pygame.transform.scale(combat.active_enemy.image, (120, 120))
        screen.blit(sprite, sprite.get_rect(centerx=C.INTERNAL_WIDTH - 205, y=208))
        hero = pygame.transform.scale(combat.player.image, (80, 80))
        screen.blit(hero, hero.get_rect(centerx=145, y=230))
    draw_log(screen, combat, font)
    if combat.phase == "VICTORY":
        draw_centered(screen, font_title, "VICTORY", 200, C.GOLD)
        draw_centered(screen, font_big, "Press Space to continue", 250)
    elif combat.current_turn == "PLAYER":
        draw_menu(screen, combat, font, font_big)
