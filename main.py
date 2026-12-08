#!/usr/bin/env python3
# help

import math

import pygame
import random
import time

# N. Beliy s2604210
# Global switch to turn on/off object frames and extra messages
DEBUG = False

backgroundColor = (0, 191, 200)
game_bg_color = (194, 178, 128)
textColor = (255, 255, 255)


# windowSize = (1200, 900)
# N. Beliy s2604210
# Calculating window and object positions in grid of blocks
OFFSET = 30  # Zone for scores at top of the screen
STANDART_SIZE = 60  # Standard size of in-game objects
# Battlefield:
#  14 columns x 10 rows + zone for scores
windowSize = (14 * STANDART_SIZE, 10 * STANDART_SIZE + OFFSET)

# N. Beliy s2604210
# Loading fonts
pygame.font.init()
FONT_BIG = pygame.font.SysFont("monospace", 60, True)
FONT_SMALL = pygame.font.SysFont("monospace", OFFSET, True)

# Keys
keyMoveRight = pygame.K_RIGHT
keyMoveLeft = pygame.K_LEFT
keyMoveUp = pygame.K_UP
keyMoveDown = pygame.K_DOWN
keySpace = pygame.K_SPACE
keyQuit = pygame.K_q
keyPause = pygame.K_p
keyLevel1 = pygame.K_1
keyLevel2 = pygame.K_2
keyLevel3 = pygame.K_3
# N. Beliy s2604210
KEYS = {
    # Singular keys will be removed as soon as they are treated
    "singular": set([keySpace, keyQuit, keyPause, keyLevel1, keyLevel2, keyLevel3]),
    # Continuos keys will be act as long as they are pressed
    "continious": set([keyMoveLeft, keyMoveUp, keyMoveDown, keyMoveRight]),
}

# Directions
N = 0
E = 1
S = 2
W = 3

# Teams
RED_TEAM = 2
GREEN_TEAM = 1
NEUTRAL_TEAM = 0
BONUS_TEAM = 3


#############
# STANDARTS #
#############
STANDART_SPEED = 2
STANDART_RELOAD_SPEED = 2
STANDART_HEALTH = 5

# Bullets parameters
BULLET_SPEED = STANDART_SPEED * 2 + 4
BULLET_SIZE = 10

# N. Beliy s2604210
# Dictionary for sprites to avoid re-loading same sprite
# every time object is created
SPRITES = {
    "enemy_tank": pygame.image.load("images/enemy_tank.png"),
    "main_tank": pygame.image.load("images/main_tank.png"),
    "wall": pygame.image.load("images/wall.png"),
    "bullet": pygame.image.load("images/bullet2.png"),
    "kamikaze": pygame.image.load("images/kamikaze.png"),
    "factory": pygame.image.load("images/factory.png"),
}

# N. Beliy s2604210
# Invulnerability times in seconds
INVUL_HURT = 1  # After being hurt
INVUL_RESPAWN = 5  # After loosing life

# logic
STANDART_RANDOM = 140  # value defines how frequently enemy tanks change their direction ; Bigger number - rare changes
STANDART_TIMEOUT_IT_NB = 20  # value how long AI tanks would move to bypass an obstacle ; Useful if change size and not too small speed to bypass obstacle

STANDART_FACTORY_PRODUCT_TIME = 6  # 10 seconds to produce new kamikaze drone

STANDART_VISION_DISTANCE = 90000  # in px^2 for not running sqrt in loop
STANDART_SNIPER_VISION_DISTANCE = STANDART_VISION_DISTANCE * 3
STANDART_AIM_DISTANCE = 5
STANDART_STOP_DISTANCE = 180
STANDART_SNIPER_RETREAT_DISTANCE = 360
STANDART_SNIPER_STOP_DISTANCE = 480

#########################
# Global object holders #
#########################
objects = []  # List of objects
bonuses = []  # List of not-activated bonuses
score = 0  # Current score
player = None  # Reference to the player
# S2601624, Lesquir, Jules
current_level = 0  # level that will be played
levels = []  # list of levels

keys = set()

#############
# MOUVEMENT #
#############


# Mykhailo Sutyrin S2601127
def test_collision(oper_ind, nex_pos):
    """
    Test collision with all objestc

    Parameters:
    ---
        oper_ind - index of object we work with
        new_pos - new rectangle of object

    Returns:
    ---
        bool    - True if collide
        int     - index in objects of collided object
    """
    answer = False
    for ind in range(len(objects)):
        if oper_ind != ind:
            rect2 = objects[ind]["position"]["rect"]
            answer = nex_pos.colliderect(rect2)
            if answer:
                # N. Beliy s2604210: debug message for collision
                if DEBUG:
                    print(
                        "{} ({}) ({}, {}) collides with {} ({}) ({}, {})".format(
                            objects[oper_ind]["name"],
                            objects[oper_ind]["type"],
                            nex_pos.topleft,
                            nex_pos.bottomright,
                            objects[ind]["name"],
                            objects[ind]["type"],
                            rect2.topleft,
                            rect2.bottomright,
                        )
                    )
                return answer, ind
    return answer, None


# N. Beliy s2604210
def moveObject(ind):
    """
    Try to move object at index ind, if movement results in collision
    do appropriate action.

    This function is used directly in the main loop

    Parameters:
    -----------
        ind: int
            index of object to move in objects list
    """
    obj = objects[ind]

    if objects[ind] is None:
        return

    mouvement = obj.get("mouvement")
    if not mouvement:
        # This object is static
        return

    speed = mouvement["speed"]
    pos = obj["position"]["rect"]
    direction = obj["position"]["direction"]

    if speed == 0:
        # This object is static
        return

    if DEBUG:
        print(
            "Moving {} ({}) by {} pixels in direction {}".format(
                obj["name"], obj["type"], speed, direction
            )
        )

    # Calculating movement vector based on speed and direction
    dx = 0
    dy = 0
    if direction == N:
        dy = -speed
    elif direction == S:
        dy = speed
    elif direction == E:
        dx = speed
    elif direction == W:
        dx = -speed
    else:
        print(
            "Error: {}({}): Can't move object -- invalid direction {}".format(
                obj["name"], obj["type"], direction
            )
        )
        return
    new_rect = pos.move(dx, dy)

    # Testing is there a collision after movement
    collision, index = test_collision(ind, new_rect)
    if collision:
        if DEBUG:
            print(
                "{} ({}) collides with {} ({})".format(
                    obj["name"],
                    obj["type"],
                    objects[index]["name"],
                    objects[index]["type"],
                )
            )
        # Getting new position compatible with collided object
        new_rect = apply_collide_logic(ind, index, new_rect)

    # Updating position of object
    obj["position"]["rect"] = new_rect


