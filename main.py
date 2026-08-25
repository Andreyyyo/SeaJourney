import time
import os
import sys
import arcade
import random
import math

if hasattr(sys, '_MEIPASS'):
    os.chdir(sys._MEIPASS)
    
EXE_DIR = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(os.path.abspath(__file__))
SCORES_PATH = os.path.join(EXE_DIR, "scores.txt")

SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 700
SCREEN_NAME = "A brief and heroic journey through the hot, sandy world of the wild west on a small but adventure-filled island in the middle of the ocean where a man must explore dusty towns, help local people, and track down a mysterious"

INTRO_TEXT = (
    "Шторм бушевал уже несколько часов, ветер и дождь хлестали по бортам моего плота. "
    "Я крепко держался, чувствуя силу волн и надеясь, что плот останется на плаву. "
    "Внезапно меня окружил густой туман. Я не мог видеть дальше, чем на несколько футов "
    "впереди себя, и понятия не имел, куда направляюсь. Я держался, позволяя волнам "
    "нести меня куда угодно."
)

SECOND_INTRO_TEXT = (
    "Внезапно волны стихли, и я почуствовал, как мой плот слегка ударился обо что-то. "
    "Я огляделся и увидел, что подплыл к берегу острова. "
    "Я осторожно выбрался из плота и вытащил его на берег."
)


class RunGun(arcade.View):
    def __init__(self, player, start_time):
        super().__init__()
        self.background = arcade.load_texture("fon.png")
        self.start_time = start_time
        self.player_list = arcade.SpriteList()
        self.enemy_list = arcade.SpriteList()
        self.arrow_list = arcade.SpriteList()
        self.misc_list = arcade.SpriteList()

        self.camera = arcade.camera.Camera2D()
        self.camera.position = (500, 350)

        self.player = player
        self.player.center_x = 700
        self.player.center_y = 300
        self.player.change_x = 0
        self.player.change_y = 0
        self.player.scale = 2
        self.player_list.append(self.player)

        self.enemy_idle = [arcade.load_texture(f"anim/enemy/sprite_{i:02d}.png") for i in range(6, 10)]
        self.enemy_shoot = [arcade.load_texture(f"anim/enemy/sprite_{i:02d}.png") for i in range(29, 35)]
        self.enemy_die = [arcade.load_texture(f"anim/enemy/sprite_{i:02d}.png") for i in range(24, 29)]


        self.enemy = arcade.Sprite(self.enemy_idle[0], scale = 2)
        self.enemy.center_x, self.enemy.center_y = 100, 200
        self.enemy_list.append(self.enemy)

        self.shoot_timer, self.anim_timer, self.cur_frame = 0, 0, 0
        self.enemy_state = "IDLE"
        self.miss_count = 0
        self.game_active = True
        self.auto_move = False
        self.stone = None
        self.bag = None

    def on_draw(self):
        self.clear()
        self.camera.use()
        arcade.draw_texture_rect(
            self.background,
            arcade.rect.XYWH(500, 350, 1000, 700),
            pixelated=True)

        self.enemy_list.draw(pixelated=True)
        self.arrow_list.draw(pixelated=True)
        self.misc_list.draw(pixelated=True)
        self.player_list.draw(pixelated=True)

    def on_update(self, delta_time):
        if self.game_active:
            self.player.center_y += self.player.change_y
            if self.player.center_y > 200: self.player.center_y = 200
            if self.player.center_y < 30: self.player.center_y = 30

            self.player.update_animation(delta_time)
            self.update_enemy_logic(delta_time)

        for arrow in self.arrow_list:
            arrow.center_x += arrow.change_x
            arrow.center_y += arrow.change_y
            if arcade.check_for_collision(arrow, self.player):
                final_score = time.time() - self.start_time
                save_score("Поражение", final_score)
                self.window.show_view(Lose(final_score))
            if not (0 < arrow.center_x < 800):
                arrow.remove_from_sprite_lists()
                if self.game_active:
                    self.miss_count += 1
                    if self.miss_count >= 4: self.spawn_stone()

        if self.stone and self.stone.change_y != 0:

            self.stone.center_y += self.stone.change_y
            if self.stone.center_y <= (self.enemy.center_y - 50):
                self.stone.change_y = 0
                self.enemy.texture = self.enemy_die[-1]
                self.spawn_bag()

        if self.bag and self.game_active == False:
            if self.bag.center_x < self.bag_target_x:
                self.bag.center_x += self.bag.change_x
            else:
                self.bag.change_x = 0
                if not self.auto_move:
                    self.auto_move = True

        if self.auto_move:
            self.player.update_animation(delta_time)
            if self.player.center_x > self.bag.center_x:
                self.player.center_x -= 5
            else:
                self.auto_move = False
                arcade.schedule(self.win_transition, 3.0)

    def update_enemy_logic(self, delta_time):
        self.anim_timer += delta_time
        if self.enemy_state == "IDLE":
            self.shoot_timer += delta_time
            if self.anim_timer > 0.2:
                self.cur_frame = (self.cur_frame + 1) % len(self.enemy_idle)
                self.enemy.texture = self.enemy_idle[self.cur_frame]
                self.anim_timer = 0
            if self.shoot_timer >= 3:
                self.enemy_state = "SHOOT"
                self.cur_frame, self.shoot_timer = 0, 0
        elif self.enemy_state == "SHOOT":
            if self.anim_timer > 0.2:
                if self.cur_frame < len(self.enemy_shoot):
                    self.enemy.texture = self.enemy_shoot[self.cur_frame]
                    if self.cur_frame == 3: self.fire()
                    self.cur_frame += 1
                    self.anim_timer = 0
                else:
                    self.enemy_state = "IDLE"

    def fire(self):
        arrow_num = random.randint(0, 3)
        arrow = arcade.Sprite(f"arrow/arrow_{arrow_num}.png", scale=3)
        arrow.center_x = self.enemy.right
        arrow.center_y = self.enemy.center_y
        arrow.angle = 0
        target_x = self.player.center_x + 50
        target_y = random.randint(30, 220)
        diff_x = target_x - arrow.center_x
        diff_y = target_y - arrow.center_y
        distance = math.sqrt(diff_x ** 2 + diff_y ** 2)
        speed = 10
        arrow.change_x = (diff_x / distance) * speed
        arrow.change_y = (diff_y / distance) * speed

        self.arrow_list.append(arrow)

    def spawn_stone(self):
        self.game_active = False
        self.player.change_y = 0
        self.stone = arcade.Sprite("rock.png", scale=1)
        self.stone.center_x, self.stone.bottom, self.stone.change_y = self.enemy.center_x, 600, -12
        self.misc_list.append(self.stone)

    def spawn_bag(self):
        self.bag = arcade.Sprite("Karta.png", scale=3)
        self.bag.center_x = self.enemy.center_x
        self.bag.center_y = self.enemy.center_y
        self.bag_target_x = self.bag.center_x + 50
        self.bag.change_x = 5
        self.misc_list.append(self.bag)

    def win_transition(self, _dt):
        arcade.unschedule(self.win_transition)
        final_score = time.time() - self.start_time
        save_score("Победа", final_score)
        self.window.show_view(Victory(final_score))


    def on_key_press(self, key, modifiers):
        if self.game_active:
            if key == arcade.key.W:
                self.player.change_y = 5
            elif key == arcade.key.S:
                self.player.change_y = -5

    def on_key_release(self, key, modifiers):
        if key in (arcade.key.W, arcade.key.S): self.player.change_y = 0

