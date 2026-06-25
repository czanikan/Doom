import Tkinter as tk
import math
import traceback
import time

WIDTH = 800
HEIGHT = 600

MAP_X = 10
MAP_Y = 10
MAP_SCALE = 0.25
MAP_OFFSET_X = 75
MAP_OFFSET_Y = 50

MOVE_SPEED = 5.0
ROT_SPEED = 0.08
FOCAL_LENGTH = 400
PLAYER_RADIUS = 16.0

player_x = 0.0
player_y = 0.0
player_z = 32.0
player_angle = 0.0
player_sector = 0

headbob = 0.0
headbob_offset = 0.0

target_player_z = 32.0

camera_pitch = 0

last_time = time.time()
frames = 0
fps = 0

keys = {}

root = tk.Tk()
root.title("DOOM Style Wireframe")

canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg="black")
canvas.pack()

# simple square sector
sectors = [
    {
        # ROOM A
        "floor": 0,
        "ceiling": 64,

        "floor_color": "#222244",
        "ceiling_color": "#444444",

        "vertices": [
            (-128, -128),
            (128, -128),
            (128, 128),
            (32, 128),
            (-32, 128),
            (-128, 128)
        ],

        "walls": [
            {"line":(-128, -128, 128, -128), "color":"#AA3333"},
            {"line":(128, -128, 128, 128), "color":"#33AA33"},
            # doorway here
            {"line":(32, 128, -32, 128), "portal": 1},

            {"line":(128, 128, 32, 128), "color":"#33AA33"},
            {"line":(-32, 128, -128, 128), "color":"#3333AA"},
            {"line":(-128, 128, -128, -128), "color":"#AAAA33"}
        ]
    },

    {
        # Stair 1
        "floor": 16,
        "ceiling": 96,

        "floor_color": "#222244",
        "ceiling_color": "#444444",

        "vertices": [
            (-32, 128),
            (32, 128),
            (32, 192),
            (-32, 192)
        ],

        "walls": [
            {"line":(-32, 128, -32, 192), "color":"#AA3333"},
            {"line":(32, 192, 32, 128), "color":"#33AA33"},
            # doorway here
            {"line":(32, 128, -32, 128), "portal": 0},
            {"line":(-32, 192, 32, 192), "portal": 2}
        ]

    },

    {
        # Stair 2
        "floor": 32,
        "ceiling": 96,

        "floor_color": "#222244",
        "ceiling_color": "#444444",

        "vertices": [
            (-32, 192),
            (32, 192),
            (32, 256),
            (-32, 256)
        ],


        "walls": [
            {"line":(-32, 192, -32, 256), "color":"#AA3333"},
            {"line":(32, 256, 32, 192), "color":"#33AA33"},
            # doorway here
            {"line":(-32, 192, 32, 192), "portal": 1},
            {"line":(32, 256, -32, 256), "portal": 3}
        ]

    },

    {
        # ROOM B
        "floor": 48,
        "ceiling": 96,

        "floor_color": "#442222",
        "ceiling_color": "#666633",

        "vertices": [
            (-128, 256),
            (-32, 256),
            (32, 256),
            (128, 256),
            (128, 512),
            (-128, 512)
        ],

        "walls": [
            {"line":(-128, 256, -32, 256), "color":"#55AAAA"},
            {"line":(32, 256, 128, 256), "color":"#55AAAA"},
            {"line":(128, 256, 128, 512), "color":"#55AAAA"},
            {"line":(128, 512, -128, 512), "color":"#55AAAA"},
            {"line":(-128, 512, -128, 256), "color":"#55AAAA"},
            
            {"line":(-32, 256, 32, 256), "portal": 2}
        ]
    }
]

entities = [
    #{
    #    "x": 0,
    #    "y": 64,
    #    "z": 0,
    #    "color": "red"
    #}
]

def key_press(event):
    keys[event.keysym] = True

def key_release(event):
    keys[event.keysym] = False

root.bind("<KeyPress>", key_press)
root.bind("<KeyRelease>", key_release)

def clip_near_plane(x1, z1, x2, z2):
    near = 1.0

    if z1 < near and z2 < near:
        return None
    
    if z1 < near:
        t = (near - z1) / float(z2 - z1)
        x1 = x1 + (x2 - x1) * t
        z1 = near

    if z2 < near:
        t = (near - z2) / float(z1 - z2)
        x2 = x2 + (x1 - x2) * t
        z2 = near

    return x1, z1, x2, z2

