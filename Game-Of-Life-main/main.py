import numpy as np
import pygame
import time

#vars
grid_w = 96
grid_h = 54
bg_colour = (10, 10, 10)
grid_colour = (40, 40, 40)
alive_colour = (255, 255, 255)
dying_colour = (190, 190, 190)


def main():
    pygame.init()
    screen = pygame.display.set_mode((1280, 720)) 
    pygame.display.set_caption("Game of Life")
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                return
            
        screen.fill(bg_colour)
        pygame.display.update()
        time.sleep(0.1)

if __name__ == "__main__":
    main()

board = np.zeros((grid_w, grid_h), dtype=int)
print(board)
