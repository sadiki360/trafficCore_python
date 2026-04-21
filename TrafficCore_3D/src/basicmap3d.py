# =============================================================================
#  basicmap3d.py  —  Carte 3D OpenGL
#  Identique à basicmap.cpp/DrawBasicMap() en C++/Raylib
# =============================================================================

import math
from OpenGL.GL import *
from OpenGL.GLU import *

from roadgraph import RoadGraph, NodeType, add_arc_path
from renderer3d import (draw_plane, draw_cube_centered, draw_cube_wires,
                         draw_cylinder, draw_sphere)

ROAD_WIDTH     = 18.0
TWO_LANE_WIDTH = 10.0
ASPHALT_RADIUS = 26.0
ISLAND_RADIUS  = 14.0
SIDEWALK_WIDTH = 4.0
SIDEWALK_H     = 0.2


# --------------------------------------------------------------------------
#  Helpers de dessin 3D carte
# --------------------------------------------------------------------------

def _draw_arc_road_3d(cx, cz, inner_r, width, start_a, end_a, color, steps=24):
    """Arc de route 3D en polygones."""
    r, g, b = color[0]/255, color[1]/255, color[2]/255
    glColor3f(r, g, b)
    outer_r = inner_r + width
    step = (end_a - start_a) / steps
    glBegin(GL_QUADS)
    for i in range(steps):
        a1 = math.radians(start_a + i * step)
        a2 = math.radians(start_a + (i+1) * step)
        glNormal3f(0, 1, 0)
        glVertex3f(cx + math.cos(a1)*inner_r, -0.05, cz + math.sin(a1)*inner_r)
        glVertex3f(cx + math.cos(a1)*outer_r, -0.05, cz + math.sin(a1)*outer_r)
        glVertex3f(cx + math.cos(a2)*outer_r, -0.05, cz + math.sin(a2)*outer_r)
        glVertex3f(cx + math.cos(a2)*inner_r, -0.05, cz + math.sin(a2)*inner_r)
    glEnd()


def _draw_ring_flat(cx, cz, inner_r, outer_r, color):
    _draw_arc_road_3d(cx, cz, inner_r, outer_r - inner_r, 0, 360, color, 40)


def _draw_sidewalk_arc(cx, cz, inner_r, width, start_a, end_a):
    """Trottoir courbé en 3D (légèrement surélevé)."""
    LIGHT_GRAY = (180, 180, 180)
    step_a = 4.0
    radius_c = inner_r + width / 2
    seg_len = radius_c * math.radians(step_a) * 1.05

    a = start_a
    while a < end_a:
        cur = math.radians(a + step_a / 2)
        bx = cx + math.cos(cur) * radius_c
        bz = cz + math.sin(cur) * radius_c

        glPushMatrix()
        glTranslatef(bx, 0.1, bz)
        glRotatef(-math.degrees(cur), 0, 1, 0)
        # Petit bloc de trottoir
        glColor3f(0.7, 0.7, 0.7)
        _draw_box(0, 0, 0, width, SIDEWALK_H, seg_len)
        glPopMatrix()
        a += step_a


def _draw_box(cx, cy, cz, w, h, d):
    """Boîte simple centrée."""
    x1,x2 = cx-w/2, cx+w/2
    y1,y2 = cy,     cy+h
    z1,z2 = cz-d/2, cz+d/2
    glBegin(GL_QUADS)
    glNormal3f(0,1,0);  glVertex3f(x1,y2,z1);glVertex3f(x2,y2,z1);glVertex3f(x2,y2,z2);glVertex3f(x1,y2,z2)
    glNormal3f(0,-1,0); glVertex3f(x1,y1,z1);glVertex3f(x1,y1,z2);glVertex3f(x2,y1,z2);glVertex3f(x2,y1,z1)
    glNormal3f(0,0,1);  glVertex3f(x1,y1,z2);glVertex3f(x2,y1,z2);glVertex3f(x2,y2,z2);glVertex3f(x1,y2,z2)
    glNormal3f(0,0,-1); glVertex3f(x1,y1,z1);glVertex3f(x1,y2,z1);glVertex3f(x2,y2,z1);glVertex3f(x2,y1,z1)
    glNormal3f(1,0,0);  glVertex3f(x2,y1,z1);glVertex3f(x2,y2,z1);glVertex3f(x2,y2,z2);glVertex3f(x2,y1,z2)
    glNormal3f(-1,0,0); glVertex3f(x1,y1,z1);glVertex3f(x1,y1,z2);glVertex3f(x1,y2,z2);glVertex3f(x1,y2,z1)
    glEnd()


