import math
import random
import sys

import pygame

pygame.init()

WIDTH, HEIGHT = 480, 720
FPS = 120
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Меткий нож")
clock = pygame.time.Clock()

font_big = pygame.font.SysFont("arial", 48, bold=True)
font = pygame.font.SysFont("arial", 26, bold=True)

CENTER = (WIDTH // 2, 250)
RADIUS = 100          # радиус бревна
KNIFE_START_Y = 580   # откуда летит нож (кончик)
KNIFE_SPEED = 28
MIN_GAP = 11          # минимальный угол между ножами (градусы)


def make_knife():
    """Нож остриём вверх: кончик в точке (10, 0)."""
    s = pygame.Surface((20, 110), pygame.SRCALPHA)
    pygame.draw.polygon(s, (220, 225, 235), [(10, 0), (17, 20), (17, 65), (3, 65), (3, 20)])
    pygame.draw.rect(s, (240, 190, 60), (1, 65, 18, 7))
    pygame.draw.rect(s, (120, 60, 40), (4, 72, 12, 38), border_radius=4)
    return s


KNIFE = make_knife()


def angle_diff(a, b):
    return abs((a - b + 180) % 360 - 180)


def point_on_log(angle, dist):
    """Угол 90° - это низ бревна (туда прилетает нож)."""
    rad = math.radians(angle)
    return (CENTER[0] + math.cos(rad) * dist, CENTER[1] + math.sin(rad) * dist)


def draw_stuck_knife(angle):
    # центр ножа на расстоянии: радиус + половина длины - глубина входа
    pos = point_on_log(angle, RADIUS + 55 - 20)
    img = pygame.transform.rotate(KNIFE, 90 - angle)
    screen.blit(img, img.get_rect(center=pos))


def draw_text(text, f, color, y):
    img = f.render(text, True, color)
    screen.blit(img, img.get_rect(center=(WIDTH // 2, y)))


class Game:
    def __init__(self):
        self.best = 0
        self.reset()

    def reset(self):
        self.level = 1
        self.score = 0
        self.apples_count = 0
        self.new_level()
        self.state = "play"

    def new_level(self):
        self.rotation = 0
        self.knives_left = min(6 + self.level // 2, 10)
        self.flying_y = None
        self.timer = 0
        self.speed = random.choice([-1, 1]) * min(1.5 + self.level * 0.25, 4)
        self.current_speed = self.speed

        # углы хранятся относительно бревна
        self.stuck = []
        for _ in range(min(self.level - 1, 4)):
            self.add_random(self.stuck, self.stuck)
        self.apples = []
        for _ in range(random.randint(1, 2)):
            self.add_random(self.apples, self.stuck + self.apples)

    def add_random(self, target, occupied):
        for _ in range(100):
            a = random.uniform(0, 360)
            if all(angle_diff(a, b) > 28 for b in occupied):
                target.append(a)
                return

    def throw(self):
        if self.state == "over":
            self.reset()
        elif self.flying_y is None and self.knives_left > 0:
            self.flying_y = KNIFE_START_Y
            self.knives_left -= 1

    def update(self):
        if self.state != "play":
            return
        self.timer += 1

        # с 3-го уровня бревно иногда меняет скорость
        if self.level >= 3 and self.timer % 150 == 0:
            self.current_speed = self.speed * random.choice([-1, 0.4, 1, 1.4])
        self.rotation = (self.rotation + self.current_speed) % 360

        if self.flying_y is None:
            return
        self.flying_y -= KNIFE_SPEED
        if self.flying_y > CENTER[1] + RADIUS - 20:
            return

        # нож долетел до бревна
        self.flying_y = None
        hit = (90 - self.rotation) % 360

        if any(angle_diff(hit, a) < MIN_GAP for a in self.stuck):
            self.state = "over"
            self.best = max(self.best, self.score)
            return

        for apple in self.apples[:]:
            if angle_diff(hit, apple) < 14:
                self.apples.remove(apple)
                self.apples_count += 1

        self.stuck.append(hit)
        self.score += 1
        self.best = max(self.best, self.score)

        if self.knives_left == 0:
            self.level += 1
            self.new_level()

    def draw(self):
        screen.fill((28, 32, 48))

        for a in self.stuck:
            draw_stuck_knife((a + self.rotation) % 360)

        # бревно с годовыми кольцами
        pygame.draw.circle(screen, (110, 70, 40), CENTER, RADIUS)
        pygame.draw.circle(screen, (190, 140, 85), CENTER, RADIUS - 10)
        for r in (65, 40, 15):
            pygame.draw.circle(screen, (150, 105, 60), CENTER, r, 3)
        pygame.draw.line(screen, (110, 70, 40), CENTER,
                         point_on_log(self.rotation, RADIUS - 12), 3)

        for a in self.apples:
            x, y = point_on_log((a + self.rotation) % 360, RADIUS + 12)
            pygame.draw.circle(screen, (220, 50, 60), (int(x), int(y)), 13)
            pygame.draw.circle(screen, (90, 190, 80), (int(x) + 5, int(y) - 12), 5)

        # летящий или готовый к броску нож
        if self.state == "play":
            if self.flying_y is not None:
                screen.blit(KNIFE, (CENTER[0] - 10, self.flying_y))
            elif self.knives_left > 0:
                screen.blit(KNIFE, (CENTER[0] - 10, KNIFE_START_Y))

        # индикатор оставшихся ножей
        for i in range(self.knives_left):
            pygame.draw.rect(screen, (220, 225, 235), (20, HEIGHT - 40 - i * 22, 28, 8),
                             border_radius=3)

        screen.blit(font.render(f"Счёт: {self.score}", True, (255, 255, 255)), (20, 20))
        screen.blit(font.render(f"Яблоки: {self.apples_count}", True, (255, 120, 120)), (20, 55))
        screen.blit(font.render(f"Уровень {self.level}", True, (240, 190, 60)), (WIDTH - 160, 20))

        if self.state == "over":
            shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 180))
            screen.blit(shade, (0, 0))
            draw_text("Игра окончена", font_big, (255, 90, 90), 280)
            draw_text(f"Счёт: {self.score}   Рекорд: {self.best}", font, (255, 255, 255), 350)
            draw_text("Пробел или клик - заново", font, (200, 200, 200), 410)


def main():
    game = Game()
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                game.throw()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                game.throw()

        game.update()
        game.draw()
        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()
