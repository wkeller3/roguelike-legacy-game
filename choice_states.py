# choice_states.py
"""Pop-up lists: events in the dungeon, and choosing a gift in town."""
import pygame
import constants as C
from events import EVENTS, can_choose, resolve, success_chance
from states import STATE_MAP, GameplayState
from ui_elements import wrap_text

CONFIRM_KEYS = (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e)


class ChoiceState(GameplayState):
    """A window over the current screen with text and a list of options."""

    RECT = pygame.Rect(90, 60, 620, 480)  # At its tallest
    VISIBLE = 6
    ROW = 48

    def __init__(self, game, title, text):
        super().__init__(game)
        self.previous_state = game.state_stack[-1]
        self.title = title
        self.text = text
        self.selected = 0
        self.option_rects = []  # (option index, rect), for the mouse
        self.font_title = pygame.font.Font(None, C.FONT_SIZE_HEADER)
        self.font_small = pygame.font.Font(None, C.FONT_SIZE_LOG)

    def options(self):
        """Returns a list of (label, detail, is_available)."""
        raise NotImplementedError

    def choose(self, index):
        raise NotImplementedError

    def footer(self):
        return "Up/Down and Enter, or a number"

    def handle_events(self, event):
        super().handle_events(event)
        options = self.options()
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for index, rect in self.option_rects:
                if rect.collidepoint(event.pos):
                    self._pick(index)
                    return
        if event.type != pygame.KEYDOWN or not options:
            return
        number = event.key - pygame.K_1
        if event.key in (pygame.K_UP, pygame.K_w):
            self.selected = (self.selected - 1) % len(options)
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            self.selected = (self.selected + 1) % len(options)
        elif event.key in CONFIRM_KEYS:
            self._pick(self.selected)
        elif 0 <= number < min(9, len(options)):
            self._pick(number)

    def _pick(self, index):
        self.selected = index
        if self.options()[index][2]:
            self.choose(index)

    def draw(self, screen):
        self.previous_state.draw(screen)
        options = self.options()
        lines = wrap_text(self.text, self.font_text, self.RECT.width - 40)
        rows = min(len(options), self.VISIBLE)
        window = self.RECT.copy()
        window.height = min(110 + len(lines) * 26 + rows * self.ROW, window.height)
        window.centery = C.INTERNAL_HEIGHT // 2
        pygame.draw.rect(screen, (30, 30, 40), window)
        pygame.draw.rect(screen, C.WHITE, window, 2)
        x, y = window.x + 20, window.y + 18
        screen.blit(self.font_title.render(self.title, True, C.GOLD), (x, y))
        y += 40
        for line in lines:
            screen.blit(self.font_text.render(line, True, C.WHITE), (x, y))
            y += 26
        y += 14

        first = max(0, self.selected - self.VISIBLE + 1)
        self.option_rects = []
        for i in range(first, min(first + self.VISIBLE, len(options))):
            label, detail, available = options[i]
            rect = pygame.Rect(x - 8, y - 4, self.RECT.width - 24, self.ROW - 4)
            if i == self.selected:
                pygame.draw.rect(screen, (60, 60, 85), rect)
            color = C.WHITE if available else (110, 110, 110)
            text = self.font_text.render(f"{i + 1}. {label}", True, color)
            screen.blit(text, (x, y))
            screen.blit(self.font_small.render(detail, True, C.GRAY), (x + 24, y + 21))
            self.option_rects.append((i, rect))
            y += self.ROW
        footer = self.font_small.render(self.footer(), True, C.GRAY)
        screen.blit(footer, (x, window.bottom - 28))


class EventState(ChoiceState):
    """An event room: pick an option, then read what it did to you."""

    def __init__(self, game, room):
        event = EVENTS[room.event_id]
        tree = game.context.family_tree
        self.ancestor = tree[-1]["first_name"] if tree else "Great-Uncle Somebody"
        super().__init__(game, event["title"], self._fill(event["text"]))
        self.room = room
        self.choices = event["choices"]
        self.finished = False

    def _fill(self, text):
        return text.replace("{ancestor}", self.ancestor)

    def _detail(self, choice):
        parts = []
        if "cost" in choice:
            parts.append(f"Costs {choice['cost']} gold")
        if "cost_health" in choice:
            cost = int(self.player.max_health * choice["cost_health"])
            parts.append(f"Costs {cost} health")
        if "stat" in choice:
            chance = success_chance(self.player, choice)
            parts.append(f"{choice['stat'].capitalize()}: {chance}% chance")
        return ". ".join(parts) or "Safe"

    def options(self):
        if self.finished:
            return []
        return [
            (self._fill(c["text"]), self._detail(c), can_choose(self.player, c))
            for c in self.choices
        ]

    def choose(self, index):
        story, results = resolve(self.player, self.choices[index])
        self.text = " ".join([story] + [f"[{result}]" for result in results])
        self.room.finish_event()
        self.finished = True

    def handle_events(self, event):
        if self.finished:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                self.game.pop_state()
            return
        super().handle_events(event)

    def footer(self):
        return "Press Space to move on" if self.finished else super().footer()


class GiftState(ChoiceState):
    """Choose what to give somebody in town."""

    def __init__(self, game, npc):
        text = f"What would you like to part with? Fondness: {npc.relationship}"
        super().__init__(game, f"A gift for {npc.name}", text)
        self.npc = npc
        # One row per kind of item, however many are in the bag
        self.items = list({i.item_id: i for i in self.player.inventory}.values())

    def options(self):
        rows = []
        for item in self.items:
            count = self.player.inventory.count(item)
            detail = f"About +{self.npc.gift_value(item)} fondness"
            if item.item_id == self.npc.wants:
                detail += ". Exactly what they asked for"
            rows.append((f"{item.name} x{count}", detail, True))
        return rows

    def choose(self, index):
        item = self.items[index]
        _, delta = self.npc.give_gift(item)
        self.player.inventory.remove(item)
        self.game.pop_state()
        self.previous_state.show_gift_result(self.npc, item, delta)

    def handle_events(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_g):
            self.game.pop_state()
            return
        super().handle_events(event)

    def footer(self):
        return super().footer() + ". Esc to keep it all"


# Registered here because states.py cannot import this file without a cycle
STATE_MAP.update({"EVENT": EventState, "GIFT": GiftState})
