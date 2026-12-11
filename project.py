# Controls:
# w, a, s, d  - Walk (Forward, Left, Backward, Right)
# Aim- Look around (Left, Right, Up, Down)
# v or Left Mouse Click - Shoot weapon
# Right Mouse Click - zoom with Sniper
# r- Reload weapon
# c- enable cheat mode (auto-aim and auto-fire at nearest bubble in practice mode only)

from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import socket
import threading
import time
import random


KEY_TIMEOUT = 0.25  #fire/movement seconds after last key pressed(key release) used in func- apply_movement(dt), apply_aiming(dt)
FIRE_TIMEOUT= 0.08  #key release but for gun fire rate(b) used in func- idle() 


# ==============================================================================
# 1. COLLISION & RAY-CASTING LOGIC
# ==============================================================================


MAP_and_objects =[
    (400,0, 20, 10, 800, 40, 0.2, 0.2, 0.2), # (x pos, y pos, z pos, x size(width), ysize(length), z size(height), r, g, b)
    (-400, 0, 20, 10, 800, 40, 0.2, 0.2, 0.2),
    (0, 400, 20, 800, 10, 40, 0.2, 0.2, 0.2), 
    (0, -400, 20, 800, 10, 40, 0.2, 0.2, 0.2),
    (0, 0, 20, 80, 80, 40, 0.2, 0.6, 0.8),    
    (-200, 0, 20, 10, 200, 40, 0.8, 0.3, 0.3),  
    (200, 0, 20, 10, 200, 40, 0.8, 0.3, 0.3), 
    (-250, 200, 20, 150, 10, 40, 0.3, 0.7, 0.3),
    (250, -150, 20, 150, 10, 40, 0.3, 0.7, 0.3), 
    (0, -150, 10, 60, 20, 20, 0.8, 0.6, 0.2),   
    (-100, 100, 10, 40, 40, 20, 0.6, 0.2, 0.8), 
    (120, 250, 10, 30, 50, 20, 0.9, 0.4, 0.2),  
    (-320, -50, 10, 30, 30, 20, 0.4, 0.4, 0.8)]

# Check overlap between two 2D AABB bounding boxes
def hit_collision_aabb(box1, box2):
    return (box1['x'] < box2['x']+box2['width'] and
            box1['x']+box1['width'] > box2['x'] and
            box1['y'] < box2['y']+box2['height'] and
            box1['y']+box1['height'] > box2['y'])



# Check if player overlaps with any wall in the map
def Hit_check_aabb(px, py, p_width, map_boxes): # (players left/right, forward/back, area ofplayer, list of objects) to detect collison

    #create an area around the centre of player & box also (x1,y1)<..<(x4,y4) could have been taken
    player_box = {
      'x': px - p_width/2, 
      'y': py - p_width/2, 
      'width': p_width, 
      'height': p_width
    }
    for (bx, by, bz, sx, sy, sz, r, g, b) in map_boxes:
      wall_box = {
        'x': bx - sx/2, 
        'y': by - sy/2, 
        'width': sx, 
        'height': sy
        }
      if hit_collision_aabb(player_box, wall_box): 
        return True 
    return False


#for bullet chekc - is that bullet inside the area of the box
def point_inside_box(px, py, pz, bx, by, bz, sx, sy, sz):
    return (abs(px-bx) <= sx/2.0 and abs(py-by) <= sy/2.0 and abs(pz-bz) <= sz/2.0)


#bullet collied with wall or not 

def trace_wall(start_x, start_y, start_z, look_x, look_y, look_z, max_dist, step=2.0): # called from fire_bullet()
    dist = 0.0
    while dist < max_dist:
        dist += step
        cx= start_x+look_x*dist
        cy= start_y+look_y*dist
        cz= start_z+look_z*dist
        
        for (bx, by, bz, sx, sy, sz, r, g, b) in MAP_and_objects:
           if point_inside_box(cx, cy, cz, bx, by, bz, sx, sy, sz):
                return (cx, cy, cz), dist, True
                
    end_point = (start_x+look_x*max_dist, 
         start_y+look_y*max_dist, 
         start_z+look_z*max_dist)
    return end_point, max_dist, False



# shoot bubbles
BUBBLE_COUNT= 15
MIN_BUBBLE_RADIUS= 2.5
MAX_BUBBLE_RADIUS= 7.0
target_bubbles= []
practice_points= 0

