"""
Tetris Game - Python implementation using pygame
"""

import pygame
import random
import sys

# ── Constants ────────────────────────────────────────────────────────────────

CELL       = 32          # pixel size of one cell
COLS       = 10
ROWS       = 20
SIDE_W     = 180         # width of the side panel
SCREEN_W   = COLS * CELL + SIDE_W
SCREEN_H   = ROWS * CELL
FPS        = 60

# Colors (R, G, B)

BLACK      = (  0,   0,   0)
WHITE      = (255, 255, 255)
GRAY       = ( 40,  40,  40)
DARK_GRAY  = ( 20,  20,  20)
BORDER     = ( 80,  80,  80)

PIECE_COLORS = {
    'I': (  0, 240, 240),
    'O': (240, 240,   0),
    'T': (160,   0, 240),
    'S': (  0, 240,   0),
    'Z': (240,   0,   0),
    'J': (  0,   0, 240),
    'L': (240, 160,   0),
}

# Tetromino shapes  (each rotation is a list of (row, col) offsets)

SHAPES = {
    'I': [
        [(0,0),(0,1),(0,2),(0,3)],
        [(0,2),(1,2),(2,2),(3,2)],
        [(1,0),(1,1),(1,2),(1,3)],
        [(0,1),(1,1),(2,1),(3,1)],
    ],
    'O': [
        [(0,0),(0,1),(1,0),(1,1)],
    ],
    'T': [
        [(0,1),(1,0),(1,1),(1,2)],
        [(0,1),(1,1),(1,2),(2,1)],
        [(1,0),(1,1),(1,2),(2,1)],
        [(0,1),(1,0),(1,1),(2,1)],
    ],
    'S': [
        [(0,1),(0,2),(1,0),(1,1)],
        [(0,1),(1,1),(1,2),(2,2)],
        [(1,1),(1,2),(2,0),(2,1)],
        [(0,0),(1,0),(1,1),(2,1)],
    ],
    'Z': [
        [(0,0),(0,1),(1,1),(1,2)],
        [(0,2),(1,1),(1,2),(2,1)],
        [(1,0),(1,1),(2,1),(2,2)],
        [(0,1),(1,0),(1,1),(2,0)],
    ],
    'J': [
        [(0,0),(1,0),(1,1),(1,2)],
        [(0,1),(0,2),(1,1),(2,1)],
        [(1,0),(1,1),(1,2),(2,2)],
        [(0,1),(1,1),(2,0),(2,1)],
    ],
    'L': [
        [(0,2),(1,0),(1,1),(1,2)],
        [(0,1),(1,1),(2,1),(2,2)],
        [(1,0),(1,1),(1,2),(2,0)],
        [(0,0),(0,1),(1,1),(2,1)],
    ],
}

PIECE_TYPES = list(SHAPES.keys())

# ── Scoring ──────────────────────────────────────────────────────────────────

LINE_POINTS = {1: 100, 2: 300, 3: 500, 4: 800}

# ── Helper ───────────────────────────────────────────────────────────────────

def new_bag():
    """Return a shuffled list of all 7 piece types (7-bag randomizer)."""
    bag = PIECE_TYPES[:]
    random.shuffle(bag)
    return bag

# ── Piece class ───────────────────────────────────────────────────────────────

class Piece:
    def __init__(self, kind, row=0, col=3):
        self.kind = kind
        self.rot  = 0
        self.row  = row
        self.col  = col

    def cells(self, row=None, col=None, rot=None):
        r = self.row if row is None else row
        c = self.col if col is None else col
        rotation = self.rot if rot is None else rot
        return [(r + dr, c + dc) for dr, dc in SHAPES[self.kind][rotation % len(SHAPES[self.kind])]]

    def color(self):
        return PIECE_COLORS[self.kind]

# ── Board / Game state ────────────────────────────────────────────────────────

