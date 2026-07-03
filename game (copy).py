import pygame
import random
import sys
import os


import arabic_reshaper
from bidi.algorithm import get_display

def render_arabic(text, font, color=(0,0,0)):
    reshaped = arabic_reshaper.reshape(text)      # يعيد تشكيل الحروف
    bidi_text = get_display(reshaped)             # يعكس الاتجاه
    return font.render(bidi_text, True, color)

# --- إعدادات عامة ---
WIDTH, HEIGHT = 1200, 400
FPS = 60
PLAYER_SIZE = 20
WOOD_SIZE = 15
GAME_TIME = 90
SPAWN_INTERVAL = 300  # بالميلي ثانية

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("لعبة جمع الخشب - 3 لاعبين")
clock = pygame.time.Clock()

# --- تحميل الخط العربي ---
font = pygame.font.Font("assets/fonts/Amiri-Regular.ttf", 20)
big_font = pygame.font.Font("assets/fonts/Amiri-Regular.ttf", 40)

# --- الأصوات ---
collect_sound = pygame.mixer.Sound("assets/sounds/collect.mp3")
gameover_sound = pygame.mixer.Sound("assets/sounds/gameover.mp3")

# --- الخلفية (pattern) ---
bg_pattern = pygame.image.load("assets/background/pattern.jpg").convert()
bg_w, bg_h = bg_pattern.get_size()

# --- العوائق ---
obstacle_images = []
for fname in os.listdir("assets/obstacles/"):
    if fname.endswith(".png") or fname.endswith(".jpg"):
        img = pygame.image.load(os.path.join("assets/obstacles/", fname)).convert_alpha()
        obstacle_images.append(img)


class Obstacle:
    def __init__(self, x, y, image):
        self.image = image
        self.rect = self.image.get_rect(topleft=(x, y))

    def draw(self, surface):
        surface.blit(self.image, self.rect)

# --- اللاعب ---
class Player:
    def __init__(self, x, y, color, controls, section_x):
        self.rect = pygame.Rect(x, y, PLAYER_SIZE, PLAYER_SIZE)
        self.color = color
        self.controls = controls
        self.wood_count = 0
        self.section_x = section_x
        self.house_size = 40

    def move(self, keys, obstacles):
        dx, dy = 0, 0
        if keys[self.controls["up"]]: dy -= 3
        if keys[self.controls["down"]]: dy += 3
        if keys[self.controls["left"]]: dx -= 3
        if keys[self.controls["right"]]: dx += 3

        # تجربة الحركة
        new_rect = self.rect.move(dx, dy)

        # منع الخروج من حدود القسم
        if new_rect.x < self.section_x:
            new_rect.x = self.section_x
        if new_rect.right > self.section_x + 400:
            new_rect.right = self.section_x + 400
        if new_rect.top < 0:
            new_rect.top = 0
        if new_rect.bottom > HEIGHT:
            new_rect.bottom = HEIGHT

        # التحقق من الاصطدام بالعوائق
        collision = any(new_rect.colliderect(ob.rect) for ob in obstacles)
        if not collision:
            self.rect = new_rect

    def grow_house(self):
        self.house_size = 40 + (self.wood_count * 5)

    def draw(self, surface):
        pygame.draw.rect(surface, self.color, self.rect)
        # رسم البيت
        house_x = self.section_x + 200 - self.house_size // 2
        house_y = HEIGHT - self.house_size - 10
        pygame.draw.rect(surface, (150, 75, 0), (house_x, house_y, self.house_size, self.house_size))

# --- قطع الخشب ---
class Wood:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, WOOD_SIZE, WOOD_SIZE)

    def draw(self, surface):
        pygame.draw.rect(surface, (139, 69, 19), self.rect)

# --- تعريف اللاعبين ---
players = [
    Player(50, 100, (255,0,0),
           {"up":pygame.K_UP, "down":pygame.K_DOWN, "left":pygame.K_LEFT, "right":pygame.K_RIGHT}, 0),

    Player(450, 100, (0,255,0),
           {"up":pygame.K_w, "down":pygame.K_s, "left":pygame.K_a, "right":pygame.K_d}, 400),

    Player(850, 100, (0,0,255),
           {"up":pygame.K_KP8, "down":pygame.K_KP5, "left":pygame.K_KP4, "right":pygame.K_KP6}, 800),
]