class Lose(arcade.View):
    def __init__(self, current_time):
        super().__init__()
        self.res = arcade.Text(
            f"ПОРАЖЕНИЕ: {current_time:.2f} сек.\n\nПОСЛЕДНИЕ 5:\n" + get_last_scores() + "\n\nESC - ВЫХОД",
            500, 350, arcade.color.WHITE, 20, anchor_x="center", multiline=True, width=600)
    def on_draw(self):
        self.clear()
        self.res.draw()

    def on_key_press(self, key, modifiers):
        if key == arcade.key.ESCAPE:
            arcade.exit()

class Victory(arcade.View):
    def __init__(self, current_time):
        super().__init__()
        self.res = arcade.Text(
            f"ПОБЕДА: {current_time:.2f} сек.\n\nПОСЛЕДНИЕ 5:\n" + get_last_scores() + "\n\nESC - ВЫХОД",
            500, 350, arcade.color.GOLD, 20, anchor_x="center", multiline=True, width=600)
    def on_draw(self):
        self.clear()
        self.res.draw()

    def on_key_press(self, key, modifiers):
        if key == arcade.key.ESCAPE:
            arcade.exit()

class Bank(arcade.View):
    def __init__(self, player, start_time):
        super().__init__()
        self.quest_accepted = None
        self.start_time = start_time
        self.room_w = SCREEN_WIDTH
        self.room_h = SCREEN_HEIGHT

        self.camera = arcade.camera.Camera2D()

        self.floor_list = arcade.SpriteList()
        self.wall_list = arcade.SpriteList()
        self.player_list = arcade.SpriteList()

        self.player = player
        self.player.change_x = 0
        self.player.change_y = 0
        self.player.center_x = self.room_w / 2
        self.player.center_y = self.room_h / 2
        self.player.scale = 2
        self.player_list.append(self.player)

        floor_sc = 2
        for x in range(0, self.room_w, int(28 * floor_sc)):
            for y in range(0, self.room_h, int(28 * floor_sc)):
                tile = arcade.Sprite("New image7222222.png", scale=floor_sc)
                tile.left = x
                tile.bottom = y
                self.floor_list.append(tile)

        wall_sc = 4

        for y in range(0, self.room_h, int(28 * wall_sc)):
            w_left = arcade.Sprite("NewSprite238.png", scale=wall_sc)
            w_left.left = 0
            w_left.bottom = y
            self.wall_list.append(w_left)

            w_right = arcade.Sprite("NewSprite238.png", scale=wall_sc)
            w_right.right = self.room_w
            w_right.bottom = y
            self.wall_list.append(w_right)

        for x in range(0, self.room_w, int(16 * wall_sc)):
            w = arcade.Sprite("NewSprite244.png", scale=wall_sc)
            w.left = x
            w.top = self.room_h
            self.wall_list.append(w)

        for i in range(3):
            win = arcade.Sprite("NewSprite230.png", scale=wall_sc)
            win.center_x = self.room_w * (i + 1) / 4
            win.top = self.room_h
            self.wall_list.append(win)

        hole_w = 32 * wall_sc
        hole_x_center = self.room_w / 4

        for x in range(0, self.room_w, int(16 * wall_sc)):
            if x < (hole_x_center - hole_w / 2) or x > (hole_x_center + hole_w / 2 - 10):
                w = arcade.Sprite("NewSprite244.png", scale=wall_sc)
                w.left = x
                w.bottom = 0
                self.wall_list.append(w)
        self.hole = arcade.Sprite("NewSprite3442.png", scale=wall_sc)
        self.hole.center_x = hole_x_center + 6
        self.hole.bottom = 0
        self.wall_list.append(self.hole)

        self.lines = arcade.Sprite("New image727.png", scale=floor_sc)
        self.lines.center_x = hole_x_center + 60
        self.lines.center_y = 122
        self.floor_list.append(self.lines)


        self.npc_list = arcade.SpriteList()
        self.banker_textures = [arcade.load_texture(f"anim/bankir/bank_{i:02d}.png") for i in range(11)]
        self.banker = arcade.Sprite(self.banker_textures[0], scale=3.5)
        self.banker.center_x = self.room_w / 2
        self.banker.center_y = self.room_h - 160
        self.npc_list.append(self.banker)
        self.banker_anim_timer = 0
        self.banker_cur_frame = 0
        self.show_dialogue = False
        self.dialogue_label = arcade.Text("Мой банк ограбили! Помоги мне поймать вора!",
            self.room_w / 2, 100,
            arcade.color.WHITE, 20,
            anchor_x="center")

        self.table = arcade.Sprite("NewSprite99.png", scale=3)
        self.table.center_x = self.banker.center_x
        self.table.center_y = self.banker.center_y - 60
        self.wall_list.append(self.table)
        self.physics_engine = arcade.PhysicsEngineSimple(self.player, self.wall_list)


    def on_draw(self):
        self.clear()

        self.camera.position = (self.room_w / 2, self.room_h / 2)
        self.camera.use()

        self.floor_list.draw(pixelated=True)
        arcade.draw_rect_filled(arcade.rect.XYWH(self.banker.center_x, self.banker.center_y - 50, 120, 120),
                                (144, 238, 144, 150))
        self.npc_list.draw(pixelated=True)
        self.wall_list.draw(pixelated=True)
        self.player_list.draw(pixelated=True)

        if self.show_dialogue:
            self.dialogue_label.draw()

    def on_update(self, delta_time):
        self.physics_engine.update()
        self.player.update_animation(delta_time)

        self.banker_anim_timer += delta_time
        if self.banker_anim_timer > 0.1:
            self.banker_anim_timer = 0
            self.banker_cur_frame = (self.banker_cur_frame + 1) % 11
            self.banker.texture = self.banker_textures[self.banker_cur_frame]
        dist = arcade.get_distance_between_sprites(self.player, self.banker)
        self.show_dialogue = dist < 150
        if self.show_dialogue:
            self.quest_accepted = True
        dist_to_hole = arcade.get_distance_between_sprites(self.player, self.hole)
        if self.quest_accepted and dist_to_hole < 100:
            self.window.show_view(RunGun(self.player, self.start_time))

    def on_key_press(self, key, modifiers):
        if key == arcade.key.W:
            self.player.change_y = 5
        elif key == arcade.key.S:
            self.player.change_y = -5
        elif key == arcade.key.A:
            self.player.change_x = -5
        elif key == arcade.key.D:
            self.player.change_x = 5

    def on_key_release(self, key, modifiers):
        if key in [arcade.key.W, arcade.key.S]:
            self.player.change_y = 0
        elif key in [arcade.key.A, arcade.key.D]:
            self.player.change_x = 0

