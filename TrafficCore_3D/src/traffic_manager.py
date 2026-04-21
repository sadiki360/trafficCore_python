# =============================================================================
#  traffic_manager.py  —  Équivalent de traffic_manager.h / traffic_manager.cpp
#  Gère la logique de trafic : évitement, file de voitures, arrêts d'urgence
# =============================================================================

import math
from typing import List
import pygame

from vehicle import Vehicle


class TrafficManager:
    """
    Gère les interactions entre véhicules :
    - Suivi de voiture (follow mode)
    - Arrêt d'urgence aux intersections
    - Mode ANGRY (force move)
    Équivalent de la classe TrafficManager en C++.
    """

    def __init__(self, slow_dist: float = 20.0, detection: float = 50.0):
        self.start_slowing_dist = slow_dist     # Distance de début de ralentissement
        self.detection_range = detection        # Portée de détection
        self.min_safe_dist = 4.0               # Distance minimale de sécurité

    # -------------------------------------------------------------------------
    #  Fonctions utilitaires — équivalentes aux helpers privés en C++
    # -------------------------------------------------------------------------

    @staticmethod
    def _distance(ax, ay, bx, by) -> float:
        """Distance euclidienne entre deux points."""
        dx, dy = bx - ax, by - ay
        return math.sqrt(dx * dx + dy * dy)

    @staticmethod
    def _dot(ax, ay, bx, by) -> float:
        """Produit scalaire 2D."""
        return ax * bx + ay * by

    def _is_in_my_lane(self, me: Vehicle, other: Vehicle) -> bool:
        """
        Vérifie si l'autre véhicule est dans la même voie que 'me'.
        Équivalent de IsInMyLane() en C++.
        """
        to_other_x = other.x - me.x
        to_other_y = other.y - me.y

        fwd_dist = self._dot(to_other_x, to_other_y, me.forward_x, me.forward_y)
        if fwd_dist < 0:
            return False    # L'autre est derrière

        # Vecteur droite (perpendiculaire à forward)
        right_x = -me.forward_y
        right_y = me.forward_x
        side_dist = self._dot(to_other_x, to_other_y, right_x, right_y)

        return abs(side_dist) < 1.8

    # -------------------------------------------------------------------------
    #  update_vehicles()  —  Boucle principale du traffic manager
    #  Équivalent de UpdateVehicles() en C++
    # -------------------------------------------------------------------------
    def update_vehicles(self, vehicles: List[Vehicle], dt: float):
        for i, current in enumerate(vehicles):
            if current.finished:
                continue

            # Décrémenter le timer de mode ANGRY
            if current.force_move_timer > 0.0:
                current.force_move_timer -= dt

            target_speed = current.desired_speed
            emergency_stop = False
            closest_gap = 9999.0
            closest_vehicle = None
            follow_mode = False

            dynamic_detection = self.detection_range + (current.speed * 2.0)
            dynamic_slowing = self.start_slowing_dist + (current.speed * 1.5)

            # --- SCAN DE L'ENVIRONNEMENT ---
            for j, other in enumerate(vehicles):
                if i == j:
                    continue
                if other.finished:
                    continue

                dist = self._distance(current.x, current.y, other.x, other.y)
                if dist > dynamic_detection:
                    continue

                to_other_x = other.x - current.x
                to_other_y = other.y - current.y

                fwd_dist = self._dot(to_other_x, to_other_y, current.forward_x, current.forward_y)
                right_x = -current.forward_y
                right_y = current.forward_x
                side_dist = self._dot(to_other_x, to_other_y, right_x, right_y)

                combined_half = (current.length * 0.5) + (other.length * 0.5)

                # Produit scalaire des directions (même sens ou croisant)
                dot_dirs = self._dot(current.forward_x, current.forward_y,
                                     other.forward_x, other.forward_y)

                if dot_dirs > 0.7:
                    # MÊME DIRECTION — logique de file
                    if self._is_in_my_lane(current, other):
                        physical_gap = dist - combined_half
                        if physical_gap < closest_gap:
                            closest_gap = physical_gap
                            closest_vehicle = other
                            follow_mode = True
                else:
                    # INTERSECTION — risque de collision
                    safe_crossing = combined_half + 3.0 + (current.speed * 0.5)
                    if fwd_dist > 0 and fwd_dist < safe_crossing and abs(side_dist) < 2.5:
                        emergency_stop = True

            # --- MODE ANGRY (Force Move) ---
            if current.force_move_timer > 0.0:
                target_speed = 8.0
                current.speed = 8.0
                emergency_stop = False
                follow_mode = False
                current.color = (255, 0, 0)     # ROUGE = en colère
            else:
                current.color = current.original_color   # Restaurer couleur

            # --- APPLIQUER LA LOGIQUE DE VITESSE ---
            if current.force_move_timer <= 0.0:
                if emergency_stop:
                    target_speed = 0.0
                    current.speed = 0.0

                elif follow_mode:
                    if closest_gap < self.min_safe_dist:
                        target_speed = 0.0
                    elif closest_gap < dynamic_slowing:
                        factor = (closest_gap - self.min_safe_dist) / (dynamic_slowing - self.min_safe_dist)
                        if closest_vehicle:
                            target_speed = closest_vehicle.speed + (current.desired_speed - closest_vehicle.speed) * factor
                        else:
                            target_speed = current.desired_speed * factor

            # --- LISSAGE DE LA VITESSE (accélération / freinage) ---
            acceleration = 10.0
            braking = 15.0 + (current.speed * 0.5)

            if follow_mode and closest_gap < self.min_safe_dist + 2.0 and current.speed > 1.0:
                braking = 50.0  # Freinage d'urgence fort

            if current.speed > target_speed:
                current.speed -= braking * dt
                if current.speed < target_speed:
                    current.speed = target_speed
            else:
                current.speed += acceleration * dt
                if current.speed > target_speed:
                    current.speed = target_speed

            if current.speed < 0.0:
                current.speed = 0.0
