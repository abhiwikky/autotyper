# AUTOTYPER — Setup & Usage

## Install dependencies (one-time)

```
pip install pyautogui pynput
```

## Run

```
python autotyper.py
```

## How to use

1. **Paste your text** into the input box
2. Set **speed** (WPM) and **start delay**
3. Toggle **Human Mode** for natural-looking typing (typos + variable speed)
4. Toggle **Newline Key** between `ENTER` and `SHIFT+ENTER` depending on your target app
5. Click **START** — the window minimizes automatically
6. During the countdown, **click into your target app** where you want text typed
7. Leave that window focused until typing is complete
8. Press **ESC** to stop at any time

## Controls

| Control | Description |
|---|---|
| START button | Begins typing after the countdown |
| STOP button | Stops typing immediately |
| ESC key | Emergency stop, works from any app |
| CLEAR button | Clears the input text box |

## Tips

- Set a **3–5 second delay** so you have time to switch windows and place your cursor
- **Always on Top** keeps the autotyper visible while you set up your target window
- Typing goes to **whichever window is focused** — don't click elsewhere while it's running
- Use **SHIFT+ENTER** mode for apps like Slack or Teams where Enter sends a message
- The autotyper window **restores automatically** when typing finishes