def _draw_zebra(cx, cz, road_w, stripe_len, angle_deg):
    """Passage piéton 3D."""
    n = 8
    total_w = road_w - 2.0
    sw = total_w / (n * 2.0 - 1.0)
    start = -(total_w/2) + sw/2
    glColor3f(0.82, 0.82, 0.82)
    glDisable(GL_LIGHTING)
    for i in range(n):
        offset = start + i * sw * 2
        glPushMatrix()
        glTranslatef(cx, 0.001, cz)
        glRotatef(angle_deg, 0, 1, 0)
        glTranslatef(offset, 0, 0)
        glBegin(GL_QUADS)
        glNormal3f(0,1,0)
        glVertex3f(-sw/2, 0, -stripe_len/2)
        glVertex3f( sw/2, 0, -stripe_len/2)
        glVertex3f( sw/2, 0,  stripe_len/2)
        glVertex3f(-sw/2, 0,  stripe_len/2)
        glEnd()
        glPopMatrix()
    glEnable(GL_LIGHTING)


def _draw_sidewalk_segment(cx, cy, cz, lx, lz):
    glColor3f(0.7, 0.7, 0.7)
    _draw_box(cx, cy, cz, lx, SIDEWALK_H, lz)


def _draw_dashed_line(x1, z1, x2, z2, dash=2.0, gap=2.0):
    """Ligne pointillée sur route."""
    dx = x2-x1; dz = z2-z1
    total = math.sqrt(dx*dx + dz*dz)
    if total == 0: return
    nx, nz = dx/total, dz/total
    d = 0
    glColor3f(0.82, 0.82, 0.82)
    glDisable(GL_LIGHTING)
    glBegin(GL_QUADS)
    while d < total:
        end = min(d + dash, total)
        px1 = x1 + nx*d - nz*0.15
        pz1 = z1 + nz*d + nx*0.15
        px2 = x1 + nx*end - nz*0.15
        pz2 = z1 + nz*end + nx*0.15
        px3 = x1 + nx*end + nz*0.15
        pz3 = z1 + nz*end - nx*0.15
        px4 = x1 + nx*d + nz*0.15
        pz4 = z1 + nz*d - nx*0.15
        glNormal3f(0,1,0)
        glVertex3f(px1, 0.002, pz1)
        glVertex3f(px2, 0.002, pz2)
        glVertex3f(px3, 0.002, pz3)
        glVertex3f(px4, 0.002, pz4)
        d += dash + gap
    glEnd()
    glEnable(GL_LIGHTING)