class Player(arcade.Sprite):
    def __init__(self):
        super().__init__()

        def load_anim(folder, name, count):
            return [arcade.load_texture(f"{folder}/{name}_{i}.png") for i in range(count)]

        self.idle_frames = load_anim("anim/idle", "idle", 6)
        self.down_frames = load_anim("anim/RunDown", "RunDown", 10)
        self.left_frames = load_anim("anim/RunLeft", "RunLeft", 6)
        self.right_frames = load_anim("anim/RunRight", "RunRight", 6)
        self.up_frames = load_anim("anim/RunUp", "RunUp", 8)

        self.texture = self.idle_frames[0]
        self.cur_frame = 0
        self.time_counter = 0

    def update_animation(self, delta_time):
        if self.change_x == 0 and self.change_y == 0:
            self.time_counter += delta_time
            if self.time_counter >= 0.2:
                self.time_counter = 0
                self.cur_frame = (self.cur_frame + 1) % len(self.idle_frames)
                self.texture = self.idle_frames[self.cur_frame]
            return
        self.time_counter += delta_time
        if self.time_counter >= 0.08:
            self.time_counter = 0
            self.cur_frame += 1

            if self.change_y > 0:
                self.cur_frame %= len(self.up_frames)
                self.texture = self.up_frames[self.cur_frame]
            elif self.change_y < 0:
                self.cur_frame %= len(self.down_frames)
                self.texture = self.down_frames[self.cur_frame]
            elif self.change_x < 0:
                self.cur_frame %= len(self.left_frames)
                self.texture = self.left_frames[self.cur_frame]
            elif self.change_x > 0:
                self.cur_frame %= len(self.right_frames)
                self.texture = self.right_frames[self.cur_frame]


