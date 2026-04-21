# =============================================================================
#  renderer3d.py  —  Moteur de rendu 3D OpenGL
#  Équivalent de BeginMode3D / EndMode3D de Raylib
#  Fournit caméra 3D perspective + fonctions de dessin 3D (cubes, cylindres...)
# =============================================================================

import math
import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *


# =============================================================================
#  Camera3D  —  Équivalent de Camera3D Raylib
# =============================================================================
class Camera3D:
    def __init__(self):
        # Position caméra — identique à C++ (130, 100, 130) mais cible ajustée
        self.pos_x   =  80.0
        self.pos_y   =  70.0
        self.pos_z   =  80.0
        # Point cible (centre de la carte)
        self.target_x = 0.0
        self.target_y = 0.0
        self.target_z = 0.0
        # FOV identique au C++
        self.fovy = 45.0

    def apply(self, screen_w: int, screen_h: int):
        """Configure la projection et la vue OpenGL."""
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(self.fovy, screen_w / screen_h, 0.1, 2000.0)

        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        gluLookAt(
            self.pos_x,   self.pos_y,   self.pos_z,
            self.target_x, self.target_y, self.target_z,
            0.0, 1.0, 0.0
        )

    def move(self, dx: float, dz: float):
        self.pos_x    += dx
        self.target_x += dx
        self.pos_z    += dz
        self.target_z += dz


# =============================================================================
#  Fonctions de dessin 3D  —  équivalents des DrawCube, DrawCylinder Raylib
# =============================================================================

def set_color(r, g, b, a=255):
    glColor4f(r / 255, g / 255, b / 255, a / 255)


def draw_cube(cx, cy, cz, w, h, d, color):
    """DrawCube équivalent — centré en (cx, cy, cz), dimensions w×h×d."""
    r, g, b = color[0], color[1], color[2]
    a = color[3] if len(color) > 3 else 255
    glColor4f(r/255, g/255, b/255, a/255)

    x1, x2 = cx - w/2, cx + w/2
    y1, y2 = cy,        cy + h
    z1, z2 = cz - d/2, cz + d/2

    glBegin(GL_QUADS)
    # Top
    glNormal3f(0, 1, 0)
    glVertex3f(x1, y2, z1); glVertex3f(x2, y2, z1)
    glVertex3f(x2, y2, z2); glVertex3f(x1, y2, z2)
    # Bottom
    glNormal3f(0, -1, 0)
    glVertex3f(x1, y1, z1); glVertex3f(x1, y1, z2)
    glVertex3f(x2, y1, z2); glVertex3f(x2, y1, z1)
    # Front
    glNormal3f(0, 0, 1)
    glVertex3f(x1, y1, z2); glVertex3f(x2, y1, z2)
    glVertex3f(x2, y2, z2); glVertex3f(x1, y2, z2)
    # Back
    glNormal3f(0, 0, -1)
    glVertex3f(x1, y1, z1); glVertex3f(x1, y2, z1)
    glVertex3f(x2, y2, z1); glVertex3f(x2, y1, z1)
    # Right
    glNormal3f(1, 0, 0)
    glVertex3f(x2, y1, z1); glVertex3f(x2, y2, z1)
    glVertex3f(x2, y2, z2); glVertex3f(x2, y1, z2)
    # Left
    glNormal3f(-1, 0, 0)
    glVertex3f(x1, y1, z1); glVertex3f(x1, y1, z2)
    glVertex3f(x1, y2, z2); glVertex3f(x1, y2, z1)
    glEnd()


def draw_cube_centered(cx, cy, cz, w, h, d, color):
    """Cube centré en Y aussi (comme DrawCube de Raylib avec y=centre)."""
    r, g, b = color[0], color[1], color[2]
    a = color[3] if len(color) > 3 else 255
    glColor4f(r/255, g/255, b/255, a/255)

    x1, x2 = cx - w/2, cx + w/2
    y1, y2 = cy - h/2, cy + h/2
    z1, z2 = cz - d/2, cz + d/2

    glBegin(GL_QUADS)
    glNormal3f(0, 1, 0);  glVertex3f(x1,y2,z1); glVertex3f(x2,y2,z1); glVertex3f(x2,y2,z2); glVertex3f(x1,y2,z2)
    glNormal3f(0,-1, 0);  glVertex3f(x1,y1,z1); glVertex3f(x1,y1,z2); glVertex3f(x2,y1,z2); glVertex3f(x2,y1,z1)
    glNormal3f(0, 0, 1);  glVertex3f(x1,y1,z2); glVertex3f(x2,y1,z2); glVertex3f(x2,y2,z2); glVertex3f(x1,y2,z2)
    glNormal3f(0, 0,-1);  glVertex3f(x1,y1,z1); glVertex3f(x1,y2,z1); glVertex3f(x2,y2,z1); glVertex3f(x2,y1,z1)
    glNormal3f(1, 0, 0);  glVertex3f(x2,y1,z1); glVertex3f(x2,y2,z1); glVertex3f(x2,y2,z2); glVertex3f(x2,y1,z2)
    glNormal3f(-1,0, 0);  glVertex3f(x1,y1,z1); glVertex3f(x1,y1,z2); glVertex3f(x1,y2,z2); glVertex3f(x1,y2,z1)
    glEnd()


