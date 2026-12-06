
import random


class Tetris:

    SHAPES = {
        1: [[1, 1, 1, 1]],

        2: [[2, 2],
            [2, 2]],

        3: [[0, 3, 0],
            [3, 3, 3]],

        4: [[0, 4, 4],
            [4, 4, 0]],

        5: [[5, 5, 0],
            [0, 5, 5]],

        6: [[6, 0, 0],
            [6, 6, 6]],

        7: [[0, 0, 7],
            [7, 7, 7]]
    }

    def __init__(self):
        self.width = 10
        self.height = 20
        self.score = 0
        self.level = 1
        self.lines = 0
        self.game_over = False

        self.board = [
            [0 for x in range(self.width)]
            for y in range(self.height)
        ]

        self.current_piece = None
        self.piece_x = 0
        self.piece_y = 0

        self.spawn_piece()

    def spawn_piece(self):
        piece_id = random.randint(1, 7)

        self.current_piece = [
            row[:] for row in self.SHAPES[piece_id]
        ]

        self.piece_x = (
            self.width - len(self.current_piece[0])
        ) // 2

        self.piece_y = 0

        if self.check_collision(
            self.current_piece,
            self.piece_x,
            self.piece_y
        ):
            self.game_over = True
            self.current_piece = None


    def show_board(self):
        display_board = [
            row[:] for row in self.board
        ]

        for y, row in enumerate(self.current_piece or []):
            for x, cell in enumerate(row):
                if cell != 0:
                    display_board[
                        self.piece_y + y
                    ][
                        self.piece_x + x
                    ] = cell

        for row in display_board:
            print(" ".join(str(cell) for cell in row))


    def check_collision(self, piece, pos_x, pos_y):

        for y, row in enumerate(piece):
            for x, cell in enumerate(row):

                if cell != 0:

                    board_x = pos_x + x
                    board_y = pos_y + y

                    if board_x < 0:
                        return True

                    if board_x >= self.width:
                        return True

                    if board_y >= self.height:
                        return True

                    if board_y < 0:
                        return True

                    if self.board[board_y][board_x] != 0:
                        return True

        return False


    def move(self, dx, dy):

        new_x = self.piece_x + dx
        new_y = self.piece_y + dy

        if not self.check_collision(
            self.current_piece,
            new_x,
            new_y
        ):
            self.piece_x = new_x
            self.piece_y = new_y

            return True

        return False


    def rotate(self):

        rotated_piece = [
            list(row)
            for row in zip(*self.current_piece[::-1])
        ]

        if not self.check_collision(
            rotated_piece,
            self.piece_x,
            self.piece_y
        ):
            self.current_piece = rotated_piece

            return True

        return False


    
    def lock_piece(self):

        for y, row in enumerate(self.current_piece):
            for x, cell in enumerate(row):

                if cell != 0:
                    self.board[
                        self.piece_y + y
                    ][
                        self.piece_x + x
                    ] = cell

        self.clear_lines()

        self.spawn_piece()



    def step(self):

        if self.game_over:
            return

        if not self.move(0, 1):
            self.lock_piece()


    def clear_lines(self):

        remaining_rows = [
            row for row in self.board
            if not all(row)
        ]

        cleared_lines = self.height - len(remaining_rows)

        empty_rows = [
            [0 for x in range(self.width)]
            for y in range(cleared_lines)
        ]

        self.board = empty_rows + remaining_rows

        self.lines += cleared_lines

        points = {
            0: 0,
            1: 100,
            2: 300,
            3: 500,
            4: 800
        }

        self.score += points[cleared_lines] * self.level

        self.level = 1 + self.lines // 10

        return cleared_lines
