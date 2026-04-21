# =============================================================================
#  interface3d.py  —  Interface 2D (menus/HUD) rendue par-dessus OpenGL
#  Utilise pygame.font pour afficher du texte sur le contexte OpenGL
# =============================================================================

import pygame
from OpenGL.GL import *
from config import global_config


class AppState:
    MENU       = "MENU"
    CONFIG     = "CONFIG"
    LOADING    = "LOADING"
    SIMULATION = "SIMULATION"
    PAUSED     = "PAUSED"


# --------------------------------------------------------------------------
#  Rendu de texte 2D par-dessus OpenGL
# --------------------------------------------------------------------------
def _render_text_2d(surface_2d: pygame.Surface, screen_w: int, screen_h: int):
    """Copie une surface pygame en texture OpenGL pour l'HUD."""
    tw = pygame.image.tostring(surface_2d, "RGBA", True)
    glWindowPos2d(0, 0)
    glDrawPixels(screen_w, screen_h, GL_RGBA, GL_UNSIGNED_BYTE, tw)


class Interface3D:
    def __init__(self, screen_w: int, screen_h: int):
        self.sw = screen_w
        self.sh = screen_h
        self.state = AppState.MENU
        self.should_exit = False
        self.should_start = False
        self._loading_timer = 0.0
        self._anim_timer = 0.0

        self.font_title  = pygame.font.SysFont("monospace", 52, bold=True)
        self.font_large  = pygame.font.SysFont("monospace", 28, bold=True)
        self.font_medium = pygame.font.SysFont("monospace", 20)
        self.font_small  = pygame.font.SysFont("monospace", 14)

        self._hud_surf = pygame.Surface((screen_w, screen_h), pygame.SRCALPHA)

    # ---- Événements --------------------------------------------------------
    def handle_event(self, event) -> str:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            my_flip = self.sh - my   # OpenGL a Y inversé → on flip pour les rects

            if self.state == AppState.MENU:
                if self._btn_rect("start").collidepoint(mx, my):
                    self.state = AppState.CONFIG
                if self._btn_rect("quit").collidepoint(mx, my):
                    self.should_exit = True

            elif self.state == AppState.CONFIG:
                if self._btn_rect("back").collidepoint(mx, my):
                    self.state = AppState.MENU
                if self._btn_rect("launch").collidepoint(mx, my):
                    self.should_start = True
                    self.state = AppState.LOADING
                    self._loading_timer = 0.0
                self._handle_config_click((mx, my))

            elif self.state == AppState.PAUSED:
                if self._btn_rect("resume").collidepoint(mx, my):
                    self.state = AppState.SIMULATION
                    return "resume"
                if self._btn_rect("to_menu").collidepoint(mx, my):
                    return "goto_menu"
        return None

    def _btn_rect(self, name):
        cx = self.sw // 2
        rects = {
            "start":   pygame.Rect(cx-120, self.sh//2+30,  240, 50),
            "quit":    pygame.Rect(cx-120, self.sh//2+100, 240, 50),
            "back":    pygame.Rect(30,     self.sh-70,     160, 50),
            "launch":  pygame.Rect(self.sw-270, self.sh-70, 240, 50),
            "resume":  pygame.Rect(cx-130, self.sh//2-20,  260, 50),
            "to_menu": pygame.Rect(cx-130, self.sh//2+50,  260, 50),
        }
        return rects.get(name, pygame.Rect(0,0,0,0))

    def _handle_config_click(self, pos):
        mx, my = pos
        y0 = 185; rh = 48
        for i, cfg in enumerate(global_config.vehicle_configs):
            row_y = y0 + i * rh + 8
            total = sum(c.count for c in global_config.vehicle_configs)
            minus_r = pygame.Rect(self.sw//2+60, row_y, 30, 30)
            plus_r  = pygame.Rect(self.sw//2+130, row_y, 30, 30)
            if minus_r.collidepoint(mx, my):
                cfg.count = max(0, cfg.count - 1)
            if plus_r.collidepoint(mx, my) and total < global_config.max_vehicles:
                cfg.count += 1

    # ---- Update ------------------------------------------------------------
    def update(self, dt: float) -> bool:
        self._anim_timer += dt
        if self.state == AppState.LOADING:
            self._loading_timer += dt
            if self._loading_timer > 2.0:
                self.state = AppState.SIMULATION
                return True
        return False

    # ---- Dessin HUD --------------------------------------------------------
    def draw_hud(self, screen_w, screen_h, vehicle_count, show_debug):
        """Dessine le HUD par-dessus le rendu 3D — identique au C++."""
        surf = pygame.Surface((screen_w, screen_h), pygame.SRCALPHA)

        # Fond semi-transparent pour le HUD (comme dans le C++)
        hud_bg = pygame.Surface((300, 175), pygame.SRCALPHA)
        hud_bg.fill((0, 0, 0, 140))
        surf.blit(hud_bg, (5, 5))

        # Ligne titre (jaune, grande)
        title = self.font_large.render("Traffic Core Simulator", True, (255, 220, 0))
        surf.blit(title, (12, 10))

        # Lignes info (blanc, taille moyenne) — exactement comme app.cpp C++
        lines = [
            (f"- [P]    : Settings",               (220, 220, 220)),
            (f"- [ESC]  : Main Menu",               (220, 220, 220)),
            (f"- [N]    : Show Nodes",              (220, 220, 220)),
            (f"- [WASD] : Move Camera",             (220, 220, 220)),
            (f"- Click Car : Force Move",           (220, 220, 220)),
            (f"- Vehicles: {vehicle_count}",        (100, 255, 100)),
            (f"- Speed: {global_config.simulation_speed:.1f}x  [← →]",
                                                    (100, 200, 255)),
        ]
        for i, (txt, col) in enumerate(lines):
            t = self.font_medium.render(txt, True, col)
            surf.blit(t, (12, 42 + i * 20))

        self._blit_to_opengl(surf, screen_w, screen_h)

    def draw_menu(self, screen_w, screen_h):
        """Dessine le menu principal 2D sur fond noir."""
        surf = pygame.Surface((screen_w, screen_h))
        surf.fill((10, 15, 40))

        # Grille animée
        import math
        off = (self._anim_timer * 20) % 40
        for x in range(-40, screen_w, 40):
            pygame.draw.line(surf, (20, 40, 70), (int(x+off), 0), (int(x+off), screen_h))
        for y in range(-40, screen_h, 40):
            pygame.draw.line(surf, (20, 40, 70), (0, int(y+off)), (screen_w, int(y+off)))

        cx = screen_w // 2

        # Titre avec halo
        for i in range(3, 0, -1):
            t = self.font_title.render("TRAFFIC CITY", True, (20, 80, 150))
            surf.blit(t, t.get_rect(center=(cx+i, screen_h//2 - 90+i)))
        t = self.font_title.render("TRAFFIC CITY", True, (255, 255, 255))
        surf.blit(t, t.get_rect(center=(cx, screen_h//2 - 90)))

        sub = self.font_medium.render("Simulation de Trafic Urbain  —  Python / PyOpenGL", True, (150, 150, 200))
        surf.blit(sub, sub.get_rect(center=(cx, screen_h//2 - 30)))

        # Petite voiture animée
        import math as m
        car_y = screen_h//2 - 10 + int(m.sin(self._anim_timer * 2) * 8)
        pygame.draw.rect(surf, (255, 200, 0), (cx-40, car_y, 80, 28))
        pygame.draw.rect(surf, (135, 206, 235), (cx-28, car_y-12, 56, 16))
        pygame.draw.circle(surf, (20,20,20), (cx-22, car_y+28), 8)
        pygame.draw.circle(surf, (20,20,20), (cx+22, car_y+28), 8)

        self._draw_btn(surf, self._btn_rect("start"), "DÉMARRER", (50, 100, 200))
        self._draw_btn(surf, self._btn_rect("quit"),  "QUITTER",  (140, 30, 30))

        foot = self.font_small.render("EL BOURMAKI • EL HAJIOUI • SADIKI • DANY  |  FST Tanger 2025-2026", True, (60,60,90))
        surf.blit(foot, foot.get_rect(center=(cx, screen_h-18)))

        self._blit_to_opengl(surf, screen_w, screen_h)

    def draw_config(self, screen_w, screen_h):
        surf = pygame.Surface((screen_w, screen_h))
        surf.fill((5, 10, 30))
        pygame.draw.rect(surf, (20, 30, 70), (screen_w//2-220, 90, 440, 390), border_radius=10)

        t = self.font_large.render("CONFIGURATION", True, (255,255,255))
        surf.blit(t, t.get_rect(center=(screen_w//2, 55)))

        # Max
        ml = self.font_medium.render(f"Max Limit :  {global_config.max_vehicles}", True, (180, 180, 255))
        surf.blit(ml, (screen_w//2-200, 120))
        total = sum(c.count for c in global_config.vehicle_configs)
        uc = (50,220,50) if total <= global_config.max_vehicles else (220,50,50)
        ut = self.font_medium.render(f"Utilisation : {total} / {global_config.max_vehicles}", True, uc)
        surf.blit(ut, ut.get_rect(center=(screen_w//2, 163)))

        vc_colors = {"Car":(100,150,255),"Bus":(255,200,50),"Truck":(180,100,50),
                     "Taxi":(255,230,0),"Police":(100,100,220),"Motorcycle":(130,130,130)}
        y0 = 185; rh = 48
        for i, cfg in enumerate(global_config.vehicle_configs):
            row_y = y0 + i * rh + 8
            col = vc_colors.get(cfg.type, (200,200,200))
            lbl = self.font_medium.render(f"{cfg.type} :", True, col)
            surf.blit(lbl, (screen_w//2-200, row_y))
            vt = self.font_medium.render(str(cfg.count), True, (255,255,255))
            surf.blit(vt, (screen_w//2+95, row_y))
            for bx, bt in [(screen_w//2+60, "-"), (screen_w//2+130, "+")]:
                br = pygame.Rect(bx, row_y, 30, 30)
                mx, my = pygame.mouse.get_pos()
                bc = (100,120,200) if br.collidepoint(mx,my) else (60,70,130)
                pygame.draw.rect(surf, bc, br, border_radius=4)
                bt_txt = self.font_medium.render(bt, True, (255,255,255))
                surf.blit(bt_txt, bt_txt.get_rect(center=br.center))

        self._draw_btn(surf, self._btn_rect("back"),   "< RETOUR",         (60,70,100))
        self._draw_btn(surf, self._btn_rect("launch"), "LANCER SIMULATION",(50,120,50))

        self._blit_to_opengl(surf, screen_w, screen_h)

    def draw_loading(self, screen_w, screen_h):
        surf = pygame.Surface((screen_w, screen_h))
        surf.fill((5, 10, 30))
        pct = min(self._loading_timer / 2.0, 1.0)
        cx = screen_w//2
        pygame.draw.rect(surf, (30,40,80), (cx-200, screen_h//2+30, 400, 20), border_radius=5)
        pygame.draw.rect(surf, (50,150,255), (cx-200, screen_h//2+30, int(400*pct), 20), border_radius=5)
        t = self.font_large.render("Chargement de la simulation 3D...", True, (200,200,255))
        surf.blit(t, t.get_rect(center=(cx, screen_h//2)))
        self._blit_to_opengl(surf, screen_w, screen_h)

    def draw_pause(self, screen_w, screen_h):
        surf = pygame.Surface((screen_w, screen_h), pygame.SRCALPHA)
        overlay = pygame.Surface((screen_w, screen_h), pygame.SRCALPHA)
        overlay.fill((0,0,0,160))
        surf.blit(overlay, (0,0))

        cx = screen_w//2
        panel = pygame.Rect(cx-190, screen_h//2-110, 380, 230)
        pygame.draw.rect(surf, (20,25,60,230), panel, border_radius=10)
        pygame.draw.rect(surf, (80,100,200), panel, 2, border_radius=10)

        t = self.font_large.render("PAUSE", True, (255,255,255))
        surf.blit(t, t.get_rect(center=(cx, screen_h//2-70)))

        # Speed display
        spd = self.font_medium.render(f"Vitesse: {global_config.simulation_speed:.1f}x  [ ← → pour ajuster ]", True, (180,180,255))
        surf.blit(spd, spd.get_rect(center=(cx, screen_h//2-20)))

        self._draw_btn(surf, self._btn_rect("resume"),  "REPRENDRE",    (30,100,40))
        self._draw_btn(surf, self._btn_rect("to_menu"), "MENU PRINCIPAL",(120,30,30))

        self._blit_to_opengl(surf, screen_w, screen_h)

    def _draw_btn(self, surf, rect, text, color):
        mx, my = pygame.mouse.get_pos()
        col = tuple(min(255, c+40) for c in color) if rect.collidepoint(mx,my) else color
        pygame.draw.rect(surf, col, rect, border_radius=6)
        pygame.draw.rect(surf, (200,200,200), rect, 1, border_radius=6)
        t = self.font_medium.render(text, True, (255,255,255))
        surf.blit(t, t.get_rect(center=rect.center))

    def _blit_to_opengl(self, surf, screen_w, screen_h):
        """Dessine une surface pygame par-dessus le rendu OpenGL."""
        glDisable(GL_DEPTH_TEST)
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

        # Flip vertical (OpenGL a Y=0 en bas, pygame en haut)
        flipped = pygame.transform.flip(surf, False, True)
        raw = pygame.image.tostring(flipped, "RGBA", False)
        glWindowPos2d(0, 0)
        glDrawPixels(screen_w, screen_h, GL_RGBA, GL_UNSIGNED_BYTE, raw)

        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)
