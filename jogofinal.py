import pygame
import random
import os
import math

pygame.init()
pygame.mixer.init()

WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Jogo Completo")
clock = pygame.time.Clock()

BASE = os.path.dirname(os.path.abspath(__file__))
def path(f): return os.path.join(BASE, "assets", f)

font = pygame.font.SysFont(None, 36)

# ========= ASSETS =========
player_img = pygame.transform.scale(pygame.image.load(path("player.png")), (50,50))
enemy_img = pygame.transform.scale(pygame.image.load(path("enemy.png")), (50,50))
boss1 = pygame.transform.scale(pygame.image.load(path("boss1.png")), (150,80))
boss2 = pygame.transform.scale(pygame.image.load(path("boss2.png")), (150,80))

shoot_s = pygame.mixer.Sound(path("shoot.wav"))
hit_s = pygame.mixer.Sound(path("hit.wav"))
expl_s = pygame.mixer.Sound(path("explosion.wav"))

pygame.mixer.music.load(path("music.mp3"))
pygame.mixer.music.set_volume(0.3)
pygame.mixer.music.play(-1)

# ========= STATES =========
MENU, PLAYING, GAME_OVER = 0, 1, 2
state = MENU

# ========= CLASSES =========
class Player:
    def __init__(self):
        self.x = WIDTH//2
        self.y = HEIGHT-70
        self.hp = 100
        self.speed = 6

    def move(self, keys):
        if keys[pygame.K_LEFT]: self.x -= self.speed
        if keys[pygame.K_RIGHT]: self.x += self.speed
        self.x = max(0, min(WIDTH-50, self.x))

    def draw(self):
        screen.blit(player_img,(self.x,self.y))


class Bullet:
    def __init__(self,x,y,dx=0,dy=-10):
        self.x,self.y=x,y
        self.dx=dx
        self.dy=dy

    def update(self):
        self.x+=self.dx
        self.y+=self.dy

    def draw(self,color=(255,255,0)):
        pygame.draw.rect(screen,color,(self.x,self.y,5,12))


class Enemy:
    def __init__(self, level):
        self.x=random.randint(0,WIDTH-50)
        self.y=-50
        self.speed=2+level*0.3

    def update(self, player):
        self.y+=self.speed
        if player.x > self.x: self.x+=1
        else: self.x-=1

    def draw(self):
        screen.blit(enemy_img,(self.x,self.y))


class Boss:
    def __init__(self, lvl):
        self.x=WIDTH//2-75
        self.y=80
        self.hp=120+lvl*80
        self.max_hp=self.hp
        self.level=lvl

        self.dir=1
        self.speed=3+lvl
        self.angle=0
        self.timer=0
        self.phase=1

    def update(self):
        self.x+=self.dir*self.speed
        if self.x<=0 or self.x>=WIDTH-150:
            self.dir*=-1

        self.angle+=0.05
        self.y=80+math.sin(self.angle)*30

        if self.hp<=self.max_hp/2:
            self.phase=2

        self.timer+=1

    def shoot(self, bullets, player):
        if self.timer > max(30, 80 - self.level*5):
            self.timer = 0

            # fase 1 → leque
            if self.phase == 1:
                for a in range(-40, 41, 20):
                    dx = math.sin(math.radians(a)) * 4
                    dy = math.cos(math.radians(a)) * 4
                    bullets.append(Bullet(self.x+75,self.y+40,dx,dy))

            # fase 2 → mira no player
            else:
                dx = player.x - self.x
                dy = player.y - self.y
                dist = math.hypot(dx,dy)

                if dist != 0:
                    dx /= dist
                    dy /= dist

                bullets.append(Bullet(self.x+75,self.y+40,dx*6,dy*6))

    def draw(self):
        img = boss1 if self.phase==1 else boss2
        screen.blit(img,(self.x,self.y))


# ========= RESET =========
def reset():
    return Player(), [], [], [], None, 1, 0, 0