class GameView(arcade.View):
    def __init__(self, rain_player, start_time):
        super().__init__()
        self.start_time = start_time
        self.WORLD_MIN_X = -80
        self.WORLD_MAX_X = 2354
        self.WORLD_MIN_Y = -1800
        self.WORLD_MAX_Y = 2080

        self.camera = arcade.Camera2D()
        self.gui_camera = arcade.Camera2D()
        self.camera.zoom = 1.2

        self.water_textures = [arcade.load_texture(f"WaterSprite{i}.png") for i in ["", "2", "3"]]
        self.water_list = arcade.SpriteList()
        self.sand_list = arcade.SpriteList()
        self.player_list = arcade.SpriteList()
        self.props_list = arcade.SpriteList()
        self.walls = arcade.SpriteList()
        self.over_player_list = arcade.SpriteList()

        self.rain_player = rain_player
        self.adventure_music_started = False
        self.display_text = ""
        self.text_idx = 0
        self.text_timer = 0
        self.text_finished = False
        self.final_wait_timer = 0

        self.label = arcade.Text(
            "", SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 - 200, arcade.color.BLACK,
            font_size=24, anchor_x="center", multiline=True, width=700,
            font_name='Epilepsy Sans')

        self.player = Player()

        self.player.scale = 1.4
        self.player_list.append(self.player)

        for x in range(int(self.WORLD_MIN_X), int(self.WORLD_MAX_X), 64):
            for y in range(int(self.WORLD_MIN_Y), int(self.WORLD_MAX_Y), 48):
                s = arcade.Sprite("sand.png")
                s.center_x = x + 32
                s.center_y = y + 24
                self.sand_list.append(s)
        ''''''''''''''''''''''''''''''''''''''
        ''''''''''''''''''''''''''''''''''''''

        self.bank_x = 600
        self.bank_y = 2000 - 400

        self.bank_tex_close = arcade.load_texture("broken_close3.png")
        self.bank_tex_open = arcade.load_texture("broken_open2.png")

        self.bank_sprite = arcade.Sprite()
        self.bank_sprite.texture = self.bank_tex_close
        self.bank_sprite.scale = 1.8
        self.bank_sprite.center_x = self.bank_x
        self.bank_sprite.center_y = self.bank_y
        self.props_list.append(self.bank_sprite)

        self.znak = arcade.load_texture('NewSprite8.png')
        self.znak_sprite = arcade.Sprite()
        self.znak_sprite.scale=1.5
        self.znak_sprite.texture = self.znak
        self.znak_sprite.center_x = self.bank_x
        self.znak_sprite.center_y = self.bank_y+20
        self.props_list.append(self.znak_sprite)


        self.wall_roof = arcade.SpriteSolidColor(360, 130, arcade.color.WHITE)
        self.wall_roof.position = (self.bank_x, self.bank_y + 70)

        self.wall_l = arcade.SpriteSolidColor(140, 110, arcade.color.WHITE)
        self.wall_l.position = (self.bank_x - 110, self.bank_y - 25)

        self.wall_r = arcade.SpriteSolidColor(140, 110, arcade.color.WHITE)
        self.wall_r.position = (self.bank_x + 110, self.bank_y - 25)

        for wall in [self.wall_roof, self.wall_l, self.wall_r]:
            wall.alpha = 0
            self.walls.append(wall)

        self.anim_zone = arcade.SpriteSolidColor(90, 80, arcade.color.WHITE)
        self.anim_zone.alpha = 0
        self.anim_zone.center_x = self.bank_x
        self.anim_zone.center_y = self.bank_y - 80

        self.entry_zone = arcade.SpriteSolidColor(50, 20, arcade.color.WHITE)
        self.entry_zone.alpha = 0
        self.entry_zone.center_x = self.bank_x
        self.entry_zone.center_y = self.bank_y - 45
        ''''''''''''''''''''''''''''''''''''''
        ''''''''''''''''''''''''''''''''''''''
        ''''''''''''''''''''''''''''''''''''''
        ''''''''''''''''''''''''''''''''''''''




        shore_x = [
            516, 490, 466, 452, 445, 433, 410, 400, 412, 427, 436, 428, 410,
            394, 380, 360, 324, 313, 312, 303, 286, 258, 244, 229, 196, 178,
            132, 122, 92, 68, 62, 57, 47, 39, 42, 47, 54, 59, 50, 25, 4, 4,
            -20, -60, -76, -95]
        start_y_top = -96
        for i, x in enumerate(shore_x):
            current_y_arcade = 2000 - (start_y_top + i * 16)
            for j in range(15):
                w = arcade.Sprite(self.water_textures[0])
                w.center_x = x - (j * 64)
                w.center_y = current_y_arcade
                self.water_list.append(w)
                self.walls.append(w)


        for y in range(-80, 3876, 16):
            wall_l = arcade.Sprite("New image32.png")
            wall_l.center_x = self.WORLD_MIN_X + 26
            wall_l.center_y = 2000 - y
            self.walls.append(wall_l)

            wall_r = arcade.Sprite("New image32.png")
            wall_r.center_x = self.WORLD_MAX_X - 26
            wall_r.center_y = 2000 - y
            self.walls.append(wall_r)

        for x in range(int(self.WORLD_MIN_X), int(self.WORLD_MAX_X), 52):
            for i in range(3):
                wall_t = arcade.Sprite("New image32.png")
                wall_t.center_x = x
                wall_t.center_y = self.WORLD_MAX_Y - (8 + i * 16)
                self.walls.append(wall_t)

                wall_b = arcade.Sprite("New image32.png")
                wall_b.center_x = x
                wall_b.center_y = self.WORLD_MIN_Y + (8 + i * 16)
                self.walls.append(wall_b)

        sand_coords = [
            (127, 375), (135, 388), (141, 400),
            (128, 411), (119, 424), (106, 416)
        ]
        for x, y in sand_coords:
            grain = arcade.Sprite("NewSprite80.png")
            grain.center_x = x - 20
            grain.center_y = 2000 - y
            self.props_list.append(grain)

        self.raft = arcade.Sprite("NewSprite83.png")
        self.raft.center_x = 75 + 10
        self.raft.center_y = 2000 - 395
        self.props_list.append(self.raft)

        trash_319 = [(90, 499), (70, 231), (217, 145)]
        for x, y in trash_319:
            t = arcade.Sprite("NewSprite319.png")
            t.center_x = x - 20
            t.center_y = 2000 - y - 10
            self.props_list.append(t)

        trash_318 = [(-16, 574), (101, 110), (346, 194)]
        for x, y in trash_318:
            t = arcade.Sprite("NewSprite318.png")
            t.center_x = x- 30
            t.center_y = 2000 - y - 10
            self.props_list.append(t)

        debris = [(214, 295), (304, 43)]
        for x, y in debris:
            d = arcade.Sprite("Oblomock2.png")
            d.center_x = x- 20
            d.center_y = 2000 - y - 10
            self.props_list.append(d)

        lily = arcade.Sprite("NewSprite325.png")
        lily.center_x = 122- 20
        lily.center_y = 2000 - 316  - 10
        self.props_list.append(lily)

        reeds = [(180, 308), (168, 324), (150, 324), (137, 339)]
        for x, y in reeds:
            r = arcade.Sprite("NewSprite326.png")
            r.center_x = x- 30
            r.center_y = 2000 - y - 10
            self.props_list.append(r)

        trash_323 = [(133, 299), (93, 299)]
        for x, y in trash_323:
            t = arcade.Sprite("NewSprite323.png")
            t.center_x = x - 20
            t.center_y = 2000 - y
            self.props_list.append(t)

        t_327 = arcade.Sprite("NewSprite327.png")
        t_327.center_x = 116 - 20
        t_327.center_y = 2000 - 294 -10
        self.props_list.append(t_327)

        palm_67 = arcade.Sprite("NewSprite67.png")
        palm_67.center_x = 120 + 30
        palm_67.center_y = 2000 - 555
        self.over_player_list.append(palm_67)

        palm_69_coords = [(412, 80), (612, 4)]
        for x, y in palm_69_coords:
            p = arcade.Sprite("NewSprite69.png")
            p.center_x = x
            p.center_y = 2000 - y
            self.over_player_list.append(p)

        self.tent = arcade.Sprite("NewSprite267.png", scale=3)
        self.tent.center_x = 637
        self.tent.center_y = 2000 - 150
        self.walls.append(self.tent)

        self.fire_textures = []
        for i in range(4):
            texture = arcade.load_texture(f"anim/fire/fire_{i}.png")
            self.fire_textures.append(texture)

        self.fire_sprite = arcade.Sprite(scale=0.7)
        self.fire_sprite.texture = self.fire_textures[0]
        self.fire_sprite.center_x = self.tent.center_x - 80
        self.fire_sprite.center_y = self.tent.center_y - 40

        self.props_list.append(self.fire_sprite)
        self.fire_timer = 0
        self.current_fire_frame = 0


        self.player.center_x = self.raft.center_x
        self.player.center_y = self.raft.center_y

        self.physics_engine = arcade.PhysicsEngineSimple(self.player, self.walls)
        self.water_timer, self.cur_water_frame = 0, 0
        self.fog = [{"x": random.randrange(0, SCREEN_WIDTH), "y": random.randrange(0, SCREEN_HEIGHT), "a": 200} for _ in
                    range(200)]

    def on_update(self, delta_time):

        self.physics_engine.update()
        if arcade.check_for_collision(self.player, self.anim_zone):
            self.bank_sprite.texture = self.bank_tex_open
        else:
            self.bank_sprite.texture = self.bank_tex_close

        if arcade.check_for_collision(self.player, self.entry_zone):
            self.window.show_view(Bank(self.player, self.start_time))

        z = self.camera.zoom
        vw, vh = self.width / z, self.height / z
        cx = max(self.WORLD_MIN_X + vw / 2, min(self.player.center_x, self.WORLD_MAX_X - vw / 2))
        cy = max(self.WORLD_MIN_Y + vh / 2, min(self.player.center_y, self.WORLD_MAX_Y - vh / 2))
        self.camera.position = cx, cy

        self.player.update_animation(delta_time)

        self.fire_timer += delta_time
        if self.fire_timer >= 0.14:
            self.fire_timer = 0
            self.current_fire_frame += 1
            if self.current_fire_frame > 3:
                self.current_fire_frame = 0
            self.fire_sprite.texture = self.fire_textures[self.current_fire_frame]

        self.water_timer += delta_time
        if self.water_timer > 0.33:
            self.cur_water_frame = (self.cur_water_frame + 1) % 3
            for w in self.water_list:
                w.texture = self.water_textures[self.cur_water_frame]
            self.water_timer = 0

        if not self.text_finished:
            self.text_timer += delta_time
            if self.text_timer > 0.035:
                if self.text_idx < len(SECOND_INTRO_TEXT):
                    self.display_text += SECOND_INTRO_TEXT[self.text_idx]
                    self.label.text = self.display_text
                    self.text_idx += 1
                else:
                    self.text_finished = True
                self.text_timer = 0
        else:
            self.final_wait_timer += delta_time
            if self.final_wait_timer > 3:
                if self.label.color[3] > 3:
                    self.label.color = (*self.label.color[:3], self.label.color[3] - 3)
                for f in self.fog:
                    f["a"] = max(0, f["a"] - 1)
                    f["x"] += 0.8

            if self.final_wait_timer > 2 and not self.adventure_music_started:
                if self.rain_player: arcade.stop_sound(self.rain_player)
                arcade.play_sound(arcade.load_sound("sonatina_letsadventure_1ATaleForTheJourney.wav"), loop=True)
                self.adventure_music_started = True

    def on_draw(self):
        self.clear()
        self.camera.use()
        self.sand_list.draw(pixelated=True)

        self.walls.draw(pixelated=True)
        self.water_list.draw(pixelated=True)
        self.props_list.draw(pixelated=True)
        self.player_list.draw(pixelated=True)
        self.over_player_list.draw(pixelated=True)

        self.gui_camera.use()
        for f in self.fog:
            if f["a"] > 0:
                arcade.draw_circle_filled(f["x"], f["y"], 150, (225, 225, 225, int(f["a"])))
        self.label.draw()

    def on_key_press(self, key, modifiers):
        if key == arcade.key.W:
            self.player.change_y = 5
        elif key == arcade.key.S:
            self.player.change_y = -5
        elif key == arcade.key.A:
            self.player.change_x = -5
        elif key == arcade.key.D:
            self.player.change_x = 5

    def on_key_release(self, key, modifiers):
        if key in [arcade.key.W, arcade.key.S]:
            self.player.change_y = 0
        elif key in [arcade.key.A, arcade.key.D]:
            self.player.change_x = 0

