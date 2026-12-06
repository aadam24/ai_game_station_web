"""AI Game Station Web: gracz, heurystyka bazowa i model genetyczny V3."""
import asyncio
import sys
import json
import math
from pathlib import Path

import pygame
from games.tetris import Tetris
from ai.tetris_ai import WEIGHTS, play_ai_turn

CELL_SIZE = 30
BOARD_WIDTH = 300
BOARD_HEIGHT = 600
PANEL_WIDTH = 300
WINDOW_WIDTH = BOARD_WIDTH + PANEL_WIDTH
WINDOW_HEIGHT = BOARD_HEIGHT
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


def draw_cell(screen, x, y, value):
    rect = pygame.Rect(x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE)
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


def draw_panel(screen, game, font, small_font, mode, model_weights, notice):
    x = BOARD_WIDTH + 15
    pygame.draw.line(screen, GRID_COLOR, (BOARD_WIDTH, 0), (BOARD_WIDTH, WINDOW_HEIGHT), 2)
    def label(text, y, color=WHITE, small=False):
        screen.blit((small_font if small else font).render(text, True, color), (x, y))
    label('AI GAME STATION', 18)
    label(MODE_LABELS[mode], 52, GREEN if mode != 'player' else WHITE)
    label(f'Punkty: {game.score}', 92)
    label(f'Poziom: {game.level}', 120)
    label(f'Linie: {game.lines}', 148)
    label('WAGI STRATEGII', 190, MUTED, True)
    weights = BASELINE if mode == 'baseline' else model_weights if mode == 'genetic_v3' else None
    if weights is None:
        label('Sterowanie reczne', 216, MUTED, True)
    else:
        for i, (name, value) in enumerate(zip(('Linie', 'Wysokosc', 'Luki', 'Nierownosci'), weights)):
            label(f'{name}: {value:.5f}', 216 + i * 22, WHITE, True)
    label('STEROWANIE', 322, MUTED, True)
    for i, text in enumerate(('1 - gracz', '2 - AI heurystyka', '3 - AI genetyczna V3', 'A - kolejny tryb', 'Strzalki - sterowanie', 'R - nowa gra | ESC - wyjscie')):
        label(text, 348 + i * 24, WHITE, True)
    if model_weights is None:
        label('Model V3 niedostepny (patrz terminal)', 508, ORANGE, True)
    if notice:
        label(notice, 536, ORANGE, True)
    if game.game_over:
        label('GAME OVER - R: restart', 565, (255, 80, 80), True)


async def main():
    try:
        model_weights = load_model()
        print('Model V3 zaladowany:', model_weights)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        model_weights = None
        print(f'Nie mozna zaladowac {MODEL_PATH}: {error}')
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption('AI Game Station - Web Edition | AI V3')
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 24)
    small_font = pygame.font.Font(None, 20)
    game = Tetris()
    mode = 'player'
    running = True
    fall_timer = 0
    notice = ''
    available = MODES if model_weights is not None else MODES[:2]
    while running:
        fall_timer += clock.tick(0 if sys.platform == "emscripten" else 60)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                key = event.key
                if key == pygame.K_ESCAPE:
                    running = False
                elif key == pygame.K_r:
                    game = Tetris()
                    fall_timer = 0
                    notice = ''
                elif key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_a):
                    requested = (available[(available.index(mode) + 1) % len(available)]
                                 if key == pygame.K_a else
                                 MODES[(pygame.K_1, pygame.K_2, pygame.K_3).index(key)])
                    if requested in available:
                        mode = requested
                        fall_timer = 0
                        notice = ''
                    else:
                        notice = 'Nie wlaczono V3: brak poprawnego modelu'
                elif mode == 'player' and not game.game_over:
                    if key == pygame.K_LEFT:
                        game.move(-1, 0)
                    elif key == pygame.K_RIGHT:
                        game.move(1, 0)
                    elif key == pygame.K_DOWN:
                        game.step()
                        fall_timer = 0
                    elif key == pygame.K_UP:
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
                    notice = 'AI: brak dopuszczalnego ruchu'
            fall_timer = 0
        screen.fill(BACKGROUND)
        draw_board(screen, game)
        draw_panel(screen, game, font, small_font, mode, model_weights, notice)
        pygame.display.flip()
        await asyncio.sleep(0)
    pygame.quit()


if __name__ == '__main__':
    asyncio.run(main())
