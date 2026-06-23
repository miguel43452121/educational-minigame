"""
Educational Mini-Game: Pac-Man Style Learning Game
Phase 1: Core game with maze, movement, coins, questions, lives, and game states
"""

import sys
import os
from enum import Enum
from dataclasses import dataclass
from typing import List, Tuple, Optional, Set
import random

try:
    import pygame
except ImportError:
    print("pygame is required. Install it with: pip install pygame")
    sys.exit(1)


class GameState(Enum):
    """Game states."""
    MENU = 1
    PLAYING = 2
    GAME_OVER = 3
    VICTORY = 4
    QUESTION = 5


class Direction(Enum):
    """Movement directions."""
    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)
    NONE = (0, 0)


@dataclass
class Question:
    """Represents a quiz question."""
    question: str
    options: List[str]
    correct_answer: int
    explanation: str


class Maze:
    """Represents the game maze."""
    
    # 0 = path, 1 = wall
    DEFAULT_MAZE = [
        "1111111111111111111111111111",
        "1000000000000011000000000001",
        "1011110111110011011110111101",
        "1010001000001000100010000101",
        "1010101111101111101111101011",
        "1000101000000000000000101001",
        "1111101011111110111110101111",
        "1000000010000010000010000001",
        "1011111110111100111011111101",
        "1010000000100010010000000101",
        "1010111011100011001011101011",
        "1000010100000000000010100001",
        "1111010101111111111010101111",
        "1000010000000110000010000001",
        "1011110111110110111110111101",
        "1010000100010000100010000101",
        "1010111011010111011010111011",
        "1000001000010000100010000001",
        "1111111111111111111111111111",
    ]

    def __init__(self, tile_size: int = 30):
        self.tile_size = tile_size
        self.width = len(self.DEFAULT_MAZE[0])
        self.height = len(self.DEFAULT_MAZE)
        self.maze = [list(row) for row in self.DEFAULT_MAZE]
        self.coins: Set[Tuple[int, int]] = set()
        self.question_coins: Set[Tuple[int, int]] = set()
        self._populate_coins()

    def _populate_coins(self):
        """Place coins throughout the maze on empty spaces."""
        for y in range(self.height):
            for x in range(self.width):
                if self.maze[y][x] == '0':
                    # 20% chance for each empty space to have a coin
                    if random.random() < 0.20:
                        self.coins.add((x, y))
                    # 5% chance for question coins
                    elif random.random() < 0.05:
                        self.question_coins.add((x, y))

    def is_walkable(self, x: int, y: int) -> bool:
        """Check if position is walkable (not a wall)."""
        if x < 0 or x >= self.width or y < 0 or y >= self.height:
            return False
        return self.maze[y][x] == '0'

    def get_pixel_size(self) -> Tuple[int, int]:
        """Get the pixel dimensions of the maze."""
        return (self.width * self.tile_size, self.height * self.tile_size)

    def get_spawn_position(self) -> Tuple[int, int]:
        """Get player spawn position (center of maze)."""
        return (self.width // 2, self.height // 2)


class Player:
    """Player character."""

    def __init__(self, x: int, y: int, tile_size: int = 30):
        self.x = x
        self.y = y
        self.tile_size = tile_size
        self.direction = Direction.NONE
        self.next_direction = Direction.NONE
        self.speed = 1  # tiles per move
        self.color = (255, 255, 0)  # Yellow (Pac-Man style)

    def update(self, maze: Maze):
        """Update player position."""
        # Try to move in the next direction
        if self.next_direction != Direction.NONE:
            dx, dy = self.next_direction.value
            new_x, new_y = self.x + dx, self.y + dy
            
            if maze.is_walkable(new_x, new_y):
                self.x = new_x
                self.y = new_y
                self.direction = self.next_direction
                self.next_direction = Direction.NONE
                return

        # Continue in current direction
        if self.direction != Direction.NONE:
            dx, dy = self.direction.value
            new_x, new_y = self.x + dx, self.y + dy
            
            if maze.is_walkable(new_x, new_y):
                self.x = new_x
                self.y = new_y

    def set_direction(self, direction: Direction):
        """Set the next direction to move."""
        self.next_direction = direction

    def get_pixel_position(self) -> Tuple[int, int]:
        """Get pixel position for rendering."""
        return (self.x * self.tile_size, self.y * self.tile_size)

    def get_grid_position(self) -> Tuple[int, int]:
        """Get grid position."""
        return (self.x, self.y)


@dataclass
class GameScore:
    """Tracks game score and stats."""
    coins_collected: int = 0
    questions_answered: int = 0
    correct_answers: int = 0
    score: int = 0
    lives: int = 3

    def add_coin(self, points: int = 10):
        """Collect a coin."""
        self.coins_collected += 1
        self.score += points

    def answer_question(self, correct: bool, points: int = 50):
        """Answer a question."""
        self.questions_answered += 1
        if correct:
            self.correct_answers += 1
            self.score += points
        else:
            self.score = max(0, self.score - 10)

    def lose_life(self):
        """Lose a life."""
        self.lives -= 1

    def get_accuracy(self) -> float:
        """Get answer accuracy percentage."""
        if self.questions_answered == 0:
            return 0.0
        return (self.correct_answers / self.questions_answered) * 100


class QuestionManager:
    """Manages quiz questions."""

    def __init__(self):
        self.questions = self._load_questions()
        self.current_question: Optional[Question] = None
        self.current_index = 0

    def _load_questions(self) -> List[Question]:
        """Load default questions."""
        return [
            Question(
                "What is the chemical symbol for Gold?",
                ["Go", "Gd", "Au", "Ag"],
                2,
                "Gold's symbol is Au, from its Latin name 'aurum'."
            ),
            Question(
                "What is the powerhouse of the cell?",
                ["Nucleus", "Mitochondria", "Ribosome", "Chloroplast"],
                1,
                "The mitochondria produces energy (ATP) for cells."
            ),
            Question(
                "Which process do plants use to make food?",
                ["Respiration", "Photosynthesis", "Fermentation", "Transpiration"],
                1,
                "Photosynthesis converts sunlight into chemical energy."
            ),
            Question(
                "Who wrote 'Romeo and Juliet'?",
                ["Jane Austen", "William Shakespeare", "Charles Dickens", "Mark Twain"],
                1,
                "William Shakespeare wrote this famous tragedy."
            ),
            Question(
                "What is the capital of France?",
                ["Lyon", "Paris", "Marseille", "Nice"],
                1,
                "Paris is the capital and largest city of France."
            ),
            Question(
                "Which is the largest ocean?",
                ["Atlantic", "Indian", "Arctic", "Pacific"],
                3,
                "The Pacific Ocean is the largest, covering 46% of Earth's water."
            ),
            Question(
                "What is the longest river in the world?",
                ["Amazon", "Yangtze", "Nile", "Mississippi"],
                2,
                "The Nile River is approximately 6,650 km long."
            ),
            Question(
                "In what year did World War II end?",
                ["1943", "1944", "1945", "1946"],
                2,
                "WWII ended on September 2, 1945."
            ),
            Question(
                "How many continents are there?",
                ["5", "6", "7", "8"],
                2,
                "There are 7 continents: Asia, Africa, North America, South America, Europe, Oceania, and Antarctica."
            ),
            Question(
                "What is the smallest country in the world?",
                ["Monaco", "Liechtenstein", "Vatican City", "San Marino"],
                2,
                "Vatican City is the smallest country with an area of 0.44 km²."
            ),
        ]

    def get_random_question(self) -> Question:
        """Get a random question."""
        self.current_question = random.choice(self.questions)
        return self.current_question


class GameRenderer:
    """Handles all rendering."""

    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption("Educational Pac-Man Game")
        self.font_large = pygame.font.Font(None, 48)
        self.font_medium = pygame.font.Font(None, 36)
        self.font_small = pygame.font.Font(None, 24)
        self.clock = pygame.time.Clock()

    def draw_maze(self, maze: Maze):
        """Draw the maze."""
        for y in range(maze.height):
            for x in range(maze.width):
                rect = pygame.Rect(
                    x * maze.tile_size,
                    y * maze.tile_size,
                    maze.tile_size,
                    maze.tile_size
                )
                if maze.maze[y][x] == '1':
                    pygame.draw.rect(self.screen, (33, 66, 222), rect)
                    pygame.draw.rect(self.screen, (100, 150, 255), rect, 2)

    def draw_coins(self, maze: Maze):
        """Draw coins on the maze."""
        for coin_x, coin_y in maze.coins:
            center_x = coin_x * maze.tile_size + maze.tile_size // 2
            center_y = coin_y * maze.tile_size + maze.tile_size // 2
            pygame.draw.circle(self.screen, (255, 184, 82), (center_x, center_y), 3)

    def draw_question_coins(self, maze: Maze):
        """Draw question coins (special coins) on the maze."""
        for coin_x, coin_y in maze.question_coins:
            center_x = coin_x * maze.tile_size + maze.tile_size // 2
            center_y = coin_y * maze.tile_size + maze.tile_size // 2
            pygame.draw.circle(self.screen, (255, 0, 0), (center_x, center_y), 5)
            pygame.draw.circle(self.screen, (255, 200, 0), (center_x, center_y), 4)

    def draw_player(self, player: Player):
        """Draw the player character."""
        px, py = player.get_pixel_position()
        radius = player.tile_size // 2 - 2
        pygame.draw.circle(self.screen, player.color, (px + radius + 2, py + radius + 2), radius)

    def draw_ui(self, score: GameScore, maze: Maze):
        """Draw UI elements (score, lives, coin count)."""
        ui_height = 60
        pygame.draw.rect(self.screen, (40, 40, 40), (0, self.height - ui_height, self.width, ui_height))
        pygame.draw.line(self.screen, (100, 100, 100), (0, self.height - ui_height), (self.width, self.height - ui_height), 2)

        # Score
        score_text = self.font_small.render(f"Score: {score.score}", True, (255, 255, 255))
        self.screen.blit(score_text, (10, self.height - 50))

        # Coins
        coins_text = self.font_small.render(f"Coins: {score.coins_collected}/{len(maze.coins) + len(maze.question_coins)}", True, (255, 184, 82))
        self.screen.blit(coins_text, (250, self.height - 50))

        # Questions
        q_text = self.font_small.render(f"Q: {score.correct_answers}/{score.questions_answered}", True, (255, 0, 0))
        self.screen.blit(q_text, (550, self.height - 50))

        # Lives
        lives_text = self.font_small.render(f"Lives: {'❤️ ' * score.lives}", True, (255, 100, 100))
        self.screen.blit(lives_text, (self.width - 200, self.height - 50))

    def draw_game_over(self, score: GameScore):
        """Draw game over screen."""
        self.screen.fill((20, 20, 30))

        game_over_text = self.font_large.render("GAME OVER", True, (255, 0, 0))
        game_over_rect = game_over_text.get_rect(center=(self.width // 2, 150))
        self.screen.blit(game_over_text, game_over_rect)

        score_text = self.font_medium.render(f"Final Score: {score.score}", True, (255, 255, 255))
        score_rect = score_text.get_rect(center=(self.width // 2, 250))
        self.screen.blit(score_text, score_rect)

        stats_text = self.font_small.render(
            f"Coins: {score.coins_collected} | Questions: {score.correct_answers}/{score.questions_answered} | "
            f"Accuracy: {score.get_accuracy():.1f}%",
            True,
            (200, 200, 200)
        )
        stats_rect = stats_text.get_rect(center=(self.width // 2, 320))
        self.screen.blit(stats_text, stats_rect)

        restart_text = self.font_small.render("Press SPACE to restart or Q to quit", True, (100, 255, 100))
        restart_rect = restart_text.get_rect(center=(self.width // 2, 420))
        self.screen.blit(restart_text, restart_rect)

    def draw_victory(self, score: GameScore):
        """Draw victory screen."""
        self.screen.fill((20, 30, 20))

        victory_text = self.font_large.render("VICTORY!", True, (0, 255, 0))
        victory_rect = victory_text.get_rect(center=(self.width // 2, 150))
        self.screen.blit(victory_text, victory_rect)

        score_text = self.font_medium.render(f"Final Score: {score.score}", True, (255, 255, 255))
        score_rect = score_text.get_rect(center=(self.width // 2, 250))
        self.screen.blit(score_text, score_rect)

        stats_text = self.font_small.render(
            f"Coins: {score.coins_collected} | Questions: {score.correct_answers}/{score.questions_answered} | "
            f"Accuracy: {score.get_accuracy():.1f}%",
            True,
            (200, 200, 200)
        )
        stats_rect = stats_text.get_rect(center=(self.width // 2, 320))
        self.screen.blit(stats_text, stats_rect)

        restart_text = self.font_small.render("Press SPACE to restart or Q to quit", True, (100, 255, 100))
        restart_rect = restart_text.get_rect(center=(self.width // 2, 420))
        self.screen.blit(restart_text, restart_rect)

    def draw_question_screen(self, question: Question):
        """Draw question dialog screen."""
        overlay = pygame.Surface((self.width, self.height))
        overlay.set_alpha(200)
        overlay.fill((0, 0, 0))
        self.screen.blit(overlay, (0, 0))

        # Question box
        box_width = 600
        box_height = 400
        box_x = (self.width - box_width) // 2
        box_y = (self.height - box_height) // 2

        pygame.draw.rect(self.screen, (40, 40, 60), (box_x, box_y, box_width, box_height))
        pygame.draw.rect(self.screen, (100, 150, 255), (box_x, box_y, box_width, box_height), 3)

        # Question text
        question_font = pygame.font.Font(None, 28)
        question_words = question.question.split()
        question_lines = []
        current_line = []

        for word in question_words:
            current_line.append(word)
            line_text = " ".join(current_line)
            if question_font.size(line_text)[0] > 550:
                question_lines.append(" ".join(current_line[:-1]))
                current_line = [word]
        question_lines.append(" ".join(current_line))

        y_offset = box_y + 30
        for line in question_lines:
            line_surface = question_font.render(line, True, (255, 255, 255))
            line_rect = line_surface.get_rect(center=(self.width // 2, y_offset))
            self.screen.blit(line_surface, line_rect)
            y_offset += 35

        # Options
        y_offset += 20
        for i, option in enumerate(question.options):
            option_text = self.font_small.render(f"{i + 1}. {option}", True, (200, 255, 200))
            option_rect = option_text.get_rect(x=box_x + 40, y=y_offset)
            self.screen.blit(option_text, option_rect)
            y_offset += 40

        # Instructions
        instr_text = self.font_small.render("Press 1-4 to answer", True, (255, 255, 100))
        instr_rect = instr_text.get_rect(center=(self.width // 2, box_y + box_height - 30))
        self.screen.blit(instr_text, instr_rect)

    def clear(self):
        """Clear screen."""
        self.screen.fill((0, 0, 0))

    def flip(self):
        """Update display."""
        pygame.display.flip()

    def tick(self, fps: int = 60):
        """Tick the clock."""
        self.clock.tick(fps)


class EducationalGame:
    """Main game class."""

    def __init__(self):
        pygame.init()
        
        self.maze = Maze()
        pixel_width, pixel_height = self.maze.get_pixel_size()
        self.screen_width = pixel_width
        self.screen_height = pixel_height + 60  # UI bar
        
        self.renderer = GameRenderer(self.screen_width, self.screen_height)
        self.question_manager = QuestionManager()
        
        spawn_x, spawn_y = self.maze.get_spawn_position()
        self.player = Player(spawn_x, spawn_y, self.maze.tile_size)
        
        self.score = GameScore()
        self.state = GameState.PLAYING
        self.running = True
        self.answer_in_progress = False
        self.show_question_result = False
        self.question_result_timer = 0
        self.correct_on_current = False
        self.initial_coin_count = len(self.maze.coins) + len(self.maze.question_coins)

    def handle_input(self):
        """Handle user input."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            
            if event.type == pygame.KEYDOWN:
                if self.state == GameState.PLAYING:
                    if event.key == pygame.K_UP or event.key == pygame.K_w:
                        self.player.set_direction(Direction.UP)
                    elif event.key == pygame.K_DOWN or event.key == pygame.K_s:
                        self.player.set_direction(Direction.DOWN)
                    elif event.key == pygame.K_LEFT or event.key == pygame.K_a:
                        self.player.set_direction(Direction.LEFT)
                    elif event.key == pygame.K_RIGHT or event.key == pygame.K_d:
                        self.player.set_direction(Direction.RIGHT)
                
                elif self.state == GameState.QUESTION:
                    if event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                        answer_index = int(event.unicode) - 1
                        self.process_answer(answer_index)
                
                elif self.state in (GameState.GAME_OVER, GameState.VICTORY):
                    if event.key == pygame.K_SPACE:
                        self.restart_game()
                    elif event.key == pygame.K_q:
                        self.running = False

    def process_answer(self, answer_index: int):
        """Process player's answer to a question."""
        if self.question_manager.current_question:
            correct = answer_index == self.question_manager.current_question.correct_answer
            self.score.answer_question(correct, points=50)
            self.correct_on_current = correct
            self.show_question_result = True
            self.question_result_timer = 180  # 3 seconds at 60 FPS
            self.answer_in_progress = False

    def update(self):
        """Update game state."""
        if self.state == GameState.PLAYING:
            self.player.update(self.maze)
            self.check_collisions()
            self.check_victory()
        
        elif self.state == GameState.QUESTION:
            if self.show_question_result:
                self.question_result_timer -= 1
                if self.question_result_timer <= 0:
                    self.state = GameState.PLAYING
                    self.show_question_result = False
                    self.answer_in_progress = False

    def check_collisions(self):
        """Check for coin and question collisions."""
        player_pos = self.player.get_grid_position()
        
        # Check regular coins
        if player_pos in self.maze.coins:
            self.maze.coins.remove(player_pos)
            self.score.add_coin(10)
        
        # Check question coins
        if player_pos in self.maze.question_coins:
            self.maze.question_coins.remove(player_pos)
            self.score.add_coin(20)
            self.show_question(player_pos)

    def show_question(self, position: Tuple[int, int]):
        """Show a question to the player."""
        question = self.question_manager.get_random_question()
        self.state = GameState.QUESTION
        self.answer_in_progress = True

    def check_victory(self):
        """Check if player has collected all coins."""
        if len(self.maze.coins) == 0 and len(self.maze.question_coins) == 0:
            self.state = GameState.VICTORY

    def restart_game(self):
        """Restart the game."""
        self.maze = Maze()
        spawn_x, spawn_y = self.maze.get_spawn_position()
        self.player = Player(spawn_x, spawn_y, self.maze.tile_size)
        self.score = GameScore()
        self.state = GameState.PLAYING
        self.answer_in_progress = False
        self.show_question_result = False
        self.initial_coin_count = len(self.maze.coins) + len(self.maze.question_coins)

    def render(self):
        """Render the game."""
        self.renderer.clear()
        
        if self.state == GameState.PLAYING or self.state == GameState.QUESTION:
            self.renderer.draw_maze(self.maze)
            self.renderer.draw_coins(self.maze)
            self.renderer.draw_question_coins(self.maze)
            self.renderer.draw_player(self.player)
            self.renderer.draw_ui(self.score, self.maze)
            
            if self.state == GameState.QUESTION and self.question_manager.current_question:
                if self.show_question_result:
                    # Show result
                    result_text = "CORRECT! ✓" if self.correct_on_current else "INCORRECT! ✗"
                    result_color = (0, 255, 0) if self.correct_on_current else (255, 0, 0)
                    
                    overlay = pygame.Surface((self.screen_width, self.screen_height))
                    overlay.set_alpha(150)
                    overlay.fill((0, 0, 0))
                    self.renderer.screen.blit(overlay, (0, 0))
                    
                    result_surf = self.renderer.font_large.render(result_text, True, result_color)
                    result_rect = result_surf.get_rect(center=(self.screen_width // 2, self.screen_height // 2))
                    self.renderer.screen.blit(result_surf, result_rect)
                    
                    explanation_surf = self.renderer.font_small.render(
                        self.question_manager.current_question.explanation,
                        True,
                        (255, 255, 200)
                    )
                    explanation_rect = explanation_surf.get_rect(center=(self.screen_width // 2, self.screen_height // 2 + 80))
                    self.renderer.screen.blit(explanation_surf, explanation_rect)
                else:
                    self.renderer.draw_question_screen(self.question_manager.current_question)
        
        elif self.state == GameState.GAME_OVER:
            self.renderer.draw_game_over(self.score)
        
        elif self.state == GameState.VICTORY:
            self.renderer.draw_victory(self.score)
        
        self.renderer.flip()

    def run(self):
        """Main game loop."""
        while self.running:
            self.handle_input()
            self.update()
            self.render()
            self.renderer.tick(60)
        
        pygame.quit()


def main():
    """Entry point."""
    game = EducationalGame()
    game.run()


if __name__ == "__main__":
    main()
