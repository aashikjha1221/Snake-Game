# Better Snake (Pygame)

A polished Snake game with levels, pause, and persistent high score.

## Features
- Levels with evolving obstacles
- Dynamic speed increase
- Pause/Resume (Space/P)
- Restart (R) after game over
- Persistent high score in `highscore.txt`

## Controls
- Arrow Keys: Move
- Space or P: Pause/Resume
- R: Restart (when dead)
- Esc or Q: Quit

## Requirements
- Python 3.9+ (Windows)
- Pygame (see install instructions)

## Setup & Run
```powershell
# From folder: c:\Users\Hp\Desktop\chatbot
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
pip install -r requirements.txt
python snake.py
```

If the terminal blocks key input after closing the game window, press Ctrl+C once.

## Notes
- High score is stored in `highscore.txt` in the same folder.
- If the window is too large/small, you can adjust `WINDOW_WIDTH`, `WINDOW_HEIGHT`, and `GRID_SIZE` in `snake.py`.