# Mykhailo SUTYRIN S2601127
def apply_collide_logic(oper_index, index, new_rect):
    """
    Apply collision logic to operated object and type of collision.

    Parameters:
    ---
        oper_index  - index of operated object
        index       - index of object in collision
        new_rect    - new rectangle of operated object
    """
    if objects[oper_index] is None:
        return

    operated_object = objects[oper_index]
    object = objects[index]

    oper_rect = operated_object["position"]["rect"]
    rect = object["position"]["rect"]

    operated_type = operated_object["type"]
    operated_team = operated_object["team"]

    type = object["type"]
    team = object["team"]

    # First, move operated_object close to collided object
    dx = 0
    dy = 0
    direction = operated_object["position"]["direction"]
    if direction == N:
        dy = rect.bottom - oper_rect.top
    elif direction == S:
        dy = rect.top - oper_rect.bottom
    elif direction == E:
        dx = rect.left - oper_rect.right
    elif direction == W:
        dx = rect.right - oper_rect.left
    oper_rect = oper_rect.move(dx, dy)

    enemy = True
    if operated_team == 0 or team == 0:
        enemy = False

    if operated_team == team:
        # No frendly fire
        enemy = False

    if operated_type == "tank" and enemy:
        hurt(1, operated_object)

    if type == "tank" and enemy:
        hurt(1, object)

    if operated_type == "bullet" or operated_type == "bonus":
        hurt(1, operated_object)

    if type == "bullet" or type == "bonus":
        hurt(1, object)

    return oper_rect


#################
# CREATE OBJECT #
#################


# Lesquir Jules s2601624
# create obstacles (block,...) on the stage
def create_obstacle(BLOCK_LENGHT, BLOCK_WIDTH, sprite, position):
    if sprite is not None:
        sprite = SPRITES["wall"]
        sprite = pygame.transform.scale(sprite, (BLOCK_LENGHT, BLOCK_WIDTH))
    Position = {
        "rect": pygame.Rect(position, [BLOCK_LENGHT, BLOCK_WIDTH]),
        "direction": None,
        "sprite": sprite,
        "size": (BLOCK_LENGHT, BLOCK_WIDTH),
    }
    object = {
        "position": Position,  # Will contain position dict for drawing object
        "health": None,  # Will containg health and life/respawn info
        "mouvement": None,  # Will contain seed, that will determine how object will move
        "logic": None,  # Will contain pointer to function how object will behave
        "turret": None,  # Parameters of cannon
        "bonuses": None,  # List of bonuses affecting object
        "team": 0,  # If obj frendly(1), hostile(2) or neutral(0), bonus(3)
        "type": "obstacle",
        "name": "",
    }
    return object


# N. Beliy s2604210
def create_bullet(obj):
    """
    Create a new bullet object in the direction of shooter
    Bullet is created just outside of shooter box.

    To avoid collision with shooter, bullet must be moved
    immediatly after it's creation

    Parameters:
    -----------
        obj: dict
            Shooter object

    Returns:
    --------
        Bullet object
    """
    bullet = {}
    bullet["type"] = "bullet"
    bullet["name"] = obj["name"] + "_bullet"
    obj_pos = obj["position"]
    # Detrmining the shooting point based on direction
    if obj_pos["direction"] == N:
        point = (
            obj_pos["rect"].centerx - int(BULLET_SIZE / 2),
            obj_pos["rect"].top - BULLET_SIZE,
        )
    elif obj_pos["direction"] == E:
        point = (obj_pos["rect"].right, obj_pos["rect"].centery - int(BULLET_SIZE / 2))
    elif obj_pos["direction"] == S:
        point = (obj_pos["rect"].centerx - int(BULLET_SIZE / 2), obj_pos["rect"].bottom)
    elif obj_pos["direction"] == W:
        point = (
            obj_pos["rect"].left - BULLET_SIZE,
            obj_pos["rect"].centery - int(BULLET_SIZE / 2),
        )
    else:
        # If direction if invalid, stop programm and show message
        raise Exception(
            "[{}] Invalid direction: {}".format(obj["name"], obj_pos["direction"])
        )

    sprite = pygame.transform.scale(SPRITES["bullet"], (BULLET_SIZE, BULLET_SIZE))
    bullet["position"] = {
        "rect": pygame.Rect((point), (BULLET_SIZE, BULLET_SIZE)),
        "direction": obj_pos["direction"],
        "sprite": sprite,
        "size": BULLET_SIZE,
    }

    bullet["health"] = {"hp": 1, "max_hp": 1, "lives": 1, "value": 0}
    bullet["mouvement"] = {"speed": BULLET_SPEED, "max_speed": BULLET_SPEED}
    bullet["logic"] = None
    bullet["turret"] = (None,)
    bullet["bonuses"] = []
    bullet["team"] = obj["team"]
    return bullet


# Mykhailo SUTYRIN S2601127
def create_bonus(basePosition, size, lifetime):
    """
    Create bonus object.

    Parameters:
    ---
        basePosition    - initial position of the object
        size            - size of object
        lifetime        - amount of seconds bonus will live
    Returns:
    ---
        bonus object
    """
    position = {
        "rect": pygame.Rect(basePosition, (10, 10)),
        "direction": 0,
        "sprite": None,
        "size": size,
    }
    lives = {"hp": lifetime, "max_hp": lifetime, "lives": 1, "value": 10}
    mouvement = {"speed": 0, "max_speed": 0}
    object = {
        "position": position,
        "health": lives,
        "mouvement": mouvement,
        "logic": None,
        "turrets": [],
        "bonuses": [],
        "team": 3,
        "type": "bonus",
        "name": "",
    }
    return object


# M. Sutyrin S2601127
def create_tank(
    basePosition,
    sprite,
    size=STANDART_SIZE,
    maxHealth=STANDART_HEALTH,
    lives=1,
    team=RED_TEAM,
    reloadSpeed=STANDART_RELOAD_SPEED,
    speed=STANDART_SPEED,
    logic=None,
):
    """
    Create new tank object.

    Parameters:
    ---
        basePosition: initial position ([int,int])
        size: size of tank (int)
        sprite: sprite of tank
        maxHealth: max hp of tank
        lives: number of lives
        team: team of the tank
        speed: speed of the tank
        reloadSpeed: number of seconds object need to shoot again
        logc: function of logic
    Returns:
    ---
        tank object
    """
    global current_level
    global levels
    # if health was chosen manually don't apply level multiplier
    if maxHealth == STANDART_HEALTH:
        maxHealth = maxHealth + current_level // len(levels)

    turret = {
        "direction": 0,
        "reload": reloadSpeed,
        "timeout": 0,
    }

    sprite = SPRITES[sprite]
    sprite = pygame.transform.scale(sprite, (size, size))
    position = {
        "rect": pygame.Rect(basePosition, (size, size)),
        "direction": 0,
        "sprite": sprite,
        "size": size,
    }

    # N. Beliy s2604210: Added "value" entry which depicts the score increase
    # when object is destroyed
    lives = {
        "hp": maxHealth,
        "max_hp": maxHealth,
        "lives": lives,
        "value": 1,
    }
    mouvement = {"speed": 0, "max_speed": speed}
    object = {
        "position": position,
        "health": lives,
        "mouvement": mouvement,
        "logic": logic,
        "turrets": turret,
        "bonuses": None,
        "team": team,
        "type": "tank",
        "name": "",
    }
    return object


