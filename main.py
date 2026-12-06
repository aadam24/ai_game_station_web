"""AI Game Station Web v1.1: klawiatura, mysz i ekran dotykowy."""
import asyncio
import sys
import json
import math
from pathlib import Path

import pygame
from games.tetris import Tetris
from ai.tetris_ai import WEIGHTS, play_ai_turn

CELL_SIZE = 20
BOARD_WIDTH = 200
BOARD_HEIGHT = 400
BOARD_X = 12
BOARD_Y = 44
WINDOW_WIDTH = 420
WINDOW_HEIGHT = 630
BACKGROUND = (15, 23, 42)
GRID_COLOR = (30, 41, 59)
WHITE = (241, 245, 249)
MUTED = (148, 163, 184)
GREEN = (74, 222, 128)
ORANGE = (251, 191, 36)
COLORS = {
    0: BACKGROUND, 1: (0, 220, 220), 2: (250, 210, 0),
    3: (160, 70, 220), 4: (40, 200, 80), 5: (230, 50, 50),
    6: (50, 100, 240), 7: (250, 140, 30),
}
MODEL_PATH = Path('models') / 'tetris_ga_v3.json'
BASELINE = tuple(WEIGHTS)
MODES = ('player', 'baseline', 'genetic_v3')
MODE_LABELS = {'player': 'GRACZ', 'baseline': 'AI: HEURYSTYKA',
               'genetic_v3': 'AI: GENETYCZNA V3'}


def load_model(path=MODEL_PATH):
    """Nie podmieniaj wag bazowymi po cichu, gdy model jest niedostepny."""
    with path.open(encoding='utf-8-sig') as file:
        model = json.load(file)
    if model.get('experiment') != 'ga_v3':
        raise ValueError('Nieprawidlowa wersja modelu')
    if model.get('selected_strategy') != 'ga_candidate_04':
        raise ValueError('Model nie jest kandydatem z testu koncowego')
    if model.get('weight_order') != ['lines', 'height', 'holes', 'bumpiness']:
        raise ValueError('Nieprawidlowa kolejnosc wag')
    weights = tuple(model['weights'])
    expected = (3.13273023, 0.3318573, 0.88193437, 0.2534781)
    if len(weights) != 4 or any(type(w) not in (int, float) or not math.isfinite(w) or w <= 0 for w in weights):
        raise ValueError('Nieprawidlowe wagi')
    if not all(math.isclose(a, b, rel_tol=0, abs_tol=1e-8) for a, b in zip(weights, expected)):
        raise ValueError('Wagi niezgodne z testem koncowym')
    if tuple(model['baseline_weights']) != BASELINE:
        raise ValueError('Wagi bazowe ulegly zmianie')
    return weights


PANEL = (30, 41, 59)
BLUE = (37, 99, 235)
BORDER = (71, 85, 105)
RED = (248, 113, 113)

# (akcja, napis, prostokat) – wspolne dla myszy i dotyku.
BUTTONS = (
    ('player', '1 GRACZ', (12, 453, 128, 48)),
    ('baseline', '2 AI BAZOWA', (146, 453, 128, 48)),
    ('genetic_v3', '3 AI V3', (280, 453, 128, 48)),
    ('left', '< LEWO', (12, 511, 94, 52)),
    ('rotate', 'OBROT', (112, 511, 94, 52)),
    ('down', 'DOL', (212, 511, 94, 52)),
    ('right', 'PRAWO >', (312, 511, 96, 52)),
    ('restart', 'R - NOWA GRA', (12, 574, 396, 44)),
)
KEY_ACTIONS = {
    pygame.K_1: 'player', pygame.K_2: 'baseline',
    pygame.K_3: 'genetic_v3', pygame.K_a: 'cycle',
    pygame.K_r: 'restart', pygame.K_LEFT: 'left',
    pygame.K_RIGHT: 'right', pygame.K_DOWN: 'down',
    pygame.K_UP: 'rotate', pygame.K_ESCAPE: 'exit',
}


def button_at(position):
    for action, _, rect in BUTTONS:
        if pygame.Rect(rect).collidepoint(position):
            return action
    return None


class InputHandler:
    """Obsluga klawiatury, myszy i dotyku, bez podwojnych ruchow SDL."""

    def __init__(self):
        self.last_pointer = None

    def action(self, event, now, size):
        if event.type == pygame.KEYDOWN:
            return KEY_ACTIONS.get(event.key)
        if event.type == pygame.FINGERDOWN:
            position = (int(event.x * size[0]), int(event.y * size[1]))
            source = 'finger'
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            position = event.pos
            source = 'mouse'
        else:
            return None
        action = button_at(position)
        if action is None:
            return None
        # SDL moze wygenerowac zdarzenie myszy i dotyku dla jednego tapniecia.
        if self.last_pointer is not None:
            old_action, old_source, old_time = self.last_pointer
            if action == old_action and source != old_source and now - old_time < 180:
                return None
        self.last_pointer = (action, source, now)
        return action


def draw_cell(screen, x, y, value):
    rect = pygame.Rect(BOARD_X + x * CELL_SIZE, BOARD_Y + y * CELL_SIZE,
                       CELL_SIZE, CELL_SIZE)
    pygame.draw.rect(screen, COLORS[value], rect)
    pygame.draw.rect(screen, GRID_COLOR, rect, 1)


