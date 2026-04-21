# =============================================================================
#  simulation3d.py  —  Moteur de simulation 3D
# =============================================================================

import math
from OpenGL.GL import *
from roadgraph import RoadGraph
from vehicle import Vehicle
from traffic_manager3d import TrafficManager3D
from spawner3d import VehicleSpawner3D
from basicmap3d import draw_basic_map_3d, initialize_road_network
from renderer3d import draw_sphere
from config import global_config
from roadgraph import NodeType
from typing import List


# =============================================================================
#  Ray Casting 3D — équivalent de GetMouseRay + GetRayCollisionBox en Raylib
# =============================================================================

def _world_to_screen(vx: float, vy: float, vz: float,
                      cam, screen_w: int, screen_h: int) -> tuple:
    """
    Projette un point 3D en coordonnées écran 2D.
    Méthode manuelle — fiable sans dépendre des matrices OpenGL.
    """
    # Vecteur forward (cam → target)
    fx = cam.target_x - cam.pos_x
    fy = cam.target_y - cam.pos_y
    fz = cam.target_z - cam.pos_z
    dist = math.sqrt(fx*fx + fy*fy + fz*fz)
    if dist == 0: return None
    fx /= dist; fy /= dist; fz /= dist

    # right = cross(forward, world_up)
    rx = fy*0 - fz*1; ry = fz*0 - fx*0; rz = fx*1 - fy*0
    rm = math.sqrt(rx*rx + ry*ry + rz*rz)
    if rm == 0: return None
    rx /= rm; ry /= rm; rz /= rm

    # up = cross(right, forward)
    ux = ry*fz - rz*fy
    uy = rz*fx - rx*fz
    uz = rx*fy - ry*fx

    # Vecteur objet par rapport à la caméra
    ox = vx - cam.pos_x
    oy = vy - cam.pos_y
    oz = vz - cam.pos_z

    # Profondeur le long de l'axe forward
    depth = ox*fx + oy*fy + oz*fz
    if depth <= 0.1:
        return None  # derrière la caméra

    cx = ox*rx + oy*ry + oz*rz
    cy = ox*ux + oy*uy + oz*uz

    aspect = screen_w / screen_h
    t = math.tan(math.radians(cam.fovy / 2))

    sx = int((cx / (depth * t * aspect)) * (screen_w / 2) + screen_w / 2)
    sy = int(-(cy / (depth * t)) * (screen_h / 2) + screen_h / 2)

    return (sx, sy, depth)


def _pick_vehicle(mouse_x: int, mouse_y: int,
                  vehicles, cam,
                  screen_w: int, screen_h: int) -> "Vehicle":
    """
    Sélectionne le véhicule le plus proche du curseur.
    Utilise la projection 3D→2D manuelle.
    """
    best = None
    best_dist = 40.0   # pixels de tolérance
    best_depth = 9999.0

    for v in vehicles:
        # Projeter le centre du véhicule
        res = _world_to_screen(v.x, v.y + 1.0, v.z, cam, screen_w, screen_h)
        if res is None:
            continue
        sx, sy, depth = res

        # Distance pixels entre souris et véhicule projeté
        px = mouse_x - sx; py = mouse_y - sy
        pixel_dist = math.sqrt(px*px + py*py)

        # Ajuster la tolérance selon la distance (véhicules lointains = plus petits)
        tolerance = max(15.0, 40.0 - depth * 0.1)

        if pixel_dist < tolerance and depth < best_depth:
            best_depth = depth
            best = v

    return best


class Simulation3D:
    def __init__(self):
        self.road_graph = RoadGraph()
        self.traffic_mgr = TrafficManager3D()
        self.spawner = VehicleSpawner3D()
        self.vehicles: List[Vehicle] = []

    def init(self):
        initialize_road_network(self.road_graph)

    def apply_configuration(self):
        self.vehicles.clear()
        self.road_graph.clear()
        initialize_road_network(self.road_graph)
        self.spawner.load_from_config()

    def clear(self):
        self.vehicles.clear()
        self.spawner.clear()

    def get_vehicle_count(self):
        return len(self.vehicles)

    def update(self, dt: float, mouse_pos=None, mouse_clicked=False,
               screen_w=1280, screen_h=720, cam=None):
        """
        Mise à jour + gestion du clic souris (Force Move).
        Équivalent de Simulation::Update() en C++.
        """
        self.spawner.update(self.road_graph, self.vehicles)

        # ── Picking (clic souris → véhicule) ─────────────────────────────
        if mouse_clicked and mouse_pos and cam:
            hovered = _pick_vehicle(
                mouse_pos[0], mouse_pos[1],
                self.vehicles, cam,
                screen_w, screen_h
            )
            if hovered:
                hovered.force_move_timer = 2.0   # ANGRY MODE !

        # ── Traffic + Physique ────────────────────────────────────────────
        self.traffic_mgr.update_vehicles(self.vehicles, dt)
        for v in self.vehicles:
            v.update(dt, self.road_graph, self.vehicles)

    def draw_3d(self, show_debug: bool):
        """Dessin 3D complet."""
        draw_basic_map_3d()

        if show_debug:
            glDisable(GL_LIGHTING)
            for node in self.road_graph.get_all_nodes():
                if node.type == NodeType.ARC:
                    continue
                if node.type == NodeType.START:
                    color = (0, 220, 0)
                elif node.type == NodeType.TELEPORT:
                    color = (220, 0, 0)
                else:
                    color = (220, 220, 0)
                draw_sphere(node.x, 1.0, node.y, 1.0, color)

                glColor3f(1.0, 1.0, 0.0)
                glBegin(GL_LINES)
                for nid in node.next_nodes:
                    nb = self.road_graph.get_node(nid)
                    glVertex3f(node.x, 0.5, node.y)
                    glVertex3f(nb.x,   0.5, nb.y)
                glEnd()
            glEnable(GL_LIGHTING)

        for v in self.vehicles:
            v.draw()
