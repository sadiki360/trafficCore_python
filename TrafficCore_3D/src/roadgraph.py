# =============================================================================
#  roadgraph.py  —  Équivalent de roadgraph.h / roadgraph.cpp
#  Représente le réseau routier sous forme de graphe orienté
# =============================================================================

import math
from enum import Enum, auto
from typing import List, Tuple, Optional
import pygame


# --------------------------------------------------------------------------
#  NodeType  —  équivalent de l'enum C++
# --------------------------------------------------------------------------
class NodeType(Enum):
    START    = auto()   # Point de départ (spawn) — sphère verte
    TELEPORT = auto()   # Téléportation vers un autre point — sphère rouge
    DECISION = auto()   # Carrefour / choix de direction — sphère jaune
    ARC      = auto()   # Noeud intermédiaire d'un arc (invisible)


# --------------------------------------------------------------------------
#  Node  —  équivalent du struct Node en C++
# --------------------------------------------------------------------------
class Node:
    def __init__(self, node_id: int, x: float, y: float, node_type: NodeType = NodeType.DECISION):
        self.id = node_id
        self.x = x          # Position X dans le monde (équivalent pos.x en C++)
        self.y = y          # Position Y dans le monde (équivalent pos.z en C++ — on ignore la hauteur)
        self.type = node_type
        self.next_nodes: List[int] = []         # IDs des noeuds suivants
        self.teleport_target_id: int = -1       # Cible de téléportation
        self.next_available_time: float = 0.0  # Pour le cooldown de spawn


# --------------------------------------------------------------------------
#  RoadGraph  —  équivalent de la classe RoadGraph en C++
# --------------------------------------------------------------------------
class RoadGraph:
    def __init__(self):
        self._nodes: List[Node] = []    # Conteneur interne des noeuds

    # ---- Gestion des noeuds -----------------------------------------------

    def clear(self):
        """Vide entièrement le graphe."""
        self._nodes.clear()

    def add_node(self, node_id: int, x: float, y: float, node_type: NodeType):
        """Ajoute un noeud au graphe. Équivalent de AddNode()."""
        node = Node(node_id, x, y, node_type)
        self._nodes.append(node)

    def connect_nodes(self, from_id: int, to_id: int):
        """Connecte deux noeuds. Équivalent de ConnectNodes()."""
        for node in self._nodes:
            if node.id == from_id:
                node.next_nodes.append(to_id)
                break

    def get_node(self, node_id: int) -> Node:
        """Récupère un noeud par son ID. Équivalent de GetNode()."""
        for node in self._nodes:
            if node.id == node_id:
                return node
        return self._nodes[0]   # Sécurité par défaut (même comportement que le C++)

    def get_all_nodes(self) -> List[Node]:
        """Retourne la liste de tous les noeuds."""
        return self._nodes

    def set_teleport_target(self, node_id: int, target_id: int):
        """Définit la cible de téléportation d'un noeud. Équivalent de SetTeleportTarget()."""
        for node in self._nodes:
            if node.id == node_id:
                node.teleport_target_id = target_id
                break

    # ---- Dessin (Pygame 2D — vue de dessus) --------------------------------

    def draw_nodes(self, surface: pygame.Surface, camera_offset: Tuple[float, float], scale: float, show: bool):
        """
        Dessine les noeuds et les connexions sur la surface Pygame.
        Équivalent de DrawNodes() en C++ (adapté en 2D vue de dessus).
        """
        if not show:
            return

        ox, oy = camera_offset

        for node in self._nodes:
            sx = int(node.x * scale + ox)
            sy = int(node.y * scale + oy)

            # Dessiner les lignes de connexion (en jaune)
            for next_id in node.next_nodes:
                next_node = self.get_node(next_id)
                nx = int(next_node.x * scale + ox)
                ny = int(next_node.y * scale + oy)
                pygame.draw.line(surface, (200, 200, 0), (sx, sy), (nx, ny), 1)

            # Dessiner la sphère du noeud (seulement si non ARC)
            if node.type != NodeType.ARC:
                if node.type == NodeType.START:
                    color = (0, 200, 0)         # Vert
                elif node.type == NodeType.TELEPORT:
                    color = (200, 0, 0)         # Rouge
                else:
                    color = (200, 200, 0)       # Jaune

                pygame.draw.circle(surface, color, (sx, sy), 5)

    def draw_node_ids(self, surface: pygame.Surface, camera_offset: Tuple[float, float],
                      scale: float, font: pygame.font.Font, show: bool):
        """
        Affiche les IDs des noeuds (équivalent de DrawIdNodes() en C++).
        """
        if not show:
            return

        ox, oy = camera_offset
        for node in self._nodes:
            if node.type != NodeType.ARC:
                sx = int(node.x * scale + ox)
                sy = int(node.y * scale + oy)
                text = font.render(f"ID:{node.id}", True, (0, 0, 0))
                surface.blit(text, (sx - 10, sy - 14))


# --------------------------------------------------------------------------
#  add_arc_path()  —  équivalent de addArcPath() dans basicmap.cpp
#  Crée une série de noeuds le long d'un arc de cercle
# --------------------------------------------------------------------------
def add_arc_path(graph: RoadGraph, cx: float, cy: float, radius: float,
                 start_angle: float, end_angle: float, segments: int) -> Tuple[int, int]:
    """
    Crée des noeuds ARC le long d'un arc de cercle et les connecte automatiquement.
    Retourne (premier_id, dernier_id).
    Équivalent de addArcPath() dans basicmap.cpp.
    """
    start_idx = len(graph.get_all_nodes())
    step = (end_angle - start_angle) / segments

    for i in range(segments + 1):
        angle_deg = start_angle + i * step
        angle_rad = math.radians(angle_deg)

        x = cx + math.cos(angle_rad) * radius
        y = cy + math.sin(angle_rad) * radius

        node_id = len(graph.get_all_nodes())
        graph.add_node(node_id, x, y, NodeType.ARC)

        # Connexion automatique avec le noeud précédent
        if i > 0:
            graph.connect_nodes(node_id - 1, node_id)

    end_idx = len(graph.get_all_nodes()) - 1

    # Les extrémités de l'arc deviennent des noeuds DECISION
    graph.get_node(start_idx).type = NodeType.DECISION
    graph.get_node(end_idx).type = NodeType.DECISION

    return (start_idx, end_idx)
