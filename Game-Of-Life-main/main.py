import numpy as np
import pygame
import time # not needed but maybe at some point
import os
import tkinter as tk
from tkinter import filedialog
import sys

#vars
view_w = 64
view_h = 36
grid_w = view_w * 3
grid_h = view_h * 3
bg_color = (10, 10, 10)
grid_color = (60, 60, 60)
alive_color = (255, 255, 255)
dying_color = alive_color - np.array([55, 55, 55]) 
cell_size = 1280/view_w

def resource_path(relative_path): # for exe
    base_path = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)

def update_board(board, wrap=True):
    alive_grid = (board == 1).astype(int) 
    if wrap:
        neighbours = (np.roll(alive_grid, 1, axis=0) # rolls inwards from all directions and adds to fin total #no neighbours
                    + np.roll(alive_grid, -1, axis=0)
                    + np.roll(alive_grid, 1, axis=1) 
                    + np.roll(alive_grid, -1, axis=1)
                    + np.roll(np.roll(alive_grid, 1, axis=0), 1, axis=1) + np.roll(np.roll(alive_grid, -1, axis=0), 1, axis=1)
                    + np.roll(np.roll(alive_grid, 1, axis=0), -1, axis=1) + np.roll(np.roll(alive_grid, -1, axis=0), -1, axis=1)
                    )
    else:
        p = np.pad(alive_grid, 1) # stop the wrap around hard border
        neighbours = (
            p[:-2, :-2] + p[:-2, 1:-1] + p[:-2, 2:] + p[1:-1, :-2] + p[1:-1, 2:] + p[2:, :-2] + p[2:, 1:-1] + p[2:, 2:]
        )

    birth = (neighbours == 3) & (alive_grid == 0) # actual rules of conways gol
    survive = (alive_grid == 1) & ((neighbours == 2) | (neighbours == 3))
    alive = birth | survive
    dying = (alive_grid == 1) & ((neighbours < 2) | (neighbours > 3))

    next_board = np.zeros_like(board) # adding all values to next frame   
    next_board[alive] = 1
    next_board[dying] = 2

    return next_board

def clamp_cam(cam_x, cam_y, zoom): # stops u zooming out of playable area
    min_zoom = 1280/(grid_w * cell_size)
    zoom = max(min_zoom, min(4.0, zoom))
    current_cell_size = cell_size * zoom
    board_pixel_width = grid_w * current_cell_size
    board_pixel_height = grid_h * current_cell_size
    cam_x = min(0, max(1280 - board_pixel_width, cam_x))
    cam_y = min(0, max(720 - board_pixel_height, cam_y))
    return cam_x, cam_y, zoom

def load_stamp(filename): # loads stamp npy from file
    if not os.path.exists(filename):
        return np.ones((1,1), dtype=int)
    raw = np.load(filename)
    coords = np.argwhere(raw == 1)
    if len(coords) == 0:
        return np.ones((1,1), dtype=int)
    min_x, min_y = coords.min(axis=0)
    max_x, max_y = coords.max(axis=0)
    return (raw[min_x : max_x + 1, min_y : max_y + 1] == 1).astype(int)

def open_file_dialog(): # opens window to load boards
    os.makedirs("boards", exist_ok=True)
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    file_path = filedialog.askopenfilename(
        initialdir="boards",
        title = "Load Game Of Life Board",
        filetypes=[("Numpy Board Files", "*.npy")],
    )
    root.destroy()
    return file_path

def save_file_dialog(): # opens window to save boards
    os.makedirs("boards", exist_ok=True)
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    file_path = filedialog.asksaveasfilename(
        initialdir="boards",
        title = "Save Game Of Life Board",
        filetypes=[("Numpy Board Files", "*.npy")],
        defaultextension=".npy",
    )
    root.destroy()
    return file_path

def get_next_save_path(folder="boards", prefix="board_"): # autoname next board so no overwriting
    os.makedirs(folder, exist_ok=True)
    index =1
    while os.path.exists(os.path.join(folder, f"{prefix}{index}.npy")):
        index+=1
    return os.path.join(folder, f"{prefix}{index}.npy") 