# --------------------------------------------------------------------------
#  draw_basic_map_3d()  —  Équivalent complet de DrawBasicMap() C++
# --------------------------------------------------------------------------
def draw_basic_map_3d():
    DARK_GRAY   = (64, 64, 64)
    GREEN_LAND  = (34, 100, 34)
    GREEN_ISLE  = (0, 160, 0)
    LIGHT_GRAY  = (180, 180, 180)
    MARK_COLOR  = (210, 210, 210)
    BROWN       = (101, 67, 33)

    # 1. Sol vert (grande pelouse)
    draw_plane(0, -0.1, 0, 300, 300, GREEN_LAND)

    # 2. Routes principales (croix centrale)
    glColor3f(0.25, 0.25, 0.25)
    glDisable(GL_LIGHTING)
    glBegin(GL_QUADS)  # Route Nord-Sud
    glNormal3f(0,1,0)
    glVertex3f(-ROAD_WIDTH/2, -0.06, -120); glVertex3f(ROAD_WIDTH/2, -0.06, -120)
    glVertex3f(ROAD_WIDTH/2,  -0.06,  120); glVertex3f(-ROAD_WIDTH/2,-0.06,  120)
    glEnd()
    glBegin(GL_QUADS)  # Route Est-Ouest
    glNormal3f(0,1,0)
    glVertex3f(-120, -0.05, -ROAD_WIDTH/2); glVertex3f(120, -0.05, -ROAD_WIDTH/2)
    glVertex3f( 120, -0.05,  ROAD_WIDTH/2); glVertex3f(-120,-0.05,  ROAD_WIDTH/2)
    glEnd()
    glEnable(GL_LIGHTING)

    # 3. Giratoire principal (disque asphalte)
    draw_cylinder(0, -0.04, 0, ASPHALT_RADIUS, 0.2, 40, DARK_GRAY)

    # 4. Îlot central (vert)
    draw_cylinder(0, -0.03, 0, ISLAND_RADIUS, 0.3, 32, GREEN_ISLE)
    # Petit tronc central
    draw_cylinder(0, 0.0, 0, 1.0, 2.0, 8, BROWN)

    # 5. Arcs de virage aux 4 coins
    _draw_arc_road_3d(-39, 39, ASPHALT_RADIUS+SIDEWALK_WIDTH, TWO_LANE_WIDTH, 0, 90, DARK_GRAY)
    _draw_arc_road_3d( 39, 39, ASPHALT_RADIUS+SIDEWALK_WIDTH, TWO_LANE_WIDTH, 90, 180, DARK_GRAY)
    _draw_arc_road_3d( 39,-39, ASPHALT_RADIUS+SIDEWALK_WIDTH, TWO_LANE_WIDTH, 180, 270, DARK_GRAY)
    _draw_arc_road_3d(-39,-39, ASPHALT_RADIUS+SIDEWALK_WIDTH, TWO_LANE_WIDTH, 270, 360, DARK_GRAY)

    # 6. Trottoirs courbés aux coins
    _draw_sidewalk_arc(-39,  39, ASPHALT_RADIUS, SIDEWALK_WIDTH, 0, 90)
    _draw_sidewalk_arc( 39,  39, ASPHALT_RADIUS, SIDEWALK_WIDTH, 90, 180)
    _draw_sidewalk_arc( 39, -39, ASPHALT_RADIUS, SIDEWALK_WIDTH, 180, 270)
    _draw_sidewalk_arc(-39, -39, ASPHALT_RADIUS, SIDEWALK_WIDTH, 270, 360)

    # 7. Routes secondaires
    glColor3f(0.25, 0.25, 0.25)
    glDisable(GL_LIGHTING)
    glBegin(GL_QUADS)
    # Route gauche (X = -85)
    glNormal3f(0,1,0)
    glVertex3f(-90,-0.055,-94); glVertex3f(-80,-0.055,-94)
    glVertex3f(-80,-0.055, 94); glVertex3f(-90,-0.055, 94)
    glEnd()
    glBegin(GL_QUADS)
    # Route Sud (Z = -85)
    glNormal3f(0,1,0)
    glVertex3f(-94,-0.055,-90); glVertex3f(100,-0.055,-90)
    glVertex3f( 100,-0.055,-80); glVertex3f(-94,-0.055,-80)
    glEnd()
    glBegin(GL_QUADS)
    # Route Nord (Z = +85)
    glNormal3f(0,1,0)
    glVertex3f(-94,-0.055, 80); glVertex3f(100,-0.055, 80)
    glVertex3f( 100,-0.055, 90); glVertex3f(-94,-0.055, 90)
    glEnd()
    glEnable(GL_LIGHTING)

    # 8. Route terminale droite + mini-giratoire
    glColor3f(0.25, 0.25, 0.25)
    glDisable(GL_LIGHTING)
    glBegin(GL_QUADS)
    glNormal3f(0,1,0)
    glVertex3f(100,-0.05,-ROAD_WIDTH/2); glVertex3f(120,-0.05,-ROAD_WIDTH/2)
    glVertex3f(120,-0.05, ROAD_WIDTH/2); glVertex3f(100,-0.05, ROAD_WIDTH/2)
    glEnd()
    glEnable(GL_LIGHTING)
    draw_cylinder(120, -0.04, 0, 16, 0.2, 32, DARK_GRAY)
    draw_cylinder(120, -0.03, 0, 8,  0.3, 24, GREEN_ISLE)
    draw_cylinder(120,  0.0,  0, 1,  2.0, 8,  BROWN)

    # 9. Trottoirs droits
    _draw_sidewalk_segment( 70, 0.0, -11, 60, 4)
    _draw_sidewalk_segment( 70, 0.0,  11, 60, 4)
    _draw_sidewalk_segment(-11, 0.0,  60,  4, 41)
    _draw_sidewalk_segment( 11, 0.0,  60,  4, 41)
    _draw_sidewalk_segment(-11, 0.0, -60,  4, 41)
    _draw_sidewalk_segment( 11, 0.0, -60,  4, 41)

    # 10. Marquages giratoire
    _draw_ring_flat(0, 0, ISLAND_RADIUS+0.2, ISLAND_RADIUS+0.5, MARK_COLOR)
    _draw_ring_flat(0, 0, ASPHALT_RADIUS-0.5, ASPHALT_RADIUS-0.2, MARK_COLOR)

    # 11. Lignes blanches centrales
    lstart = ASPHALT_RADIUS + 0.5
    _draw_dashed_line(-0.25, -lstart, -0.25, -120)
    _draw_dashed_line( 0.25, -lstart,  0.25, -120)
    _draw_dashed_line(-0.25,  lstart, -0.25,  120)
    _draw_dashed_line( 0.25,  lstart,  0.25,  120)
    _draw_dashed_line(-lstart, -0.25, -120, -0.25)
    _draw_dashed_line( lstart, -0.25,  120, -0.25)
    _draw_dashed_line(-lstart,  0.25, -120,  0.25)
    _draw_dashed_line( lstart,  0.25,  120,  0.25)

    # 12. Passages piétons
    _draw_zebra( 0,  32, ROAD_WIDTH, 6, 0)
    _draw_zebra( 0, -32, ROAD_WIDTH, 6, 0)
    _draw_zebra( 32,  0, ROAD_WIDTH, 6, 90)
    _draw_zebra(-32,  0, ROAD_WIDTH, 6, 90)
    _draw_zebra(-85, -13, TWO_LANE_WIDTH, 4, 0)
    _draw_zebra(-85,  13, TWO_LANE_WIDTH, 4, 0)
    _draw_zebra(-13, -85, TWO_LANE_WIDTH, 4, 90)
    _draw_zebra( 13, -85, TWO_LANE_WIDTH, 4, 90)
    _draw_zebra(-13,  85, TWO_LANE_WIDTH, 4, 90)
    _draw_zebra( 13,  85, TWO_LANE_WIDTH, 4, 90)