class IntroView(arcade.View):
    def __init__(self, rain_player, start_time):
        super().__init__()
        self.rain_player = rain_player
        self.camera = arcade.Camera2D()
        self.rain_player = rain_player
        self.start_time = start_time
        self.sea_textures = [
            arcade.load_texture("startewater3.png"),
            arcade.load_texture("startewater5.png"),
            arcade.load_texture("startewater4.png")]
        self.sea_list = arcade.SpriteList()
        tile_w, tile_h = 1192, 1170
        for y in range(0, SCREEN_HEIGHT + tile_h, tile_h):
            for x in range(0, SCREEN_WIDTH + tile_w, tile_w):
                self.sea_list.append(arcade.Sprite(self.sea_textures[0], scale=2, center_x=x, center_y=y))

        self.sea_timer = 0
        self.cur_sea_frame = 0
        self.raft_textures = [arcade.load_texture(f"anim/swim/swim{i:03d}.png") for i in range(100)]
        self.raft_sprite = arcade.Sprite(self.raft_textures[0], scale=3.5, center_x=SCREEN_WIDTH / 2,
                                         center_y=SCREEN_HEIGHT / 2+100)
        self.raft_list = arcade.SpriteList()
        self.raft_list.append(self.raft_sprite)
        self.raft_timer = 0
        self.cur_raft_frame = 0
        self.rain_drops = []
        for _ in range(500):
            self.rain_drops.append([
                random.randrange(-200, SCREEN_WIDTH + 600),
                random.randrange(SCREEN_HEIGHT + 200),
                random.randrange(8, 15)])
        self.fog = []
        for _ in range(120):
            self.fog.append([
                random.randrange(-200, SCREEN_WIDTH + 200),
                random.randrange(-200, SCREEN_HEIGHT + 200),
                random.randrange(50, 200),
                random.uniform(-0.4, 0.4)])
        self.gfog_alpha = 0
        self.fog_alpha = 0
        self.text_timer = 0.0

        self.textx = 0
        self.text_timer = 0
        self.text_finished = False

        self.intro_textt = arcade.Text(
            "", SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 - 200, arcade.color.BLACK,
            font_size=24, anchor_x="center", anchor_y="center",
            multiline=True, width=800, font_name='Epilepsy Sans')

    def on_show_view(self):
        arcade.set_background_color(arcade.color.BLACK)

    def on_update(self, delta_time):
        #self.window.show_view(GameView(self.rain_player, self.start_time))
        self.sea_timer += delta_time
        if self.sea_timer > 0.3:
            self.cur_sea_frame = (self.cur_sea_frame + 1) % 3
            for s in self.sea_list: s.texture = self.sea_textures[self.cur_sea_frame]
            self.sea_timer = 0

        self.raft_timer += delta_time
        if self.raft_timer > 0.167:
            if self.cur_raft_frame < 99:
                self.cur_raft_frame = (self.cur_raft_frame + 1) % 100
                self.raft_sprite.texture = self.raft_textures[self.cur_raft_frame]
            self.raft_timer = 0

        for d in self.rain_drops:
            d[1] -= d[2]
            d[0] -= d[2] * 0.5
            if d[1] < -10 or d[0] > SCREEN_WIDTH + 600:
                d[1] = SCREEN_HEIGHT + random.randrange(10, 100)
                d[0] = random.randrange(0, SCREEN_WIDTH + 600)

        for f in self.fog:
            f[0] += f[3]
            if f[0] < -300:
                f[0] = SCREEN_WIDTH + 300
            elif f[0] > SCREEN_WIDTH + 300:
                f[0] = -300

        if not self.text_finished:
            self.text_timer += delta_time
            if self.text_timer > 0.04:
                if self.textx < len(INTRO_TEXT):
                    self.intro_textt.text += INTRO_TEXT[self.textx]
                    self.textx += 1
                else:
                    self.text_finished = True
                self.text_timer = 0
        else:
            self.text_timer += delta_time
            self.fog_alpha = int(min(70, self.text_timer * 11))
            self.gfog_alpha = int(min(255, self.text_timer * 40))

            if self.text_timer > 6:
                self.window.show_view(GameView(self.rain_player, self.start_time))
    def on_draw(self):
        self.clear()
        self.camera.use()
        self.sea_list.draw(pixelated=True)
        self.raft_list.draw(pixelated=True)

        for d in self.rain_drops:
            arcade.draw_line(
                d[0], d[1],
                d[0] + 5, d[1] + 15,
                (72, 104, 114, 180), 2)

        if self.text_finished:
            for f in self.fog:
                arcade.draw_circle_filled(f[0], f[1], f[2], (225, 225, 225, self.fog_alpha))
            if self.gfog_alpha > 0:
                arcade.draw_rect_filled(
                    arcade.rect.XYWH(SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2, SCREEN_WIDTH, SCREEN_HEIGHT),
                    (210, 210, 210, self.gfog_alpha))

        self.intro_textt.draw()


