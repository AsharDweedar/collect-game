import pygame
import random
import sys
import os
import arabic_reshaper
from bidi.algorithm import get_display

# --- إعدادات عامة ---
WIDTH, HEIGHT = 1200, 400
FPS = 60
PLAYER_SIZE = 20
WOOD_SIZE = 15
GAME_TIME = 90
SPAWN_INTERVAL = 300

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("لعبة جمع الخشب - 3 لاعبين")
clock = pygame.time.Clock()

# --- الخط ---
font = pygame.font.Font("assets/fonts/Amiri-Regular.ttf", 20)
big_font = pygame.font.Font("assets/fonts/Amiri-Regular.ttf", 40)

def render_arabic(text, font, color=(0,0,0)):
    reshaped = arabic_reshaper.reshape(text)
    bidi_text = get_display(reshaped)
    return font.render(bidi_text, True, color)

# --- الأصوات ---
collect_sounds = [
    pygame.mixer.Sound("assets/sounds/collect-1.mp3"),  # لاعب 1
    pygame.mixer.Sound("assets/sounds/collect-2.mp3"),  # لاعب 2
    pygame.mixer.Sound("assets/sounds/collect-3.mp3"),  # لاعب 3
]
gameover_sound = pygame.mixer.Sound("assets/sounds/gameover.mp3")

# --- صور اللاعبين ---
player_images = [
    pygame.image.load("assets/players/player1.png").convert_alpha(),
    pygame.image.load("assets/players/player2.png").convert_alpha(),
    pygame.image.load("assets/players/player3.png").convert_alpha(),
]

# --- الخلفية ---
bg_pattern = pygame.image.load("assets/background/pattern.jpg").convert()
bg_w, bg_h = bg_pattern.get_size()

# --- اللاعب ---
class Player:
    def __init__(self, x, y, color, controls, section_x, image):
        self.rect = pygame.Rect(x, y, PLAYER_SIZE, PLAYER_SIZE)
        self.color = color
        self.controls = controls
        self.wood_count = 0
        self.section_x = section_x
        self.progress = 0
        self.image = pygame.transform.scale(image, (PLAYER_SIZE*2, PLAYER_SIZE*2))  # تكبير شوي

    def move(self, keys, obstacles):
        dx, dy = 0, 0
        if keys[self.controls["up"]]: dy -= 3
        if keys[self.controls["down"]]: dy += 3
        if keys[self.controls["left"]]: dx -= 3
        if keys[self.controls["right"]]: dx += 3

        new_rect = self.rect.move(dx, dy)
        if new_rect.x < self.section_x: new_rect.x = self.section_x
        if new_rect.right > self.section_x + 400: new_rect.right = self.section_x + 400
        if new_rect.top < 0: new_rect.top = 0
        if new_rect.bottom > HEIGHT: new_rect.bottom = HEIGHT

        if not any(new_rect.colliderect(ob.rect) for ob in obstacles):
            self.rect = new_rect

    def draw(self, surface):
        # عرض صورة اللاعب
        surface.blit(self.image, self.rect.topleft)

        # progress bar
        bar_x = self.section_x + 380
        bar_y = 20
        bar_height = HEIGHT - 40
        bar_width = 15

        pygame.draw.rect(surface, (180,180,180), (bar_x, bar_y, bar_width, bar_height))
        filled = int(bar_height * (self.progress / 100))
        pygame.draw.rect(surface, self.color, (bar_x, bar_y + bar_height - filled, bar_width, filled))

    def add_progress(self):
        self.progress += 1
        if self.progress > 100:
            self.progress = 100


# --- قطع الخشب ---
class Wood:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, WOOD_SIZE, WOOD_SIZE)

    def draw(self, surface):
        pygame.draw.rect(surface, (139, 69, 19), self.rect)

# --- تعريف اللاعبين ---
players = [
    Player(50, 100, (255,0,0),
           {"up":pygame.K_UP, "down":pygame.K_DOWN, "left":pygame.K_LEFT, "right":pygame.K_RIGHT},
           0, player_images[0]),
    Player(450, 100, (0,255,0),
           {"up":pygame.K_w, "down":pygame.K_s, "left":pygame.K_a, "right":pygame.K_d},
           400, player_images[1]),
    Player(850, 100, (0,0,255),
           {"up":pygame.K_KP8, "down":pygame.K_KP5, "left":pygame.K_KP4, "right":pygame.K_KP6},
           800, player_images[2]),
]

# --- الخشب الأولي ---
woods = []
for i in range(20):  # 20 لوح بداية
    section = i % 3  # وزع بالتساوي بين الأقسام الثلاثة
    x = random.randint(section*400, (section+1)*400 - WOOD_SIZE)
    y = random.randint(0, HEIGHT - WOOD_SIZE)
    woods.append(Wood(x, y))

# --- المؤقت ---
start_ticks = pygame.time.get_ticks()
SPAWN_EVENT = pygame.USEREVENT + 1
pygame.time.set_timer(SPAWN_EVENT, SPAWN_INTERVAL)

running = True
game_over = False
winner = None

while running:
    clock.tick(FPS)
    keys = pygame.key.get_pressed()

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == SPAWN_EVENT and not game_over:
            # اختَر قسم عشوائي لتوليد الخشب فيه
            section = random.randint(0, 2)
            x = random.randint(section*400, (section+1)*400 - WOOD_SIZE)
            y = random.randint(0, HEIGHT - WOOD_SIZE)
            woods.append(Wood(x, y))

    if not game_over:
        seconds_passed = (pygame.time.get_ticks() - start_ticks) // 1000
        time_left = GAME_TIME - seconds_passed

        for player in players:
            player.move(keys, [])

        for i, player in enumerate(players):
            for wood in woods[:]:
                if player.rect.colliderect(wood.rect):
                    woods.remove(wood)
                    player.add_progress()
                    collect_sounds[i].play()  # ← صوت اللاعب نفسه

                    # تحقق من الفوز
                    if player.progress >= 100:
                        game_over = True
                        winner = player
                        gameover_sound.play()
                        break

        # --- الرسم ---
        # الخلفية (pattern)
        for x in range(0, WIDTH, bg_w):
            for y in range(0, HEIGHT, bg_h):
                screen.blit(bg_pattern, (x, y))

        # تقسيم الشاشة
        pygame.draw.line(screen, (0,0,0), (400,0), (400,HEIGHT), 3)
        pygame.draw.line(screen, (0,0,0), (800,0), (800,HEIGHT), 3)

        # رسم الخشب
        for wood in woods:
            wood.draw(screen)

        # رسم اللاعبين + البارات + النصوص
        for i, player in enumerate(players):
            player.draw(screen)
            text = render_arabic(f"اللاعب {i+1}: {player.progress}%", font)
            screen.blit(text, (i*400 + 10, 10))

        # المؤقت
        timer_text = render_arabic(f"الوقت المتبقي: {max(0,time_left)} ثانية", font)
        screen.blit(timer_text, (WIDTH//2 - 100, 10))

        if game_over and winner:
            screen.fill((200,200,200))
            msg = f"انتهت اللعبة! الفائز هو اللاعب {players.index(winner)+1} 🏆"
            gameover_text = render_arabic(msg, big_font)
            screen.blit(gameover_text, (WIDTH//2 - gameover_text.get_width()//2, HEIGHT//2 - 30))

    pygame.display.flip()

pygame.quit()
sys.exit()