# M. Sutyrin S2601127
def create_kamikaze(
    basePosition,
    size=STANDART_SIZE // 2,
    maxHealth=1,
    lives=1,
    team=RED_TEAM,
    speed=int(STANDART_SPEED * 1.5),
):
    """
    Create kamikaze object.

    Parameters:
    ---
        basePosition: initial position ([int,int])
        size: size of object(int)
        maxHealth: max hp of object
        lives: number of lives
        team: team of the object
        speed: speed of the object
        reloadSpeed: number of seconds object need to shoot again
        logc: function of logic
    Returns:
    ---
        kamikaze object
    """
    object = create_tank(
        basePosition,
        size=size,
        maxHealth=maxHealth,
        sprite="kamikaze",
        lives=lives,
        team=team,
        speed=speed,
        logic=kamikaze_logic,
    )
    return object


# M. Sutyrin S2601127
def create_factory(
    basePosition,
    logic,
    size=STANDART_SIZE,
    maxHealth=STANDART_HEALTH,
    lives=1,
    team=RED_TEAM,
    reload_speed=STANDART_FACTORY_PRODUCT_TIME,
):
    """
    Create kamikaze factory object.

    Parameters:
    ---
        basePosition: initial position ([int,int])
        logic: factory_kamikaze_logic or factory_tank_logic
        size: size of object(int)
        maxHealth: max hp of object
        lives: number of lives
        team: team of the object
        reloadSpeed: number of seconds object need to shoot again
    Returns:
    ---
        kamikaze factory object
    """
    sprite = SPRITES["factory"]
    sprite = pygame.transform.scale(sprite, (size, size))
    position = {
        "rect": pygame.Rect(basePosition, (size, size)),
        "direction": 0,
        "sprite": sprite,
        "size": size,
    }

    # N. Beliy s2604210: Added "value" entry which depicts the score increase
    # when object is destroyed
    lives = {
        "hp": maxHealth,
        "max_hp": maxHealth,
        "lives": lives,
        "value": 2,
    }
    turret = {
        "direction": 0,
        "reload": STANDART_FACTORY_PRODUCT_TIME,
        "timeout": 0,
    }
    object = {
        "position": position,
        "health": lives,
        "mouvement": None,
        "logic": logic,
        "turrets": turret,
        "bonuses": None,
        "team": team,
        "type": "tank",  # leave tank because possible logic bugs
        "name": "",
    }
    return object


################
# TANK ACTIONS #
################


# N. Beliy s2604210
def shoot(obj):
    """
    Checks if object can shoot (has turret and not reloading)
    and create a new bullet.

    Created bullet is moved immediatly to avoid collision

    Parameters:
    -----------
        obj: Object
            shooter
    """
    if obj.get("turrets") is None or obj["turrets"]["timeout"] > 0:
        # Object can't shoot
        return None

    obj["turrets"]["timeout"] = obj["turrets"]["reload"]
    bullet = create_bullet(obj)
    objects.append(bullet)
    moveObject(len(objects) - 1)


# TODO: create func
def add_bonus(tank):
    return


# N. Beliy s2604210
def applyLogic(ind):
    """
    Decide what object must do (move, shoot, etc...) based
    on environment or user input by calling logic function
    defined in object

    Parameters:
    -----------
        ind: int
            index of object in object list
    """
    obj = objects[ind]

    if obj is None:
        return

    logic = obj.get("logic")
    if logic is not None:
        obj["logic"](obj)


# N. Beliy s2604210
def user_control(obj):
    """
    Reads user commands and apply them to selected tank:
    Arrows kews moves tank in given direction
    Space shoots
    """

    # Selecting direction
    direction = None
    # Checking if corresponding key is in list of pressed keys
    if keyMoveRight in keys:
        direction = E
    elif keyMoveLeft in keys:
        direction = W
    elif keyMoveUp in keys:
        direction = N
    elif keyMoveDown in keys:
        direction = S

    if direction is None:
        # No direction keys pressed: stop object
        obj["mouvement"]["speed"] = 0
    else:
        # Move object in given direction
        obj["position"]["direction"] = direction
        obj["mouvement"]["speed"] = obj["mouvement"]["max_speed"]

    if keySpace in keys:
        # Removing pressed space immediatly
        keys.discard(keySpace)
        shoot(obj)


###########
# UTILITY #
###########