# --------------------------------------------------------------------------
#  initialize_road_network  —  identique à basicmap.cpp (inchangé)
# --------------------------------------------------------------------------
def initialize_road_network(graph: RoadGraph):
    """Identique à InitializeRoadNetwork() de basicmap.cpp."""
    graph.add_node( 0, -120.0,   6.75, NodeType.START)
    graph.add_node( 1, -120.0,   2.50, NodeType.START)
    graph.add_node( 2,  -40.0,   6.75, NodeType.DECISION)
    graph.add_node( 3,  -35.75,  2.50, NodeType.DECISION)
    graph.add_node( 4,   -6.75,  40.0, NodeType.DECISION)
    graph.add_node( 5,   -2.50,  35.75,NodeType.DECISION)
    graph.add_node( 6,   -6.75, 120.0, NodeType.TELEPORT)
    graph.add_node( 7,   -2.50, 120.0, NodeType.TELEPORT)
    graph.add_node( 8,    40.0,  -6.75,NodeType.DECISION)
    graph.add_node( 9,   35.75,  -2.50,NodeType.DECISION)
    graph.add_node(10,    6.75, -40.0, NodeType.DECISION)
    graph.add_node(11,    2.50, -35.75,NodeType.DECISION)
    graph.add_node(12,   -6.75, -40.0, NodeType.DECISION)
    graph.add_node(13,   -2.50, -35.75,NodeType.DECISION)
    graph.add_node(14,  -40.0,  -6.75, NodeType.DECISION)
    graph.add_node(15,  -35.75, -2.50, NodeType.DECISION)
    graph.add_node(16,    6.75,  40.0, NodeType.DECISION)
    graph.add_node(17,    2.50,  35.75,NodeType.DECISION)
    graph.add_node(18,   40.0,   6.75, NodeType.DECISION)
    graph.add_node(19,   35.75,  2.50, NodeType.DECISION)
    graph.add_node(20,  -87.5,   6.75, NodeType.DECISION)
    graph.add_node(21,  -82.5,   6.75, NodeType.DECISION)
    graph.add_node(22,  -87.5,  87.5,  NodeType.DECISION)
    graph.add_node(23,  -82.5,  82.5,  NodeType.DECISION)
    graph.add_node(24,   -6.75,  87.5, NodeType.DECISION)
    graph.add_node(25,   -6.75,  82.5, NodeType.DECISION)
    graph.add_node(26,    6.75, 120.0, NodeType.START)
    graph.add_node(27,    2.50, 120.0, NodeType.START)
    graph.add_node(28,    6.75,-120.0, NodeType.TELEPORT)
    graph.add_node(29,    2.50,-120.0, NodeType.TELEPORT)
    graph.add_node(30,   -6.75,-120.0, NodeType.START)
    graph.add_node(31,   -2.50,-120.0, NodeType.START)
    graph.add_node(32,    6.75,  87.5, NodeType.DECISION)
    graph.add_node(33,    6.75,  82.5, NodeType.DECISION)
    graph.add_node(34,  100.0,   87.5, NodeType.TELEPORT)
    graph.add_node(35,  100.0,   82.5, NodeType.START)
    graph.add_node(36,  106.5,   6.75, NodeType.DECISION)
    graph.add_node(37,  109.0,   2.50, NodeType.DECISION)
    graph.add_node(38,  106.5,  -6.75, NodeType.DECISION)
    graph.add_node(39,  109.0,  -2.50, NodeType.DECISION)
    graph.add_node(40,   -6.75, -87.5, NodeType.DECISION)
    graph.add_node(41,   -6.75, -82.5, NodeType.DECISION)
    graph.add_node(42,    6.75, -87.5, NodeType.DECISION)
    graph.add_node(43,    6.75, -82.5, NodeType.DECISION)
    graph.add_node(44, -120.0,  -6.75, NodeType.TELEPORT)
    graph.add_node(45, -120.0,  -2.50, NodeType.TELEPORT)
    graph.add_node(46,  -87.5,  -6.75, NodeType.DECISION)
    graph.add_node(47,  -82.5,  -6.75, NodeType.DECISION)
    graph.add_node(48,  -87.5, -87.5,  NodeType.DECISION)
    graph.add_node(49,  -82.5, -82.5,  NodeType.DECISION)
    graph.add_node(50,  100.0, -87.5,  NodeType.START)
    graph.add_node(51,  100.0, -82.5,  NodeType.TELEPORT)

    arc2_1  = add_arc_path(graph, -39,  39, 32.25, -90,  -45, 10)
    arc2_2  = add_arc_path(graph, -39,  39, 32.25, -45,    0, 10)
    arc3_1  = add_arc_path(graph, -34.25, 34.25, 31.75, -90, -45, 10)
    arc3_2  = add_arc_path(graph, -34.25, 34.25, 31.75, -45,   0, 10)
    arc16_1 = add_arc_path(graph,  39,  39, 32.25, -180,-135, 10)
    arc16_2 = add_arc_path(graph,  39,  39, 32.25, -135, -90, 10)
    arc17_1 = add_arc_path(graph,  34.25, 34.25, 31.75,-180,-135, 10)
    arc17_2 = add_arc_path(graph,  34.25, 34.25, 31.75,-135, -90, 10)
    arc8_1  = add_arc_path(graph,  39, -39, 32.25, -270,-225, 10)
    arc8_2  = add_arc_path(graph,  39, -39, 32.25, -225,-180, 10)
    arc9_1  = add_arc_path(graph,  34.25,-34.25, 31.75,-270,-225, 10)
    arc9_2  = add_arc_path(graph,  34.25,-34.25, 31.75,-225,-180, 10)
    arc12_1 = add_arc_path(graph, -39, -39, 32.25, -360,-315, 10)
    arc12_2 = add_arc_path(graph, -39, -39, 32.25, -315,-270, 10)
    arc13_1 = add_arc_path(graph, -34.25,-34.25, 31.75,-360,-315, 10)
    arc13_2 = add_arc_path(graph, -34.25,-34.25, 31.75,-315,-270, 10)
    arc_r1_1= add_arc_path(graph, 0, 0, 16.75,  135,  45, 15)
    arc_r1_2= add_arc_path(graph, 0, 0, 23.00,  135,  45, 15)
    arc_r2_1= add_arc_path(graph, 0, 0, 16.75,   45, -45, 15)
    arc_r2_2= add_arc_path(graph, 0, 0, 23.00,   45, -45, 15)
    arc_r3_1= add_arc_path(graph, 0, 0, 16.75,  -45,-135, 15)
    arc_r3_2= add_arc_path(graph, 0, 0, 23.00,  -45,-135, 15)
    arc_r4_1= add_arc_path(graph, 0, 0, 16.75, -135,-225, 15)
    arc_r4_2= add_arc_path(graph, 0, 0, 23.00, -135,-225, 15)
    arc_tr37= add_arc_path(graph, 120.25, 0, 10.5,  160,-160, 15)
    arc_tr36= add_arc_path(graph, 120.50, 0, 14.0,  150,-150, 15)

    graph.connect_nodes( 0, 20); graph.connect_nodes(20, 22); graph.connect_nodes(20,  2)
    graph.connect_nodes(22, 24); graph.connect_nodes(24,  6); graph.connect_nodes( 4, 25)
    graph.connect_nodes(25,  6); graph.connect_nodes(25, 23); graph.connect_nodes(23, 21)
    graph.connect_nodes(21,  2); graph.connect_nodes( 1,  3); graph.connect_nodes( 5,  7)
    graph.connect_nodes(27, 17); graph.connect_nodes(26, 32); graph.connect_nodes(32, 16)
    graph.connect_nodes(32, 34); graph.connect_nodes(35, 33); graph.connect_nodes(33, 16)
    graph.connect_nodes(18, 36); graph.connect_nodes(19, 37); graph.connect_nodes(39,  9)
    graph.connect_nodes(38,  8); graph.connect_nodes(11, 29); graph.connect_nodes(10, 43)
    graph.connect_nodes(43, 51); graph.connect_nodes(43, 28); graph.connect_nodes(50, 42)
    graph.connect_nodes(42, 28); graph.connect_nodes(31, 13); graph.connect_nodes(30, 40)
    graph.connect_nodes(40, 12); graph.connect_nodes(40, 48); graph.connect_nodes(48, 46)
    graph.connect_nodes(46, 44); graph.connect_nodes(15, 45); graph.connect_nodes(14, 47)
    graph.connect_nodes(47, 44); graph.connect_nodes(47, 49); graph.connect_nodes(49, 41)
    graph.connect_nodes(41, 12)

    graph.connect_nodes(2, arc2_1[0]);   graph.connect_nodes(arc2_1[1], arc2_2[0]);   graph.connect_nodes(arc2_2[1], 4)
    graph.connect_nodes(3, arc3_1[0]);   graph.connect_nodes(arc3_1[1], arc3_2[0]);   graph.connect_nodes(arc3_2[1], 5)
    graph.connect_nodes(16, arc16_1[0]); graph.connect_nodes(arc16_1[1], arc16_2[0]); graph.connect_nodes(arc16_2[1], 18)
    graph.connect_nodes(17, arc17_1[0]); graph.connect_nodes(arc17_1[1], arc17_2[0]); graph.connect_nodes(arc17_2[1], 19)
    graph.connect_nodes(8, arc8_1[0]);   graph.connect_nodes(arc8_1[1], arc8_2[0]);   graph.connect_nodes(arc8_2[1], 10)
    graph.connect_nodes(9, arc9_1[0]);   graph.connect_nodes(arc9_1[1], arc9_2[0]);   graph.connect_nodes(arc9_2[1], 11)
    graph.connect_nodes(12, arc12_1[0]); graph.connect_nodes(arc12_1[1], arc12_2[0]); graph.connect_nodes(arc12_2[1], 14)
    graph.connect_nodes(13, arc13_1[0]); graph.connect_nodes(arc13_1[1], arc13_2[0]); graph.connect_nodes(arc13_2[1], 15)

    graph.connect_nodes(arc2_1[1],  arc_r1_2[0]); graph.connect_nodes(arc_r1_2[1], arc16_2[0]); graph.connect_nodes(arc_r1_2[1], arc_r2_2[0])
    graph.connect_nodes(arc3_1[1],  arc_r1_1[0]); graph.connect_nodes(arc_r1_1[1], arc17_2[0]); graph.connect_nodes(arc_r1_1[1], arc_r2_1[0])
    graph.connect_nodes(arc16_1[1], arc_r2_2[0]); graph.connect_nodes(arc_r2_2[1],  arc8_2[0]); graph.connect_nodes(arc_r2_2[1], arc_r3_2[0])
    graph.connect_nodes(arc17_1[1], arc_r2_1[0]); graph.connect_nodes(arc_r2_1[1],  arc9_2[0]); graph.connect_nodes(arc_r2_1[1], arc_r3_1[0])
    graph.connect_nodes(arc8_1[1],  arc_r3_2[0]); graph.connect_nodes(arc_r3_2[1], arc12_2[0]); graph.connect_nodes(arc_r3_2[1], arc_r4_2[0])
    graph.connect_nodes(arc9_1[1],  arc_r3_1[0]); graph.connect_nodes(arc_r3_1[1], arc13_2[0]); graph.connect_nodes(arc_r3_1[1], arc_r4_1[0])
    graph.connect_nodes(arc12_1[1], arc_r4_2[0]); graph.connect_nodes(arc_r4_2[1],  arc2_2[0]); graph.connect_nodes(arc_r4_2[1], arc_r1_2[0])
    graph.connect_nodes(arc13_1[1], arc_r4_1[0]); graph.connect_nodes(arc_r4_1[1],  arc3_2[0]); graph.connect_nodes(arc_r4_1[1], arc_r1_1[0])

    graph.connect_nodes(36, arc_tr36[0]); graph.connect_nodes(arc_tr36[1], 38)
    graph.connect_nodes(37, arc_tr37[0]); graph.connect_nodes(arc_tr37[1], 39)

    graph.set_teleport_target( 6, 30); graph.set_teleport_target( 7, 31)
    graph.set_teleport_target(29, 26); graph.set_teleport_target(28, 27)
    graph.set_teleport_target(44, 50); graph.set_teleport_target(45, 35)
    graph.set_teleport_target(34,  0); graph.set_teleport_target(51,  1)