# --- إنشاء ألواح أولية ---
woods = [Wood(random.randint(0, WIDTH-20), random.randint(0, HEIGHT-20)) for _ in range(20)]

# --- إنشاء عوائق مع تصغير وتجنب الخشب ---
obstacles = []
num_obstacles = 12  # عدد العوائق
for i in range(num_obstacles):
    img = random.choice(obstacle_images)

    # حجم عشوائي أصغر
    size = random.randint(20, 40)
    img = pygame.transform.scale(img, (size, size))

    placed = False
    while not placed:
        x = random.randint(0, WIDTH - img.get_width())
        y = random.randint(0, HEIGHT - img.get_height())
        rect = img.get_rect(topleft=(x, y))

        # تأكد ما يتداخل مع أي لوح خشب
        overlap_wood = any(rect.colliderect(wood.rect) for wood in woods)
        overlap_obstacle = any(rect.colliderect(ob.rect) for ob in obstacles)
        overlap_player = any(rect.colliderect(player.rect) for player in players)

        if not overlap_wood and not overlap_obstacle and not overlap_player:
            obstacles.append(Obstacle(x, y, img))
            placed = True

# --- المؤقت ---
start_ticks = pygame.time.get_ticks()
SPAWN_EVENT = pygame.USEREVENT + 1
pygame.time.set_timer(SPAWN_EVENT, SPAWN_INTERVAL)

running = True

game_over = False

while running:
    clock.tick(FPS)
    keys = pygame.key.get_pressed()

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        # توليد خشب جديد
        if event.type == SPAWN_EVENT and not game_over:
            x = random.randint(0, WIDTH - WOOD_SIZE)
            y = random.randint(0, HEIGHT - WOOD_SIZE)
            woods.append(Wood(x, y))

    if not game_over:
        seconds_passed = (pygame.time.get_ticks() - start_ticks) // 1000
        time_left = GAME_TIME - seconds_passed

        if time_left <= 0:
            game_over = True
            gameover_sound.play()
            winner = max(players, key=lambda p: p.wood_count)
            winners = [p for p in players if p.wood_count == winner.wood_count]
        else:
            for player in players:
                player.move(keys, obstacles)

            for player in players:
                for wood in woods[:]:
                    if player.rect.colliderect(wood.rect):
                        woods.remove(wood)
                        player.wood_count += 1
                        player.grow_house()
                        collect_sound.play()

        # --- الرسم ---
        # رسم الخلفية (tile pattern)
        for x in range(0, WIDTH, bg_w):
            for y in range(0, HEIGHT, bg_h):
                screen.blit(bg_pattern, (x, y))

        # تقسيم الشاشة
        pygame.draw.line(screen, (0,0,0), (400,0), (400,HEIGHT), 3)
        pygame.draw.line(screen, (0,0,0), (800,0), (800,HEIGHT), 3)

        # رسم العوائق
        for ob in obstacles:
            ob.draw(screen)

        # رسم الخشب
        for wood in woods:
            wood.draw(screen)

        # رسم اللاعبين + البيوت + العداد
        for i, player in enumerate(players):
            player.draw(screen)
            text = render_arabic(f"اللاعب {i+1}: {player.wood_count} ألواح", font, (0,0,0))
            screen.blit(text, (i*400 + 10, 10))

        # المؤقت
        timer_text = render_arabic(f"الوقت المتبقي: {max(0,time_left)} ثانية", font, (0,0,0))
        screen.blit(timer_text, (WIDTH//2 - 100, 10))

        if game_over:
            screen.fill((200,200,200))
            if len(winners) == 1:
                msg = f"انتهت اللعبة! الفائز هو اللاعب {players.index(winner)+1} 🏆"
            else:
                msg = "انتهت اللعبة! تعادل بين اللاعبين!"
            gameover_text = render_arabic(msg, font, (0,0,0))
            screen.blit(gameover_text, (WIDTH//2 - gameover_text.get_width()//2, HEIGHT//2 - 30))

    pygame.display.flip()

pygame.quit()
sys.exit()
