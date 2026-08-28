# Flappy Bird Clone - Enhanced Edition

A visually rich, highly animated Flappy Bird clone built with Python and Pygame — no external image or sound files required, everything is drawn and synthesized procedurally at runtime.

## Features

### Gameplay
- **Gravity Physics**: Realistic falling with constant gravity and squash & stretch
- **Jump Mechanics**: Press SPACE / UP, or click, to jump
- **Procedural Pipes**: Randomly generated pipes with variable gaps
- **Progressive Difficulty**: Pipes gradually speed up and the gap tightens as your score rises
- **Collision Detection**: A slightly forgiving hitbox keeps things fair
- **Score System**: 1 point per pipe passed, with a persistent high score saved to `highscore.txt`

### Visuals & Animation
- **Parallax Sky**: Gradient sky, a glowing sun, and two layers of drifting clouds
- **Rolling Hills**: Two wavy silhouette layers scrolling at different speeds
- **Scrolling Ground**: Textured dirt and grass with a wavy edge
- **Animated Bird**: Procedurally drawn with wing-flap animation, momentum-based rotation, squash & stretch, a blinking eye, and a glowing motion trail
- **3D-Style Pipes**: Gradient-shaded bodies with beveled, highlighted caps
- **Particle Effects**: Feather bursts on flap, an explosive feather/spark burst on death, and sparkles on scoring
- **Screen Shake & Flash**: Punchy impact feedback when you crash
- **Animated UI**: A bouncing outlined title, a hovering demo bird on the menu, an elastic pop-in game-over panel, an animated medal (bronze/silver/gold/platinum), and a "NEW BEST!" celebration
- **Cinematic Vignette**: A subtle edge-darkening overlay ties the whole scene together

### Audio
- **Procedural Sound Effects**: Flap, score, hit, and menu-swoosh sounds are synthesized in code (no audio assets) and degrade gracefully to silence if no audio device is available

## Requirements

- Python 3.7+
- Pygame 2.1.0+

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

## How to Play

1. Run the game:
```bash
python flappy_bird.py
```

2. **Menu Screen**: Press SPACE, UP, or click to start the game
3. **During Game**:
   - Press SPACE / UP, or click, to make the bird jump
   - Avoid hitting the pipes, the ground, and the top of the screen
   - Try to beat your best score!
4. **Game Over**: A results panel shows your score, medal, and best score. Press SPACE to return to the menu (a brief moment after the panel appears, so you can't skip it by accident).

## Game Controls

- **SPACE / UP / Left-Click**: Jump / Start / Return to Menu
- **CLOSE WINDOW**: Exit game

## Game Mechanics

- **Gravity**: Bird constantly falls with 0.6 pixels/frame² acceleration
- **Jump**: Pressing SPACE gives the bird a velocity of -12 pixels/frame (upward)
- **Pipes**:
  - Spawn roughly every 100 frames at the right edge of the screen
  - Move left, speeding up gradually as your score increases
  - Have a gap that starts at 150 pixels and gradually narrows (down to 105px) as you score more
- **Scoring**: 1 point awarded for each pipe completely passed
- **Medals**: Bronze at 5, Silver at 15, Gold at 30, Platinum at 50
- **High Score**: Automatically saved to `highscore.txt` next to the script

## Game Parameters

You can adjust these values in `flappy_bird.py` to customize difficulty:

```python
GRAVITY = 0.6              # Acceleration due to gravity
JUMP_STRENGTH = -12        # Upward velocity when jumping
PIPE_WIDTH = 80            # Width of each pipe
PIPE_GAP = 150             # Base size of the gap between top and bottom pipe
PIPE_SPEED = 5             # Base speed at which pipes move left
PIPE_SPAWN_INTERVAL = 100  # Frames between pipe spawns
```

## Code Structure

- **Particle / ParticleSystem**: Lightweight particle effects (flap puffs, death bursts, score sparkles)
- **FloatingText**: Pop-in/fade-out score text (e.g. "+1")
- **Cloud / Background**: Parallax sky, sun glow, clouds, and hills
- **Ground**: Scrolling textured ground
- **Bird**: Player-controlled bird with full procedural animation
- **Pipe**: Gradient-shaded obstacle pipes with beveled caps
- **Game**: Handles the state machine (menu / playing / game over), physics, collisions, rendering, screen shake, and sound

Enjoy the game!
