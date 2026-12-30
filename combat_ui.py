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
from trait_moves import moves_for
from ui_elements import wrap_text

LOG_TOP = 292
LOG_LINES = 4
MENU_TOP = 386
MENU_ROW = 42
MENU_ROWS = 5
MENU_COLUMN = 392
CARDS_LEFT = 285
UNAVAILABLE = (95, 95, 95)


class CombatFonts:
    def __init__(self):
        self.small = pygame.font.Font(None, 19)
        self.text = pygame.font.Font(None, C.FONT_SIZE_LOG)
        self.label = pygame.font.Font(None, 25)
        self.title = pygame.font.Font(None, C.FONT_SIZE_TITLE)


def describe_attack(combat, kind):
    odds = attack_odds(combat.player, combat.active_enemy, kind)
    text = f"{odds['low']}-{odds['high']} damage, {odds['hit']}% to hit"
    if odds["crit"]:
        text += f", {odds['crit']}% crit"
    return text


def _describe_defend(combat):
    attackers = [
        e for e in combat.enemies if e.next_action in ("normal", "vicious_bite")
    ]
    parts = []
    if attackers:
        full = sum(e.next_damage for e in attackers)
        reduced = sum(
            damage_after_defending(combat.player, e.next_damage) for e in attackers
        )
        parts.append(f"Take up to {reduced}, not {full}")
    countered = sum(e.next_action in COUNTERED_BY_DEFENDING for e in combat.enemies)
    if countered:
        parts.append(f"counters {countered}")
    parts.append("+2 stamina")
    text = ", ".join(parts)
    return text[0].upper() + text[1:]


def _describe_potion(combat):
    potion = combat.find_potion()
    if potion and combat.player.trait_effect("potions_useless"):
        return "Bloodthirsty: potions do nothing"
    if potion:
        return f"+{combat.potion_healing(potion)} health. Uses your turn"
    return "None left"


def _describe_swap(combat):
    weapon = combat.next_weapon()
    if not weapon:
        return "No other weapon"
    bonus = combat.player.weapon_bonus(weapon)
    low, high = (base + bonus for base in weapon.base_damage)
    return f"To {weapon.name}, {low}-{high}. 1 stamina, free turn"


def build_menu(combat):
    """Returns (label, effect, is_available) for each move, in key order."""
    player = combat.player
    cost = player.power_attack_cost
    power_text = describe_attack(combat, "power")
    if combat.active_enemy.next_action in INTERRUPTED_BY_POWER:
        power_text += ". Interrupts"
    can_flee = not player.trait_effect("cannot_flee")
    flee_text = "They move first, then heal up while you're gone"
    menu = [
        ("Attack", describe_attack(combat, "normal"), True),
        (f"Power Attack ({cost} stamina)", power_text, combat.stamina >= cost),
        ("Defend", _describe_defend(combat), True),
        (
            f"Potion (have {combat.count_potions()})",
            _describe_potion(combat),
            combat.can_drink(),
        ),
        (
            "Swap weapon",
            _describe_swap(combat),
            bool(combat.next_weapon()) and combat.stamina >= 1,
        ),
        ("Flee", flee_text if can_flee else "Too brave", can_flee),
    ]
    for trait_id, move in moves_for(player):
        used = trait_id in combat.used_moves
        effect = "Used. Once per fight" if used else move.describe(combat)
        available = combat.can_use_trait_move(trait_id, move)
        menu.append((f"{move.name} (once)", effect, available))
    return [
        (f"[{i + 1}] {label}", effect, available)
        for i, (label, effect, available) in enumerate(menu)
    ]


def draw_bar(screen, font, rect, value, maximum, color, label):
    pygame.draw.rect(screen, (120, 120, 120), rect)
    filled = rect.copy()
    filled.width = int(rect.width * max(0, value) / max(1, maximum))
    pygame.draw.rect(screen, color, filled)
    text = font.render(f"{label}{value}/{maximum}", True, C.BLACK)
    screen.blit(text, text.get_rect(center=rect.center))


def draw_hero(screen, combat, fonts):
    player = combat.player
    screen.blit(fonts.label.render(player.first_name, True, C.WHITE), (20, 12))
    bar = pygame.Rect(20, 38, 240, 22)
    draw_bar(
        screen, fonts.text, bar, player.health, player.max_health, C.GREEN, "Health "
    )
    bar = pygame.Rect(20, 65, 240, 22)
    draw_bar(
        screen,
        fonts.text,
        bar,
        combat.stamina,
        player.max_stamina,
        C.BLUE,
        "Stamina ",
    )
    traits = [g.name for g in player.get_trait_genes() if g.is_expressed]
    lines = [
        (player.equipped_weapon.name, C.GRAY),
        (f"Gold {player.gold}", C.GOLD),
        (", ".join(traits), C.YELLOW),
    ]
    for i, (line, color) in enumerate(lines):
        screen.blit(fonts.text.render(line, True, color), (20, 95 + i * 21))
    sprite = pygame.transform.scale(player.image, (80, 80))
    screen.blit(sprite, (100, 185))