# Spawns a practice bubble at a random location with random size
def make_bubble():
    return {
        'x': random.randint(-320, 320),
        'y': random.randint(-320, 320),
        'z': random.uniform(16.0, 20.0),
        'radius': random.uniform(MIN_BUBBLE_RADIUS, MAX_BUBBLE_RADIUS),
    }

# Check if a shot hits any bubble
def check_bubble_hit(look_x, look_y, look_z, hit_wall, wall_dist):# used in fire_bullet() and p.wall_dist is from trae wall()
    global practice_points
    
    for bubble in target_bubbles:
        dist_x = bubble['x']-player_x
        dist_y = bubble['y']-player_y
        dist_z = bubble['z']-player_z
        
        aim_dist = dist_x*look_x + dist_y*look_y + dist_z*look_z
        
        # Skip if bubble is behind the player or behind an obstructing wall
        #to avoid shooting behind as well while i shooted forwards --caused by dot product in aim_dist
        if aim_dist <= 0:
            continue
        if hit_wall and aim_dist > wall_dist:
            continue


       # hit or not
        spot_x = player_x + look_x*aim_dist
        spot_y = player_y + look_y*aim_dist
        spot_z = player_z + look_z*aim_dist
        
        miss_dist = math.sqrt((spot_x-bubble['x'])**2 + (spot_y-bubble['y'])**2 + (spot_z-bubble['z'])**2)
        hit_margin = bubble['radius']+2.0
        
        #point update
        if miss_dist < hit_margin:
            pts = max(1, round(100/bubble['radius']))
            practice_points += pts
            print(f"[POINTS] Bubble hit! (radius {bubble['radius']:.1f}) +{pts} pts - Total: {practice_points}")
            
            target_bubbles.remove(bubble)
            target_bubbles.append(make_bubble())
            return

# Weapon system state 
current_weapon= "Assault" 
is_zoomed =False         
is_reloading =False
is_firing= False         
reload_finish_time = 0
bullet_tracers = []  

weapons = {
    "Assault": {
        "mag_size": 30, 
        "ammo": 30, 
        "reload_time": 2.0, 
        "fire_rate": 0.1, 
        "last_shot": 0,
        "damage": {"head": 500, "body": 120, "leg": 80}
    },
    "Sniper": {
        "mag_size": 5, 
        "ammo": 5, 
        "reload_time": 3.0, 
        "fire_rate": 0.8, 
        "last_shot": 0,
        "damage": {"head": 500, "body": 500, "leg": 400}
    }
}

def reload_weapon():
    global is_reloading, reload_finish_time, is_zoomed
    active_gun = weapons[current_weapon]
    
    if is_reloading or active_gun["ammo"] == active_gun["mag_size"]: 
        return
        
    is_reloading =True
    is_zoomed =False 
    reload_finish_time= time.time()+active_gun["reload_time"]
    print(f"[RELOAD] Reloading {current_weapon}...")


def shoot_sniper():
    if current_weapon != "Sniper": 
        return
    if game_mode == "GAME_OVER" or is_dead or is_reloading: 
        return

    sniper_gun = weapons["Sniper"]
    now =time.time()
    
    if now - sniper_gun["last_shot"] < sniper_gun["fire_rate"]:
        return

    if sniper_gun["ammo"] <= 0:
        reload_weapon()
        return

    sniper_gun["last_shot"] = now
    sniper_gun["ammo"] -= 1
    fire_bullet()
    print(f"[FIRE] Sniper shot! Ammo left: {sniper_gun['ammo']}/{sniper_gun['mag_size']}")



def update_assault_fire():
    global is_firing
    if not is_firing or current_weapon != "Assault" or game_mode == "GAME_OVER" or is_dead or is_reloading: 
        return
        
    assault_gun = weapons["Assault"]
    now = time.time()
    
    if now - assault_gun["last_shot"] >= assault_gun["fire_rate"]:
        if assault_gun["ammo"] <= 0:
            reload_weapon()
            is_firing = False
            return
            
        assault_gun["last_shot"] = now
        assault_gun["ammo"] -= 1
        fire_bullet()
        print(f"[FIRE] Assault shot! Ammo left: {assault_gun['ammo']}/{assault_gun['mag_size']}")



def fire_bullet():
    global bullet_tracers
    active_gun = weapons[current_weapon]

    rad_h =math.radians(facing_angle)
    rad_v =math.radians(look_angle)

    #converts camera angle to 3d vector
    look_x= math.cos(rad_h)*math.cos(rad_v)
    look_y= math.sin(rad_h)*math.cos(rad_v)
    look_z= math.sin(rad_v)