# Lesquir Jules s2601624
# Draw objects based on their "type"
def draw_object(obj):
    if obj is None:
        return
    if obj["type"] == "obstacle":
        if obj["position"]["sprite"] is not None:
            image = obj["position"]["sprite"].convert_alpha(mainWindow)
            mainWindow.blit(image, obj["position"]["rect"].topleft)

    elif obj["type"] == "tank" or obj["type"] == "bullet":
        image = obj["position"]["sprite"].convert_alpha(mainWindow)
        image = pygame.transform.rotate(image, -90 * obj["position"]["direction"])
        timeout = obj["health"].get("timeout", 0)
        if timeout <= 0:
            mainWindow.blit(image, obj["position"]["rect"].topleft)
        else:
            frames = int(timeout * 50)
            # Blink every 5 frames
            if (frames // 5) % 2:
                mainWindow.blit(image, obj["position"]["rect"].topleft)

    else:
        image = obj["position"]["sprite"].convert_alpha(mainWindow)
        image = pygame.transform.rotate(image, -90 * obj["position"]["direction"])
        mainWindow.blit(image, obj["position"]["rect"].topleft)

    # Added frame around collision box in debug mode
    if DEBUG:
        color = (255, 0, 0)
        pygame.draw.rect(mainWindow, color, obj["position"]["rect"], width=1)


# S2601624, Lesquir, Jules
# Reduce hp based on the damages
def hurt(damage, obj):
    # N. Beliy s2604210 Added invuln check
    if obj["health"].get("timeout", 0) <= 0:
        obj["health"]["hp"] -= damage
        # N. Beliy s2604210: Added invulnerability set
        obj["health"]["timeout"] = INVUL_HURT


# N. Beliy s2604210
def update_coundown(obj, clock):
    """
    Recursively updates all countdowns related to object
    (for ex. timeout of turrets).

    Function is used in the main loop

    Parameters:
    -----------
        obj: dict
            object to update
        clock: pygame.time.Clock
            clock object
    """
    if obj is None:
        return

    for key, val in obj.items():
        if key == "timeout" and val > 0:
            # Update value of timeout
            # get_time returns the duration of precedent frame in ms
            obj[key] -= clock.get_time() / 1000
        elif isinstance(val, dict):
            # if value is dict, re-apply same function to it
            # isinstance check the type of an object
            update_coundown(val, clock)
        elif isinstance(val, list):
            # if value is list, re-apply same function
            # to all element of list
            # Useful for active bonuses
            for v in val:
                if isinstance(val, dict):
                    update_coundown(v, clock)


# N. Beliy s2604210
def parseKeys(events):
    """
    Detect pressed keys and put seleted ones in the global keys
    For continious keys, it also detect unpressing of key.

    Parameters:
    -----------
        events: list
            List of events of pygame
    """
    for event in events:
        if event.type == pygame.QUIT:
            keys.add(keyQuit)
        elif event.type == pygame.KEYDOWN:
            # If key is in the sets of authorized keys
            if event.key in KEYS["singular"] or event.key in KEYS["continious"]:
                keys.add(event.key)
        elif event.type == pygame.KEYUP:
            if event.key in KEYS["continious"]:
                # Removing continious keys as soon key is unpressed
                keys.discard(event.key)


# S. Mykhailo S2601127
def check_end():
    """
    Check if all enemies are destroyed and change global game started variable to false if no enemy found.
    """
    global game_started
    global loose_screen
    found_player = False
    found_enemy = False
    for obj in objects:
        # find player
        if obj.get("team") == GREEN_TEAM:
            found_player = True
        # find enemy
        unit_on_screen = obj["position"]["rect"].colliderect((0, 0), windowSize)
        if obj.get("team") == RED_TEAM and unit_on_screen:
            found_enemy = True
    if not found_player:
        loose_screen = True
        return
    # game started when enemy exist
    game_started = found_enemy


# S. Mykhailo S2601127
def clean_objects():
    """
    Clean objects with no life and remove life if no hp left.
    """
    global objects
    global score
    global current_level
    for i in range(len(objects)):
        health = objects[i].get("health")
        if health is not None:
            if objects[i]["health"]["hp"] <= 0:
                if objects[i]["health"]["lives"] > 0:
                    objects[i]["health"]["lives"] -= 1
                    objects[i]["health"]["hp"] = objects[i]["health"]["max_hp"]
                    score += objects[i]["health"]["value"] * current_level
                # N. Beliy s2604210
                # Added invulnerability time after loss of a life
                health["timeout"] = INVUL_RESPAWN
            if objects[i]["health"]["lives"] <= 0:
                objects[i] = None
    # Removing all None from objects
    objects = [obj for obj in objects if obj is not None]


# N. Beliy s2604210
def draw_text(window, text, pos, police, color, background=None, adjust=None):
    """
    Draw given text at provided position

    Parameters:
    -----------
        window:
            Window to draw text on
        text:
            Formatted text to draw
        pos: (int, int)
            Where to draw
        color: (int, int, int)
            Color of the text
        background: (int, int, int) or None
            Color of the background, if None, transparent
        adjust:
            Horizontal text adjustement E or W or None (center),
            Vertical adjustement is always top
    """
    surface = police.render(text, True, color)
    pos_x, pos_y = pos
    # Getting text position, based on adjust parameter
    # Warning: 'if adjust' will be false also for direction N
    # Not important here, as function accepts only EW
    if adjust and adjust == W:
        pos_x = pos[0]
    elif adjust and adjust == E:
        pos_x = pos[0] - surface.get_width()
    else:
        pos_x = pos[0] - surface.get_width() // 2
    pos_y = pos[1]

    if background:
        # If background color is defined, draw a rectangle below text
        pygame.draw.rect(
            window,
            background,
            ((pos_x, pos_y), (surface.get_width(), surface.get_height())),
        )
    window.blit(surface, (pos_x, pos_y))


# N. Beliy s2604210
def draw_score(window, player, score):
    """
    Draws score (left), and lives(right) of player tank at top of the window

    Parameters:
    -----------
        window:
            window to draw score
        player:
            Reference to player tank to retrieve lives
        score:
            current score
    """
    # Score zone with black background
    pygame.draw.rect(window, (0, 0, 0), ((0, 0), (windowSize[0], OFFSET)))
    draw_text(
        window, "Points: {:06d}".format(score), (0, 0), FONT_SMALL, textColor, adjust=W
    )

    # Drawing representation of lives in form of small tank sprites
    lives = player["health"]["lives"]
    hp = int(OFFSET * player["health"]["hp"] / player["health"]["max_hp"])
    sprite = player["position"]["sprite"]
    sprite = sprite.convert_alpha(mainWindow)
    sprite = pygame.transform.scale(sprite, (OFFSET, OFFSET))

    pos = [windowSize[0], 0]
    for i in range(lives - 1):
        pos[0] -= OFFSET
        mainWindow.blit(sprite, pos)
    if lives > 0:
        # Last marker is used also to show remaining hp
        pos[0] -= OFFSET
        mainWindow.blit(sprite, pos, ((0, 0), (OFFSET, hp)))


###################
# ENEMY LOGIC(AI) #
###################


# S. Mykhailo S2601127
def dist2(obj1, obj2):
    """
    Return squared distance between 2 objects.

    Parameters:
    ---
        obj1: first object
        obj2: second object

    Returns:
    ---
        float distance
    """
    center1 = obj1["position"]["rect"].center
    center2 = obj2["position"]["rect"].center

    distance = (center1[0] - center2[0]) ** 2 + (center1[1] - center2[1]) ** 2
    return distance


# N. Beliy s2604210
def awarness(obj, radius):
    """
    Check if any other object is within radius; objects are searched within
    4 cardinal directions (N, S, E, W). Found closest objects are plased
    in return list:
        [obj at N, obj at E, obj at S, obj at W]

    It is intended to be used by computer controlled entities

    Parameters:
    -----------
        obj: object to test
        radius: radius

    Returns:
    --------
        list of found objects
    """
    obj_pos = obj["position"]["rect"]
    # Rectangles in all ' directions to test collisions
    projections = [
        pygame.Rect(obj_pos.left, obj_pos.top - radius, obj_pos.width, radius),  # N
        pygame.Rect(obj_pos.right, obj_pos.top, radius, obj_pos.height),  # E
        pygame.Rect(obj_pos.left, obj_pos.bottom, obj_pos.width, radius),  # S
        pygame.Rect(obj_pos.left - radius, obj_pos.top, radius, obj_pos.height),  # W
    ]

    results = [None, None, None, None]
    if DEBUG:
        for i in projections:
            pygame.draw.rect(mainWindow, (0, 0, 0), i)

    for test_obj in objects:
        test_rect = test_obj["position"]["rect"]
        # gives 0,1,2,3
        for i in range(4):
            # Check for collision objects, and choose the closest one
            # in case if projections are large enough to contain several
            # objects
            if projections[i].colliderect(test_rect):
                if results[i] is None or dist2(obj, results[i]) > dist2(obj, test_obj):
                    results[i] = test_obj
    return results


# S. Mykhailo S2601127
def do_wander(obj):
    """
    Wander randomly around, don't move in direction where is an obstacle.

    Parameters:
    ---
        obj - object to wander
    """
    obj["mouvement"]["speed"] = obj["mouvement"]["max_speed"]

    near = awarness(obj, 10)
    free_directions = []
    # append directions without obstacles to free directions
    for direction in range(4):
        if near[direction] is None:
            free_directions.append(direction)

    current_direction = obj["position"]["direction"]
    # do nothing if no free directions
    if not free_directions:
        return
    # if current direction meet obstacle - chose random direction of free pull
    if not (current_direction in free_directions):
        i = random.randint(0, len(free_directions) - 1)
        obj["position"]["direction"] = free_directions[i]
        return
    roll = random.randint(0, STANDART_RANDOM)
    if roll < len(free_directions):
        obj["position"]["direction"] = free_directions[roll]


# S. Mykhailo S2601127
def do_attack(obj, enemy, behaviour="standart"):
    """
    Move obj toward enemy and shoot when aligned, according to behaviour. Behaviour is explained in BTypes (Behaviour Types).

    Parameters:
        obj: tank
        enemy: tank
        behaviour:  string (standart/suicide/sniper/tank)

    BTypes:
        standart    - approach, stop if close enough, shoot when aligned
        suicide     - ram the enemy, never shoot
        sniper      - like standart, but run away when too close, also vision is much higher
        tank        - like suicide, but also shoot when aligned
    """
    position = obj.get("position")
    mouvement = obj.get("mouvement")
    enemy_position = enemy.get("position")

    my_rect = position.get("rect")
    enemy_rect = enemy_position.get("rect")

    distance_x = enemy_rect.centerx - my_rect.centerx
    distance_y = enemy_rect.centery - my_rect.centery

    need_to_shoot = False
    # STRUCTURE OF FUNCTION #
    # 1) Identify best direction to move
    # 2) Identify move or not
    # 3) If move and selected direction meet obstacle bypass obstacle

    # place direction toward enemy
    # abs(x) is same as |x| in math

    # axe_distance var to stock selected movement axis
    axe_distance = None
    # 1) Identify best direction to move
    # chose most efficient axis
    if abs(distance_x) <= abs(distance_y):
        # distance on most efficient axis should be less then aim distance to move directly in direction of enemy. If moving directly to enemy, object shoot
        if abs(distance_x) > STANDART_AIM_DISTANCE:
            direction = E if distance_x > 0 else W
        else:
            direction = S if distance_y > 0 else N
            need_to_shoot = True
            # need for sniper retreat
            axe_distance = distance_y
    else:
        if abs(distance_y) > STANDART_AIM_DISTANCE:
            direction = S if distance_y > 0 else N
        else:
            direction = E if distance_x > 0 else W
            need_to_shoot = True
            # need for sniper retreat
            axe_distance = distance_x

    # tank, cases when need to stop defined in stop block
    mouvement["speed"] = mouvement["max_speed"]

    # 2) Identify move or not
    # stop if close enough to enemy only for sniper
    if (
        behaviour == "sniper"
        and axe_distance is not None
        and abs(axe_distance) < STANDART_SNIPER_STOP_DISTANCE
    ):
        mouvement["speed"] = 0

    # stop if close enough to enemy only for standart
    if (
        behaviour == "standart"
        and axe_distance is not None
        and abs(axe_distance) < STANDART_STOP_DISTANCE
    ):
        mouvement["speed"] = 0

    # 3) Bypass obstacles
    # don't do in case tank need just stay and shoot
    if mouvement["speed"] != 0:
        near = awarness(obj, 10)
        ahead = near[direction]

        # specially added key for tank object
        countdown = obj.get("countdown")

        # countdown is dictionary with old direction and number of iteration need to repeat
        # was added to prevent stuck
        if countdown is not None:
            countdown["iteration_number"] -= 1
            direction = countdown["direction"]
            need_to_shoot = False
            if countdown["iteration_number"] <= 0:
                # remove countdown characteristic from object if moved enough times to preffered direction
                del obj["countdown"]

        # bypass if in direction meet obstacle or friendly tank
        elif ahead is not None and (
            ahead["type"] == "obstacle"
            or (ahead["team"] == obj.get("team") and ahead["type"] == "tank")
        ):
            if direction in (N, S):
                preferred_direction = E if distance_x > 0 else W
                # opposite to prefered direction and prefered direction itself
                direction_pull = [
                    preferred_direction,
                    (preferred_direction + 2) % 4,
                ]
            else:
                preferred_direction = S if distance_y > 0 else N
                # opposite to prefered direction and prefered direction itself
                direction_pull = [
                    preferred_direction,
                    (preferred_direction + 2) % 4,
                ]

            chosen = None
            # chose first not blocked direction between 2 preffered directions (preferred_direction and opposite)
            for dir in direction_pull:
                blocking = near[dir]
                if blocking is None or blocking["type"] != "obstacle":
                    chosen = dir
                    break

            # chosen is None only if both preffered directions are blocked by an obstacle
            if chosen is not None:
                direction = chosen
                # append new characteristic to tank named countdown
                # needed to move number of times on prefer direction to prevent stuck of tank
                countdown_to_apply = {
                    # iteration_number means how many times apply chosen mouvement
                    "iteration_number": STANDART_TIMEOUT_IT_NB,
                    "direction": chosen,
                }
                obj["countdown"] = countdown_to_apply
                need_to_shoot = False
            else:
                # move in opposite of current direction if both sides are blocked by obstacle
                # case when all 4 directions is impossible so no need to handle it
                direction = (direction + 2) % 4
                need_to_shoot = False

    # save old direction for limiting shoot after changing direction
    old_direction = obj.get("position").get("direction")
    obj["position"]["direction"] = direction
    # don't allow to shoot 1 second after direction change
    if old_direction != direction:
        obj["turrets"]["timeout"] = 1
    # shoot only if need to shoot and behaviour that have a gun (only suicide)
    if need_to_shoot and behaviour != "suicide":
        shoot(obj)


# S. Mykhailo S2601127
def logic(obj, behaviour):
    """
    Scan in range for enemy tanks, shoot and move to them. More precise about behaviour in BTypes section.

    Moves randomly if no enemy is seen.

    Parameters:
        obj: object to apply
        behaviour:  string (standart/suicide/sniper/tank)

    BTypes:
        standart    - approach, stop if close enough, shoot when aligned
        suicide     - ram the enemy, never shoot
        sniper      - like standart, but run away when too close, also vision is much higher
        tank        - like suicide, but also shoot when aligned
    """
    center = obj["position"]["rect"].center
    need_attack = False
    # search for enemy to attack
    attacked_object = None
    old_distance = None
    for enemy in objects:
        if enemy is None or enemy["type"] != "tank" or enemy["team"] == obj["team"]:
            # skip loop with wrong enemy target
            continue

        enemy_center = enemy["position"]["rect"].center
        distance = (enemy_center[0] - center[0]) ** 2 + (
            enemy_center[1] - center[1]
        ) ** 2
        blocked = False

        # check for blocking obstacles
        for obstacle in objects:
            if (
                obstacle is not None
                and obstacle is not obj
                and obstacle is not enemy
                and obstacle["type"] != "bullet"
                and obstacle["position"]["rect"].clipline(center, enemy_center)
            ):
                blocked = True
                break

        # sense enemy only if distance is smaller then standarts
        if (
            (distance <= STANDART_VISION_DISTANCE and not blocked)
            if behaviour != "sniper"
            else distance <= STANDART_SNIPER_VISION_DISTANCE and not blocked
        ):
            if (
                attacked_object is None
                or distance < old_distance
                or enemy["name"] == "user"
            ):
                old_distance = distance
                need_attack = True
                attacked_object = enemy
    if need_attack:
        do_attack(obj, attacked_object, behaviour)
    else:
        do_wander(obj)


# S. Mykhailo S2601127
def standart_logic(obj):
    logic(obj, "standart")


# S. Mykhailo S2601127
def sniper_logic(obj):
    logic(obj, "sniper")


# S. Mykhailo S2601127
def kamikaze_logic(obj):
    logic(obj, "suicide")


# S. Mykhailo S2601127
def tank_logic(obj):
    logic(obj, "tank")


def factory_kamikaze_logic(obj):
    """
    Create new kamikaze under factory as soon as reload.
    Parameters:
        obj: factory to apply logic
    """
    timeout = obj.get("turrets").get("timeout")
    factory_center = obj.get("position").get("rect").center
    factory_height = obj.get("position").get("rect").height
    if timeout > 0:
        return
    objects.append(
        create_kamikaze((factory_center[0], factory_center[1] + factory_height))
    )
    obj["turrets"]["timeout"] = obj["turrets"]["reload"]


def factory_tank_logic(obj):
    """
    Create new tank under factory as soon as reload.
    Parameters:
        obj: factory to apply logic
    """
    timeout = obj.get("turrets").get("timeout")
    factory_center = obj.get("position").get("rect").center
    factory_height = obj.get("position").get("rect").height
    if timeout > 0:
        return
    objects.append(
        create_tank(
            (factory_center[0], factory_center[1] + factory_height),
            size=int(STANDART_SIZE / 2),
            maxHealth=1,
            speed=STANDART_SPEED * 2,
            sprite="enemy_tank",
            logic=standart_logic,
        )
    )
    obj["turrets"]["timeout"] = obj["turrets"]["reload"]


####################
# Load levels      #
####################


# S2601624, Lesquir, Jules
def load_next_level():
    global current_level
    global objects
    global player
    objects = []
    levels[current_level % len(levels)]()
    current_level = current_level + 1
    player["health"]["lives"] += 1


def level_0():
    global player
    # create the obstacles, (BLOCK_LENGHT, BLOCK_WICTH, "type", (x, y))
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 3, STANDART_SIZE * 3 + OFFSET),
        )
    )

    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 3, STANDART_SIZE * 6 + OFFSET),
        )
    )

    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 4, STANDART_SIZE * 2 + OFFSET),
        )
    )

    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 4, STANDART_SIZE * 7 + OFFSET),
        )
    )

    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 9, STANDART_SIZE * 2 + OFFSET),
        )
    )

    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 9, STANDART_SIZE * 7 + OFFSET),
        )
    )

    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 10, STANDART_SIZE * 3 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 10, STANDART_SIZE * 6 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(STANDART_SIZE, STANDART_SIZE, "wall", (0, 0 + OFFSET))
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE, STANDART_SIZE, "wall", (0, STANDART_SIZE * 9 + OFFSET)
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE, STANDART_SIZE, "wall", (STANDART_SIZE * 13, 0 + OFFSET)
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 13, STANDART_SIZE * 9 + OFFSET),
        )
    )

    objects.append(
        create_tank(
            (STANDART_SIZE * 2, STANDART_SIZE + OFFSET),
            "enemy_tank",
            logic=sniper_logic,
        )
    )

    objects.append(
        create_tank(
            (STANDART_SIZE * 1, STANDART_SIZE + OFFSET),
            "enemy_tank",
            logic=sniper_logic,
        )
    )

    objects.append(
        create_tank(
            (STANDART_SIZE * 2, STANDART_SIZE + OFFSET),
            "enemy_tank",
            logic=sniper_logic,
        )
    )

    objects.append(
        create_factory(
            (STANDART_SIZE * 10, STANDART_SIZE * 2 + OFFSET),
            logic=factory_kamikaze_logic,
        )
    )

    player["position"]["rect"] = pygame.Rect(
        (STANDART_SIZE * 7, STANDART_SIZE * 8), (STANDART_SIZE, STANDART_SIZE)
    )

    objects.append(
        create_tank(
            (STANDART_SIZE * 5, STANDART_SIZE * 8),
            "main_tank",
            team=GREEN_TEAM,
            logic=standart_logic,
        )
    )

    tmp = current_level // len(levels)
    while tmp > 0:
        tmp -= 1
        objects.append(
            create_tank(
                (STANDART_SIZE * 11, STANDART_SIZE + OFFSET + STANDART_SIZE * 2),
                size=int(STANDART_SIZE / 2),
                maxHealth=1,
                sprite="kamikaze",
                speed=STANDART_SPEED * 2,
                logic=tank_logic,
            )
        )

    objects.append(player)

    # block outside window to stop the player from going too far
    objects.append(create_obstacle(1, windowSize[1], None, (-1, OFFSET)))
    objects.append(create_obstacle(1, windowSize[1], None, (windowSize[0] + 1, OFFSET)))
    objects.append(create_obstacle(windowSize[0], 1, None, (0, OFFSET - 1)))
    objects.append(create_obstacle(windowSize[0], 1, None, (0, windowSize[1] + 1)))