def card_rects(count):
    """Where each enemy's card goes: fewer enemies get wider cards."""
    space = C.INTERNAL_WIDTH - CARDS_LEFT - 5
    width = space // count - 5
    return [
        pygame.Rect(CARDS_LEFT + i * (width + 5), 5, width, 280) for i in range(count)
    ]


def draw_enemy(screen, combat, enemy, rect, fonts):
    is_target = enemy is combat.active_enemy
    pygame.draw.rect(screen, (45, 25, 25) if is_target else (28, 20, 22), rect)
    border = C.WHITE if is_target else (90, 60, 60)
    pygame.draw.rect(screen, border, rect, 3 if is_target else 1)
    x, width = rect.x + 9, rect.width - 18

    fits = fonts.text.size(enemy.name)[0] <= width
    name_font = fonts.text if fits else fonts.small
    screen.blit(name_font.render(enemy.name, True, C.WHITE), (x, rect.y + 8))
    bar = pygame.Rect(x, rect.y + 28, width, 18)
    draw_bar(screen, fonts.small, bar, enemy.health, enemy.max_health, C.RED, "")

    y = rect.y + 54
    label = fonts.text.render(f"Next: {LABELS[enemy.next_action]}", True, C.YELLOW)
    screen.blit(label, (x, y))
    y += 20
    odds = attack_odds(enemy, combat.player, enemy.next_action)
    for line in wrap_text(describe(enemy, odds["hit"]), fonts.small, width):
        screen.blit(fonts.small.render(line, True, C.WHITE), (x, y))
        y += 16
    status = []
    if enemy.is_guarding:
        status.append("GUARDING")
    if enemy.off_balance:
        status.append("OFF BALANCE")
    if combat.player.has_trait("second_sight"):
        status.append(f"Then: {LABELS[enemy.following_action]}")
    for line in status:
        screen.blit(fonts.small.render(line, True, C.GOLD), (x, y + 2))
        y += 16
    sprite = pygame.transform.scale(enemy.image, (74, 74))
    screen.blit(sprite, sprite.get_rect(midbottom=(rect.centerx, rect.bottom - 6)))


def draw_log(screen, combat, fonts):
    """The latest messages, newest at the bottom."""
    lines = []
    for message in combat.combat_log[-10:]:
        lines += wrap_text(message, fonts.text, C.INTERNAL_WIDTH - 40)
    # Results of a win can run long, and there is no menu to leave room for
    count = 12 if combat.phase == "VICTORY" else LOG_LINES
    for i, text in enumerate(lines[-count:]):
        is_last = i == min(count, len(lines)) - 1
        color = C.WHITE if is_last else C.GRAY
        screen.blit(fonts.text.render(text, True, color), (20, LOG_TOP + i * 22))


def draw_menu(screen, combat, fonts):
    for i, (label, effect, available) in enumerate(build_menu(combat)):
        x = 15 + (i // MENU_ROWS) * MENU_COLUMN
        y = MENU_TOP + (i % MENU_ROWS) * MENU_ROW
        color = C.WHITE if available else UNAVAILABLE
        screen.blit(fonts.label.render(label, True, color), (x, y))
        effect_color = C.GRAY if available else UNAVAILABLE
        screen.blit(fonts.small.render(effect, True, effect_color), (x + 28, y + 19))
    if len(combat.enemies) > 1:
        hint = fonts.small.render("Left/Right: choose target", True, C.YELLOW)
        screen.blit(hint, hint.get_rect(bottomright=(790, 595)))


def draw_combat(screen, combat, fonts):
    screen.fill((15, 12, 18))
    panel = pygame.Rect(0, MENU_TOP - 8, C.INTERNAL_WIDTH, C.INTERNAL_HEIGHT)
    pygame.draw.rect(screen, (24, 24, 34), panel)
    draw_hero(screen, combat, fonts)
    draw_log(screen, combat, fonts)
    if combat.phase == "VICTORY":
        draw_centered(screen, fonts.title, "VICTORY", 130, C.GOLD)
        draw_centered(screen, fonts.label, "Press Space to continue", 180)
        return
    for enemy, rect in zip(combat.enemies, card_rects(max(1, len(combat.enemies)))):
        draw_enemy(screen, combat, enemy, rect, fonts)
    if combat.current_turn == "PLAYER":
        draw_menu(screen, combat, fonts)