# takes current pos and -2 to make bullet looks like not coming out of chest
    start_x= player_x
    start_y= player_y
    start_z= player_z-2
    
    (end_point, wall_dist, hit_wall) = trace_wall(start_x, start_y, start_z, look_x, look_y, look_z, 2000)
    end_x= end_point[0]
    end_y= end_point[1]
    end_z= end_point[2]

 
    bullet_tracers.append({ # used in draw_tracer main methpd
        'start': (start_x, start_y, start_z), 
        'end': (end_x, end_y, end_z), 
        'time': time.time()
    })
    
    # Broadcast shot to all players
    shoot_msg = f"SHOOT,{my_id},{start_x},{start_y},{start_z},{end_x},{end_y},{end_z}".encode('utf-8')
    sock.sendto(shoot_msg, ('255.255.255.255', 5555))

  
    if game_mode == "WAITING":
        check_bubble_hit(look_x, look_y, look_z, hit_wall, wall_dist)

    for target_id, (tx, ty, tz) in opponent.items():
        aim_dist = (tx-player_x)*look_x + (ty-player_y)*look_y + (tz-player_z)*look_z
        
        if aim_dist <= 0:
            continue
        if hit_wall and aim_dist > wall_dist:
            continue 

        ray_x =player_x +look_x*aim_dist
        ray_y =player_y +look_y*aim_dist
        ray_z =player_z +look_z*aim_dist
        
        # Check hitbox and hit region
        if math.hypot(ray_x-tx, ray_y-ty) < 12.0:
            height_diff = ray_z-tz
            if height_diff > 4:
                body_part = "head"
            elif height_diff > -8:
                body_part = "body"
            else:
                body_part = "leg"
                
            dmg = active_gun['damage'][body_part]
            dmg_msg = f"DMG,{my_id},{target_id},{dmg}".encode('utf-8')
            sock.sendto(dmg_msg, ('255.255.255.255', 5555))
            print(f"[HIT] Landed a {body_part} shot on player {target_id} for {dmg} damage!")


# ==============================================================================
# 3. HEALTH, DAMAGE & ROUND MANAGEMENT
# ==============================================================================


health_packs = []
last_health_spawn = time.time()
health_generate_time= 20.0

# Spawns health packs at fixed time

def manage_health_spawns():
     global last_health_spawn, health_packs
     if game_mode != "PLAYING": 
        return
    
     now = time.time()
     if now - last_health_spawn >=health_generate_time:
        last_health_spawn = now
        hx = random.randint(-300,300)
        hy = random.randint(-300,300)
        hz = 10.0
        health_packs.append({'x':hx, 'y':hy, 'z':hz})
        
        spawn_msg = f"HP_SPAWN,{my_id},{hx},{hy},{hz}".encode('utf-8')
        sock.sendto(spawn_msg, ('255.255.255.255', 5555))



MAX_HEALTH = 500
player_health = MAX_HEALTH
is_dead = False

game_mode = "WAITING"   
current_round= 1
total_rounds=5
my_score = 0
enemy_score=0

# Spawn locations for two players
SPAWN_POINT_1 = (0, -300, 10)
SPAWN_POINT_2 = (0, 300, 10)
my_spawn_point = SPAWN_POINT_1


def check_health_pickup():
    global player_health, health_packs
    if is_dead or game_mode != "PLAYING": 
        return
    
    remaining = []
    for pack in health_packs:
       dist = math.sqrt((player_x-pack['x'])**2 + (player_y-pack['y'])**2)
       if dist < 15.0:
            player_health = MAX_HEALTH 
            pickup_msg = f"HP_PICKUP,{my_id},{pack['x']},{pack['y']}".encode('utf-8')
            sock.sendto(pickup_msg, ('255.255.255.255', 5555))
            print("[HEALTH] Picked up a health pack - health fully restored!")
       else:
          remaining.append(pack)
            
    health_packs = remaining


def take_damage(amount, killer_id=None):
    global player_health, is_dead
    if is_dead or game_mode == "GAME_OVER":
        return
        
    player_health -= amount
    print(f"[DAMAGE] Took {amount} damage! Health: {max(0, player_health)}/{MAX_HEALTH}")
    
    if player_health <= 0:
        player_health = 0
        is_dead = True
        print("[DEATH] You died!")
        
        if killer_id is not None:
            death_msg = f"KILL,{my_id},{killer_id}".encode('utf-8')
            sock.sendto(death_msg, ('255.255.255.255', 5555))
            round_ended(killer_id)


