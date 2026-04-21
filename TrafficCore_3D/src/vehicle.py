# =============================================================================
#  vehicle.py  —  Véhicules 3D avec OpenGL
#  Dessin identique au C++/Raylib : DrawCube, DrawCylinder, etc.
# =============================================================================

import math
import random
from typing import List, TYPE_CHECKING
from OpenGL.GL import *

if TYPE_CHECKING:
    from roadgraph import RoadGraph

from roadgraph import NodeType
from config import global_config as CONFIG
from renderer3d import (draw_cube_centered, draw_cube_wires,
                         draw_cylinder, draw_wheel, draw_sphere)


# =============================================================================
#  CLASSE DE BASE : Vehicle
# =============================================================================
class Vehicle:
    def __init__(self, x: float, y: float, z: float, initial_target_id: int):
        # Position 3D (x, y=hauteur, z)
        self.x = x
        self.y = y
        self.z = z
        self.forward_x = 1.0
        self.forward_z = 0.0   # direction sur le plan XZ (comme C++)

        self.speed = 5.0
        self.desired_speed = 5.0
        self.length = 4.0

        self.target_node_id = initial_target_id
        self.color = (200, 0, 0)
        self.original_color = (200, 0, 0)

        self.finished = False
        self.force_move_timer = 0.0

    def update(self, dt: float, graph, all_vehicles):
        """Navigation sur le RoadGraph — identique à vehicle.cpp."""
        target_node = graph.get_node(self.target_node_id)
        tx, tz = target_node.x, target_node.y   # node.y = Z dans notre graphe 2D→3D

        dx = tx - self.x
        dz = tz - self.z
        dist = math.sqrt(dx*dx + dz*dz)

        if dist < CONFIG.ARRIVAL_THRESHOLD:
            if target_node.type == NodeType.TELEPORT:
                dest_id = target_node.teleport_target_id
                dest = graph.get_node(dest_id)
                is_blocked = any(
                    math.sqrt((v.x-dest.x)**2 + (v.z-dest.y)**2) < 5.0
                    for v in all_vehicles if v is not self
                )
                if not is_blocked:
                    self.x = dest.x
                    self.z = dest.y
                    self.target_node_id = dest.next_nodes[0]
                    nxt = graph.get_node(self.target_node_id)
                    ndx = nxt.x - self.x
                    ndz = nxt.y - self.z
                    nmag = math.sqrt(ndx*ndx + ndz*ndz)
                    if nmag > 0:
                        self.forward_x = ndx / nmag
                        self.forward_z = ndz / nmag
                else:
                    self.speed = 0
                return
            elif target_node.type in (NodeType.DECISION, NodeType.START, NodeType.ARC):
                if target_node.next_nodes:
                    self.target_node_id = random.choice(target_node.next_nodes)
            return

        if dist > 0:
            dx /= dist; dz /= dist

        turn_rate = 12.0 * dt
        self.forward_x += (dx - self.forward_x) * turn_rate
        self.forward_z += (dz - self.forward_z) * turn_rate

        fmag = math.sqrt(self.forward_x**2 + self.forward_z**2)
        if fmag > 0:
            self.forward_x /= fmag
            self.forward_z /= fmag

        self.x += self.forward_x * self.speed * dt
        self.z += self.forward_z * self.speed * dt

    def draw(self):
        """Dessin 3D OpenGL de base."""
        angle = math.degrees(math.atan2(self.forward_x, self.forward_z))
        glPushMatrix()
        glTranslatef(self.x, self.y, self.z)
        glRotatef(angle, 0, 1, 0)
        draw_cube_centered(0, 0.4, 0, 2.0, 0.6, 4.0, self.color)
        glPopMatrix()

    def _draw_vehicle_base(self, angle):
        """Helper commun : push matrix + translate + rotate."""
        glPushMatrix()
        glTranslatef(self.x, self.y, self.z)
        glRotatef(angle, 0, 1, 0)