levels.append(level_0)


def level_1():
    global player
    # create the obstacles, (BLOCK_LENGHT, BLOCK_WICTH, "type", (x, y))
    objects.append(create_obstacle(STANDART_SIZE, STANDART_SIZE, "wall", (0, OFFSET)))
    objects.append(
        create_obstacle(STANDART_SIZE, STANDART_SIZE, "wall", (STANDART_SIZE, OFFSET))
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE, STANDART_SIZE, "wall", (STANDART_SIZE * 6, OFFSET)
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE, STANDART_SIZE, "wall", (STANDART_SIZE * 7, OFFSET)
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE, STANDART_SIZE, "wall", (STANDART_SIZE * 12, OFFSET)
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE, STANDART_SIZE, "wall", (STANDART_SIZE * 13, OFFSET)
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE, STANDART_SIZE, "wall", (STANDART_SIZE * 7, OFFSET)
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE, STANDART_SIZE, "wall", (0, STANDART_SIZE + OFFSET)
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE, STANDART_SIZE + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 12, STANDART_SIZE + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 13, STANDART_SIZE + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 5, STANDART_SIZE * 3 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 8, STANDART_SIZE * 3 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE, STANDART_SIZE, "wall", (0, STANDART_SIZE * 4 + OFFSET)
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 13, STANDART_SIZE * 4 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE, STANDART_SIZE, "wall", (0, STANDART_SIZE * 5 + OFFSET)
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 13, STANDART_SIZE * 5 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 5, STANDART_SIZE * 6 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 8, STANDART_SIZE * 6 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE, STANDART_SIZE, "wall", (0, STANDART_SIZE * 8 + OFFSET)
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE, STANDART_SIZE * 8 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 12, STANDART_SIZE * 8 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 13, STANDART_SIZE * 8 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE, STANDART_SIZE, "wall", (0, STANDART_SIZE * 9 + OFFSET)
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE, STANDART_SIZE * 9 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 6, STANDART_SIZE * 9 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 7, STANDART_SIZE * 9 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 12, STANDART_SIZE * 9 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 13, STANDART_SIZE * 9 + OFFSET),
        )
    )

    objects.append(
        create_tank((STANDART_SIZE * 5, OFFSET), "enemy_tank", logic=standart_logic)
    )
    objects.append(
        create_factory(
            (STANDART_SIZE * 3, STANDART_SIZE + OFFSET), logic=factory_tank_logic
        )
    )

    objects[-1]["name"] = "enemy1"  # Adding tanks names N. Beliy s2604210

    objects.append(
        create_tank((STANDART_SIZE * 8, OFFSET), "enemy_tank", logic=standart_logic)
    )
    player["position"]["rect"] = pygame.Rect(
        (STANDART_SIZE * 3, STANDART_SIZE * 9), (STANDART_SIZE, STANDART_SIZE)
    )

    objects[-1]["name"] = "enemy2"  # Adding tanks names N. Beliy s2604210

    tmp = current_level // len(levels)
    while tmp > 0:
        tmp -= 1
        objects.append(
            create_tank(
                (STANDART_SIZE * 8, OFFSET + STANDART_SIZE * 2),
                size=int(STANDART_SIZE / 2),
                maxHealth=1,
                speed=STANDART_SPEED * 2,
                sprite="enemy_tank",
                logic=standart_logic,
            )
        )

    objects.append(
        create_tank(
            (STANDART_SIZE * 2, STANDART_SIZE * 9),
            "main_tank",
            team=GREEN_TEAM,
            logic=standart_logic,
        )
    )
    objects.append(player)

    # block outside window to stop the player from going too far
    objects.append(create_obstacle(1, windowSize[1], None, (-1, OFFSET)))
    objects.append(create_obstacle(1, windowSize[1], None, (windowSize[0] + 1, OFFSET)))
    objects.append(create_obstacle(windowSize[0], 1, None, (0, OFFSET - 1)))
    objects.append(create_obstacle(windowSize[0], 1, None, (0, windowSize[1] + 1)))