def wait_mode():
    global game_mode, player_x, player_y, player_z, target_bubbles
    global my_spawn_point, practice_points
    
    game_mode = "WAITING"
    my_spawn_point = SPAWN_POINT_1
    player_x=my_spawn_point[0]
    player_y=my_spawn_point[1]
    player_z=my_spawn_point[2]
    
    target_bubbles.clear()
    for _ in range(BUBBLE_COUNT):
        target_bubbles.append(make_bubble())
        
    practice_points = 0

# Starts a competitive multiplayer match
def start_match(new_enemy_id):
    global game_mode, enemy_id, my_spawn_point
    global current_round, my_score, enemy_score, target_bubbles
    
    enemy_id = new_enemy_id
    game_mode = "PLAYING"
    current_round = 1
    my_score = 0
    enemy_score = 0
    
    if my_id > enemy_id:
        my_spawn_point = SPAWN_POINT_1
    else:
        my_spawn_point = SPAWN_POINT_2
        
    target_bubbles.clear()  
    reset_round()

# Resets state at the beginning of a round
def reset_round():
    global player_health, is_dead, is_reloading
    global player_x, player_y, player_z, is_zoomed, is_firing, health_packs
    
    player_health = MAX_HEALTH
    is_dead=False
    is_reloading=False
    is_zoomed=False
    is_firing=False
    health_packs.clear()
    
    weapons["Assault"]["ammo"] = weapons["Assault"]["mag_size"]
    weapons["Sniper"]["ammo"] = weapons["Sniper"]["mag_size"]
    player_x=my_spawn_point[0]
    player_y=my_spawn_point[1]
    player_z=my_spawn_point[2]


def round_ended(winner_id):
    global current_round, my_score, enemy_score, game_mode
    
    if winner_id == str(my_id): 
        my_score += 1
        print(f"[ROUND] You won round {current_round}! Score: {my_score}-{enemy_score}")
    else: 
        enemy_score += 1
        print(f"[ROUND] You lost round {current_round}. Score: {my_score}-{enemy_score}")
        
    current_round += 1
    if current_round > total_rounds: 
        game_mode = "GAME_OVER"
        print(f"[MATCH] GAME OVER! Final score: {my_score}-{enemy_score}")
    else: 
        reset_round()
        print(f"[ROUND] Round {current_round} starting...")


# ==============================================================================
# 4. NETWORKING
# ==============================================================================


my_id = random.randint(10000, 99999) 
enemy_id = None
opponent = {} 

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
try: 
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
except AttributeError: 
    pass 
sock.bind(('', 5555))

# Broadcast UDP packets
def network_listener():
    global opponent, player_health, is_dead
    global bullet_tracers, health_packs
    
    while True:
         try:
            data, addr = sock.recvfrom(1024)
            msg = data.decode('utf-8')
            parts = msg.split(',')
            msg_type = parts[0]
            sender_id = parts[1]
            
            if sender_id==str(my_id): 
               continue 
            if msg_type =="POS": #send_my_position()
                opponent[sender_id] = (float(parts[2]), float(parts[3]), float(parts[4]))
                if game_mode == "WAITING" and enemy_id is None:
                    start_match(int(sender_id)) 
                    
            elif msg_type == "SHOOT": #fire_bullet()
                bullet_tracers.append({
                    'start': (float(parts[2]), float(parts[3]), float(parts[4])),
                    'end': (float(parts[5]), float(parts[6]), float(parts[7])),
                    'time': time.time()
                })
                    
            elif msg_type == "DMG" and parts[2] == str(my_id) and not is_dead:
                dmg_val = int(parts[3])
                take_damage(dmg_val, sender_id)
                    
            elif msg_type == "KILL": #take_damage()
                round_ended(parts[2]) 
                
            elif msg_type == "HP_SPAWN": #manage_health_spawns(
                hx = float(parts[2])
                hy = float(parts[3])
                hz = float(parts[4])
                if not any(abs(p['x']-hx) < 5 and abs(p['y']-hy) < 5 for p in health_packs):
                    health_packs.append({'x': hx, 'y': hy, 'z': hz})
                    
            elif msg_type == "HP_PICKUP": #	check_health_pickup()	
                px_val = float(parts[2])
                py_val = float(parts[3])
                health_packs = [p for p in health_packs if not (abs(p['x']-px_val) < 5 and abs(p['y']-py_val) < 5)]
                
         except Exception:
            pass

