# legacy_states.py
"""The states between heroes: death, choosing an heir, and the end of the saga."""
import random
import pygame
import constants as C
from factories import FLAVOR, TUNING
from gene import StatGene
from legacy_ui import draw_centered, draw_person_card
from states import STATE_MAP, GameplayState


class LegacyState(GameplayState):
    """Shared fonts for the family screens."""

    def __init__(self, game):
        super().__init__(game)
        self.font_title = pygame.font.Font(None, C.FONT_SIZE_TITLE)
        self.font_small = pygame.font.Font(None, 22)


class GameOverState(LegacyState):
    """A hero has died. Shows the epitaph, then moves on to the heirs, if any."""

    def __init__(self, game):
        super().__init__(game)
        enemy = self.context.active_enemy
        enemy_name = enemy.name if enemy else "staircase"
        self.context.fate = f"Killed by: {enemy_name}"
        self.epitaph = random.choice(FLAVOR["epitaphs"]).format(enemy=enemy_name)

    def handle_events(self, event):
        super().handle_events(event)
        if event.type == pygame.KEYDOWN:
            self.done = True
            can_continue = self.context.can_continue()
            self.next_state = "HEIR_CHOICE" if can_continue else "SAGA_END"

    def draw(self, screen):
        screen.fill((15, 10, 15))
        name = f"{self.player.first_name} {self.player.family_name}"
        draw_centered(screen, self.font_title, f"Here lies {name}", 180)
        draw_centered(screen, self.font_text, self.epitaph, 250, C.GRAY)
        if self.context.can_continue():
            message = "The curse would like to meet your children."
        elif self.player.children:
            message = "The curse has run out of patience, and generations."
        else:
            message = "You left no children. The curse finds this very efficient."
        draw_centered(screen, self.font_text, message, 330)
        draw_centered(screen, self.font_text, "Press any key", 500, C.GRAY)


class HeirChoiceState(LegacyState):
    """Choose which child carries on, after a death or a retirement."""

    CARD_WIDTH = 185
    CARD_HEIGHT = 380

    def __init__(self, game):
        super().__init__(game)
        self.heirs = self.player.children
        self.retired = self.player.health > 0
        # Retirement can be called off, unless the hero is out of expeditions
        self.can_cancel = self.retired and not self.context.must_retire()
        self.selected = 0
        gap = 10
        total = len(self.heirs) * (self.CARD_WIDTH + gap) - gap
        left = (C.INTERNAL_WIDTH - total) // 2
        self.rects = [
            pygame.Rect(
                left + i * (self.CARD_WIDTH + gap),
                130,
                self.CARD_WIDTH,
                self.CARD_HEIGHT,
            )
            for i in range(len(self.heirs))
        ]
        self.best_stats = {}
        if len(self.heirs) > 1:
            for heir in self.heirs:
                for gene in heir.genome.values():
                    if isinstance(gene, StatGene):
                        best = self.best_stats.get(gene.gene_id, 0)
                        self.best_stats[gene.gene_id] = max(best, gene.value)

    def handle_events(self, event):
        super().handle_events(event)
        if event.type == pygame.MOUSEBUTTONDOWN:
            for i, rect in enumerate(self.rects):
                if rect.collidepoint(event.pos):
                    self.selected = i
        if event.type != pygame.KEYDOWN:
            return
        number = event.key - pygame.K_1
        if event.key in (pygame.K_LEFT, pygame.K_a):
            self.selected = (self.selected - 1) % len(self.heirs)
        elif event.key in (pygame.K_RIGHT, pygame.K_d):
            self.selected = (self.selected + 1) % len(self.heirs)
        elif 0 <= number < len(self.heirs):
            self.selected = number
        elif event.key == pygame.K_RETURN:
            self.context.continue_as(self.heirs[self.selected], self.retired)
            self.done = True
            self.next_state = "TOWN"
        elif event.key == pygame.K_ESCAPE and self.can_cancel:
            self.done = True
            self.next_state = "TOWN"

    def draw(self, screen):
        screen.fill((25, 20, 30))
        draw_centered(screen, self.font_title, "Who carries the curse?", 25)
        if self.retired:
            text = "Retiring: your heir gets all your gold and your weapon."
        else:
            text = "You died: half the gold survives. The weapon does not."
        draw_centered(screen, self.font_text, text, 75, C.GRAY)
        for i, (heir, rect) in enumerate(zip(self.heirs, self.rects)):
            draw_person_card(
                screen,
                rect,
                f"{i + 1}. {heir.first_name}",
                heir.genome,
                self.font_small,
                notes=[f"Max health {heir.max_health}"],
                selected=i == self.selected,
                best_stats=self.best_stats,
            )
        hint = "Arrows or 1-4 to compare, Enter to choose"
        if self.can_cancel:
            hint += ", Esc to keep adventuring"
        draw_centered(screen, self.font_text, hint, 545)


class SagaEndState(LegacyState):
    """The family chronicle, shown when the saga is won or lost."""

    def __init__(self, game):
        super().__init__(game)
        self.won = self.context.saga_won
        if self.won:
            self.context.fate = "Broke the curse. Unbearable about it."
        self.context.register_ancestor(self.player)

    def handle_events(self, event):
        super().handle_events(event)
        if event.type == pygame.KEYDOWN:
            self.done = True
            self.next_state = "MAIN_MENU"

    def draw(self, screen):
        screen.fill((15, 10, 15))
        family = self.player.family_name
        title = f"The {family}s are free" if self.won else f"The {family}s are finished"
        draw_centered(
            screen, self.font_title, title, 50, C.GOLD if self.won else C.WHITE
        )
        y = 130
        for node in self.context.family_tree:
            line = f"{node['generation']}. {node['first_name']} - {node.get('fate', 'Fate unknown')}"
            draw_centered(screen, self.font_text, line, y)
            y += 40
        seals = f"Seals broken: {self.context.seals}/{TUNING['saga']['seals']}"
        draw_centered(screen, self.font_text, seals, y + 15, C.GOLD)
        draw_centered(screen, self.font_text, "Press any key", 540, C.GRAY)


# Registered here because states.py cannot import this file without a cycle
STATE_MAP.update(
    {
        "GAME_OVER": GameOverState,
        "HEIR_CHOICE": HeirChoiceState,
        "SAGA_END": SagaEndState,
    }
)
