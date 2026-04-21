# =============================================================================
#  spawner.py  —  Équivalent de spawner.h / spawner.cpp
#  Gère la file d'attente de création des véhicules
# =============================================================================

import math
import random
from typing import List
from dataclasses import dataclass

from vehicle import Vehicle, create_vehicle
from roadgraph import RoadGraph
from config import global_config


# --------------------------------------------------------------------------
#  SpawnEntry  —  Entrée dans la file de spawn
# --------------------------------------------------------------------------
@dataclass
class SpawnEntry:
    vehicle_type: str
    start_node_id: int


# --------------------------------------------------------------------------
#  VehicleSpawner  —  Équivalent de VehicleSpawner en C++
# --------------------------------------------------------------------------
class VehicleSpawner:
    def __init__(self):
        self._spawn_queue: List[SpawnEntry] = []

    def load_from_config(self):
        """
        Remplit la file de spawn depuis la config globale.
        Équivalent de LoadFromConfig() en C++.
        """
        self._spawn_queue.clear()
        for cfg in global_config.vehicle_configs:
            for _ in range(cfg.count):
                if not cfg.start_nodes:
                    continue
                node_id = random.choice(cfg.start_nodes)
                self._spawn_queue.append(SpawnEntry(cfg.type, node_id))

    def clear(self):
        """Vide la file de spawn."""
        self._spawn_queue.clear()

    def update(self, graph: RoadGraph, vehicles: List[Vehicle]):
        """
        Tente de spawner les véhicules en attente si la zone est libre.
        Équivalent de Update() en C++.
        """
        remaining = []

        for entry in self._spawn_queue:
            node = graph.get_node(entry.start_node_id)

            # Vérification de sécurité : zone libre ?
            is_blocked = False
            for v in vehicles:
                dx = v.x - node.x
                dy = v.y - node.y
                if math.sqrt(dx * dx + dy * dy) < 8.0:
                    is_blocked = True
                    break

            if not is_blocked and node.next_nodes:
                pos_x = node.x
                pos_y = node.y
                target_id = node.next_nodes[0]

                new_vehicle = create_vehicle(entry.vehicle_type, pos_x, pos_y, target_id)
                if new_vehicle:
                    # Orienter le véhicule vers son premier noeud cible
                    target_node = graph.get_node(target_id)
                    dx = target_node.x - pos_x
                    dy = target_node.y - pos_y
                    mag = math.sqrt(dx * dx + dy * dy)
                    if mag > 0:
                        new_vehicle.forward_x = dx / mag
                        new_vehicle.forward_y = dy / mag
                    vehicles.append(new_vehicle)
                # Succès : ne pas remettre dans la file
            else:
                # Bloqué : réessayer plus tard
                remaining.append(entry)

        self._spawn_queue = remaining