# Sends player's current position to other clients
def send_my_position():
    if not is_dead:
        msg = f"POS,{my_id},{player_x},{player_y},{player_z}".encode('utf-8')
        sock.sendto(msg, ('255.255.255.255', 5555))


# ==============================================================================
# 5. LOOK, MOVEMENT & PHYSICS
# ==============================================================================

# Movement speed settings
MOVE_SPEED = 120.0
AIM_SPEED = 20.0
ZOOM_AIM_SPEED=12.0

# Player position, look angles, and body dimensions
player_x = 0
player_y = -300
player_z = 10  
facing_angle=90  # to see rotation of body/head tilting left/right
look_angle = 0   # to see tilt of head top/down
up_speed = 0.0          
player_width = 8.0        

# Key tracking dictionaries
last_pressed_key={
    b'w': 0.0, 
    b'a': 0.0, 
    b's': 0.0, 
    b'd': 0.0, 
    b'v': 0.0
}

last_pressed_arrow={
    GLUT_KEY_LEFT: 0.0,
    GLUT_KEY_RIGHT: 0.0,
    GLUT_KEY_UP: 0.0,
    GLUT_KEY_DOWN: 0.0,
}

# Cheat and camera toggle variables
left_mouse_held=False
cheat_mode=False  
CHEAT_AIM_SPEED = 140.0   
CHEAT_TOLERANCE = 4.0  



def keyboardListener(key, x, y):
    global up_speed, current_weapon, is_zoomed, is_firing, cheat_mode
    k = key.lower()
    
    if key == b'\x1b': 
        glutLeaveMainLoop()

    if k in last_pressed_key:
        last_pressed_key[k] = time.time()

    if k == b'v':
        shoot_sniper()

    if key == b' ' and player_z <= 10.0 and not is_zoomed: 
        up_speed = 120.0  
        
    if key == b'r': 
        reload_weapon()

    if k == b'c':
        cheat_mode = not cheat_mode
        print(f"[CHEAT] Cheat Mode: {'ON' if cheat_mode else 'OFF'}")



def specialKeyListener(key, x, y):
    if key in last_pressed_arrow:
        last_pressed_arrow[key] = time.time()



def mouseListener(button, state, x, y):
    global is_zoomed, current_weapon, is_firing
    global left_mouse_held

    if button == GLUT_LEFT_BUTTON:
        left_mouse_held = (state == GLUT_DOWN)
        if state == GLUT_DOWN:
            shoot_sniper()
        return

    if button == 3 or button == 4:
        if state == GLUT_DOWN:
            is_firing = False
            if current_weapon == "Assault": 
                current_weapon = "Sniper"
            else:
                current_weapon = "Assault"
                is_zoomed = False  
            print(f"[WEAPON] Switched to {current_weapon}")
            return
            
    elif button == GLUT_RIGHT_BUTTON:
        if current_weapon == "Sniper":
            is_zoomed = (state == GLUT_DOWN)

# Applies WASD movement and collision against obstacles
def apply_movement(dt):
    global player_x, player_y
    if is_dead or game_mode == "GAME_OVER" or is_zoomed: 
        return

   #create direct vection based on where you are facing 
    step = MOVE_SPEED*dt
    rad_h = math.radians(facing_angle)
    
    fwd_x = math.cos(rad_h)*step
    fwd_y = math.sin(rad_h)*step
    right_x = math.sin(rad_h)*step
    right_y = -math.cos(rad_h)*step

# for upper dv due to which keys
    dx = 0
    dy = 0
    now = time.time()
    
    if now - last_pressed_key[b'w'] < KEY_TIMEOUT: 
        dx += fwd_x
        dy += fwd_y
    if now - last_pressed_key[b's'] < KEY_TIMEOUT: 
        dx -= fwd_x
        dy -= fwd_y
    if now - last_pressed_key[b'a'] < KEY_TIMEOUT: 
        dx -= right_x
        dy -= right_y
    if now - last_pressed_key[b'd'] < KEY_TIMEOUT: 
        dx += right_x
        dy += right_y

    if dx != 0 or dy != 0:
        if not Hit_check_aabb(player_x+dx, player_y, player_width, MAP_and_objects): 
            player_x+=dx
        if not Hit_check_aabb(player_x, player_y+dy, player_width, MAP_and_objects): 
            player_y+=dy

