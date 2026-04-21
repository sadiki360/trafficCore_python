# =============================================================================
#  config.py  —  Équivalent de config.h / config.cpp
#  Contient toutes les constantes et la configuration globale de la simulation
# =============================================================================

from dataclasses import dataclass, field
from typing import List


# --------------------------------------------------------------------------
#  VehicleSpawnConfig  —  Config d'un groupe de véhicules
# --------------------------------------------------------------------------
@dataclass
class VehicleSpawnConfig:
    type: str = ""          # "Car", "Bus", "Truck", "Taxi", "Police", "Motorcycle"
    count: int = 0          # Nombre à spawner
    start_nodes: List[int] = field(default_factory=list)  # IDs des noeuds de départ


# --------------------------------------------------------------------------
#  SimulationConfig  —  Config principale (équivalent du struct C++)
# --------------------------------------------------------------------------
@dataclass
class SimulationConfig:
    # --- Paramètres de simulation ---
    max_vehicles: int = 50
    simulation_speed: float = 1.0   # 1.0 = normal, 2.0 = rapide, 0.5 = lent

    # --- Groupes de véhicules ---
    vehicle_configs: List[VehicleSpawnConfig] = field(default_factory=list)

    # --- Taille de la fenêtre ---
    SCREEN_WIDTH: int = 1280
    SCREEN_HEIGHT: int = 720

    # --- Vitesses des véhicules (unités/seconde) ---
    CAR_SPEED: float        = 15.0
    BUS_SPEED: float        = 10.0
    TRUCK_SPEED: float      = 8.0
    TAXI_SPEED: float       = 18.0
    POLICE_SPEED: float     = 22.0
    MOTORCYCLE_SPEED: float = 20.0

    # --- Seuil d'arrivée à un noeud ---
    ARRIVAL_THRESHOLD: float = 2.0


# --------------------------------------------------------------------------
#  get_default_config()  —  Équivalent de GetDefaultConfig() en C++
# --------------------------------------------------------------------------
def get_default_config() -> SimulationConfig:
    cfg = SimulationConfig()

    # Noeuds de départ valides (noeuds verts START sur la carte)
    valid_start_nodes = [0, 1, 26, 27, 30, 31, 35, 50]

    cfg.vehicle_configs = [
        VehicleSpawnConfig(type="Car",        count=8,  start_nodes=valid_start_nodes),
        VehicleSpawnConfig(type="Bus",        count=3,  start_nodes=valid_start_nodes),
        VehicleSpawnConfig(type="Truck",      count=3,  start_nodes=valid_start_nodes),
        VehicleSpawnConfig(type="Taxi",       count=5,  start_nodes=valid_start_nodes),
        VehicleSpawnConfig(type="Police",     count=2,  start_nodes=valid_start_nodes),
        VehicleSpawnConfig(type="Motorcycle", count=4,  start_nodes=valid_start_nodes),
    ]

    return cfg


# --------------------------------------------------------------------------
#  Instance globale  —  équivalent de "extern SimulationConfig globalConfig"
# --------------------------------------------------------------------------
global_config = get_default_config()
