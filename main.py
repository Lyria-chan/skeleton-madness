import pgzrun
import random

TILE_SIZE = 32
GRID_WIDTH = 20
GRID_HEIGHT = 15

WIDTH = TILE_SIZE * GRID_WIDTH
HEIGHT = TILE_SIZE * GRID_HEIGHT


class Entity(Actor):
    def __init__(self, tile_x, tile_y, name, anchor=("center", "bottom")):
        super().__init__(name, anchor=anchor)
        self.tile_x = tile_x
        self.tile_y = tile_y
        self.name = name
        self.image_name = name
        self.x = self.tile_x * TILE_SIZE + (TILE_SIZE // 2)
        self.y = self.tile_y * TILE_SIZE
        self.moving = False
        self.next_move = None
        self.animate = True
        self.animation_frame = random.randint(0, 59)

    def draw(self):
        if self.animate == True:
            # change animation frames between 0 and 1 based on current frame
            self.image = self.image_name + "_" + str(self.animation_frame // 30)
        super().draw()

    def teleport(self, tile_x, tile_y):
        self.tile_x = tile_x
        self.tile_y = tile_y
        self.x = self.tile_x * TILE_SIZE + (TILE_SIZE // 2)
        self.y = self.tile_y * TILE_SIZE

    def move(self, direction, tween="accel_decel", duration=0.15):
        if self.moving:
            self.next_move = direction
            return

        self.moving = True
        self.move_dir = direction

        if direction == "up":
            animate(self, tween, duration, on_finished=self.stop_moving, y=self.y - TILE_SIZE)
        elif direction == "down":
            animate(self, tween, duration, on_finished=self.stop_moving, y=self.y + TILE_SIZE)
        elif direction == "left":
            animate(self, tween, duration, on_finished=self.stop_moving, x=self.x - TILE_SIZE)
            self.image_name = self.name + "_flipped"
        elif direction == "right":
            animate(self, tween, duration, on_finished=self.stop_moving, x=self.x + TILE_SIZE)
            self.image_name = self.name

    def stop_moving(self):
        # update tile positions
        if self.move_dir == "up":
            self.tile_y -= 1
        elif self.move_dir == "down":
            self.tile_y += 1
        elif self.move_dir == "left":
            self.tile_x -= 1
        elif self.move_dir == "right":
            self.tile_x += 1

        self.moving = False

        # execute next move if cached
        if self.next_move:
            direction = self.next_move
            self.next_move = None
            self.move(direction)


class Player(Entity):
    def __init__(self):
        super().__init__(tile_x=9, tile_y=13, name="player")
        self.projectiles = []
        self.idle_frame = 0

    # cut part of the image name to change animation
    def trim_image_name(self, string="_cast"):
        if string in self.image_name:
            self.image_name = self.image_name.split(string)[0]

    def shoot(self, direction):
        self.animation_frame = 20
        # clear out remaining cast animation
        self.trim_image_name("_cast")
        if direction == "left" and "_flipped" not in self.image_name:
            self.image_name += "_flipped"
        if direction == "right" and "_flipped" in self.image_name:
            self.trim_image_name("_flipped")
        if not "_cast" in self.image_name:
            self.image_name += "_cast"

        sounds.shoot.play()
        # schedule reverting the shooting animation
        clock.schedule_unique(self.trim_image_name, 0.3)
        self.projectiles.append(Projectile(self.x // TILE_SIZE, self.y // TILE_SIZE, direction))

    def move(self, direction, tween="accel_decel", duration=0.15):
        going_out_of_bounds = False
        # check and prevent possible out of bounds
        if direction == "up" and self.tile_y - 1 < 2:
            going_out_of_bounds = True
        elif direction == "down" and self.tile_y + 1 > GRID_HEIGHT:
            going_out_of_bounds = True
        elif direction == "right" and self.tile_x + 1 > GRID_WIDTH - 1:
            going_out_of_bounds = True
        elif direction == "left" and self.tile_x - 1 < 0:
            going_out_of_bounds = True

        if going_out_of_bounds == False:
            return super().move(direction, tween, duration)


class Enemy(Entity):
    def __init__(self):
        # choose off-screen spawn position at random
        self.spawn_position = []
        side = random.choice(["top", "bottom", "left", "right"])

        if side == "top":
            self.spawn_position = [random.randint(0, GRID_WIDTH - 2), -1]
        elif side == "bottom":
            self.spawn_position = [random.randint(0, GRID_WIDTH - 2), GRID_HEIGHT + 2]
        elif side == "left":
            self.spawn_position = [-2, random.randint(1, GRID_HEIGHT - 1)]
        elif side == "right":
            self.spawn_position = [GRID_WIDTH, random.randint(1, GRID_HEIGHT - 1)]

        tile_x = self.spawn_position[0]
        tile_y = self.spawn_position[1]
        super().__init__(tile_x, tile_y, "enemy", anchor=("center", "bottom"))
        self.speed = 1
        self.intelligence = 0.8
        self.move_timer = self.animation_frame

    def move_towards(self, entity):
        # move towards target
        # if y and x distance are the same, go to closest y first
        y_distance = abs(self.tile_y - entity.tile_y)
        x_distance = abs(self.tile_x - entity.tile_x)
        if y_distance >= x_distance:
            if self.tile_y < entity.tile_y:
                self.move("down")
            elif self.tile_y > entity.tile_y:
                self.move("up")
        else:
            if self.tile_x < entity.tile_x:
                self.move("right")
            elif self.tile_x > entity.tile_x:
                self.move("left")

    def move(self, direction):
        # if smart enough, move towards player. if not, move randomly
        if random.uniform(0, 1) > self.intelligence:
            direction = random.choice(["up", "down", "left", "right"])

        # check if movement won't collide with another enemy
        for enemy in game.enemies:
            if enemy != self:
                if direction == "up" and enemy.tile_x == self.tile_x and enemy.tile_y == self.tile_y - 1:
                    return
                elif direction == "down" and enemy.tile_x == self.tile_x and enemy.tile_y == self.tile_y + 1:
                    return
                elif direction == "left" and enemy.tile_x == self.tile_x - 1 and enemy.tile_y == self.tile_y:
                    return
                elif direction == "right" and enemy.tile_x == self.tile_x + 1 and enemy.tile_y == self.tile_y:
                    return
        super().move(direction)

    def try_to_move(self, difficulty):
        if self.move_timer > 0:
            self.move_timer -= 1
        else:
            base_delay = 60
            # semi-random movement timer
            self.move_timer = max(5, 30 - difficulty // 20,
                                  base_delay - difficulty + random.randint(0, 30 - difficulty // 20))
            self.move_towards(player)


class Projectile(Entity):
    def __init__(self, tile_x, tile_y, direction):
        super().__init__(tile_x, tile_y, "projectile", anchor=("center", "center"))
        self.move_dir = direction
        self.lifetime = 0
        self.angle = 0
        self.moving = False
        self.animate = False
        # set spawning position based on direction
        if direction == "right":
            self.x = self.tile_x * TILE_SIZE + TILE_SIZE + (TILE_SIZE // 2)
            self.y = self.tile_y * TILE_SIZE - TILE_SIZE
        elif direction == "left":
            self.x = self.tile_x * TILE_SIZE - (TILE_SIZE // 2)
            self.y = self.tile_y * TILE_SIZE - TILE_SIZE
            self.angle = 180
        elif direction == "up":
            self.angle = 90
            self.y = self.tile_y * TILE_SIZE - TILE_SIZE * 2
        elif direction == "down":
            self.angle = 270
            self.y = self.tile_y * TILE_SIZE + (TILE_SIZE // 2)

    def move_and_kill(self, enemies):
        if not self.moving:
            self.move(self.move_dir, tween="linear", duration=0.08)
        # remove projectile if out of bounds
        if self.x < -32 or self.x > WIDTH + 32 or self.y < -32 or self.y > HEIGHT + 32:
            player.projectiles.remove(self)
            return

        for enemy in enemies:
            if self.colliderect(enemy):
                # target hit
                enemies.remove(enemy)
                player.projectiles.remove(self)
                game.increase_score(10)
                sounds.enemy_die.play()
                break


class Game():
    def __init__(self):
        self.in_menu = True
        self.in_level = False
        self.in_game_over = False
        self.play_music = True
        self.tick = 0
        self.difficulty = 20
        self.enemies = []
        self.score = 0
        self.menu_textboxes = {
            "title": ["Skeleton Madness", Rect(WIDTH // 2 - 200, HEIGHT // 2 - 200, 400, 120), "deutsch"],
            "start": ["Start Game", Rect(WIDTH // 2 - 120, HEIGHT // 2 - 20, 240, 50), "custom_font"],
            "music_on": ["Music On", Rect(WIDTH // 2 - 100, HEIGHT // 2 + 40, 200, 40), "custom_font"],
            "music_off": ["Music Off", Rect(WIDTH // 2 - 100, HEIGHT // 2 + 40, 200, 40), "custom_font"],
            "exit": ["Exit", Rect(WIDTH // 2 - 100, HEIGHT // 2 + 90, 200, 40), "custom_font"],
            "game_over": ["Game Over!", Rect(WIDTH // 2 - 120, HEIGHT // 2 - 130, 240, 50), "custom_font"],
            "back": ["Back to Main Menu", Rect(WIDTH // 2 - 100, HEIGHT // 2 + 30, 200, 40), "custom_font"]}
        # start bgm
        music.set_volume(0.5)
        music.play("asgore_theme")

    def toggle_music(self):
        if music.is_playing("asgore_theme"):
            self.play_music = False
            music.pause()
        else:
            self.play_music = True
            music.unpause()

    def start_game(self):
        self.in_game_over = False
        self.tick = 0
        self.score = 0
        self.difficulty = 20
        self.enemies = []
        self.in_menu = False
        self.in_level = True
        self.enemy_spawn_timer = 120
        player.projectiles = []
        player.teleport(9, 13)

    def return_to_menu(self):
        self.in_menu = True
        self.in_level = False
        self.in_game_over = False

    def game_over(self):
        self.in_menu = False
        self.in_level = False
        self.in_game_over = True

    def try_spawning_enemy(self):
        # see if it's time to spawn a new enemy
        if game.enemy_spawn_timer > 0:
            game.enemy_spawn_timer -= 1
            return
        self.enemies.append(Enemy())
        base_delay = 120
        # semi-random spawn timer
        game.enemy_spawn_timer = max(5, 30 - self.difficulty // 20,
                                     base_delay - self.difficulty + random.randint(0, 30 - self.difficulty // 20))

    def increase_score(self, amount):
        self.score += amount


def draw():
    screen.clear()
    # draw the background tiles
    for tile in background_tiles:
        screen.blit(tile["name"], (tile["x"], tile["y"]))

    rgb_green = (39, 122, 48)
    rgb_red = (230, 11, 11)
    rgb_white = (255, 255, 255)

    if game.in_menu:
        # draw background rectangles
        screen.draw.filled_rect((game.menu_textboxes["start"][1]), rgb_green)
        if game.play_music == True:
            screen.draw.filled_rect((game.menu_textboxes["music_on"][1]), rgb_green)
        else:
            screen.draw.filled_rect((game.menu_textboxes["music_off"][1]), rgb_red)
        screen.draw.filled_rect((game.menu_textboxes["exit"][1]), rgb_green)

        # white outline around the rectangles
        screen.draw.rect(game.menu_textboxes["start"][1], rgb_white)
        screen.draw.rect(game.menu_textboxes["music_on"][1], rgb_white)
        screen.draw.rect(game.menu_textboxes["exit"][1], rgb_white)

        # draw text
        screen.draw.textbox(*game.menu_textboxes["title"], color="black")
        screen.draw.textbox(*game.menu_textboxes["start"])
        if game.play_music == True:
            screen.draw.textbox(*game.menu_textboxes["music_on"])
        else:
            screen.draw.textbox(*game.menu_textboxes["music_off"])
        screen.draw.textbox(*game.menu_textboxes["exit"])

    if game.in_game_over:
        screen.draw.textbox(*game.menu_textboxes["game_over"])
        screen.draw.textbox(f"Score: {game.score}", Rect(WIDTH // 2 - 120, HEIGHT // 2 - 80, 240, 50))
        # draw background rectangle + outline + text for back button
        screen.draw.filled_rect((game.menu_textboxes["back"][1]), rgb_green)
        screen.draw.rect(game.menu_textboxes["back"][1], rgb_white)
        screen.draw.textbox(*game.menu_textboxes["back"])

    if game.in_level:
        screen.draw.textbox(f"Score: {game.score}", Rect(WIDTH // 2 + 120, HEIGHT // 2 - 220, 200, 40))
        entities = game.enemies + [player] + player.projectiles
        if entities:
            for entity in entities:
                entity.draw()


def update():
    if game.in_level:
        # increase game difficulty every second
        game.tick += 1
        if game.tick % 60 == 0:
            game.difficulty += 1
        # advance projectiles       
        for projectile in player.projectiles:
            projectile.move_and_kill(game.enemies)

        # advance animations  
        for entity in game.enemies + [player] + player.projectiles:
            entity.animation_frame += 1
            if entity.moving == True:
                entity.animation_frame += 8
            if entity.animation_frame >= 60:
                entity.animation_frame = 0
        player.idle_frame += 1
        if player.idle_frame == 60:
            player.image_name += "_idle"

        # check if game over should be triggered
        if game.enemies:
            for enemy in game.enemies:
                if enemy.tile_x == player.tile_x and enemy.tile_y == player.tile_y:
                    sounds.game_over.play()
                    game.game_over()
                # try moving enemy towards player
                enemy.try_to_move(game.difficulty)

        game.try_spawning_enemy()


def on_mouse_down(pos):
    # reset idle player animation
    player.idle_frame = 0
    player.trim_image_name("_idle")

    # logic for clicking buttons in the menu
    
    # if game.in_level:
    #     print(f"difficulty: {game.difficulty}")

    if game.in_menu:
        if Rect(game.menu_textboxes["start"][1]).collidepoint(pos):
            sounds.click.play()
            game.start_game()
        elif Rect(game.menu_textboxes["music_on"][1]).collidepoint(pos):
            sounds.click.play()
            game.toggle_music()
        elif Rect(game.menu_textboxes["exit"][1]).collidepoint(pos):
            sounds.click.play()
            exit()

    if game.in_game_over:
        if Rect(game.menu_textboxes["back"][1]).collidepoint(pos):
            sounds.click.play()
            game.return_to_menu()


def on_key_down(key):
    # reset idle player animation
    player.idle_frame = 0
    player.trim_image_name("_idle")

    if game.in_level:
        if key == keys.A:
            player.move("left")
        elif key == keys.D:
            player.move("right")
        elif key == keys.W:
            player.move("up")
        elif key == keys.S:
            player.move("down")

        if key == keys.RIGHT:
            player.shoot("right")
        elif key == keys.LEFT:
            player.shoot("left")
        elif key == keys.UP:
            player.shoot("up")
        elif key == keys.DOWN:
            player.shoot("down")

    # confirm with ENTER
    if key == keys.RETURN and game.in_menu:
        game.start_game()
    elif key == keys.RETURN and game.in_game_over:
        game.return_to_menu()

    # go back/exit with ESC
    if key == keys.ESCAPE:
        if game.in_level:
            game.game_over()
        elif game.in_game_over:
            game.return_to_menu()
        elif game.in_menu:
            exit()


# initialize player and game
player = Player()
game = Game()

# compile a list of background tiles to draw
background_tile_names = ["green_block_0", "green_block_1", "green_block_2"]
background_tiles = []
for x in range(GRID_WIDTH):
    for y in range(GRID_HEIGHT):
        background_tiles.append({
            "name": random.choice(background_tile_names),
            "x": x * TILE_SIZE,
            "y": y * TILE_SIZE
        })

pgzrun.go()