# Updates viewing direction with arrow keys
def apply_aiming(dt):
    global facing_angle, look_angle
    # Cheat aim takes over only in WAITING mode
    if cheat_mode:
        if game_mode == "WAITING":
            return
        
    if is_zoomed:
        speed = ZOOM_AIM_SPEED*dt
    else:
        speed = AIM_SPEED*dt
        
    now = time.time()

    if now - last_pressed_arrow[GLUT_KEY_LEFT] < KEY_TIMEOUT:  
        facing_angle += speed  
    if now - last_pressed_arrow[GLUT_KEY_RIGHT] < KEY_TIMEOUT: 
        facing_angle -= speed  
    if now - last_pressed_arrow[GLUT_KEY_UP] < KEY_TIMEOUT:    
        look_angle += speed
    if now - last_pressed_arrow[GLUT_KEY_DOWN] < KEY_TIMEOUT:  
        look_angle -= speed

    if look_angle > 89: 
        look_angle = 89
    if look_angle < -89: 
        look_angle = -89

# Cheat mode: only works in practice/waiting mode
def apply_cheat_aim(dt):
    global facing_angle, look_angle, is_firing
    
    if is_dead:
       return
    else:
     if game_mode != "WAITING":
       return

    # Find nearest bubble in practice mode
    target = None
    if len(target_bubbles) > 0:
        closest_dist = 999999999.0
        closest_bubble = None
        for b in target_bubbles:
            diff_x=b['x']-player_x
            diff_y=b['y']-player_y
            diff_z=b['z']-player_z
            dist_sq = diff_x*diff_x + diff_y*diff_y + diff_z*diff_z
            if dist_sq < closest_dist:
                closest_dist = dist_sq
                closest_bubble = b
        if closest_bubble is not None:
            target = (closest_bubble['x'], closest_bubble['y'], closest_bubble['z'])

    if target is None:
        return
#vector+horizontal angle for aiming
    tx = target[0]
    ty = target[1]
    tz = target[2]
    
    dx = tx-player_x  #right/left
    dy = ty-player_y   #forward/backward
    dz = tz-player_z     #up/down
    
    horiz_dist=math.hypot(dx, dy)
    target_h_angle = math.degrees(math.atan2(dy, dx)) #hozizontal angle calc
    

    target_v_angle=math.degrees(math.atan2(dz, horiz_dist)) #vertical angle


    turn_step=CHEAT_AIM_SPEED*dt

    # Smooth horizontal rotation
    diff_h = (target_h_angle-facing_angle+180)%360 - 180
    if diff_h > turn_step:
        step_h = turn_step
    else:
        if diff_h < -turn_step:
            step_h=-turn_step
        else:
            step_h=diff_h
    facing_angle=(facing_angle+step_h)%360

    # Smooth vertical rotation
    diff_v = target_v_angle-look_angle
    if diff_v > turn_step:
        step_v=turn_step
    else:
        if diff_v < -turn_step:
            step_v=-turn_step
        else:
            step_v=diff_v
    look_angle = look_angle+step_v
    
    if look_angle > 89:
        look_angle=89
    else:
        if look_angle < -89:
            look_angle=-89

    # Check aim tolerance and auto-fire
    h_error = abs((target_h_angle-facing_angle+180)%360 - 180)
    v_error = abs(target_v_angle-look_angle)
    
    if h_error <= CHEAT_TOLERANCE:
        if v_error <= CHEAT_TOLERANCE:
            if current_weapon == "Assault":
                is_firing = True
            else:
                shoot_sniper()

# Applies gravity, jumping vertical velocity, and reload timers
def apply_gravity(dt):
    global player_z, up_speed
    
    up_speed -= 350.0*dt
    player_z += up_speed*dt
    
    if player_z < 10.0:
        player_z = 10.0
        up_speed = 0.0


def update_reload(dt):
    global is_reloading
    
    if is_reloading and time.time() >= reload_finish_time:
        weapons[current_weapon]["ammo"] = weapons[current_weapon]["mag_size"]
        is_reloading = False
        print(f"[RELOAD] {current_weapon} reloaded! Ammo: {weapons[current_weapon]['ammo']}/{weapons[current_weapon]['mag_size']}")