levels.append(level_1)


def level_2():
    global player
    # create the obstacles, (BLOCK_LENGHT, BLOCK_WICTH, "type", (x, y))
    objects.append(
        create_obstacle(
            STANDART_SIZE, STANDART_SIZE, "wall", (STANDART_SIZE * 6, OFFSET)
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE, STANDART_SIZE, "wall", (STANDART_SIZE * 7, OFFSET)
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 2, STANDART_SIZE + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 2, STANDART_SIZE + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 3, STANDART_SIZE + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 10, STANDART_SIZE + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 11, STANDART_SIZE + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 2, STANDART_SIZE * 2 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 3, STANDART_SIZE * 2 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 10, STANDART_SIZE * 2 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 11, STANDART_SIZE * 2 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 6, STANDART_SIZE * 3 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 7, STANDART_SIZE * 3 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 6, STANDART_SIZE * 4 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 7, STANDART_SIZE * 4 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 2, STANDART_SIZE * 5 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 3, STANDART_SIZE * 5 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 10, STANDART_SIZE * 5 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 11, STANDART_SIZE * 5 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 2, STANDART_SIZE * 6 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 3, STANDART_SIZE * 6 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 10, STANDART_SIZE * 6 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 11, STANDART_SIZE * 6 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 6, STANDART_SIZE * 7 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 7, STANDART_SIZE * 7 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 6, STANDART_SIZE * 8 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 7, STANDART_SIZE * 8 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 2, STANDART_SIZE * 9 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 3, STANDART_SIZE * 9 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 10, STANDART_SIZE * 9 + OFFSET),
        )
    )
    objects.append(
        create_obstacle(
            STANDART_SIZE,
            STANDART_SIZE,
            "wall",
            (STANDART_SIZE * 11, STANDART_SIZE * 9 + OFFSET),
        )
    )

    objects.append(create_tank((0, OFFSET), "enemy_tank", logic=sniper_logic))
    objects.append(
        create_tank(
            (STANDART_SIZE, STANDART_SIZE * 2 + OFFSET),
            "enemy_tank",
            logic=standart_logic,
        )
    )
    objects.append(
        create_factory((STANDART_SIZE, STANDART_SIZE * 5), logic=factory_kamikaze_logic)
    )
    objects.append(
        create_factory((STANDART_SIZE, STANDART_SIZE * 11), logic=factory_tank_logic)
    )
    objects[-1]["name"] = "enemy1"  # Adding tanks names N. Beliy s2604210

    objects.append(
        create_tank((STANDART_SIZE * 13, OFFSET), "enemy_tank", logic=sniper_logic)
    )

    objects.append(
        create_factory(
            (STANDART_SIZE * 13, STANDART_SIZE * 6), logic=factory_kamikaze_logic
        )
    )

    player["position"]["rect"] = pygame.Rect(
        (STANDART_SIZE * 6, STANDART_SIZE * 6), (STANDART_SIZE, STANDART_SIZE)
    )

    objects.append(
        create_tank(
            (STANDART_SIZE * 5, STANDART_SIZE * 6),
            "main_tank",
            team=GREEN_TEAM,
            maxHealth=STANDART_HEALTH + current_level // 2,
            logic=tank_logic,
        )
    )

    tmp = current_level // len(levels)
    while tmp > 0:
        tmp -= 1
        objects.append(
            create_tank(
                (STANDART_SIZE * 13, OFFSET + STANDART_SIZE * 2),
                size=int(STANDART_SIZE / 2),
                maxHealth=1,
                sprite="enemy_tank",
                speed=STANDART_SPEED * 2,
                logic=standart_logic,
            )
        )

    objects.append(player)

    # block outside window to stop the player from going too far
    objects.append(create_obstacle(1, windowSize[1], None, (-1, OFFSET)))
    objects.append(create_obstacle(1, windowSize[1], None, (windowSize[0] + 1, OFFSET)))
    objects.append(create_obstacle(windowSize[0], 1, None, (0, OFFSET - 1)))
    objects.append(create_obstacle(windowSize[0], 1, None, (0, windowSize[1] + 1)))