class Tetris:
    def __init__(self):
        self.board   = [[None]*COLS for _ in range(ROWS)]
        self.score   = 0
        self.level   = 1
        self.lines   = 0
        self.bag     = new_bag()
        self.next_kind = self._next_from_bag()
        self.current  = self._spawn()
        self.game_over = False
        self.paused    = False
        self._fall_timer = 0.0
        self._lock_timer = 0.0
        self._locking    = False

    # ── internals ────────────────────────────────────────────────────────────
    def _next_from_bag(self):
        if not self.bag:
            self.bag = new_bag()
        return self.bag.pop()

    def _spawn(self):
        kind = self.next_kind
        self.next_kind = self._next_from_bag()
        p = Piece(kind)
        # Center the I and O pieces properly
        if kind == 'I':
            p.col = 3
        if self._collides(p):
            self.game_over = True
        return p

    def _collides(self, piece, row=None, col=None, rot=None):
        for r, c in piece.cells(row, col, rot):
            if r < 0 or r >= ROWS or c < 0 or c >= COLS:
                return True
            if r >= 0 and self.board[r][c] is not None:
                return True
        return False

    def _lock(self):
        for r, c in self.current.cells():
            if 0 <= r < ROWS:
                self.board[r][c] = self.current.color()
        cleared = self._clear_lines()
        if cleared:
            pts = LINE_POINTS.get(cleared, 0) * self.level
            self.score += pts
            self.lines  += cleared
            self.level   = self.lines // 10 + 1
        self.current     = self._spawn()
        self._locking    = False
        self._lock_timer = 0.0

    def _clear_lines(self):
        full  = [r for r in range(ROWS) if all(c is not None for c in self.board[r])]
        for r in full:
            del self.board[r]
            self.board.insert(0, [None]*COLS)
        return len(full)

    # ── public actions ────────────────────────────────────────────────────────
    def move(self, dr, dc):
        nr, nc = self.current.row + dr, self.current.col + dc
        if not self._collides(self.current, row=nr, col=nc):
            self.current.row = nr
            self.current.col = nc
            if dr:
                self._locking    = False
                self._lock_timer = 0.0
            return True
        return False

    def rotate(self, direction=1):
        new_rot = (self.current.rot + direction) % len(SHAPES[self.current.kind])
        # Wall-kick offsets to try
        kicks = [(0,0),(0,-1),(0,1),(0,-2),(0,2),(-1,0)]
        for dr, dc in kicks:
            nr = self.current.row + dr
            nc = self.current.col + dc
            if not self._collides(self.current, row=nr, col=nc, rot=new_rot):
                self.current.rot = new_rot
                self.current.row = nr
                self.current.col = nc
                return

    def hard_drop(self):
        while self.move(1, 0):
            self.score += 2
        self._lock()

    def hold_down(self):
        """Move down one; returns True when piece locks."""
        moved = self.move(1, 0)
        if moved:
            self.score += 1
        return not moved

    def update(self, dt):
        """Call every frame with elapsed seconds."""
        if self.game_over or self.paused:
            return

        fall_interval = max(0.05, 1.0 - (self.level - 1) * 0.07)
        self._fall_timer += dt
        if self._fall_timer >= fall_interval:
            self._fall_timer = 0.0
            if not self.move(1, 0):
                self._locking = True

        if self._locking:
            self._lock_timer += dt
            if self._lock_timer >= 0.5:
                self._lock()

    def ghost_cells(self):
        r = self.current.row
        while not self._collides(self.current, row=r+1):
            r += 1
        return self.current.cells(row=r)

# ── Renderer ──────────────────────────────────────────────────────────────────

