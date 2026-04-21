# TRAFFIC CORE — Python 3D (PyOpenGL + Pygame)
> Simulation 3D identique au projet C++/Raylib, traduite en Python

## Installation

```bash
pip install pygame PyOpenGL PyOpenGL_accelerate
```

## Lancement

```bash
cd src
python main.py
```

## Structure

```
src/
├── main.py              ← Point d'entrée + boucle OpenGL
├── config.py            ← Configuration globale
├── renderer3d.py        ← Moteur 3D : Camera3D, DrawCube, DrawCylinder...
├── vehicle.py           ← Véhicules 3D (Car, Bus, Truck, Taxi, Police, Moto)
├── basicmap3d.py        ← Carte 3D (routes, giratoire, trottoirs, passages piétons)
├── simulation3d.py      ← Moteur central de simulation
├── traffic_manager3d.py ← Logique de trafic (évitement, file, freinages)
├── spawner3d.py         ← Création des véhicules
├── interface3d.py       ← Menus 2D + HUD rendus par-dessus OpenGL
├── roadgraph.py         ← Graphe routier (inchangé)
└── config.py            ← Configuration (inchangé)
```

## Contrôles

| Touche | Action |
|--------|--------|
| WASD   | Déplacer la caméra |
| P      | Pause / Reprendre  |
| ← →    | Ajuster vitesse simulation (pendant pause) |
| N      | Afficher/Cacher les noeuds du graphe |
| ESC    | Retour au menu principal |
| Clic   | Force Move sur un véhicule |

## Correspondance C++/Raylib → Python/OpenGL

| Raylib C++         | Python PyOpenGL           |
|--------------------|---------------------------|
| `InitWindow()`     | `pygame.display.set_mode(DOUBLEBUF\|OPENGL)` |
| `BeginMode3D()`    | `begin_3d(camera, w, h)`  |
| `EndMode3D()`      | `end_3d()`                |
| `DrawCube()`       | `draw_cube_centered()`    |
| `DrawCylinder()`   | `draw_cylinder()`         |
| `DrawPlane()`      | `draw_plane()`            |
| `rlPushMatrix()`   | `glPushMatrix()`          |
| `rlRotatef()`      | `glRotatef()`             |
| `Camera3D`         | `Camera3D` + `gluLookAt()`|
| `GetFrameTime()`   | `clock.tick(60)/1000`     |
