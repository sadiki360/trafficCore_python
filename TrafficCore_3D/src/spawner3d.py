# =============================================================================
#  spawner3d.py  —  Spawner adapté 3D (x, z au lieu de x, y)
# =============================================================================

import math
import random
from dataclasses import dataclass
from typing import List

from vehicle import Vehicle, create_vehicle
from roadgraph import RoadGraph
from config import global_config


@dataclass
class SpawnEntry:
    vehicle_type: str
    start_node_id: int


class VehicleSpawner3D:
    def __init__(self):
        self._spawn_queue: List[SpawnEntry] = []

    def load_from_config(self):
        self._spawn_queue.clear()
        for cfg in global_config.vehicle_configs:
            for _ in range(cfg.count):
                if not cfg.start_nodes:
                    continue
                node_id = random.choice(cfg.start_nodes)
                self._spawn_queue.append(SpawnEntry(cfg.type, node_id))

    def clear(self):
        self._spawn_queue.clear()

    def update(self, graph: RoadGraph, vehicles: List[Vehicle]):
        remaining = []
        for entry in self._spawn_queue:
            node = graph.get_node(entry.start_node_id)
            # Seuil réduit à 5.0 (les paires 0/1, 26/27, 30/31 sont à 4.25m)
            is_blocked = any(
                math.sqrt((v.x - node.x)**2 + (v.z - node.y)**2) < 5.0
                for v in vehicles
            )
            if not is_blocked and node.next_nodes:
                nx, nz = node.x, node.y
                target_id = node.next_nodes[0]
                new_v = create_vehicle(entry.vehicle_type, nx, nz, target_id)
                if new_v:
                    tn = graph.get_node(target_id)
                    ddx = tn.x - nx; ddz = tn.y - nz
                    mag = math.sqrt(ddx*ddx + ddz*ddz)
                    if mag > 0:
                        new_v.forward_x = ddx / mag
                        new_v.forward_z = ddz / mag
                    vehicles.append(new_v)
            else:
                remaining.append(entry)
        self._spawn_queue = remaining
