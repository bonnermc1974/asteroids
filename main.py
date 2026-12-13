"""Space Asteroids — run this file to play:  python main.py"""
import pygame

from game.app import App


def main():
    pygame.mixer.pre_init(22050, -16, 1, 512)
    pygame.init()
    try:
        App().run()
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
