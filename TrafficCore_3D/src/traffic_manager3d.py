# =============================================================================
#  traffic_manager3d.py  —  TrafficManager 3D corrigé
#  Corrections :
#   1. Séparation physique forcée (push-back) pour éviter les overlaps
#   2. Angry mode (Force Move) robuste
#   3. Freinage d'urgence plus réactif
# =============================================================================

import math
from typing import List
from vehicle import Vehicle


class TrafficManager3D:
    def __init__(self, slow_dist=20.0, detection=50.0):
        self.start_slowing_dist = slow_dist
        self.detection_range    = detection
        self.min_safe_dist      = 4.0

    @staticmethod
    def _dist(a: Vehicle, b: Vehicle) -> float:
        dx = b.x - a.x; dz = b.z - a.z
        return math.sqrt(dx*dx + dz*dz)

    @staticmethod
    def _dot2(ax, az, bx, bz) -> float:
        return ax*bx + az*bz

    def _in_lane(self, me: Vehicle, other: Vehicle) -> bool:
        tx = other.x - me.x; tz = other.z - me.z
        fwd = self._dot2(tx, tz, me.forward_x, me.forward_z)
        if fwd < 0: return False
        rx = -me.forward_z; rz = me.forward_x
        side = self._dot2(tx, tz, rx, rz)
        return abs(side) < 1.8

    def update_vehicles(self, vehicles: List[Vehicle], dt: float):
        for i, cur in enumerate(vehicles):
            if cur.finished:
                continue

            # ── Décrémenter angry timer ──────────────────────────────────
            if cur.force_move_timer > 0:
                cur.force_move_timer -= dt

            target_spd   = cur.desired_speed
            emergency    = False
            closest_gap  = 9999.0
            closest_v    = None
            follow       = False

            dyn_det  = self.detection_range + cur.speed * 2
            dyn_slow = self.start_slowing_dist + cur.speed * 1.5

            for j, other in enumerate(vehicles):
                if i == j or other.finished:
                    continue

                dist = self._dist(cur, other)
                if dist > dyn_det:
                    continue

                tx = other.x - cur.x; tz = other.z - cur.z
                fwd_d  = self._dot2(tx, tz, cur.forward_x, cur.forward_z)
                rx = -cur.forward_z; rz = cur.forward_x
                side_d = self._dot2(tx, tz, rx, rz)
                half   = (cur.length + other.length) * 0.5
                dot    = self._dot2(cur.forward_x, cur.forward_z,
                                    other.forward_x, other.forward_z)

                if dot > 0.7:
                    # ── Même direction : file indienne ───────────────────
                    if self._in_lane(cur, other):
                        gap = dist - half
                        if gap < closest_gap:
                            closest_gap = gap
                            closest_v   = other
                            follow      = True

                        # ── Push-back : correction d'overlap ─────────────
                        # Si les véhicules se chevauchent physiquement,
                        # on les repousse immédiatement (anti-overlap)
                        if gap < -0.5 and fwd_d > 0:
                            push = (-gap + 0.5)    # distance de correction
                            cur.x -= cur.forward_x * push * 0.5
                            cur.z -= cur.forward_z * push * 0.5
                else:
                    # ── Intersection : freinage réduit ───────────────────
                    safe = half + 2.0 + cur.speed * 0.2
                    if fwd_d > 0 and fwd_d < safe and abs(side_d) < 2.0:
                        emergency = True

            # ── Mode ANGRY (Force Move) ──────────────────────────────────
            if cur.force_move_timer > 0:
                cur.speed      = cur.desired_speed * 1.2   # vitesse forcée
                cur.color      = (255, 0, 0)               # rouge vif
                # On ignore tout : emergency + follow
                # Appliquer directement et passer au suivant
                if cur.speed > cur.desired_speed * 1.5:
                    cur.speed = cur.desired_speed * 1.5
                continue

            # ── Restaurer couleur normale ────────────────────────────────
            cur.color = cur.original_color

            # ── Appliquer logique de vitesse ─────────────────────────────
            if emergency:
                target_spd  = 0.0
                cur.speed   = 0.0

            elif follow:
                if closest_gap <= 0:
                    # Overlap : arrêt immédiat
                    target_spd = 0.0
                    cur.speed  = 0.0
                elif closest_gap < self.min_safe_dist:
                    target_spd = 0.0
                elif closest_gap < dyn_slow:
                    f = (closest_gap - self.min_safe_dist) / (dyn_slow - self.min_safe_dist)
                    lead_spd   = closest_v.speed if closest_v else 0
                    target_spd = lead_spd + (cur.desired_speed - lead_spd) * f

            # ── Lissage vitesse (accélération / freinage) ────────────────
            acc = 10.0
            brk = 20.0 + cur.speed * 0.8   # freinage plus fort qu'avant

            # Freinage d'urgence si trop proche
            if follow and closest_gap < self.min_safe_dist + 1.0 and cur.speed > 0.5:
                brk = 80.0

            if cur.speed > target_spd:
                cur.speed = max(target_spd, cur.speed - brk * dt)
            else:
                cur.speed = min(target_spd, cur.speed + acc * dt)

            cur.speed = max(0.0, cur.speed)