class StartMenu(arcade.View):
    def __init__(self):
        super().__init__()

        self.bg_list = arcade.SpriteList()
        self.background = arcade.Sprite("start_pic.png")
        self.background.center_x = SCREEN_WIDTH / 2
        self.background.center_y = SCREEN_HEIGHT / 2
        self.bg_list.append(self.background)

        self.main_camera = arcade.camera.Camera2D()
        self.main_camera.zoom = 1.4

        self.start_text = arcade.Text(
            "S t a r t  G a m e",
            SCREEN_WIDTH / 2,
            SCREEN_HEIGHT / 2 + 10,
            arcade.color.AQUAMARINE,
            font_size=60,
            font_name="Pentapixel",
            anchor_x="center")

        self.settings_text = arcade.Text(
            "S e t t i n g s",
            SCREEN_WIDTH / 2,
            SCREEN_HEIGHT / 2 - 100,
            arcade.color.AQUAMARINE,
            font_size=60,
            font_name="Pentapixel",
            anchor_x="center")

        self.music = arcade.load_sound("Welcome.mp3")
        self.music_player = arcade.play_sound(self.music, loop=True)

    def on_show_view(self):
        arcade.set_background_color(arcade.color.BLACK)
        self.main_camera.position = (SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)

    def on_draw(self):
        self.clear()
        self.main_camera.use()
        self.bg_list.draw(pixelated=True)
        self.start_text.draw()
        self.settings_text.draw()

    def on_mouse_press(self, x, y, button, modifiers):
        if y > SCREEN_HEIGHT / 2 - 50:
            if self.music_player:
                arcade.stop_sound(self.music_player)
            start_time = time.time()
            rain_sound = arcade.load_sound("Stereo OCEAN (squall, creaks, boat, wind).wav")
            rain_player = arcade.play_sound(rain_sound, loop=True)
            intro_view = IntroView(rain_player, start_time)
            self.window.show_view(intro_view)
        else:
            settings_view = SettingsView(self)
            self.window.show_view(settings_view)