# =============================================================================
#  Car  —  Voiture (identique à Car::draw() en C++)
# =============================================================================
class Car(Vehicle):
    def __init__(self, x, y, z, target_id):
        super().__init__(x, y, z, target_id)
        self.color = (50, 100, 220)
        self.original_color = self.color
        self.desired_speed = CONFIG.CAR_SPEED
        self.speed = self.desired_speed
        self.length = 4.5

    def draw(self):
        angle = math.degrees(math.atan2(self.forward_x, self.forward_z))
        c = self.color

        glPushMatrix()
        glTranslatef(self.x, self.y, self.z)
        glRotatef(angle, 0, 1, 0)

        # Châssis
        draw_cube_centered(0, 0.4, 0,   2.0, 0.5, 4.0, c)
        draw_cube_wires   (0, 0.4, 0,   2.0, 0.5, 4.0, (20, 50, 120))
        # Cabine
        draw_cube_centered(0, 0.9, -0.3, 1.6, 0.5, 2.0, (135, 206, 235))
        draw_cube_wires   (0, 0.9, -0.3, 1.6, 0.5, 2.0, (0, 0, 0))
        # Roues
        draw_wheel(-1.1, 0.3,  1.2)
        draw_wheel( 1.1, 0.3,  1.2)
        draw_wheel(-1.1, 0.3, -1.2)
        draw_wheel( 1.1, 0.3, -1.2)
        # Phares avant jaunes
        draw_cube_centered(-0.6, 0.4, 2.0, 0.3, 0.2, 0.1, (255, 240, 0))
        draw_cube_centered( 0.6, 0.4, 2.0, 0.3, 0.2, 0.1, (255, 240, 0))
        # Feux arrière rouges
        draw_cube_centered(-0.6, 0.4, -2.0, 0.3, 0.2, 0.1, (200, 0, 0))
        draw_cube_centered( 0.6, 0.4, -2.0, 0.3, 0.2, 0.1, (200, 0, 0))

        glPopMatrix()


# =============================================================================
#  Bus  —  Bus (identique à Bus::draw() en C++)
# =============================================================================
class Bus(Vehicle):
    def __init__(self, x, y, z, target_id):
        super().__init__(x, y, z, target_id)
        self.color = (255, 200, 0)
        self.original_color = self.color
        self.desired_speed = CONFIG.BUS_SPEED
        self.speed = self.desired_speed
        self.length = 8.5

    def draw(self):
        angle = math.degrees(math.atan2(self.forward_x, self.forward_z))

        glPushMatrix()
        glTranslatef(self.x, self.y, self.z)
        glRotatef(angle, 0, 1, 0)

        # Corps
        draw_cube_centered(0, 0.9, 0,   2.2, 1.5, 7.0, self.color)
        draw_cube_wires   (0, 0.9, 0,   2.2, 1.5, 7.0, (160, 120, 0))
        # Fenêtres latérales
        draw_cube_centered( 1.11, 1.2, 0, 0.1, 0.6, 6.0, (50, 50, 60))
        draw_cube_centered(-1.11, 1.2, 0, 0.1, 0.6, 6.0, (50, 50, 60))
        draw_cube_centered(0, 1.2, 3.51, 2.0, 0.6, 0.1, (50, 50, 60))
        # Roues (6)
        draw_wheel(-1.25, 0.4,  2.2, 0.4)
        draw_wheel( 1.25, 0.4,  2.2, 0.4)
        draw_wheel(-1.25, 0.4,  0.0, 0.4)
        draw_wheel( 1.25, 0.4,  0.0, 0.4)
        draw_wheel(-1.25, 0.4, -2.2, 0.4)
        draw_wheel( 1.25, 0.4, -2.2, 0.4)

        glPopMatrix()


# =============================================================================
#  Truck  —  Camion (identique à Truck::draw() en C++)
# =============================================================================
class Truck(Vehicle):
    def __init__(self, x, y, z, target_id):
        super().__init__(x, y, z, target_id)
        self.color = (139, 69, 19)
        self.original_color = self.color
        self.desired_speed = CONFIG.TRUCK_SPEED
        self.speed = self.desired_speed
        self.length = 10.0

    def draw(self):
        angle = math.degrees(math.atan2(self.forward_x, self.forward_z))

        glPushMatrix()
        glTranslatef(self.x, self.y, self.z)
        glRotatef(angle, 0, 1, 0)

        # Cabine
        draw_cube_centered(0, 0.7,  2.5, 2.0, 1.2, 2.5, self.color)
        draw_cube_wires   (0, 0.7,  2.5, 2.0, 1.2, 2.5, (0, 0, 0))
        draw_cube_centered(0, 1.1,  3.5, 1.8, 0.6, 0.1, (135, 206, 235))
        # Remorque
        draw_cube_centered(0, 1.0, -2.0, 2.4, 1.8, 6.0, (128, 128, 128))
        draw_cube_wires   (0, 1.0, -2.0, 2.4, 1.8, 6.0, (80, 80, 80))
        # Roues
        draw_wheel(-1.35, 0.4,  2.8, 0.4)
        draw_wheel( 1.35, 0.4,  2.8, 0.4)
        draw_wheel(-1.35, 0.4, -1.5, 0.45)
        draw_wheel( 1.35, 0.4, -1.5, 0.45)
        draw_wheel(-1.35, 0.4, -3.5, 0.45)
        draw_wheel( 1.35, 0.4, -3.5, 0.45)
        # Feux arrière
        draw_cube_centered(-1.0, 1.0, -5.0, 0.4, 0.3, 0.1, (200, 0, 0))
        draw_cube_centered( 1.0, 1.0, -5.0, 0.4, 0.3, 0.1, (200, 0, 0))

        glPopMatrix()


