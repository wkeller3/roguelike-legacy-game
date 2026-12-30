# map_view.py
"""The corner minimap: rooms seen so far, the way out, and hints of more."""
import pygame
import constants as C

MAP_RECT = pygame.Rect(C.INTERNAL_WIDTH - 190, 10, 180, 150)
ROOM_SIZE = 16
STEP = 25  # Distance between room centres
DIRECTIONS = {"NORTH": (0, -1), "SOUTH": (0, 1), "WEST": (-1, 0), "EAST": (1, 0)}


def draw_map(screen, game_map, font):
    """Draws the minimap, centred on the player's room."""
    surface = pygame.Surface(MAP_RECT.size, pygame.SRCALPHA)
    surface.fill(C.MAP_BG)
    here = game_map.current_room_coords

    def center(coords):
        return (
            MAP_RECT.width // 2 + (coords[0] - here[0]) * STEP,
            MAP_RECT.height // 2 + (coords[1] - here[1]) * STEP,
        )

    def draw_room(coords, color):
        rect = pygame.Rect(0, 0, ROOM_SIZE, ROOM_SIZE)
        rect.center = center(coords)
        pygame.draw.rect(surface, color, rect, border_radius=3)

    # Paths first, so rooms are drawn over the ends
    for x, y in game_map.explored_rooms:
        for dx, dy in DIRECTIONS.values():
            neighbor = (x + dx, y + dy)
            if neighbor in game_map.explored_rooms:
                pygame.draw.line(
                    surface, C.MAP_CONNECTION, center((x, y)), center(neighbor), 2
                )
            elif neighbor in game_map.rooms:
                start = pygame.math.Vector2(center((x, y)))
                end = start + pygame.math.Vector2(dx, dy) * (STEP * 0.6)
                pygame.draw.line(surface, C.MAP_UNEXPLORED_PATH, start, end, 3)
    exit_coords = DIRECTIONS[game_map.entry_direction]
    pygame.draw.line(surface, C.MAP_EXIT, center((0, 0)), center(exit_coords), 2)
    draw_room(exit_coords, C.MAP_EXIT)

    for coords in game_map.explored_rooms:
        room = game_map.rooms[coords]
        color = C.MAP_CLEARED if room.is_cleared else C.MAP_EXPLORED
        draw_room(coords, C.MAP_PLAYER if coords == here else color)
        if room.has_event:
            mark = font.render("?", True, C.YELLOW)
            surface.blit(mark, mark.get_rect(center=center(coords)))

    pygame.draw.rect(surface, C.GRAY, surface.get_rect(), 1)
    screen.blit(surface, MAP_RECT)
    hint = font.render("[M] hide map", True, C.GRAY)
    screen.blit(hint, hint.get_rect(topright=(MAP_RECT.right, MAP_RECT.bottom + 3)))
