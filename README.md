# Math Sniper

![Math Sniper Logo](assets/images/icon.png)

> A fullscreen pixel-art shooter where every bullet is a math answer.

<p align="center">
  <img src="assets/images/app_mascot.png" width="220" alt="Math Sniper Mascot">
  <img src="assets/images/math_kids.png" width="360" alt="Math Kids">
</p>

## Overview

Math Sniper is a fullscreen Python game that turns math practice into an arcade sniper experience.
Players log in, choose a difficulty, then shoot moving answer bubbles in a popping pixel-art scope.
The game supports authentic board feel, score combos, and increasing math challenge as you level up.

## Highlights

- **Fullscreen arcade mode** with no minimize button
- **Login / signup system** with CSV-backed user storage
- **Difficulty-specific math questions** from EASY to EXTREME
- **Fallback offline generator** plus optional Groq AI question support
- **Dynamic target movement** driven by NumPy
- **Mascot and kids artwork** integrated into login and menu screens
- **Leaderboard, profile stats, and game summary** screens

## Screenshots

<p align="center">
  <img src="assets/test_images/login.png" width="380" alt="Login Screen">
  <img src="assets/test_images/main_menu.png" width="380" alt="Main Menu">
</p>

<p align="center">
  <img src="assets/test_images/game_page.png" width="380" alt="Gameplay">
  <img src="assets/test_images/level_up.png" width="380" alt="Level Up">
</p>

<p align="center">
  <img src="assets/test_images/leaderboard.png" width="380" alt="Leaderboard">
  <img src="assets/test_images/settings.png" width="380" alt="Settings">
</p>

## Install

Open PowerShell in `c:\Users\stusa\Desktop\math_sniper` and run:

```powershell
python3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python3 -m pip install -r requirements.txt
```

## Run

```powershell
python main.py
```

## Dependencies

- `pygame`
- `numpy`
- `pandas`

Optional:

- `groq` for AI question generation

## Asset setup

### Fonts

Place the following fonts in `assets/fonts/`:

- `PressStart2P-Regular.ttf`
- `Orbitron-Bold.ttf`

### Images

Recommended assets in `assets/images/`:

- `icon.png` — app logo
- `app_mascot.png` — mascot PNG with transparent background
- `math_kids.png` — math kids PNG with transparent background
- `bg_menu.png` — optional background for menus
- `crosshair.png` — optional custom cursor
- `splatter_r.png`, `splatter_g.png` — hit effects
- `skull.png`, `star_bonus.png` — special target icons

### Sounds

Optional audio files in `assets/sounds/`:

- `shoot.wav`
- `hit_correct.wav`
- `hit_wrong.wav`
- `level_up.wav`
- `game_over.wav`
- `countdown.wav`
- `bonus.wav`
- `combo.wav`
- `click.wav`
- `login.wav`

## Optional Groq API setup

To enable AI-generated questions, add a key to `data/settings.json`:

```json
{
  "groq_api_key": "gsk_your_key_here"
}
```

If the value is missing, the game automatically falls back to the local generator.

## Repo structure

```text
math_sniper/
├── main.py             # game engine and UI state machine
├── utils.py            # data, question generator, and helpers
├── requirements.txt    # Python dependencies
├── README.md           # project documentation
├── assets/
│   ├── fonts/          # game fonts
│   ├── images/         # logo, mascot, sprites
│   ├── sounds/         # audio effects and music
│   └── test_images/    # screenshot gallery assets
├── data/
│   ├── users.csv
│   ├── sessions.csv
│   ├── leaderboard.csv
│   ├── questions_cache.csv
│   └── settings.json
└── logs/               # runtime logs
```

## Notes

- The login and main menu use built-in mascot and math kids art when available.
- Missing optional assets are handled gracefully; the game still runs.
- `assets/test_images/` includes repository-ready screenshots for README previews.

## Customization

Want to brand your own version?

- Replace `assets/images/app_mascot.png` with your mascot
- Replace `assets/images/math_kids.png` with your own learner art
- Add more `assets/images/` sprites and backgrounds

---

Built with Python, pixel art, and math energy.
"# math-sniper" 