def draw_wall(x1, y1, x2, y2, color, floor_h, ceiling_h, ceiling_color, floor_color):
    dx1 = x1 - player_x
    dy1 = y1 - player_y

    dx2 = x2 - player_x
    dy2 = y2 - player_y

    cos_a = math.cos(-player_angle)
    sin_a = math.sin(-player_angle)

    cx1 = dx1 * cos_a + dy1 * sin_a
    cz1 = -dx1 * sin_a + dy1 * cos_a

    cx2 = dx2 * cos_a + dy2 * sin_a
    cz2 = -dx2 * sin_a + dy2 * cos_a

    clipped = clip_near_plane(cx1, cz1, cx2, cz2)

    if clipped is None:
        return
    
    cx1, cz1, cx2, cz2 = clipped

    sx1 = WIDTH / 2 + (cx1 * FOCAL_LENGTH / cz1)
    sx2 = WIDTH / 2 + (cx2 * FOCAL_LENGTH / cz2)

    center_y = HEIGHT / 2 + headbob_offset + camera_pitch

    top1 = center_y - ((ceiling_h - player_z) * FOCAL_LENGTH / cz1)
    bot1 = center_y - ((floor_h - player_z) * FOCAL_LENGTH / cz1)

    top2 = center_y - ((ceiling_h - player_z) * FOCAL_LENGTH / cz2)
    bot2 = center_y - ((floor_h - player_z) * FOCAL_LENGTH / cz2)

    left = int(min(sx1, sx2))
    right = int(max(sx1, sx2))

    if right != left:
        for x in range(left, right + 1):
            if x < 0:
                continue
            if x >= WIDTH:
                continue
            t = float(x - left) / float(right - left)
            wall_top = top1 + (top2 - top1) * t
            wall_bottom = bot1 + (bot2 - bot1) * t

            # canvas.create_line(x, 0, x, wall_top, fill=ceiling_color)
            # canvas.create_line(x, wall_bottom, x, HEIGHT, fill=floor_color)

    canvas.create_polygon(
        sx1, top1,
        sx2, top2,
        sx2, bot2,
        sx1, bot1,
        fill=color,
        outline=""
    )

def draw_portal_wall(wall, current_sector, neighbor_sector):
    x1, y1, x2, y2 = wall["line"]

    dx1 = x1 - player_x
    dy1 = y1 - player_y

    dx2 = x2 - player_x
    dy2 = y2 - player_y

    cos_a = math.cos(-player_angle)
    sin_a = math.sin(-player_angle)

    cx1 = dx1 * cos_a + dy1 * sin_a
    cz1 = -dx1 * sin_a + dy1 * cos_a

    cx2 = dx2 * cos_a + dy2 * sin_a
    cz2 = -dx2 * sin_a + dy2 * cos_a

    clipped = clip_near_plane(cx1, cz1, cx2, cz2)

    if clipped is None:
        return
    
    cx1, cz1, cx2, cz2 = clipped

    sx1 = WIDTH / 2 + (cx1 * FOCAL_LENGTH / cz1)
    sx2 = WIDTH / 2 + (cx2 * FOCAL_LENGTH / cz2)

    center_y = HEIGHT / 2 + headbob_offset + camera_pitch

    current_ceil_top1 = center_y - (current_sector["ceiling"] - player_z) * FOCAL_LENGTH / cz1
    current_ceil_top2 = center_y - (current_sector["ceiling"] - player_z) * FOCAL_LENGTH / cz2

    neighbor_ceil_top1 = center_y - (neighbor_sector["ceiling"] - player_z) * FOCAL_LENGTH / cz1
    neighbor_ceil_top2 = center_y - (neighbor_sector["ceiling"] - player_z) * FOCAL_LENGTH / cz2

    current_floor_bot1 = center_y - (current_sector["floor"] - player_z) * FOCAL_LENGTH / cz1
    current_floor_bot2 = center_y - (current_sector["floor"] - player_z) * FOCAL_LENGTH / cz2

    neighbor_floor_bot1 = center_y - (neighbor_sector["floor"] - player_z) * FOCAL_LENGTH / cz1
    neighbor_floor_bot2 = center_y - (neighbor_sector["floor"] - player_z) * FOCAL_LENGTH / cz2

    if current_sector["ceiling"] != neighbor_sector["ceiling"]:
        canvas.create_polygon(sx1, current_ceil_top1, sx2, current_ceil_top2, sx2, neighbor_ceil_top2, sx1, neighbor_ceil_top1, fill="#666666", outline="")

    if current_sector["floor"] != neighbor_sector["floor"]:
        canvas.create_polygon(sx1, neighbor_floor_bot1, sx2, neighbor_floor_bot2, sx2, current_floor_bot2, sx1, current_floor_bot1, fill="#444444", outline="")