levels.append(level_2)


player = create_tank(
    (STANDART_SIZE * 7, STANDART_SIZE * 8 + OFFSET),
    "main_tank",
    lives=2,
    maxHealth=STANDART_HEALTH + 1,
    team=GREEN_TEAM,
    speed=STANDART_SPEED * 2,
    reloadSpeed=STANDART_RELOAD_SPEED // 2,
    logic=user_control,
)

player["name"] = "user"  # Adding tanks names N. Beliy s2604210
player["health"]["value"] = 0  # No score adding for destroyng player tank
########
# MENU #
########


# S. Mykhailo S2601127
def load_main_menu():
    """
    Load main menu(draw main menu) and listen to pressed level keys. If level key is pressed, load level.
    """
    global game_started
    global current_level
    mainWindow.fill(backgroundColor)
    draw_text(
        mainWindow,
        "MENU",
        (windowSize[0] / 2, windowSize[1] / 2 - windowSize[1] / 4),
        FONT_BIG,
        (0, 0, 0),
    )
    draw_text(
        mainWindow,
        "PRESS SPACE TO START THE GAME",
        (windowSize[0] / 2, windowSize[1] / 2 - windowSize[1] / 10),
        FONT_SMALL,
        (0, 0, 0),
        adjust="E",
    )
    draw_text(
        mainWindow,
        f"CURRENT LEVEL: {current_level + 1}",
        (windowSize[0] / 2, windowSize[1] / 2 - windowSize[1] / 18),
        FONT_SMALL,
        (0, 0, 0),
        adjust="E",
    )
    if keySpace in keys:
        # remove key space
        keys.discard(keySpace)
        game_started = True
        load_next_level()


