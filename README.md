# 3D Multiplayer FPS & Aim-Practice Arena

A 3D first-person shooter and aim-training simulation built from scratch in **Python** using **PyOpenGL (OpenGL / GLUT / GLU)** for **CSE423 (Computer Graphics)** at BRAC University—without using any external game engine.

## Key Features
- **Custom Collision & Ray-Casting:** 2D/3D AABB bounding-box wall collision detection (`Hit_check_aabb`) and 3D ray-casting (`trace_wall`) for line-of-sight occlusion and bullet/target hit detection.
- **Multiplayer Networking:** Real-time networked gameplay powered by Python `socket` and `threading`.
- **Weapon & Aim Mechanics:** Sniper zoom, fire-rate and reload state handling, and an interactive target-bubble practice mode with an optional auto-aim mode.

## Controls
- `W, A, S, D` — Move (Forward, Left, Backward, Right)
- `Mouse / Aim` — Look around
- `V` or `Left Click` — Shoot
- `Right Click` — Sniper Zoom
- `R` — Reload
- `C` — Toggle auto-aim (practice mode)

## Tech Stack
- **Language:** Python
- **Libraries:** `PyOpenGL` (`OpenGL.GL`, `OpenGL.GLUT`, `OpenGL.GLU`), `socket`, `threading`, `math`

## Running Locally
```bash
pip install PyOpenGL PyOpenGL_accelerate
python project.py
```
