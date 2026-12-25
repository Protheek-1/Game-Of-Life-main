import numpy as np
import pygame
import time
import os
#vars
grid_w = 64
grid_h = 36
bg_colour = (10, 10, 10)
grid_colour = (60, 60, 60)
alive_colour = (255, 255, 255)
dying_colour = alive_colour - np.array([55, 55, 55]) 
cell_size = 1280/grid_w

def update_board(board):
    alive_grid = (board == 1).astype(int) 
    neighbours = (np.roll(alive_grid, 1, axis=0) # rolls inwards from all directions and adds to fin total #no neighbours
                + np.roll(alive_grid, -1, axis=0)
                + np.roll(alive_grid, 1, axis=1) 
                + np.roll(alive_grid, -1, axis=1)
                + np.roll(np.roll(alive_grid, 1, axis=0), 1, axis=1) + np.roll(np.roll(alive_grid, -1, axis=0), 1, axis=1)
                + np.roll(np.roll(alive_grid, 1, axis=0), -1, axis=1) + np.roll(np.roll(alive_grid, -1, axis=0), -1, axis=1)
                )
    birth = (neighbours == 3) & (alive_grid == 0) # actual rules of conways gol
    survive = (alive_grid == 1) & ((neighbours == 2) | (neighbours == 3))
    alive = birth | survive
    dying = (alive_grid == 1) & ((neighbours < 2) | (neighbours > 3))

    next_board = np.zeros_like(board) # adding all values to next frame   
    next_board[alive] = 1
    next_board[dying] = 2

    return next_board

def main():
    pygame.init() # setup pygame
    screen = pygame.display.set_mode((1280, 720)) 
    pygame.display.set_caption("Game of Life")
    running = True
    clock = pygame.time.Clock()
    erase_icon = pygame.transform.invert(pygame.transform.scale_by(pygame.image.load("eraser.png").convert_alpha(), 0.05))
    if os.path.exists("title.npy"):
        board = np.roll(np.load("title.npy"), -1, axis=1)
    else:
        board = np.zeros((grid_w, grid_h), dtype=int)

    paused = True

    while running:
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
                elif event.key == pygame.K_n  or event.key == pygame.K_RIGHT and paused:
                    board = update_board(board)
                elif event.key == pygame.K_s:
                    board = np.random.choice([0, 1], size=(grid_w, grid_h), p=[0.8, 0.2])
                elif event.key == pygame.K_p:
                    np.save("board.npy", board)
                
            

        left_click, _, right_click = pygame.mouse.get_pressed()
        is_erasing = right_click and not left_click
        pygame.mouse.set_visible( not is_erasing)

        screen.fill(bg_colour) # setup grid
        for i in range(grid_w):
            pygame.draw.line(screen, grid_colour, (i * cell_size, 0), (i * cell_size, 720))
        for i in range(grid_h):
            pygame.draw.line(screen, grid_colour, (0, i * cell_size), (1280, i * cell_size))

        if pygame.mouse.get_pressed()[0]: # mouse click detection and where it happens
            mx, my = pygame.mouse.get_pos()
            gx = int(mx // cell_size)
            gy = int(my // cell_size)
            if 0 <= gx < grid_w and 0 <= gy < grid_h:
                if board[gx, gy] != 1: 
                    board[gx, gy] = 1
        elif pygame.mouse.get_pressed()[2]:  # same for erasing  
            mx, my = pygame.mouse.get_pos()
            gx = int(mx // cell_size)
            gy = int(my // cell_size)
            if 0 <= gx < grid_w and 0 <= gy < grid_h:
                if board[gx, gy] == 1:
                    board[gx, gy] = 0
            pygame.mouse.set_visible(False)

        for gx, gy in np.argwhere(board == 1): # search for alive cells and draw them
            pygame.draw.rect(screen, alive_colour, (gx * cell_size + 1, gy * cell_size + 1, cell_size - 1, cell_size - 1))
        for gx, gy in np.argwhere(board == 2): # searches for dying cells and draws them
            pygame.draw.rect(screen, dying_colour, (gx * cell_size + 1, gy * cell_size + 1, cell_size - 1, cell_size - 1))

        if is_erasing: # icon draws
            mx, my = pygame.mouse.get_pos()
            screen.blit(erase_icon, (mx-12, my-16))

        if not paused:
            board = update_board(board) # updates the board after every frame  
            clock.tick(10)
        if paused:
            clock.tick(120) # 120 fps so smooth whilst drawing  
            pygame.draw.rect(screen, (dying_colour), (20, 20, 5, 18))
            pygame.draw.rect(screen, (dying_colour), (30, 20, 5, 18))
        else:
            pygame.draw.polygon(screen, (dying_colour), [(20, 20), (20, 38), (36, 29)])

        pygame.display.update()
        
if __name__ == "__main__":
    main()
