
from collections import deque


WEIGHTS = (3.0, 0.5, 0.8, 0.3)


def evaluate_board(board, weights=WEIGHTS):

    width = len(board[0])
    height = len(board)

    remaining_rows = [
        row for row in board if not all(row)
    ]

    completed_lines = height - len(remaining_rows)

    board = (
        [[0] * width for _ in range(completed_lines)]
        + remaining_rows
    )

    heights = []
    holes = 0

    for x in range(width):

        column_height = 0
        block_found = False

        for y in range(height):

            if board[y][x] != 0:

                if not block_found:
                    column_height = height - y
                    block_found = True

            elif block_found:
                holes += 1

        heights.append(column_height)

    aggregate_height = sum(heights)

    bumpiness = sum(
        abs(heights[x] - heights[x + 1])
        for x in range(width - 1)
    )

    score = (
        weights[0] * completed_lines
        - weights[1] * aggregate_height
        - weights[2] * holes
        - weights[3] * bumpiness
    )

    return score


def find_best_move(game, weights=WEIGHTS):

    if game.game_over:
        return None

    best_score = float("-inf")
    best_move = None

    start_piece = tuple(
        tuple(row) for row in game.current_piece
    )

    queue = deque([(start_piece, game.piece_x)])
    visited = set()

    while queue:

        piece, x = queue.popleft()

        if (piece, x) in visited:
            continue

        visited.add((piece, x))

        if game.check_collision(
            piece, x, game.piece_y
        ):
            continue

        y = game.piece_y

        while not game.check_collision(piece, x, y + 1):
            y += 1

        test_board = [
            row[:] for row in game.board
        ]

        for row_y, row in enumerate(piece):
            for col_x, cell in enumerate(row):

                if cell != 0:
                    test_board[y + row_y][x + col_x] = cell

        score = evaluate_board(test_board, weights)

        if score > best_score:

            best_score = score
            best_move = (piece, x, y)

        rotated_piece = tuple(
            zip(*piece[::-1])
        )

        queue.append((piece, x - 1))
        queue.append((piece, x + 1))
        queue.append((rotated_piece, x))

    return best_move


def play_ai_turn(game, weights=WEIGHTS):

    best_move = find_best_move(game, weights)

    if best_move is None:
        return False

    piece, x, y = best_move

    game.current_piece = [
        list(row) for row in piece
    ]

    game.piece_x = x
    game.piece_y = y

    game.lock_piece()

    return True
