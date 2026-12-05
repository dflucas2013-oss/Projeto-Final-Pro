#pgzero
import math
import time

WIDTH = 600
HEIGHT = 300

TITLE = "Bubble story"
FPS = 600

# ---------------- OBJETOS ----------------
cell = Actor('stone', size=(66,33))
cell1 = Actor('grass', size=(66,33))
p1 = Actor("character_green_walk_a", (100, 140), size=(150,150))
p2 = Actor("character_yellow_walk_a", (300, 140), size=(150,150))
p3 = Actor("character_beige_walk_a", (500, 140), size=(150,150))
p1g = Actor("greenidle", size=(75,75))
p1g.pos = (WIDTH // 2, 100)
base_y = p1g.y

menuin2 = Actor("background_fade_trees", size=(600,300))
menuin = Actor("menu11", size=(600,300))
menugame = Actor("background_color_hills", size=(600,300))
buttons = Actor("button", (300,150), size=(150,50))

mode = "menu1"

# ---------------- MAPA ----------------
map_width_blocks = 60
map_height_blocks = 12
my_map = [[0 for _ in range(map_width_blocks)] for _ in range(map_height_blocks)]

# Camada de pedra e terra
for x in range(map_width_blocks):
    my_map[map_height_blocks-1][x] = 2  # pedra base
    my_map[map_height_blocks-2][x] = 1  # terra

# Triângulo de montanha
mountain_start = 20
mountain_height = 5
for h in range(mountain_height):
    row = map_height_blocks - 3 - h
    for dx in range(-h, h+1):
        col = mountain_start + mountain_height + dx
        if 0 <= col < map_width_blocks:
            if dx == -h or dx == h:
                my_map[row][col] = 1
            else:
                my_map[row][col] = 2

# Plataformas flutuantes
floating = [(8,2), (12,1), (40,2), (50,3)]
for col,row_offset in floating:
    row = map_height_blocks - 3 - row_offset
    if row >= 0 and col < map_width_blocks:
        my_map[row][col] = 1

map_width = len(my_map[0]) * cell.width
map_height = len(my_map) * cell.height
map_offset_y = HEIGHT - map_height

# ---------------- CÂMERA ----------------
camera_x = 0

# ---------------- FÍSICA ----------------
gravity = 1200
velocity_y = 0
jump_force = -400
jump_hold_force = -700
max_jump_time = 0.25
jump_time = 0

on_ground = False
base_speed = 110
turbo_multiplier = 1.8
is_running = False

# ---------------- ANIMAÇÃO ----------------
walk_time = 0
bob_amount = 5
walk_bob_speed = 4
run_bob_speed = 10

# ---------------- VIDA ----------------
max_lives = 5
player_lives = 3
life_sprites = [Actor("life",size = (50,50)) for _ in range(max_lives)]
for i, life in enumerate(life_sprites):
    life.pos = (WIDTH - 20 - i*30, 20)

player_dead = False
death_time = 0

# ---------------- INVENCIBILIDADE ----------------
damage_cooldown = 2  # segundos
last_damage_time = -damage_cooldown
hit_sprite_duration = 1  # segundos
hit_start_time = 0
is_hit_sprite = False

# ---------------- MOEDAS ----------------
total_coins = 100
collected_coins = 0
coin_sprites = []
coin_icon = Actor("coin",(300,300))  # contador no canto esquerdo superior

# espalhar moedas pelo mapa
import random
for _ in range(total_coins):
    while True:
        col = random.randint(0,map_width_blocks-1)
        row = random.randint(0,map_height_blocks-3)
        if my_map[row][col] == 0:  # só colocar no ar
            coin_sprites.append(Actor("coin", size = (50,50), pos=(col*cell.width + cell.width//2, row*cell.height + map_offset_y + cell.height//2)))
            break

# ---------------- INIMIGOS ----------------
class Slime:
    def __init__(self, x, y):
        self.actor = Actor("slime", pos=(x, y), size=(50,50))
        self.start_x = x
        self.range = 50
        self.speed = 50
        self.direction = 1
        self.velocity_y = 0
        self.alive = True
        self.width = 50
        self.height = 50

    def update(self, dt):
        if not self.alive or not self.actor:
            return
        self.actor.x += self.direction * self.speed * dt
        if abs(self.actor.x - self.start_x) >= self.range:
            self.direction *= -1
        self.velocity_y += gravity * dt
        self.actor.y += self.velocity_y * dt
        col = int(self.actor.x // cell.width)
        if 0 <= col < map_width_blocks:
            row = map_height_blocks - 1
            tile_top = row * cell.height + map_offset_y - cell.height
            if self.actor.y + self.height/2 >= tile_top:
                self.actor.y = tile_top - self.height/2
                self.velocity_y = 0

    def draw(self, cam_x):
        if self.alive and self.actor:
            old_x = self.actor.x
            self.actor.x -= cam_x
            self.actor.draw()
            self.actor.x = old_x

enemies = [Slime(400,50), Slime(600,50), Slime(800,50), Slime(1000,500), Slime(1200,50)]

# ---------------- MAPA DRAW ----------------
def map_draw():
    start_col = int(camera_x // cell.width)
    end_col = start_col + int(WIDTH // cell.width) + 2
    for i in range(len(my_map)):
        for j in range(start_col, min(end_col, len(my_map[0]))):
            x = cell.width * j - camera_x
            y = cell.height * i + map_offset_y
            tile = my_map[i][j]
            if tile == 1:
                cell1.left = x
                cell1.top = y
                cell1.draw()
            elif tile == 2:
                cell.left = x
                cell.top = y
                cell.draw()

# ---------------- COLISÃO ----------------
def check_collision():
    global velocity_y, on_ground, base_y
    on_ground = False
    player_world_x = camera_x + p1g.x
    col = int(player_world_x // cell.width)
    for row in range(len(my_map)):
        if 0 <= col < len(my_map[0]):
            tile = my_map[row][col]
            if tile in [1,2]:
                tile_top = row * cell.height + map_offset_y
                tile_bottom = tile_top + cell.height
                player_bottom = base_y + p1g.height/2
                player_top = base_y - p1g.height/2
                if velocity_y >= 0 and player_bottom >= tile_top and player_top < tile_top:
                    base_y = tile_top - p1g.height/2
                    velocity_y = 0
                    on_ground = True
                elif velocity_y < 0 and player_top <= tile_bottom and player_bottom > tile_bottom:
                    base_y = tile_bottom + p1g.height/2
                    velocity_y = 0

# ---------------- DRAW ----------------
def draw():
    global player_dead
    if mode == "menu1":
        menuin.draw()
        buttons.draw()
        screen.draw.text("Jogar", center=(300,140), color="black")
    elif mode == "menu2":
        menuin2.draw()
        p1.draw()
        p2.draw()
        p3.draw()
        screen.draw.text("Escolha seu personagem", center=(300,50), color="black")
    elif mode == "game":
        menugame.draw()
        map_draw()
        for enemy in enemies:
            enemy.draw(camera_x)
        for coin in coin_sprites:
            coin.x -= camera_x
            coin.draw()
            coin.x += camera_x
        if p1g:
            p1g.draw()
        # vida
        for i in range(player_lives):
            life_sprites[i].draw()
        # contador de moedas
        screen.draw.text(collected_coins, (70, 20), color="yellow", fontsize=30)
        # morte
        if player_dead:
            screen.draw.text("Você foi derrotado", center=(WIDTH//2, HEIGHT//2), color="red", fontsize=40)

# ---------------- UPDATE ----------------
def update(dt):
    global velocity_y, jump_time, camera_x, walk_time, base_y
    global player_lives, player_dead, death_time, last_damage_time, hit_start_time, is_hit_sprite
    global collected_coins

    if mode != "game" or not p1g:
        return

    current_time = time.time()

    # se morreu, contar 3s e voltar para menu
    if player_dead:
        death_time += dt
        if death_time >= 3:
            restart_game()
        return

    speed = base_speed * (turbo_multiplier if is_running else 1)
    moving = False
    if keyboard.left:
        camera_x -= speed * dt
        moving = True
    if keyboard.right:
        camera_x += speed * dt
        moving = True
    camera_x = max(0, min(camera_x, map_width - WIDTH))

    velocity_y += gravity * dt
    base_y += velocity_y * dt
    check_collision()

    # animação bob
    if moving and on_ground:
        walk_time += dt * (run_bob_speed if is_running else walk_bob_speed)
        bob_offset = math.sin(walk_time) * bob_amount
        p1g.y = base_y + bob_offset
    else:
        walk_time = 0
        p1g.y = base_y

    if base_y > HEIGHT + 200:
        base_y = 100
        velocity_y = 0

    # Sprites
    if is_hit_sprite:
        if current_time - hit_start_time >= hit_sprite_duration:
            is_hit_sprite = False
            p1g.image = "greenidle"
    else:
        if keyboard.down:
            p1g.image = "greenb"
        elif not on_ground:
            p1g.image = "greenjump"
        else:
            if moving:
                p1g.image = "greenwalk1"
            else:
                p1g.image = "greenidle"

    # pulo segurando espaço
    if keyboard.space and jump_time > 0:
        velocity_y += jump_hold_force * dt
        jump_time -= dt

    # update inimigos
    for enemy in enemies:
        enemy.update(dt)
        if enemy.alive:
            dx = (camera_x + p1g.x) - enemy.actor.x
            dy = base_y - enemy.actor.y
            if abs(dx) < (p1g.width/2 + enemy.width/2) and abs(dy) < (p1g.height/2 + enemy.height/2):
                if velocity_y > 0:
                    enemy.alive = False
                    velocity_y = jump_force / 2
                else:
                    if current_time - last_damage_time >= damage_cooldown and player_lives > 0:
                        player_lives -= 1
                        last_damage_time = current_time
                        is_hit_sprite = True
                        hit_start_time = current_time
                        p1g.image = "greenhit"
                        if player_lives == 0:
                            player_dead = True
                            death_time = 0

    # coletar moedas
    for coin in coin_sprites[:]:
        dx = (camera_x + p1g.x) - coin.x
        dy = base_y - coin.y
        if abs(dx) < (p1g.width/2 + 10) and abs(dy) < (p1g.height/2 + 10):
            coin_sprites.remove(coin)
            collected_coins += 1
            if collected_coins % 25 == 0 and player_lives < max_lives:
                player_lives += 1
            if collected_coins >= 100:
                collected_coins = 0

# ---------------- RESTART ----------------
def restart_game():
    global player_lives, player_dead, camera_x, base_y, velocity_y, jump_time, last_damage_time, is_hit_sprite, collected_coins
    player_lives = 3
    player_dead = False
    camera_x = 0
    base_y = 100
    velocity_y = 0
    jump_time = 0
    last_damage_time = -damage_cooldown
    is_hit_sprite = False
    collected_coins = 0
    if p1g:
        p1g.y = base_y
        p1g.image = "greenidle"
    # reinicia inimigos
    for enemy in enemies:
        enemy.alive = True
        enemy.actor.x = enemy.start_x
        enemy.actor.y = 50
    # reinicia moedas
    for _ in range(total_coins):
        while True:
            col = random.randint(0,map_width_blocks-1)
            row = random.randint(0,map_height_blocks-3)
            if my_map[row][col] == 0:
                coin_sprites.append(Actor("coin",size = (50,50), pos=(col*cell.width + cell.width//2, row*cell.height + map_offset_y + cell.height//2)))
                break

# ---------------- CONTROLES ----------------
def on_key_down(key):
    global velocity_y, jump_time, is_running
    if mode != "game" or not p1g:
        return
    if key == keys.SPACE and on_ground:
        velocity_y = jump_force
        jump_time = max_jump_time
    if key == keys.Q:
        is_running = not is_running

# ---------------- MOUSE ----------------
def on_mouse_down(button, pos):
    global mode, camera_x, velocity_y, base_y
    if mode == "menu1":
        if buttons.collidepoint(pos):
            mode = "menu2"
    elif mode == "menu2":
        if p1.collidepoint(pos):
            camera_x = 0
            base_y = 100
            velocity_y = 0
            p1g.y = base_y
            mode = "game"