def draw_cube_wires(cx, cy, cz, w, h, d, color):
    """Contour du cube en lignes."""
    r, g, b = color[0], color[1], color[2]
    glColor3f(r/255, g/255, b/255)
    x1, x2 = cx - w/2, cx + w/2
    y1, y2 = cy - h/2, cy + h/2
    z1, z2 = cz - d/2, cz + d/2
    glBegin(GL_LINE_LOOP)
    glVertex3f(x1,y1,z1); glVertex3f(x2,y1,z1); glVertex3f(x2,y2,z1); glVertex3f(x1,y2,z1)
    glEnd()
    glBegin(GL_LINE_LOOP)
    glVertex3f(x1,y1,z2); glVertex3f(x2,y1,z2); glVertex3f(x2,y2,z2); glVertex3f(x1,y2,z2)
    glEnd()
    glBegin(GL_LINES)
    glVertex3f(x1,y1,z1); glVertex3f(x1,y1,z2)
    glVertex3f(x2,y1,z1); glVertex3f(x2,y1,z2)
    glVertex3f(x2,y2,z1); glVertex3f(x2,y2,z2)
    glVertex3f(x1,y2,z1); glVertex3f(x1,y2,z2)
    glEnd()


def draw_plane(cx, cy, cz, w, d, color):
    """Plan plat (sol)."""
    r, g, b = color[0], color[1], color[2]
    glColor3f(r/255, g/255, b/255)
    x1, x2 = cx - w/2, cx + w/2
    z1, z2 = cz - d/2, cz + d/2
    glBegin(GL_QUADS)
    glNormal3f(0, 1, 0)
    glVertex3f(x1, cy, z1); glVertex3f(x2, cy, z1)
    glVertex3f(x2, cy, z2); glVertex3f(x1, cy, z2)
    glEnd()


def draw_cylinder(cx, cy, cz, radius, height, segments, color):
    """Cylindre vertical centré en (cx, cy, cz)."""
    r, g, b = color[0], color[1], color[2]
    glColor3f(r/255, g/255, b/255)
    step = 2 * math.pi / segments
    # Corps latéral
    glBegin(GL_QUAD_STRIP)
    for i in range(segments + 1):
        angle = i * step
        x = cx + math.cos(angle) * radius
        z = cz + math.sin(angle) * radius
        glNormal3f(math.cos(angle), 0, math.sin(angle))
        glVertex3f(x, cy,          z)
        glVertex3f(x, cy + height, z)
    glEnd()
    # Disque haut
    glBegin(GL_TRIANGLE_FAN)
    glNormal3f(0, 1, 0)
    glVertex3f(cx, cy + height, cz)
    for i in range(segments + 1):
        angle = i * step
        glVertex3f(cx + math.cos(angle)*radius, cy + height, cz + math.sin(angle)*radius)
    glEnd()
    # Disque bas
    glBegin(GL_TRIANGLE_FAN)
    glNormal3f(0, -1, 0)
    glVertex3f(cx, cy, cz)
    for i in range(segments + 1):
        angle = -i * step
        glVertex3f(cx + math.cos(angle)*radius, cy, cz + math.sin(angle)*radius)
    glEnd()


def draw_wheel(cx, cy, cz, radius=0.3, width=0.4):
    """Roue de véhicule (cylindre couché sur le côté)."""
    BLACK = (20, 20, 20)
    glPushMatrix()
    glTranslatef(cx, cy, cz)
    glRotatef(90, 0, 0, 1)   # Rotation pour coucher le cylindre
    draw_cylinder(0, -width/2, 0, radius, width, 12, BLACK)
    # Enjoliveur gris clair
    glColor3f(0.7, 0.7, 0.7)
    glBegin(GL_TRIANGLE_FAN)
    glVertex3f(0, width/2 + 0.01, 0)
    for i in range(9):
        a = i * 2*math.pi/8
        glVertex3f(math.cos(a)*radius*0.5, width/2+0.01, math.sin(a)*radius*0.5)
    glEnd()
    glPopMatrix()


def draw_sphere(cx, cy, cz, radius, color, slices=12):
    """Sphère (pour les noeuds du graphe)."""
    r, g, b = color[0], color[1], color[2]
    glColor3f(r/255, g/255, b/255)
    glPushMatrix()
    glTranslatef(cx, cy, cz)
    quad = gluNewQuadric()
    gluSphere(quad, radius, slices, slices)
    gluDeleteQuadric(quad)
    glPopMatrix()


def setup_lighting():
    """Configure l'éclairage OpenGL (équivalent de l'éclairage Raylib)."""
    glEnable(GL_LIGHTING)
    glEnable(GL_LIGHT0)
    glEnable(GL_COLOR_MATERIAL)
    glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)

    glLightfv(GL_LIGHT0, GL_POSITION,  [200.0, 300.0, 200.0, 1.0])
    glLightfv(GL_LIGHT0, GL_AMBIENT,   [0.4, 0.4, 0.4, 1.0])
    glLightfv(GL_LIGHT0, GL_DIFFUSE,   [0.8, 0.8, 0.8, 1.0])
    glLightfv(GL_LIGHT0, GL_SPECULAR,  [0.2, 0.2, 0.2, 1.0])


def begin_3d(camera: Camera3D, screen_w: int, screen_h: int):
    """Début du rendu 3D — équivalent de BeginMode3D()."""
    glViewport(0, 0, screen_w, screen_h)
    glEnable(GL_DEPTH_TEST)
    camera.apply(screen_w, screen_h)
    setup_lighting()


def end_3d():
    """Fin du rendu 3D — équivalent de EndMode3D()."""
    glDisable(GL_LIGHTING)
    glDisable(GL_DEPTH_TEST)
    # Préparer pour rendu 2D HUD
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