# ==============================================================================
# 6. CAMERA & RENDERING  
# ==============================================================================


def setup_camera():
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    
    if is_zoomed and current_weapon == "Sniper":
        fov = 30
    else:
        fov = 75
    gluPerspective(fov, 1000/800, 0.1, 1500) 
    
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity() 
    
    rad_h = math.radians(facing_angle)
    rad_v = math.radians(look_angle)

    #direct player is looking
    look_x = math.cos(rad_h)*math.cos(rad_v)
    look_y = math.sin(rad_h)*math.cos(rad_v)
    look_z = math.sin(rad_v)
    #look_x,y,z are direction vector 
    if is_dead:
        cam_z = 2.0
    else:
        cam_z = player_z

    gluLookAt(
        player_x, player_y, cam_z,     #camera pos basically my eye
        player_x+look_x, player_y+look_y, cam_z+look_z,     #looking at
        0, 0, 1  #up
    )


def show_text(x, y, text, r=1.0, g=1.0, b=1.0, font= GLUT_BITMAP_HELVETICA_18):
    glColor3f(r, g, b)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, 1000, 0, 800) 
    
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glRasterPos2f(x, y)
    
    for ch in text: 
        glutBitmapCharacter(font, ord(ch))
        
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


def draw_obj():
    ammo_left = weapons[current_weapon]["ammo"]
    mag_size = weapons[current_weapon]["mag_size"]
    
    show_text(10, 770, f"{current_weapon.upper()}", 1, 1, 1)
    
    if is_reloading: 
        show_text(10, 740, "RELOADING...", 1, 1, 0)
    else: 
        show_text(10, 740, f"{ammo_left} / {mag_size}", 1, 1, 1)
        
    if cheat_mode:
        show_text(10, 710, "CHEAT MODE ON (PRACTICE ONLY)", 1, 0.2, 0.2)

    # Draw health bar 
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, 1000, 0, 800) 
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glColor3f(0.3, 0.3, 0.3)
    glBegin(GL_QUADS)
    glVertex2f(10, 680)
    glVertex2f(210, 680)
    glVertex2f(210, 700)
    glVertex2f(10, 700)
    glEnd()
    
    health_pct = player_health/float(MAX_HEALTH)
    fill_w = max(0, 200*health_pct)
    glColor3f(0.0, 0.8, 0.2)
    glBegin(GL_QUADS)
    glVertex2f(10, 680)
    glVertex2f(10+fill_w, 680)
    glVertex2f(10+fill_w, 700)
    glVertex2f(10, 700)
    glEnd()
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)
    
    show_text(10, 655, f"HEALTH: {player_health} / {MAX_HEALTH}", 1, 1, 1)

    if game_mode=="PLAYING":
       show_text(450, 770, f"SCORE: {my_score} - {enemy_score}", 1, 1, 1)

    elif game_mode =="GAME_OVER":
      show_text(430, 450, "MATCH OVER", 1, 1, 1)
      show_text(400, 400, f"FINAL SCORE: {my_score} - {enemy_score}", 1, 1, 1)

    elif game_mode == "WAITING":
      show_text(320, 745, "Shoot the bubbles!", 1, 0.8, 0.2)
      show_text(320, 715, f"Points: {practice_points}", 1, 1, 1)

# Draw opponent character 
def draw_enemy(ex, ey, ez):
    if game_mode == "GAME_OVER": 
        return
        
    glPushMatrix()
    glTranslatef(ex, ey, ez)
    glColor3f(0.8, 0.2, 0.2) 
    glPushMatrix()
    glTranslatef(0, 0, -5)
    glScalef(8, 8, 18)
    glutSolidCube(1.0)
    glPopMatrix()
    glColor3f(0.9, 0.7, 0.6) 
    glPushMatrix()
    glTranslatef(0, 0, 8)
    gluSphere(gluNewQuadric(), 5.0, 15, 15)
    glPopMatrix()
    glPopMatrix()

# Draws green health bar
def draw_health_packs():
     if game_mode == "GAME_OVER": 
        return
        
     for pack in health_packs:
        glPushMatrix()
        glTranslatef(pack['x'], pack['y'], pack['z']+5)     
        glColor3f(0.0, 1.0, 0.0) 
        glLineWidth(5.0)
        glBegin(GL_LINES)
        glVertex3f(0, 0, -6)
        glVertex3f(0, 0, 6)
        glVertex3f(-6, 0, 0)
        glVertex3f(6, 0, 0)
        glEnd()
        glLineWidth(1.0)
        glPopMatrix()

