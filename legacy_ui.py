# legacy_ui.py
"""Drawing for the family screens: person cards for suitors and heirs."""
import pygame
import constants as C
from gene import StatGene, TraitGene
from trait_moves import TRAIT_MOVES
from ui_elements import wrap_text

LINE_HEIGHT = 20


def draw_centered(screen, font, text, y, color=C.WHITE):
    surface = font.render(text, True, color)
    screen.blit(surface, surface.get_rect(centerx=C.INTERNAL_WIDTH // 2, y=y))


def draw_person_card(
    screen, rect, title, genome, font, notes=(), selected=False, best_stats=None
):
    """
    Draws a person's stats with both alleles, their traits, and any notes.
    best_stats maps a stat id to the value that should be highlighted.
    """
    best_stats = best_stats or {}
    pygame.draw.rect(screen, (30, 30, 40), rect)
    border = C.GOLD if selected else C.GRAY
    pygame.draw.rect(screen, border, rect, 3 if selected else 1)

    x, y = rect.x + 10, rect.y + 10
    lines = [(title, C.GOLD if selected else C.WHITE)]
    for gene in genome.values():
        if isinstance(gene, StatGene):
            is_best = best_stats.get(gene.gene_id) == gene.value
            text = f"{gene.name} {gene.value} ({gene.alleles[0]}+{gene.alleles[1]})"
            lines.append((text, C.GREEN if is_best else C.WHITE))
    for gene in genome.values():
        if isinstance(gene, TraitGene):
            if gene.is_expressed:
                lines.append((gene.name, C.YELLOW))
                move = TRAIT_MOVES[gene.gene_id].name
                text = f"{gene.description} Move: {move}."
                wrapped = wrap_text(text, font, rect.width - 20)
                lines += [(line, C.GRAY) for line in wrapped]
            else:
                lines.append((f"Carries {gene.name}", C.BLUE))
    for note in notes:
        lines += [(line, C.WHITE) for line in wrap_text(note, font, rect.width - 20)]

    for text, color in lines:
        screen.blit(font.render(text, True, color), (x, y))
        y += LINE_HEIGHT