# =============================================================================
#  Taxi  —  Taxi avec enseigne clignotante (identique au C++)
# =============================================================================
class Taxi(Vehicle):
    def __init__(self, x, y, z, target_id):
        super().__init__(x, y, z, target_id)
        self.color = (255, 220, 0)
        self.original_color = self.color
        self.desired_speed = CONFIG.TAXI_SPEED
        self.speed = self.desired_speed
        self.length = 4.5
        self._sign_blink_timer = 0.0

    def update(self, dt, graph, all_vehicles):
        super().update(dt, graph, all_vehicles)
        self._sign_blink_timer += dt

    def draw(self):
        angle = math.degrees(math.atan2(self.forward_x, self.forward_z))

        glPushMatrix()
        glTranslatef(self.x, self.y, self.z)
        glRotatef(angle, 0, 1, 0)

        # Corps jaune
        draw_cube_centered(0, 0.4,  0,    2.0, 0.5, 4.0, self.color)
        draw_cube_wires   (0, 0.4,  0,    2.0, 0.5, 4.0, (180, 140, 0))
        # Cabine
        draw_cube_centered(0, 0.9, -0.3,  1.6, 0.5, 2.0, (135, 206, 235))
        draw_cube_wires   (0, 0.9, -0.3,  1.6, 0.5, 2.0, (0, 0, 0))
        # Enseigne clignotante
        sign_on = int(self._sign_blink_timer * 2.0) % 2 == 0
        sign_color = (255, 120, 0) if sign_on else (100, 50, 0)
        draw_cube_centered(0, 1.4, -0.3,  1.0, 0.2, 0.5, sign_color)
        draw_cube_wires   (0, 1.4, -0.3,  1.0, 0.2, 0.5, (0, 0, 0))
        # Roues + phares
        draw_wheel(-1.1, 0.3,  1.2); draw_wheel(1.1, 0.3,  1.2)
        draw_wheel(-1.1, 0.3, -1.2); draw_wheel(1.1, 0.3, -1.2)
        draw_cube_centered(-0.6, 0.4,  2.0, 0.3, 0.2, 0.1, (255, 240, 0))
        draw_cube_centered( 0.6, 0.4,  2.0, 0.3, 0.2, 0.1, (255, 240, 0))
        draw_cube_centered(-0.6, 0.4, -2.0, 0.3, 0.2, 0.1, (200, 0, 0))
        draw_cube_centered( 0.6, 0.4, -2.0, 0.3, 0.2, 0.1, (200, 0, 0))

        glPopMatrix()


# =============================================================================
#  PoliceCar  —  Police avec gyrophare alternant (identique au C++)
# =============================================================================
class PoliceCar(Vehicle):
    def __init__(self, x, y, z, target_id):
        super().__init__(x, y, z, target_id)
        self.color = (20, 20, 120)
        self.original_color = self.color
        self.desired_speed = CONFIG.POLICE_SPEED
        self.speed = self.desired_speed
        self.length = 4.5
        self._siren_timer = 0.0

    def update(self, dt, graph, all_vehicles):
        super().update(dt, graph, all_vehicles)
        self._siren_timer += dt

    def draw(self):
        angle = math.degrees(math.atan2(self.forward_x, self.forward_z))

        glPushMatrix()
        glTranslatef(self.x, self.y, self.z)
        glRotatef(angle, 0, 1, 0)

        # Corps bleu foncé
        draw_cube_centered(0, 0.4, 0,    2.0, 0.5, 4.0, self.color)
        draw_cube_wires   (0, 0.4, 0,    2.0, 0.5, 4.0, (255, 255, 255))
        # Bandes blanches
        draw_cube_centered( 1.05, 0.4, 0, 0.1, 0.5, 3.0, (255, 255, 255))
        draw_cube_centered(-1.05, 0.4, 0, 0.1, 0.5, 3.0, (255, 255, 255))
        # Cabine sombre
        draw_cube_centered(0, 0.9, -0.3, 1.6, 0.5, 2.0, (40, 40, 60))
        draw_cube_wires   (0, 0.9, -0.3, 1.6, 0.5, 2.0, (0, 0, 0))
        # Gyrophare rouge/bleu
        siren_phase = (self._siren_timer * 3.0) % 2.0
        siren_color = (220, 0, 0) if siren_phase < 1.0 else (0, 80, 220)
        glDisable(GL_LIGHTING)
        draw_cylinder(0, 1.3, -0.3, 0.3, 0.3, 8, siren_color)
        glEnable(GL_LIGHTING)
        # Roues + phares blancs
        draw_wheel(-1.1, 0.3,  1.2); draw_wheel(1.1, 0.3,  1.2)
        draw_wheel(-1.1, 0.3, -1.2); draw_wheel(1.1, 0.3, -1.2)
        draw_cube_centered(-0.6, 0.4,  2.0, 0.3, 0.2, 0.1, (240, 240, 240))
        draw_cube_centered( 0.6, 0.4,  2.0, 0.3, 0.2, 0.1, (240, 240, 240))
        draw_cube_centered(-0.6, 0.4, -2.0, 0.3, 0.2, 0.1, (200, 0, 0))
        draw_cube_centered( 0.6, 0.4, -2.0, 0.3, 0.2, 0.1, (200, 0, 0))

        glPopMatrix()