# Renders practice bubbles in waiting mode
def draw_bubbles():
    if game_mode != "WAITING": 
        return
        
    for idx, bubble in enumerate(target_bubbles):
        glPushMatrix()
        glTranslatef(bubble['x'], bubble['y'], bubble['z'])
        
        color_choice = idx%3
        if color_choice == 0: 
            glColor3f(1.0, 0.3, 0.7)
        elif color_choice == 1: 
            glColor3f(0.3, 0.8, 1.0)
        else: 
            glColor3f(1.0, 0.8, 0.2)
            
        gluSphere(gluNewQuadric(), bubble['radius'], 16, 16)
        glPopMatrix()

# Renders bullet 
def draw_tracers():
    global bullet_tracers
    now = time.time()
    active_tracers = []
    
    glLineWidth(2.0)
    glBegin(GL_LINES)
    glColor3f(1.0, 1.0, 0.0) 
    
    for tracer in bullet_tracers:
         if now - tracer['time'] < 0.1:
            sx = tracer['start'][0]
            sy = tracer['start'][1]
            sz = tracer['start'][2]         
            ex = tracer['end'][0]
            ey = tracer['end'][1]
            ez = tracer['end'][2]
            
            glVertex3f(sx, sy, sz)
            glVertex3f(ex, ey, ez)
            active_tracers.append(tracer)
    glEnd()
    glLineWidth(1.0)
    
    bullet_tracers = active_tracers

# Renders center crosshair overlay
def draw_crosshair():
    if game_mode == "GAME_OVER": 
      return
        
    glColor3f(0, 1, 0)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, 1000, 0, 800)  
    
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    
    if is_zoomed:
        spread = 5
    else:
        spread = 15
    
    glBegin(GL_LINES)
    glVertex2f(500-spread, 400)
    glVertex2f(500+spread, 400)
    glVertex2f(500, 400-spread)
    glVertex2f(500, 400+spread)
    glEnd()
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

# Renders arena floor and walls
def draw_map():
    glPushMatrix()
    glColor3f(0.657, 0.5264, 0.9324)
    glTranslatef(0, 0, 0)
    glScalef(800, 800, 1)
    glutSolidCube(1.0)
    glPopMatrix() 
    
    for (bx, by, bz, sx, sy, sz, r, g, b) in MAP_and_objects:
      glPushMatrix()
      glColor3f(r, g, b)
      glTranslatef(bx, by, bz)
      glScalef(sx, sy, sz)
      glutSolidCube(1.0)
      glPopMatrix()


def showScreen():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()
    glViewport(0, 0, 1000, 800)    
    setup_camera()  
    draw_map()
    draw_health_packs()
    draw_bubbles()
    draw_tracers()
    
    for enemy_player_id, (ex, ey, ez) in opponent.items():
      draw_enemy(ex, ey, ez)

    if not is_dead: 
     draw_crosshair()
        
    draw_obj()
    glutSwapBuffers()



# Frame and broadcast timers
last_send_time = 0
last_frame_time = time.time()  

#frame upda
def idle():
    global last_send_time, last_frame_time, is_firing
    
    now = time.time()
    dt = now - last_frame_time
    last_frame_time = now

    if current_weapon == "Assault":
       key_held = (now - last_pressed_key[b'v'] < FIRE_TIMEOUT)
       is_firing = key_held or left_mouse_held

    if cheat_mode:
     apply_cheat_aim(dt)

    update_assault_fire()
    apply_movement(dt)
    apply_aiming(dt)
    apply_gravity(dt)
    update_reload(dt)
    manage_health_spawns()
    check_health_pickup()
    
    if now - last_send_time > 0.03:
         send_my_position()
         last_send_time = now
        
    glutPostRedisplay()


def main():
    wait_mode()
    
    net_thread = threading.Thread(target=network_listener, daemon=True)
    net_thread.start()

    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH) 
    glutInitWindowSize(1000, 800)
    glutInitWindowPosition(100, 100) 
    glutCreateWindow(b"FPS shooter") 
    glutDisplayFunc(showScreen) 
    glutKeyboardFunc(keyboardListener)
    glutMouseFunc(mouseListener)
    glutSpecialFunc(specialKeyListener)
    glutIdleFunc(idle) 
    glutMainLoop() 

if __name__ == "__main__":
    main()