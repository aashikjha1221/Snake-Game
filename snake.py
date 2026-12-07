import sys
import random
import pygame
from pygame import Rect

# Config
WINDOW_WIDTH = 640
WINDOW_HEIGHT = 480
GRID_SIZE = 20
GRID_WIDTH = WINDOW_WIDTH // GRID_SIZE
GRID_HEIGHT = WINDOW_HEIGHT // GRID_SIZE
FPS_BASE = 10
SPEED_INCREMENT_INTERVAL = 5  # increase speed every N apples
MAX_FPS = 25

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (50, 50, 50)
DARK_GRAY = (30, 30, 30)
GREEN = (0, 200, 0)
DARK_GREEN = (0, 160, 0)
RED = (220, 50, 50)
ORANGE = (255, 165, 0)
BLUE = (50, 150, 255)

# Extra colors for improved visuals
FOREST_GREEN = (34, 139, 34)
LEAF_GREEN = (46, 180, 46)
APPLE_RED = (235, 64, 52)
APPLE_GLOSS = (255, 220, 220)
TONGUE_RED = (220, 30, 30)

UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)

HIGH_SCORE_FILE = "highscore.txt"

# Visual parameters
SNAKE_BASE_RADIUS = max(6, GRID_SIZE // 2 - 2)
SNAKE_TAPER = 0.45  # how fast the tail thins
EYE_OFFSET = 6
EYE_RADIUS = 3
TONGUE_FLICK_FRAMES = 50  # total cycle
TONGUE_ON_RANGE = (6, 14)  # frames in cycle to show tongue

class Snake:
    def __init__(self):
        self.reset()

    def reset(self):
        center = (GRID_WIDTH // 2, GRID_HEIGHT // 2)
        self.segments = [
            (center[0], center[1]),
            (center[0] - 1, center[1]),
            (center[0] - 2, center[1]),
        ]
        self.direction = RIGHT
        self.grow = 0
        self.alive = True

    def head(self):
        return self.segments[0]

    def turn(self, dir):
        # Prevent reversing directly into self
        if (dir[0] * -1, dir[1] * -1) == self.direction:
            return
        self.direction = dir

    def update(self):
        if not self.alive:
            return
        hx, hy = self.head()
        dx, dy = self.direction
        nx, ny = hx + dx, hy + dy
        # Wrap around screen
        nx %= GRID_WIDTH
        ny %= GRID_HEIGHT
        new_head = (nx, ny)
        # Check self collision
        if new_head in self.segments:
            self.alive = False
            return
        self.segments.insert(0, new_head)
        if self.grow > 0:
            self.grow -= 1
        else:
            self.segments.pop()

    def eat(self):
        self.grow += 1

    def collides_with(self, cells):
        return self.head() in cells

class Apple:
    def __init__(self, snake_cells, obstacle_cells):
        self.position = self._random_pos(snake_cells, obstacle_cells)

    def _random_pos(self, snake_cells, obstacle_cells):
        occupied = set(snake_cells) | set(obstacle_cells)
        free = [(x, y) for x in range(GRID_WIDTH) for y in range(GRID_HEIGHT) if (x, y) not in occupied]
        return random.choice(free) if free else None

    def respawn(self, snake_cells, obstacle_cells):
        self.position = self._random_pos(snake_cells, obstacle_cells)

class Obstacles:
    def __init__(self):
        self.level = 0
        self.cells = []

    def build_for_level(self, level):
        self.level = level
        cells = []
        if level <= 0:
            self.cells = []
            return
        # A few patterns depending on level
        if level == 1:
            # Border gaps
            for x in range(GRID_WIDTH):
                if x in (GRID_WIDTH//2,):
                    continue
                cells.append((x, 2))
                cells.append((x, GRID_HEIGHT-3))
        elif level == 2:
            # Vertical bars
            for y in range(4, GRID_HEIGHT-4):
                if y % 2 == 0:
                    cells.append((GRID_WIDTH//3, y))
                    cells.append((2*GRID_WIDTH//3, y))
        elif level >= 3:
            # Plus shape in center
            cx, cy = GRID_WIDTH//2, GRID_HEIGHT//2
            for x in range(cx-5, cx+6):
                cells.append((x, cy))
            for y in range(cy-4, cy+5):
                cells.append((cx, y))
        self.cells = cells

class HUD:
    def __init__(self, screen):
        self.screen = screen
        self.font = pygame.font.SysFont("consolas", 20)
        self.big_font = pygame.font.SysFont("consolas", 48, bold=True)

    def draw_top_bar(self, score, level, high_score, paused):
        text = f"Score: {score}   Level: {level}   Best: {high_score}"
        if paused:
            text += "   [PAUSED]"
        surf = self.font.render(text, True, WHITE)
        self.screen.blit(surf, (10, 8))

    def draw_center_message(self, header, subtext):
        head_s = self.big_font.render(header, True, ORANGE)
        sub_s = self.font.render(subtext, True, WHITE)
        rect = head_s.get_rect(center=(WINDOW_WIDTH//2, WINDOW_HEIGHT//2 - 20))
        self.screen.blit(head_s, rect)
        rect2 = sub_s.get_rect(center=(WINDOW_WIDTH//2, WINDOW_HEIGHT//2 + 24))
        self.screen.blit(sub_s, rect2)

class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Better Snake")
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True

        self.snake = Snake()
        self.obstacles = Obstacles()
        self.score = 0
        self.level = 0
        self.paused = False
        self.fps = FPS_BASE

        self.apple = Apple(self.snake.segments, self.obstacles.cells)
        self.hud = HUD(self.screen)
        self.high_score = self._load_high_score()
        self.frame = 0  # for tongue flick animation

    def _load_high_score(self):
        try:
            with open(HIGH_SCORE_FILE, 'r') as f:
                return int(f.read().strip() or 0)
        except Exception:
            return 0

    def _save_high_score(self):
        try:
            with open(HIGH_SCORE_FILE, 'w') as f:
                f.write(str(self.high_score))
        except Exception:
            pass

    def reset(self):
        self.snake.reset()
        self.score = 0
        self.level = 0
        self.fps = FPS_BASE
        self.obstacles.build_for_level(self.level)
        self.apple.respawn(self.snake.segments, self.obstacles.cells)

    def increase_difficulty(self):
        # Increase speed every SPEED_INCREMENT_INTERVAL score and add level obstacles every 2 intervals
        new_fps = min(MAX_FPS, FPS_BASE + self.score // SPEED_INCREMENT_INTERVAL)
        self.fps = new_fps
        new_level = (self.score // (2 * SPEED_INCREMENT_INTERVAL))
        if new_level != self.level:
            self.level = new_level
            self.obstacles.build_for_level(self.level)
            # Ensure apple not inside new obstacles
            if self.apple.position in self.obstacles.cells:
                self.apple.respawn(self.snake.segments, self.obstacles.cells)

    def handle_input(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    self.running = False
                elif event.key in (pygame.K_p, pygame.K_SPACE):
                    self.paused = not self.paused
                elif event.key in (pygame.K_r,):
                    if not self.snake.alive:
                        self.reset()
                elif event.key == pygame.K_UP:
                    self.snake.turn(UP)
                elif event.key == pygame.K_DOWN:
                    self.snake.turn(DOWN)
                elif event.key == pygame.K_LEFT:
                    self.snake.turn(LEFT)
                elif event.key == pygame.K_RIGHT:
                    self.snake.turn(RIGHT)

    def update(self):
        if self.paused:
            return
        if not self.snake.alive:
            return
        self.snake.update()
        # Collisions with obstacles
        if self.snake.collides_with(self.obstacles.cells):
            self.snake.alive = False
            return
        # Eat apple
        if self.snake.head() == self.apple.position:
            self.snake.eat()
            self.score += 1
            if self.score > self.high_score:
                self.high_score = self.score
                self._save_high_score()
            self.apple.respawn(self.snake.segments, self.obstacles.cells)
            self.increase_difficulty()

    def draw_grid(self):
        # Background
        self.screen.fill(DARK_GRAY)
        # Grid lines
        for x in range(0, WINDOW_WIDTH, GRID_SIZE):
            pygame.draw.line(self.screen, GRAY, (x, 0), (x, WINDOW_HEIGHT))
        for y in range(0, WINDOW_HEIGHT, GRID_SIZE):
            pygame.draw.line(self.screen, GRAY, (0, y), (WINDOW_WIDTH, y))

    def draw_cell(self, cell, color, eye=False):
        x, y = cell
        rect = Rect(x * GRID_SIZE, y * GRID_SIZE, GRID_SIZE, GRID_SIZE)
        pygame.draw.rect(self.screen, color, rect)
        pygame.draw.rect(self.screen, BLACK, rect, 1)
        if eye:
            # simple eyes on head for flair
            eye_size = 3
            pygame.draw.circle(self.screen, BLACK, (rect.centerx - 4, rect.centery - 4), eye_size)
            pygame.draw.circle(self.screen, BLACK, (rect.centerx + 4, rect.centery - 4), eye_size)

    def cell_center(self, cell):
        cx = cell[0] * GRID_SIZE + GRID_SIZE // 2
        cy = cell[1] * GRID_SIZE + GRID_SIZE // 2
        return cx, cy

    def draw_glossy_apple(self, cell):
        cx, cy = self.cell_center(cell)
        r = GRID_SIZE // 2 - 2
        pygame.draw.circle(self.screen, APPLE_RED, (cx, cy), r)
        # gloss highlight
        gloss_r = max(2, r // 3)
        pygame.draw.circle(self.screen, APPLE_GLOSS, (cx - r//3, cy - r//3), gloss_r)
        # outline
        pygame.draw.circle(self.screen, BLACK, (cx, cy), r, 1)

    def draw_snake(self):
        segs = self.snake.segments
        if not segs:
            return
        # Precompute centers
        centers = [self.cell_center(c) for c in segs]
        max_len = max(1, len(segs) - 1)
        for i, (cx, cy) in enumerate(centers):
            # Taper: head thick, tail thin
            t = i / max_len
            radius = max(3, int(SNAKE_BASE_RADIUS * (1.0 - SNAKE_TAPER * t)))
            color = FOREST_GREEN if i == 0 else LEAF_GREEN
            pygame.draw.circle(self.screen, color, (cx, cy), radius)
            if i < len(centers) - 1:
                nx, ny = centers[i + 1]
                # draw capsule between (cx,cy) and (nx,ny)
                vecx, vecy = nx - cx, ny - cy
                length = max(1, (vecx**2 + vecy**2) ** 0.5)
                # dynamic width uses min of adjacent radii
                nx_radius = max(3, int(SNAKE_BASE_RADIUS * (1.0 - SNAKE_TAPER * ((i+1)/max_len))))
                width = 2 * min(radius, nx_radius)
                if width > 2:
                    pygame.draw.line(self.screen, LEAF_GREEN, (cx, cy), (nx, ny), width)
        # Head details (eyes + tongue)
        self.draw_snake_head_details(centers)

    def draw_snake_head_details(self, centers):
        if not centers:
            return
        hx, hy = centers[0]
        dx, dy = self.snake.direction
        # Eyes position depends on direction
        if dx == 1:  # right
            eye1 = (hx + EYE_OFFSET//2, hy - EYE_OFFSET//2)
            eye2 = (hx + EYE_OFFSET//2, hy + EYE_OFFSET//2)
            tongue_tip = (hx + GRID_SIZE//2, hy)
        elif dx == -1:  # left
            eye1 = (hx - EYE_OFFSET//2, hy - EYE_OFFSET//2)
            eye2 = (hx - EYE_OFFSET//2, hy + EYE_OFFSET//2)
            tongue_tip = (hx - GRID_SIZE//2, hy)
        elif dy == 1:  # down
            eye1 = (hx - EYE_OFFSET//2, hy + EYE_OFFSET//2)
            eye2 = (hx + EYE_OFFSET//2, hy + EYE_OFFSET//2)
            tongue_tip = (hx, hy + GRID_SIZE//2)
        else:  # up
            eye1 = (hx - EYE_OFFSET//2, hy - EYE_OFFSET//2)
            eye2 = (hx + EYE_OFFSET//2, hy - EYE_OFFSET//2)
            tongue_tip = (hx, hy - GRID_SIZE//2)
        pygame.draw.circle(self.screen, BLACK, eye1, EYE_RADIUS)
        pygame.draw.circle(self.screen, BLACK, eye2, EYE_RADIUS)
        # Tongue flick
        phase = self.frame % TONGUE_FLICK_FRAMES
        if TONGUE_ON_RANGE[0] <= phase <= TONGUE_ON_RANGE[1]:
            # forked tongue as two small lines
            base = (hx, hy)
            if dx == 1:
                d1, d2 = (1, -1), (1, 1)
            elif dx == -1:
                d1, d2 = (-1, -1), (-1, 1)
            elif dy == 1:
                d1, d2 = (-1, 1), (1, 1)
            else:
                d1, d2 = (-1, -1), (1, -1)
            pygame.draw.line(self.screen, TONGUE_RED, base, tongue_tip, 2)
            pygame.draw.line(self.screen, TONGUE_RED, base, (tongue_tip[0] + 6*d1[0], tongue_tip[1] + 6*d1[1]), 2)
            pygame.draw.line(self.screen, TONGUE_RED, base, (tongue_tip[0] + 6*d2[0], tongue_tip[1] + 6*d2[1]), 2)

    def render(self):
        self.draw_grid()
        # Draw obstacles
        for cell in self.obstacles.cells:
            self.draw_cell(cell, BLUE)
        # Draw apple
        if self.apple.position:
            self.draw_glossy_apple(self.apple.position)
        # Draw snake
        self.draw_snake()
        # HUD
        self.hud.draw_top_bar(self.score, self.level, self.high_score, self.paused)
        if not self.snake.alive:
            self.hud.draw_center_message(
                "Game Over",
                "Press R to Restart • ESC to Quit"
            )
        pygame.display.flip()

    def run(self):
        self.reset()
        while self.running:
            self.handle_input()
            self.update()
            self.render()
            self.frame = (self.frame + 1) % TONGUE_FLICK_FRAMES
            self.clock.tick(self.fps)
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    Game().run()