def draw_sprite(entity):
    dx = entity["x"] - player_x
    dy = entity["y"] - player_y
    dz = entity["z"] - player_z
    
    cos_a = math.cos(player_angle)
    sin_a = math.sin(player_angle)

    cx = dx * cos_a + dy * sin_a
    cz = -dx * sin_a + dy * cos_a

    if cz <= 1:
        return
    
    screen_x = WIDTH / 2 + cx * FOCAL_LENGTH / cz

    sprite_height = 64.0 * FOCAL_LENGTH / cz
    sprite_width = sprite_height

    screen_y = HEIGHT / 2 - dz * FOCAL_LENGTH / cz

    canvas.create_rectangle(
        screen_x - sprite_width / 2,
        screen_y - sprite_height,
        screen_x + sprite_width / 2,
        screen_y + sprite_height,
        fill="red",
        outline=""
        )
    #canvas.create_image(screen_x, screen_y, image=entity["image"])

def point_line_distance(px, py, x1, y1, x2, y2):
    dx = x2 - x1
    dy = y2 - y1

    length_sq = dx * dx + dy * dy

    if length_sq == 0:
        return math.sqrt((px -x1) ** 2 + (py - y1) ** 2)
    
    t = ((px - x1) * dx + (py - y1) * dy) / float(length_sq)

    if t < 0:
        t = 0
    
    if t > 1:
        t = 1

    nearest_x = x1 + t * dx
    nearest_y = y1 + t * dy

    dx = px - nearest_x
    dy = py - nearest_y

    return math.sqrt(dx * dx + dy * dy)

def collides(px, py):
    for sector in sectors:
        for wall in sector["walls"]:

            if wall.has_key("portal"):
                continue

            x1, y1, x2, y2 = wall["line"]

            dist = point_line_distance(px, py, x1, y1, x2, y2)

            if dist < PLAYER_RADIUS:
                return True
    return False

def point_in_sector(px, py, sector):
    inside = False

    walls = sector["walls"]

    count = len(walls)

    for i in range(count):
        x1, y1, x2, y2 = walls[i]["line"]

        if ((y1 > py) != (y2 > py)):
            intersect = (x2 - x1) * (py - y1) / float(y2 - y1) + x1

            if px < intersect:
                inside = not inside

    return inside

def find_sector(px, py):
    for i in range(len(sectors)):
        if point_in_sector(px, py, sectors[i]):
            return i
    return -1

def shade_color(color, brightness):
    brightness = max(0, min(255, brightness))

    r = int(color[1:3], 16)
    g = int(color[3:5], 16)
    b = int(color[5:7], 16)

    r = r * brightness / 255
    g = g * brightness / 255
    b = b * brightness / 255

    return "#%02x%02x%02x" % (r, g, b)