# ========= LOOP =========
player, bullets, enemy_bullets, enemies, boss, level, score, kills = reset()
cooldown = 0

running = True
while running:
    screen.fill((0,0,0))

    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            running = False

        if state == MENU and e.type == pygame.KEYDOWN:
            state = PLAYING

        elif state == GAME_OVER and e.type == pygame.KEYDOWN:
            player, bullets, enemy_bullets, enemies, boss, level, score, kills = reset()
            state = PLAYING

    # ========= MENU =========
    if state == MENU:
        screen.blit(font.render("PRESSIONE QUALQUER TECLA",True,(255,255,255)),(180,280))

    # ========= GAME =========
    elif state == PLAYING:
        keys = pygame.key.get_pressed()
        player.move(keys)

        # TIRO PLAYER
        if keys[pygame.K_SPACE] and cooldown == 0:
            bullets.append(Bullet(player.x+25,player.y))
            shoot_s.play()
            cooldown = 10

        if cooldown > 0:
            cooldown -= 1

        # SPAWN
        if boss is None:
            if level % 5 != 0:
                if len(enemies) < level*2 and random.randint(1,10)==1:
                    enemies.append(Enemy(level))
            else:
                boss = Boss(level//5)
                enemies.clear()

        # UPDATE
        for b in bullets[:]:
            b.update()
            if b.y < 0:
                bullets.remove(b)

        for e in enemies[:]:
            e.update(player)

        if boss:
            boss.update()
            boss.shoot(enemy_bullets, player)

        for b in enemy_bullets[:]:
            b.update()
            if b.y > HEIGHT or b.x < 0 or b.x > WIDTH:
                enemy_bullets.remove(b)

        # COLISÕES
        player_rect = pygame.Rect(player.x,player.y,50,50)

        for b in enemy_bullets[:]:
            if player_rect.colliderect(pygame.Rect(b.x,b.y,5,12)):
                enemy_bullets.remove(b)
                player.hp -= 5
                hit_s.play()

        for e in enemies[:]:
            if player_rect.colliderect(pygame.Rect(e.x,e.y,50,50)):
                enemies.remove(e)
                player.hp -= 5

        for b in bullets[:]:
            rect = pygame.Rect(b.x,b.y,5,12)

            for e in enemies[:]:
                if rect.colliderect(pygame.Rect(e.x,e.y,50,50)):
                    enemies.remove(e)
                    bullets.remove(b)
                    score += 10
                    kills += 1
                    expl_s.play()
                    break

            if boss and rect.colliderect(pygame.Rect(boss.x,boss.y,150,80)):
                boss.hp -= 1
                bullets.remove(b)
                score += 5

                if boss.hp <= 0:
                    boss = None
                    level += 1

        # LEVEL
        if boss is None and level % 5 != 0:
            if kills >= level*3:
                kills = 0
                level += 1

        if player.hp <= 0:
            state = GAME_OVER

        # DRAW
        player.draw()

        for b in bullets: b.draw()
        for e in enemies: e.draw()
        for b in enemy_bullets: b.draw((255,0,0))

        if boss:
            boss.draw()
            pygame.draw.rect(screen,(255,0,0),(boss.x,boss.y-10,150,10))
            pygame.draw.rect(screen,(0,255,0),(boss.x,boss.y-10,150*(boss.hp/boss.max_hp),10))

        pygame.draw.rect(screen,(255,0,0),(10,50,200,10))
        pygame.draw.rect(screen,(0,255,0),(10,50,2*player.hp,10))

        screen.blit(font.render(f"Level: {level}",True,(255,255,255)),(10,10))
        screen.blit(font.render(f"Score: {score}",True,(255,255,255)),(10,30))

    # ========= GAME OVER =========
    elif state == GAME_OVER:
        screen.blit(font.render("GAME OVER",True,(255,0,0)),(300,250))
        screen.blit(font.render("APERTE UMA TECLA",True,(255,255,255)),(250,300))

    pygame.display.update()
    clock.tick(60)

pygame.quit()