class Renderer:
    def __init__(self, surface: pygame.Surface):
        self.surf  = surface
        self.font  = pygame.font.SysFont('consolas', 20, bold=True)
        self.small = pygame.font.SysFont('consolas', 14)
        self.big   = pygame.font.SysFont('consolas', 36, bold=True)

    def _cell_rect(self, row, col):
        return pygame.Rect(col * CELL, row * CELL, CELL, CELL)

    def _draw_cell(self, row, col, color, alpha=255, ghost=False):
        rect = self._cell_rect(row, col)
        if ghost:
            s = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
            pygame.draw.rect(s, (*color, 60), s.get_rect())
            pygame.draw.rect(s, (*color, 120), s.get_rect(), 2)
            self.surf.blit(s, rect.topleft)
        else:
            pygame.draw.rect(self.surf, color, rect)
            # Highlight
            pygame.draw.rect(self.surf, tuple(min(255, v+80) for v in color),
                             rect.inflate(-CELL//2, -CELL//2))
            pygame.draw.rect(self.surf, BORDER, rect, 1)

    def draw(self, game: Tetris):
        self.surf.fill(DARK_GRAY)
        # Board background
        board_rect = pygame.Rect(0, 0, COLS*CELL, ROWS*CELL)
        pygame.draw.rect(self.surf, GRAY, board_rect)

        # Grid lines
        for r in range(ROWS+1):
            pygame.draw.line(self.surf, (50,50,50), (0, r*CELL), (COLS*CELL, r*CELL))
        for c in range(COLS+1):
            pygame.draw.line(self.surf, (50,50,50), (c*CELL, 0), (c*CELL, ROWS*CELL))

        # Locked cells
        for r in range(ROWS):
            for c in range(COLS):
                if game.board[r][c]:
                    self._draw_cell(r, c, game.board[r][c])

        # Ghost piece
        for r, c in game.ghost_cells():
            if 0 <= r < ROWS:
                self._draw_cell(r, c, game.current.color(), ghost=True)

        # Active piece
        for r, c in game.current.cells():
            if 0 <= r < ROWS:
                self._draw_cell(r, c, game.current.color())

        # Board border
        pygame.draw.rect(self.surf, WHITE, board_rect, 2)

        # Side panel
        sx = COLS * CELL + 10
        self._label("NEXT",  sx, 20)
        self._draw_preview(game.next_kind, sx, 48)
        self._label("SCORE", sx, 160)
        self._value(str(game.score), sx, 185)
        self._label("LEVEL", sx, 230)
        self._value(str(game.level), sx, 255)
        self._label("LINES", sx, 300)
        self._value(str(game.lines), sx, 325)
        self._label("CONTROLS", sx, 390)
        for i, line in enumerate(["← → Move","↑  Rotate","↓  Soft drop","SPC Hard drop","P  Pause","R  Restart"]):
            t = self.small.render(line, True, (160,160,160))
            self.surf.blit(t, (sx, 415 + i*20))

        if game.paused:
            self._overlay("PAUSED")
        if game.game_over:
            self._overlay("GAME OVER")

    def _label(self, text, x, y):
        t = self.small.render(text, True, (140,140,140))
        self.surf.blit(t, (x, y))

    def _value(self, text, x, y):
        t = self.font.render(text, True, WHITE)
        self.surf.blit(t, (x, y))

    def _draw_preview(self, kind, x, y):
        shape = SHAPES[kind][0]
        color = PIECE_COLORS[kind]
        min_r = min(r for r,c in shape)
        min_c = min(c for r,c in shape)
        for r, c in shape:
            rect = pygame.Rect(x + (c-min_c)*26, y + (r-min_r)*26, 24, 24)
            pygame.draw.rect(self.surf, color, rect)
            pygame.draw.rect(self.surf, tuple(min(255,v+80) for v in color),
                             rect.inflate(-12,-12))
            pygame.draw.rect(self.surf, BORDER, rect, 1)

    def _overlay(self, text):
        s = pygame.Surface((COLS*CELL, ROWS*CELL), pygame.SRCALPHA)
        s.fill((0,0,0,160))
        self.surf.blit(s, (0,0))
        t = self.big.render(text, True, WHITE)
        self.surf.blit(t, t.get_rect(center=(COLS*CELL//2, ROWS*CELL//2)))
        hint = self.small.render("Press R to restart", True, (180,180,180))
        self.surf.blit(hint, hint.get_rect(center=(COLS*CELL//2, ROWS*CELL//2+44)))

# ── Main loop ─────────────────────────────────────────────────────────────────

def main():
    pygame.init()
    pygame.display.set_caption("Tetris")
    screen   = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    clock    = pygame.time.Clock()
    game     = Tetris()
    renderer = Renderer(screen)

    das_delay   = 0.17   # seconds before auto-repeat kicks in
    das_repeat  = 0.05   # seconds between auto-repeat steps
    das_dir     = 0
    das_timer   = 0.0
    soft_drop   = False

    while True:
        dt = clock.tick(FPS) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    game = Tetris()
                    das_dir = 0
                elif event.key == pygame.K_p and not game.game_over:
                    game.paused = not game.paused
                elif not game.game_over and not game.paused:
                    if event.key == pygame.K_LEFT:
                        game.move(0, -1); das_dir = -1; das_timer = 0.0
                    elif event.key == pygame.K_RIGHT:
                        game.move(0,  1); das_dir =  1; das_timer = 0.0
                    elif event.key == pygame.K_UP:
                        game.rotate(1)
                    elif event.key == pygame.K_z:
                        game.rotate(-1)
                    elif event.key == pygame.K_SPACE:
                        game.hard_drop()
                    elif event.key == pygame.K_DOWN:
                        soft_drop = True

            if event.type == pygame.KEYUP:
                if event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    das_dir = 0
                if event.key == pygame.K_DOWN:
                    soft_drop = False

        if not game.game_over and not game.paused:
            # DAS (Delayed Auto Shift)
            if das_dir:
                das_timer += dt
                if das_timer >= das_delay:
                    das_timer = das_delay - das_repeat
                    game.move(0, das_dir)

            # Soft drop
            if soft_drop:
                game.move(1, 0)
                game._fall_timer = 0.0

            game.update(dt)

        renderer.draw(game)
        pygame.display.flip()

if __name__ == "__main__":
    main()