def update():
    global player_x, player_y, player_z, player_angle, player_sector, camera_pitch, frames, last_time, fps
    global headbob, headbob_offset

    moving = False

    try:
        player_sector = find_sector(player_x, player_y)

        frames = frames + 1

        if time.time() - last_time >= 1.0:
            fps = frames
            frames = 0
            last_time = time.time()

        move_x = 0
        move_y = 0

        if keys.get("a"):
            player_angle -= ROT_SPEED

        if keys.get("d"):
            player_angle += ROT_SPEED

        if keys.get("w"):
            move_x += math.sin(player_angle) * MOVE_SPEED
            move_y += math.cos(player_angle) * MOVE_SPEED

        if keys.get("s"):
            move_x -= math.sin(player_angle) * MOVE_SPEED
            move_y -= math.cos(player_angle) * MOVE_SPEED

        new_x = player_x + move_x

        if not collides(new_x, player_y):
            player_x = new_x

        new_y = player_y + move_y

        if not collides(player_x, new_y):
            player_y = new_y

        current_sector = sectors[player_sector]

        target_player_z = current_sector["floor"] + 32

        player_z += (target_player_z - player_z) * 0.15

        # detect movement
        if abs(move_x) > 0.01 or abs(move_y) > 0.01:
            moving = True

        # headbob
        if moving :
            headbob += 0.24
            headbob_offset = math.sin(headbob) * 5
        else:
            headbob_offset *= 0.85

        #--------------------
        # Rendering
        #--------------------
        
        canvas.delete("all")

        canvas.create_rectangle(0, 0, WIDTH, HEIGHT / 2, fill=current_sector["ceiling_color"])
        canvas.create_rectangle(0, HEIGHT / 2, WIDTH, HEIGHT, fill=current_sector["floor_color"])

        # Draw Walls

        render_list = []

        for sector in sectors:

            for wall in sector["walls"]:

                x1, y1, x2, y2 = wall["line"]

                mx = (x1 + x2) * 0.5
                my = (y1 + y2) * 0.5

                dist = (mx - player_x) ** 2 + (my - player_y) ** 2

                render_list.append(
                    (
                        dist,
                        "wall",
                        wall,
                        sector["floor"],
                        sector["ceiling"],
                        sector
                    )
                )
            
            for entity in entities:
                dx = entity["x"] - player_x
                dy = entity["y"] - player_y

                dist = dx * dx + dy * dy

                render_list.append(
                    (
                        dist,
                        "sprite",
                        entity,
                        None,
                        None,
                        None
                    )
                )

        render_list.sort(key=lambda item: item[0], reverse=True)

        for dist, obj_type, obj, floor_h, ceiling_h, sector in render_list:

            if obj_type == "wall":
                if obj.has_key("portal"):
                    draw_portal_wall(obj, sector, sectors[obj["portal"]])
                    continue
                else:
                    x1, y1, x2, y2 = obj["line"]
            
                    brightness = 255 - int(math.sqrt(dist) * 0.75)

                    if brightness < 50:
                        brightness = 50

                    draw_wall(
                        x1, y1,
                        x2, y2,
                        shade_color(obj["color"], brightness),
                        floor_h,
                        ceiling_h,
                        sector["floor_color"],
                        sector["ceiling_color"]
                    )

            elif obj_type == "sprite":
                draw_sprite(obj)

        # MAP

        canvas.create_rectangle(5, 5, 205, 205, outline="white")

        for sector in sectors:
            for wall in sector["walls"]:
                x1, y1, x2, y2 = wall["line"]

                sx1 = MAP_X + MAP_OFFSET_X + x1 * MAP_SCALE
                sy1 = MAP_Y + MAP_OFFSET_Y + y1 * MAP_SCALE

                sx2 = MAP_X + MAP_OFFSET_X + x2 * MAP_SCALE
                sy2 = MAP_Y + MAP_OFFSET_Y + y2 * MAP_SCALE

                if wall.has_key("portal"):
                    color = "cyan"
                else:
                    color = "white"

                canvas.create_line(sx1, sy1, sx2, sy2, fill=color)

        # Player

        player_map_x = MAP_X + MAP_OFFSET_X + player_x * MAP_SCALE
        player_map_y = MAP_Y + MAP_OFFSET_Y + player_y * MAP_SCALE

        canvas.create_oval(
            player_map_x - 3,
            player_map_y - 3,
            player_map_x + 3,
            player_map_y + 3,
            fill="red"
        )

        dir_x = player_map_x + math.sin(player_angle) * 5
        dir_y = player_map_y + math.cos(player_angle) * 5

        canvas.create_line(player_map_x, player_map_y, dir_x, dir_y, fill="red", width=2)
        

        # DEBUG CONSOLE

        status_x = WIDTH - 160
        status_y = 10
        line_height = 16

        canvas.create_text(
            status_x,
            status_y + line_height * 0,
            text="x %.1f y %.1f a %.2f" % 
            (player_x, player_y, player_angle),
            fill="white"
        )

        canvas.create_text(
            status_x,
            status_y + line_height * 1,
            text="Sector %d" % player_sector,
            fill="white"
        )

        canvas.create_text(
            status_x, 
            status_y + line_height * 2,
            text="FPS: %d" % fps,
            fill="white"
        )
    
    except Exception, e:
        print "crash"
        print "Type:", type(e)
        print "Error:", e

        traceback.print_exc()

    root.after(16, update)

update()
root.mainloop()