# =============================================================================
#  Motorcycle  —  Moto avec inclinaison (identique au C++)
# =============================================================================
class Motorcycle(Vehicle):
    def __init__(self, x, y, z, target_id):
        super().__init__(x, y, z, target_id)
        self.color = (50, 50, 50)
        self.original_color = self.color
        self.desired_speed = CONFIG.MOTORCYCLE_SPEED
        self.speed = self.desired_speed
        self.length = 2.5
        self._tilt_angle = 0.0
        self._last_forward_x = 1.0
        self._last_forward_z = 0.0

    def update(self, dt, graph, all_vehicles):
        prev_fx = self._last_forward_x
        prev_fz = self._last_forward_z
        super().update(dt, graph, all_vehicles)
        turn_rate = (self.forward_x - prev_fx) + (self.forward_z - prev_fz)
        self._tilt_angle = max(-25.0, min(25.0, turn_rate * 30.0)) * 0.9
        self._last_forward_x = self.forward_x
        self._last_forward_z = self.forward_z

    def draw(self):
        angle = math.degrees(math.atan2(self.forward_x, self.forward_z))

        glPushMatrix()
        glTranslatef(self.x, self.y, self.z)
        glRotatef(angle, 0, 1, 0)
        glRotatef(self._tilt_angle, 0, 0, 1)   # ← Inclinaison en virage !

        # Corps et selle
        draw_cube_centered(0, 0.5, 0,    0.3, 0.3, 2.5, self.color)
        draw_cube_centered(0, 0.7, 0.2,  0.5, 0.3, 0.8, (180, 0, 0))    # Réservoir
        draw_cube_wires   (0, 0.7, 0.2,  0.5, 0.3, 0.8, (80, 80, 80))
        draw_cube_centered(0, 0.9, 0.8,  1.0, 0.1, 0.1, (60, 60, 60))   # Guidon
        draw_cube_centered(0, 0.8, -0.5, 0.5, 0.2, 0.8, (20, 20, 20))   # Selle

        # Roues moto (cylindres fins)
        def draw_bike_wheel(z_pos):
            glPushMatrix()
            glTranslatef(0, 0.3, z_pos)
            glRotatef(90, 0, 0, 1)
            draw_cylinder(0, -0.075, 0, 0.3, 0.15, 14, (20, 20, 20))
            glPopMatrix()

        draw_bike_wheel( 1.0)
        draw_bike_wheel(-1.2)

        # Phare avant + feu arrière
        draw_cube_centered(0, 0.6,  1.3, 0.3, 0.2, 0.1, (255, 240, 0))
        draw_cube_centered(0, 0.6, -1.3, 0.2, 0.15, 0.1, (200, 0, 0))

        glPopMatrix()


# =============================================================================
#  Factory
# =============================================================================
def create_vehicle(vehicle_type: str, x: float, z: float, target_id: int) -> Vehicle:
    y = 0.0   # Sol = 0
    mapping = {
        "Car":        Car,
        "Bus":        Bus,
        "Truck":      Truck,
        "Taxi":       Taxi,
        "Police":     PoliceCar,
        "Motorcycle": Motorcycle,
    }
    cls = mapping.get(vehicle_type)
    return cls(x, y, z, target_id) if cls else None