def pause():
    """
    Put game on pause
    """
    pausing = True
    keys.clear()
    draw_text(
        mainWindow,
        "Pause",
        (windowSize[0] / 2, windowSize[1] / 2 - windowSize[1] / 4),
        FONT_BIG,
        textColor,
    )
    pygame.display.flip()
    while pausing:
        time1.tick(50)
        events = pygame.event.get()
        parseKeys(events)
        if keyPause in keys:
            keys.clear()
            pausing = False


def load_loose_screen():
    """
    Load loose screen.
    """
    global game_started
    global current_level
    global loose_screen
    global player
    global score
    mainWindow.fill(backgroundColor)
    draw_text(
        mainWindow,
        "YOU DIED",
        (windowSize[0] / 2, windowSize[1] / 2 - windowSize[1] / 4),
        FONT_BIG,
        (0, 0, 0),
    )
    draw_text(
        mainWindow,
        f"YOUR FINAL SCORE: {score}",
        (windowSize[0] / 2, windowSize[1] / 2 - windowSize[1] / 8),
        FONT_SMALL,
        (0, 0, 0),
        adjust="E",
    )
    draw_text(
        mainWindow,
        "PRESS SPACE TO START NEW GAME",
        (windowSize[0] / 2, windowSize[1] / 2 - windowSize[1] / 13),
        FONT_SMALL,
        (0, 0, 0),
        adjust="E",
    )
    if keySpace in keys:
        # remove key space
        keys.discard(keySpace)
        loose_screen = False
        game_started = False
        current_level = 0
        player = create_tank(
            (STANDART_SIZE * 7, STANDART_SIZE * 8 + OFFSET),
            "main_tank",
            lives=1,
            maxHealth=6,
            team=GREEN_TEAM,
            speed=STANDART_SPEED * 2,
            logic=user_control,
        )


####################
# START GAME BLOCK #
####################

pygame.init()

#####################
# Main game loop    #
# N. Beliy s2604210 #
#####################

mainWindow = pygame.display.set_mode(windowSize)

mainWindow.fill(backgroundColor)

time1 = pygame.time.Clock()

running = True
game_started = False
loose_screen = False

while running:
    events = pygame.event.get()
    parseKeys(events)
    if loose_screen:
        load_loose_screen()
    elif not game_started:
        load_main_menu()
    # if game already started - do actions with all objects
    else:
        if keyPause in keys:
            pause()
        mainWindow.fill(game_bg_color)
        draw_score(mainWindow, player, score)
        for i in range(len(objects)):
            update_coundown(objects[i], time1)
            applyLogic(i)
            moveObject(i)

        for i in range(len(objects)):
            draw_object(objects[i])
        clean_objects()
        check_end()

    # S2601624, Lesquir, Jules (the "quit" part)
    if any(e.type == pygame.QUIT for e in events):
        running = False

    pygame.display.flip()
    time1.tick(50)


pygame.display.quit()
pygame.quit()