class SettingsView(arcade.View):
    def __init__(self, menu_view):
        super().__init__()
        self.menu_view = menu_view
        self.main_camera = arcade.camera.Camera2D()

        orange_color = (240, 167, 0)
        settings_content = "A - left\nD - right\nW - up\nS - down\nLeft Mouse\nEscape - Pause"

        self.info_text = arcade.Text(
            settings_content,
            SCREEN_WIDTH / 2,
            SCREEN_HEIGHT / 2,
            orange_color,
            font_size=40,
            font_name="Pentapixel",
            anchor_x="center",
            anchor_y="center",
            multiline=True,
            width=800)

    def on_show_view(self):
        arcade.set_background_color(arcade.color.BLACK)
        self.main_camera.position = (SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)

    def on_draw(self):
        self.clear()
        self.main_camera.use()
        self.info_text.draw()

    def on_mouse_release(self, x, y, key, modifiers):
        self.window.show_view(self.menu_view)

def save_score(status, score_time):
    with open(SCORES_PATH, "a", encoding="utf-8") as file:
        file.write(f"{status} | {score_time:.2f} сек.\n")
def get_last_scores():
    try:
        with open(SCORES_PATH, "r", encoding="utf-8") as file:
            lines = file.readlines()
            last_5 = [line.strip() for line in lines[-5:]]
            return "".join(lines[-5:][::-1])
    except FileNotFoundError:
        return "Нет рекордов"

if __name__ == "__main__":
    window = arcade.Window(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_NAME)
    menu = StartMenu()
    window.show_view(menu)
    arcade.run()
