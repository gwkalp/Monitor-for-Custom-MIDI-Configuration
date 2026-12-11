# Stage Monitor for a Custom MIDI Pedal

A full-screen desktop app that listens to my [Arduino MIDI pedal](https://github.com/gwkalp/MIDI-Pedal-Controller-with-Arduino) and shows, in very large type, which amp is active and which effects are on. The pedal's own OLED is too small to read from across a stage; this runs on a laptop or monitor facing the player.

## What it shows

- **Active amp** (from Program Change messages), each in its own color
- **Drive, chorus/wah and delay** on/off states (from Control Change messages)
- **Live wah position** as a progress bar (CC 51)

When the amp changes, the effect indicators reset so the screen never shows a stale state.

## How it works

- `mido` opens the MIDI input port you pick from the drop-down.
- A background thread polls the port every 2 ms and puts messages on a queue.
- The UI thread drains up to 20 messages every 16 ms (about 60 fps) and updates the labels. MIDI reading never blocks the UI, and Tkinter is only touched from its own thread.

The CC numbers match the pedal's MIDI map. For drive, chorus and delay, the monitor reads value 0 as "on", matching how those controls are mapped in the plugin.

## Run

```sh
pip install customtkinter mido python-rtmidi
python app.py
```

Pick the pedal's MIDI port from the drop-down at the top. `a.cmd` is a Windows shortcut I use to start the app without a console window; edit its paths for your machine.

## Stack

Python · CustomTkinter · mido / python-rtmidi · threading + queue