def main():
    pygame.init() # setup pygame and some vars
    screen = pygame.display.set_mode((1280, 720)) 
    pygame.display.set_caption("Game of Life")
    running = True
    clock = pygame.time.Clock()
    menu_hitbox = pygame.Rect(1236, 15, 32, 25)
    menu_bg_surf = pygame.Surface((1280, 720), pygame.SRCALPHA)
    erase_icon = pygame.transform.invert(pygame.transform.scale_by(pygame.image.load(resource_path("eraser.png")).convert_alpha(), 0.05))
    board = np.zeros((grid_w, grid_h), dtype=int)
    title_font = pygame.font.Font(resource_path("Pixel.ttf"), 84)
    desc_font = pygame.font.Font(resource_path("Pixel.ttf"), 24)
    hud_font = pygame.font.Font(resource_path("Pixel.ttf"), 24)

    history = []

    controls = [
        ("SPACE", "Play / Pause"),
        ("R", "Reset Board"),
        ("L/R Arrow", "Step Back / Fwd"),
        ("U-Arrow", "Speed Up"),
        ("D-Arrow", "Slow Down"),
        ("S", "Random Board"),
        ("P", "Quick Save Board"),
        ("Mouse Wheel", "Zoom In / Out"),
        ("L-Click", "Draw Cells"),
        ("R-Click", "Erase Cells"),
        ("M-Drag", "Pan Camera"),
        ("T", "Title Screen"),
        ("1-5", "Select Stamp"),
        ("A and D", "Rotate Stamp")
    ]

    templates_list = [
        ("1", "Glider Gun"),
        ("2", "Pulsar"),
        ("3", "Smiley"),
        ("4", "Title"),
        ("5", "Space Filler"),
    ]

    themes = [
        ("Classic", (10,10,10), (255,255,255), (190,190,190), (60,60,60)),
        ("Matrix", (5,14,8), (80,255,120), (30,150,65), (20, 45, 28)),
        ("Cyber", (12,10,24), (130, 90, 220), (120, 70, 155), (38, 32, 68)),
        ("Mocha", (234, 226, 214), (77, 53, 40), (145, 108, 78), (218, 206, 190)),
    ]
    theme_index = 0
    _, bg_color, alive_color, dying_color, grid_color = themes[theme_index]
    color_palette = np.array([bg_color, alive_color, dying_color], dtype=np.uint8)
    SPEED_LEVELS = [0.25, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0]
    speed_index = 2
    load_btn_rect = pygame.Rect(775, 170, 380, 46)
    save_btn_rect = pygame.Rect(775, 250, 380, 46)
    wrap_btn_rect = pygame.Rect(780, 350, 180, 46)
    color_btn_rect = pygame.Rect(1024, 350, 180, 46)

    stamps = { pygame.K_1: load_stamp(resource_path("boards/glider_gun.npy")), pygame.K_2: load_stamp(resource_path("boards/pulsar.npy")), pygame.K_3: load_stamp(resource_path("boards/smile.npy")), pygame.K_4: load_stamp(resource_path("boards/title.npy")), pygame.K_5: load_stamp(resource_path("boards/space_filler.npy"))}
    active_stamp = None

    if os.path.exists(resource_path("boards/title.npy")): # title screen
        title_data = np.roll(np.load(resource_path("boards/title.npy")), -1, axis=1)
        board[view_w : view_w * 2, view_h : view_h * 2] = title_data

    paused = True # more vars
    zoom = 1.0
    cam_x = -view_w * cell_size
    cam_y = -view_h * cell_size
    sim_timer = 0
    sim_delay = 12
    menu_open = False
    just_stamped = False
    wrap_borders = True
    generation = 0
    toast_text = ""
    toast_timer = 0

    while running: # main game loop
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                return
            if event.type == pygame.KEYDOWN: # pauses simulation  
                if event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_r: 
                    board.fill(0)
                    paused = True
                    cam_x = -view_w * cell_size
                    cam_y = -view_h * cell_size
                    zoom = 1.0
                    zoom_factor = 1.0
                    speed_index = 2
                    sim_delay = 12
                    sim_timer = 0
                    menu_open = False
                    generation = 0

                elif event.key == pygame.K_t: # return to title
                    board.fill(0)
                    if os.path.exists(resource_path("boards/title.npy")):
                            title_data = np.roll(np.load(resource_path("boards/title.npy")), -1, axis=1)
                            board[view_w : view_w * 2, view_h : view_h * 2] = title_data
                    paused = True
                    cam_x = -view_w * cell_size
                    cam_y = -view_h * cell_size
                    zoom = 1.0
                    zoom_factor = 1.0
                    speed_index = 2
                    sim_delay = 12
                    sim_timer = 0
                    menu_open = False
                    generation = 0

                elif (event.key == pygame.K_n  or event.key == pygame.K_RIGHT) and paused and not menu_open:
                    history.append(board.copy())
                    if len(history) > 100:
                        history.pop(0)
                    board = update_board(board, wrap_borders) # next frame
                    generation += 1

                elif event.key == pygame.K_s and not menu_open: # random
                    board = np.random.choice([0, 1], size=(grid_w, grid_h), p=[0.8, 0.2])
                    generation = 0

                elif event.key == pygame.K_p: # quick save
                    save_path = get_next_save_path()
                    np.save(save_path, board)
                    toast_text = f"Saved {os.path.basename(save_path)}"
                    toast_timer = 240
                
                elif event.key == pygame.K_DOWN: # speed down
                    speed_index = max(0, speed_index - 1)
                    sim_delay = max(1, round(12 / SPEED_LEVELS[speed_index]))
                    sim_timer = 0
                
                elif event.key == pygame.K_UP: # speed up
                    speed_index = min(len(SPEED_LEVELS) - 1, speed_index + 1)
                    sim_delay = max(1, round(12 / SPEED_LEVELS[speed_index]))
                    sim_timer = 0

                if event.key in stamps:
                    active_stamp = stamps[event.key].copy()
                
                elif event.key == pygame.K_ESCAPE: # general close
                    active_stamp = None
                    menu_open = False

                elif event.key == pygame.K_LEFT and paused and not menu_open and history:
                    board = history.pop()
                    generation = max(0, generation - 1)
                
                elif active_stamp is not None: # to manuipulate the stamp movements and thingy
                    if event.key == pygame.K_a:
                        active_stamp = np.rot90(active_stamp, 1)
                    elif event.key == pygame.K_d:
                        active_stamp = np.rot90(active_stamp, -1)
                    elif event.key == pygame.K_f:
                        active_stamp = np.fliplr(active_stamp)

            if event.type == pygame.MOUSEWHEEL and not menu_open:
                mx, my = pygame.mouse.get_pos() # zooooooom
                old_cell_size = cell_size * zoom 
                world_x = (mx - cam_x) / old_cell_size
                world_y = (my - cam_y) / old_cell_size
                zoom_factor = 1.15 if event.y > 0 else (1/1.15)
                zoom = max(1/3, min(4.0, zoom * zoom_factor))
                new_cell_size = cell_size * zoom
                cam_x = mx - world_x * new_cell_size
                cam_y = my - world_y * new_cell_size

            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1 and menu_hitbox.collidepoint(event.pos):
                    menu_open = not menu_open

                elif event.button == 1 and active_stamp is not None:
                    w, h = active_stamp.shape
                    gx = int((event.pos[0] - cam_x) // current_cell_size) - w //2 # acually stamping
                    gy = int((event.pos[1] - cam_y) // current_cell_size) - h //2
                    if wrap_borders:
                        for sx, sy in np.argwhere(active_stamp == 1):
                            board[(gx+sx) % grid_w, (gy+sy) % grid_h] = 1
                    else:
                        x0, y0 = max(0, gx), max(0, gy)
                        x1, y1 = min(grid_w, gx + w), min(grid_h, gy + h)
                        if x0 < x1 and y0 < y1:
                            sub_stamp = active_stamp[x0-gx:x1-gx, y0-gy:y1-gy]
                            board[x0:x1, y0:y1][sub_stamp == 1] = 1
                    active_stamp = None
                    just_stamped = True

                elif menu_open and load_btn_rect.collidepoint(event.pos): # menu collisions
                    path = open_file_dialog()
                    if path:
                        loaded = np.load(path)
                        if loaded.shape == board.shape:
                            board = loaded
                            menu_open = False
                    paused = True
                    active_stamp = None
                    generation = 0
                    
                elif menu_open and save_btn_rect.collidepoint(event.pos):
                    path = save_file_dialog()
                    if path:
                        np.save(path, board)
                        menu_open = False
                        toast_text = f"Saved {os.path.basename(path)}"
                        toast_timer = 240
                    paused = True
                    active_stamp = None

                elif menu_open and wrap_btn_rect.collidepoint(event.pos):
                    wrap_borders = not wrap_borders

                elif menu_open and color_btn_rect.collidepoint(event.pos):
                    theme_index = (theme_index + 1) % len(themes)
                    _, bg_color, alive_color, dying_color, grid_color = themes[theme_index]
                    color_palette = np.array([bg_color, alive_color, dying_color], dtype=np.uint8)
                    

        left_click, middle_click, right_click = pygame.mouse.get_pressed() # cam and click controls
        if not left_click:
            just_stamped = False
        dx, dy = pygame.mouse.get_rel()
       
        if middle_click and not menu_open :
            cam_x += dx
            cam_y += dy
        cam_x, cam_y, zoom = clamp_cam(cam_x, cam_y, zoom)
        current_cell_size = cell_size * zoom
        is_erasing = right_click and not left_click
       
        if not menu_open:
            pygame.mouse.set_visible( not is_erasing)

        screen.fill(bg_color) # setup grid#
        
        start_gx = max(0, int(-cam_x // current_cell_size)) # code that draws and aligns grid and cell rects
        start_gy = max(0, int(-cam_y // current_cell_size))
        
        end_gx = min(grid_w, int((-cam_x + 1280) // current_cell_size) + 2)
        end_gy = min(grid_h, int((-cam_y + 720) // current_cell_size) + 2)

        left_px = round(start_gx * current_cell_size + cam_x) # helps lines stay alligned to cells
        top_px = round(start_gy * current_cell_size + cam_y)
        right_px = round(end_gx * current_cell_size + cam_x)
        bottom_px = round(end_gy * current_cell_size + cam_y)

        visible_board = board[start_gx:end_gx, start_gy:end_gy]
        rgb_grid = color_palette[visible_board]
        board_surf = pygame.surfarray.make_surface(rgb_grid)

        scaled_surf = pygame.transform.scale(board_surf, (right_px - left_px, bottom_px - top_px))
        screen.blit(scaled_surf, (left_px, top_px))

        if current_cell_size >= 6:
            scaled_w = right_px - left_px
            scaled_h = bottom_px - top_px
            vis_w, vis_h = visible_board.shape

            for gx in range(start_gx, end_gx + 1):
                x = left_px + round((gx-start_gx) * (scaled_w / vis_w))
                pygame.draw.line(screen, grid_color, (x, 0), (x, 720))
            for gy in range(start_gy, end_gy + 1):
                y = top_px + round((gy-start_gy) * (scaled_h / vis_h))
                pygame.draw.line(screen, grid_color, (0, y), (1280, y))

        if (left_click or right_click) and not menu_open and not menu_hitbox.collidepoint(pygame.mouse.get_pos()) and active_stamp is None and not just_stamped: # mouse click detection and where it happens
            mx, my = pygame.mouse.get_pos() # pos
            gx = int((mx - cam_x) // current_cell_size)
            gy = int((my - cam_y) // current_cell_size)
            if 0 <= gx < grid_w and 0 <= gy < grid_h:
                if left_click and board[gx, gy] != 1: 
                    board[gx, gy] = 1
                elif right_click and board[gx, gy] != 0:
                    board[gx, gy] = 0

        if is_erasing and not menu_open: # icon draws
            mx, my = pygame.mouse.get_pos()
            screen.blit(erase_icon, (mx-12, my-16))

        if not paused: # main next gen loop
            sim_timer += 1
            if sim_timer >= sim_delay:
                history.append(board.copy())
                if len(history) > 100:
                    history.pop(0)
                board = update_board(board, wrap_borders)
                generation += 1
                sim_timer = 0
            pygame.draw.polygon(screen, (dying_color), [(20, 20), (20, 38), (36, 29)])
        else:  
            pygame.draw.rect(screen, (dying_color), (20, 20, 5, 18)) # pause and unpaused symbols
            pygame.draw.rect(screen, (dying_color), (30, 20, 5, 18))

        #hud
        speed_text = hud_font.render(f"{SPEED_LEVELS[speed_index]:.2g}x", False, dying_color) # text for current speed
        screen.blit(speed_text, (16, 50))

        alive_count = int(np.count_nonzero(board == 1))
        stats_text = hud_font.render(f"Gen: {generation} \nCells: {alive_count}", False, dying_color) # text for stats
        screen.blit(stats_text, (12, 80))

        if toast_timer > 0: # popup message for quick save
            toast_timer -= 1
            toast_surf = hud_font.render(toast_text, False, alive_color)
            screen.blit(toast_surf, (12, 144))

        if not wrap_borders: #only when no wrapping
            pygame.draw.rect(screen, grid_color, (cam_x, cam_y, grid_w * current_cell_size, grid_h * current_cell_size), 5)

        bar = pygame.Rect(1240, 19, 24, 5)
        pygame.draw.rect(screen, (dying_color if not menu_hitbox.collidepoint(pygame.mouse.get_pos()) else alive_color), bar) # menu
        pygame.draw.rect(screen, (dying_color if not menu_hitbox.collidepoint(pygame.mouse.get_pos()) else (alive_color)), bar.move(0, 12))


        if menu_open: # making everything in menu
            paused = True
            is_light = (theme_index == 3)
            overlay_rgba = (244, 236, 224, 235) if is_light else (20, 20, 20, 240) # so that it changes with lightmode mocha theme
            menu_accent = (62, 39, 25) if is_light else (255, 255, 255)
            pygame.draw.rect(menu_bg_surf, overlay_rgba, (0,0,1280,720))
            screen.blit(menu_bg_surf, (0,0))
            pygame.draw.rect(screen, (dying_color if not menu_hitbox.collidepoint(pygame.mouse.get_pos()) else (alive_color)), bar)
            pygame.draw.rect(screen, (dying_color if not menu_hitbox.collidepoint(pygame.mouse.get_pos()) else (alive_color)), bar.move(0, 12))
            title_surf = title_font.render("MENU", True, menu_accent)
            screen.blit(title_surf, (640 - title_surf.get_width() // 2, 45))
            pygame.draw.line(screen, menu_accent, (640, 160), (640, 670), 1)
            start_y = 160
            row_spacing = 38
            
            for index, (key_label, action_label) in enumerate(controls): # for controls rendering
                y = start_y + index * row_spacing
                key_surf = desc_font.render(key_label, False, alive_color)
                action_surf = desc_font.render(action_label, False, dying_color)
                screen.blit(key_surf, (580 - key_surf.get_width(), y))
                screen.blit(action_surf, (100, y))

            load_hovered = load_btn_rect.collidepoint(pygame.mouse.get_pos()) # buttons on right
            save_hovered = save_btn_rect.collidepoint(pygame.mouse.get_pos())
            wrap_hovered = wrap_btn_rect.collidepoint(pygame.mouse.get_pos())
            color_hovered = color_btn_rect.collidepoint(pygame.mouse.get_pos())
            
            load_btn_color = menu_accent if load_hovered else (dying_color)
            save_btn_color = menu_accent if save_hovered else dying_color
            wrap_btn_color = menu_accent if wrap_hovered else dying_color
            color_btn_color = menu_accent if color_hovered else dying_color

            pygame.draw.rect(screen, load_btn_color, load_btn_rect, width =1)
            pygame.draw.rect(screen, save_btn_color, save_btn_rect, width =1)
           
            load_surf = desc_font.render("Load Board", False, load_btn_color)
            save_surf = desc_font.render("Save Board", False, save_btn_color)
            wrap_surf = desc_font.render(f"Wrap: {'On' if wrap_borders else 'Off'}", False, wrap_btn_color)
            color_surf = desc_font.render(themes[theme_index][0], False, color_btn_color)
            template_header = desc_font.render("Templates", False, alive_color)
            
            screen.blit(color_surf, color_surf.get_rect(center=color_btn_rect.topleft).move(70, 20))
            screen.blit(load_surf, load_surf.get_rect(center=load_btn_rect.center).move(0, 5))
            screen.blit(save_surf, save_surf.get_rect(center=save_btn_rect.center).move(0, 5))
            screen.blit(wrap_surf, wrap_surf.get_rect(center=wrap_btn_rect.topleft).move(70, 20))
            screen.blit(template_header, (770, 430))

            for index, (key_label, name_label) in enumerate(templates_list): # for template keys
                y = 480 + index * 34
                key_surf = desc_font.render(key_label, False, alive_color)
                name_surf = desc_font.render(name_label, False, dying_color)
                screen.blit(key_surf, (795 - key_surf.get_width(), y))
                screen.blit(name_surf, (825, y))

        if active_stamp is not None and not menu_open: # stamp hover overlay
            mx, my = pygame.mouse.get_pos()
            w, h = active_stamp.shape
            gx = int((mx - cam_x) // current_cell_size) - w //2
            gy = int((my - cam_y) // current_cell_size) - h //2

            for sx, sy in np.argwhere(active_stamp == 1): # wrap around
                tx, ty = gx + sx, gy + sy
                if wrap_borders:
                    tx %= grid_w
                    ty%= grid_h
                elif not (0 <= tx < grid_w and 0 <= ty < grid_h):
                    continue

                px = round(tx * current_cell_size + cam_x)
                py = round((ty ) * current_cell_size + cam_y)
                pw = round((tx+1) * current_cell_size + cam_x) - px
                ph = round((ty+1) * current_cell_size + cam_y) - py
                pygame.draw.rect(screen, (130, 130, 200), ( px + 1, py + 1, pw - 1, ph - 1))


        clock.tick(120) # 120 fps so smooth whilst drawing
        pygame.display.update()
        
if __name__ == "__main__":
    main()