def draw_board(screen, game):
    for y, row in enumerate(game.board):
        for x, cell in enumerate(row):
            draw_cell(screen, x, y, cell)
    if game.current_piece is not None:
        for y, row in enumerate(game.current_piece):
            for x, cell in enumerate(row):
                if cell:
                    draw_cell(screen, game.piece_x + x, game.piece_y + y, cell)
    pygame.draw.rect(screen, BORDER, (BOARD_X, BOARD_Y, BOARD_WIDTH, BOARD_HEIGHT), 1)


def draw_panel(screen, game, font, small_font, mode, model_weights, notice):
    x = 225
    def label(text, y, color=WHITE, small=False):
        screen.blit((small_font if small else font).render(text, True, color), (x, y))
    screen.blit(font.render('AI GAME STATION | WEB 1.1', True, WHITE), (12, 12))
    label('TRYB GRY', 49, MUTED, True)
    label(MODE_LABELS[mode], 72, GREEN if mode != 'player' else WHITE, True)
    label(f'Punkty: {game.score}', 109)
    label(f'Poziom: {game.level}', 139)
    label(f'Linie: {game.lines}', 169)
    label('WAGI STRATEGII', 209, MUTED, True)
    weights = BASELINE if mode == 'baseline' else model_weights if mode == 'genetic_v3' else None
    if weights is None:
        label('Sterowanie reczne', 234, MUTED, True)
    else:
        for i, (name, value) in enumerate(zip(('Linie', 'Wysokosc', 'Luki', 'Nierownosci'), weights)):
            label(f'{name}: {value:.5f}', 234 + i * 22, WHITE, True)
    label('Dotknij przyciskow', 335, MUTED, True)
    label('lub uzyj klawiatury.', 355, MUTED, True)
    if game.game_over:
        label('GAME OVER', 387, RED)
        label('Wybierz NOWA GRA', 412, RED, True)
    elif notice:
        label(notice, 389, ORANGE, True)
    elif model_weights is None:
        label('Model V3 niedostepny', 389, ORANGE, True)


def draw_buttons(screen, font, mode, model_weights, game_over):
    for action, text, bounds in BUTTONS:
        rect = pygame.Rect(bounds)
        disabled = ((action == 'genetic_v3' and model_weights is None) or
                    (action in ('left', 'rotate', 'down', 'right') and
                     (mode != 'player' or game_over)))
        active = action == mode
        color = BLUE if active or action == 'restart' else PANEL
        if disabled:
            color = BACKGROUND
        pygame.draw.rect(screen, color, rect, border_radius=8)
        pygame.draw.rect(screen, GREEN if active else BORDER, rect,
                         width=2 if active else 1, border_radius=8)
        surface = font.render(text, True, MUTED if disabled else WHITE)
        screen.blit(surface, surface.get_rect(center=rect.center))


async def main():
    try:
        model_weights = load_model()
        print('Model V3 zaladowany:', model_weights)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        model_weights = None
        print(f'Nie mozna zaladowac {MODEL_PATH}: {error}')
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption('AI Game Station - Web Edition 1.1')
    if sys.platform == 'emscripten':
        try:
            import platform
            # Ogranicz przewijanie/zoom podczas dotykania obszaru gry.
            platform.window.canvas.style.touchAction = 'none'
        except Exception:
            pass  # Przyciskami steruje SDL, nawet gdy dostep do DOM jest niemozliwy.
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 25)
    small_font = pygame.font.Font(None, 20)
    button_font = pygame.font.Font(None, 21)
    game = Tetris()
    mode = 'player'
    running = True
    fall_timer = 0
    notice = ''
    controls = InputHandler()
    available = MODES if model_weights is not None else MODES[:2]
    while running:
        fall_timer += clock.tick(0 if sys.platform == 'emscripten' else 60)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break
            action = controls.action(event, pygame.time.get_ticks(), screen.get_size())
            if action == 'exit':
                running = False
                break
            if action == 'restart':
                game = Tetris()
                fall_timer = 0
                notice = ''
            elif action in MODES or action == 'cycle':
                requested = (available[(available.index(mode) + 1) % len(available)]
                             if action == 'cycle' else action)
                if requested in available:
                    mode = requested
                    fall_timer = 0
                    notice = ''
                else:
                    notice = 'Brak modelu V3'
            elif mode == 'player' and not game.game_over:
                if action == 'left':
                    game.move(-1, 0)
                elif action == 'right':
                    game.move(1, 0)
                elif action == 'down':
                    game.step()
                    fall_timer = 0
                elif action == 'rotate':
                    game.rotate()
        if not running:
            break
        fall_speed = max(100, 600 - (game.level - 1) * 50) if mode == 'player' else 350
        if not game.game_over and fall_timer >= fall_speed:
            if mode == 'player':
                game.step()
            else:
                weights = BASELINE if mode == 'baseline' else model_weights
                if not play_ai_turn(game, weights):
                    game.game_over = True
                    notice = 'AI: brak ruchu'
            fall_timer = 0
        screen.fill(BACKGROUND)
        draw_board(screen, game)
        draw_panel(screen, game, font, small_font, mode, model_weights, notice)
        draw_buttons(screen, button_font, mode, model_weights, game.game_over)
        pygame.display.flip()
        await asyncio.sleep(0)
    pygame.quit()


if __name__ == '__main__':
    asyncio.run(main())
