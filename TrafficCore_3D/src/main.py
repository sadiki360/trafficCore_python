# =============================================================================
#  main.py  —  TRAFFIC CORE 3D — Python / PyOpenGL + Pygame
#
#  Installation :
#      pip install pygame PyOpenGL PyOpenGL_accelerate
#
#  Lancement :
#      python main.py
# =============================================================================

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *

from config import global_config
from renderer3d import Camera3D, begin_3d, end_3d
from simulation3d import Simulation3D
from interface3d import Interface3D, AppState


class App:
    def __init__(self):
        pygame.init()
        pygame.font.init()

        self.sw = global_config.SCREEN_WIDTH
        self.sh = global_config.SCREEN_HEIGHT

        # Créer fenêtre OpenGL
        self.screen = pygame.display.set_mode(
            (self.sw, self.sh),
            DOUBLEBUF | OPENGL
        )
        pygame.display.set_caption("Traffic Core Simulator — 3D Python/OpenGL")
        self.clock = pygame.time.Clock()

        # Setup OpenGL de base
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glClearColor(0.72, 0.87, 0.95, 1.0)  # Ciel bleu clair (comme Raylib)

        # Caméra 3D (identique à C++)
        self.camera = Camera3D()

        # Modules
        self.simulation = Simulation3D()
        self.interface  = Interface3D(self.sw, self.sh)

        self.simulation.init()
        self.show_debug = False
        self.game_started = False
        self._mouse_clicked = False

    # -------------------------------------------------------------------------
    def run(self):
        while True:
            dt = self.clock.tick(60) / 1000.0
            dt_sim = dt * global_config.simulation_speed

            self._handle_events(dt)
            if self.interface.should_exit:
                break

            # On dessine EN PREMIER pour charger les matrices OpenGL
            # Puis update utilise ces matrices pour le ray casting
            self._draw()
            self._update(dt_sim)

        pygame.quit()
        sys.exit()

    # -------------------------------------------------------------------------
    def _handle_events(self, dt):
        self._mouse_clicked = False

        for event in pygame.event.get():
            if event.type == QUIT:
                self.interface.should_exit = True

            if event.type == KEYDOWN:
                if self.game_started:
                    if event.key == K_p:
                        if self.interface.state == AppState.SIMULATION:
                            self.interface.state = AppState.PAUSED
                        elif self.interface.state == AppState.PAUSED:
                            self.interface.state = AppState.SIMULATION

                    if event.key == K_ESCAPE:
                        self._goto_menu()

                    if event.key == K_n:
                        self.show_debug = not self.show_debug

                    # Ajuster vitesse — disponible en simulation ET pause
                    if event.key == K_RIGHT:
                        global_config.simulation_speed = min(3.0, round(global_config.simulation_speed + 0.25, 2))
                    if event.key == K_LEFT:
                        global_config.simulation_speed = max(0.25, round(global_config.simulation_speed - 0.25, 2))

            # Zoom molette souris
            if event.type == MOUSEWHEEL:
                zoom = event.y * 5.0
                self.camera.pos_y  = max(20, self.camera.pos_y  - zoom)
                self.camera.pos_x  = self.camera.pos_x  * (1 - zoom * 0.005)
                self.camera.pos_z  = self.camera.pos_z  * (1 - zoom * 0.005)

            if event.type == MOUSEBUTTONDOWN and event.button == 1:
                if self.interface.state == AppState.SIMULATION:
                    self._mouse_clicked = True

            result = self.interface.handle_event(event)
            if result == "goto_menu":
                self._goto_menu()

    def _goto_menu(self):
        self.interface.state = AppState.MENU
        self.interface.should_start = False
        self.game_started = False
        self.simulation.clear()

    # -------------------------------------------------------------------------
    def _update(self, dt):
        # Transition LOADING → SIMULATION
        if self.interface.update(dt / global_config.simulation_speed if global_config.simulation_speed > 0 else dt):
            self.simulation.apply_configuration()
            self.game_started = True

        if self.game_started and self.interface.state == AppState.SIMULATION:
            # Déplacements caméra WASD
            keys = pygame.key.get_pressed()
            spd = 60.0 * (dt / global_config.simulation_speed if global_config.simulation_speed > 0 else dt)
            if keys[K_a]: self.camera.move(-spd, 0)
            if keys[K_d]: self.camera.move( spd, 0)
            if keys[K_w]: self.camera.move(0, -spd)
            if keys[K_s]: self.camera.move(0,  spd)

            # Zoom molette
            # (géré dans handle_events si besoin)

            self.simulation.update(
                dt,
                mouse_pos=pygame.mouse.get_pos(),
                mouse_clicked=self._mouse_clicked,
                screen_w=self.sw,
                screen_h=self.sh,
                cam=self.camera
            )
            self._mouse_clicked = False  # reset après traitement

    # -------------------------------------------------------------------------
    def _draw(self):
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        if self.game_started and self.interface.state in (AppState.SIMULATION, AppState.PAUSED):
            # ---- Rendu 3D ----
            begin_3d(self.camera, self.sw, self.sh)
            self.simulation.draw_3d(self.show_debug)
            # Les matrices OpenGL sont maintenant chargées → le ray cast peut fonctionner
            end_3d()

            # ---- HUD 2D (par-dessus) ----
            self.interface.draw_hud(self.sw, self.sh,
                                     self.simulation.get_vehicle_count(),
                                     self.show_debug)
            if self.interface.state == AppState.PAUSED:
                self.interface.draw_pause(self.sw, self.sh)

        elif self.interface.state == AppState.MENU:
            self.interface.draw_menu(self.sw, self.sh)

        elif self.interface.state == AppState.CONFIG:
            self.interface.draw_config(self.sw, self.sh)

        elif self.interface.state == AppState.LOADING:
            self.interface.draw_loading(self.sw, self.sh)

        pygame.display.flip()


# --------------------------------------------------------------------------
if __name__ == "__main__":
    app = App()
    app.run()
