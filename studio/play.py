"""Local Forge studio player. Run from the Forge root with python -m studio.play."""

import argparse
from importlib import import_module
from types import ModuleType

import numpy as np

try:
    import tkinter as tk
    from tkinter import ttk
except ImportError:
    tk = None  # Keep --help and the player logic available without Tk.


from studio.catalog import CATALOG, CLOCK_GAMES, GAMES, STARTERS

ACTION_KEYS = "0123456789abcdefghijklmoqstuwxyz"  # Reserve N, P, R and V.


class Session:
    """One manual action per step, or one queued action per clock pulse."""

    def __init__(self, module: ModuleType, seed: int, continuous: bool):
        self.module = module
        self.continuous = continuous
        self.neutral = getattr(module, "NEUTRAL", 0)
        self.style = 0
        self.reset(seed)

    def reset(self, seed: int) -> None:
        self.pause()
        self.seed = seed
        self.game = self.module.Game(seed)

    def pause(self) -> None:
        self.running = False
        self.pending = self.neutral

    def toggle_clock(self) -> None:
        if self.running:
            self.pause()
        elif self.continuous and not self.game.done:
            self.running = True

    def toggle_style(self) -> None:
        self.pause()
        self.style = 1 - self.style

    def act(self, action: int) -> None:
        if self.game.done:
            return
        if self.running:
            self.pending = action
        else:
            self.game.step(action)

    def pulse(self) -> None:
        if self.running:
            self.game.step(self.pending)
            self.pending = self.neutral
            if self.game.done:
                self.pause()


def fit_ppm(rgb: np.ndarray, width: int, height: int) -> bytes:
    """Scale an RGB frame to fit the viewport, keeping hard pixel edges."""
    rows, cols = rgb.shape[:2]
    scale = min(width / cols, height / rows)
    w, h = max(1, round(cols * scale)), max(1, round(rows * scale))
    x = np.arange(w) * cols // w
    y = np.arange(h) * rows // h
    return f"P6\n{w} {h}\n255\n".encode() + rgb[y[:, None], x].tobytes()


class Player:
    def __init__(self, root, slug: str, seed: int):
        self.root = root
        root.title("Forge Studio")
        width = min(1280, int(root.winfo_screenwidth() * 0.92))
        height = min(820, int(root.winfo_screenheight() * 0.86))
        root.geometry(f"{width}x{height}")
        root.minsize(min(width, 720), min(height, 420))
        self.timer = None
        self.rate = tk.IntVar(value=4)
        self.modules = {name: import_module(f"studio.{name}") for name in GAMES}
        self.choice = tk.StringVar(value=slug)

        bar = ttk.Frame(root, padding=6)
        bar.pack(fill="x")
        self.titles = {m.TITLE: k for k, m in self.modules.items()}
        ttk.Label(bar, text="Game").pack(side="left", padx=4)
        self.picker = ttk.Combobox(bar, values=list(self.titles), state="readonly",
                                   width=max(map(len, self.titles)) + 3, postcommand=self.pause)
        self.picker.pack(side="left", padx=4)
        self.picker.bind("<<ComboboxSelected>>", self.pick_game)
        self.level = ttk.Combobox(bar, state="readonly", width=14, postcommand=self.pause,
                                  values=("All levels", "Elementary", "Intermediate", "Advanced"))
        self.level.current(0)
        self.level.pack(side="left")
        self.level.bind("<<ComboboxSelected>>", self.filter_games)
        ttk.Button(bar, text="Next seed [N]", command=self.next_seed).pack(side="right")
        ttk.Button(bar, text="Reset [R]", command=self.reset).pack(side="right", padx=4)
        self.status = ttk.Label(root, padding=8, font="TkHeadingFont")
        self.status.pack(side="bottom", fill="x")

        # Scroll the instructions and controls independently on short displays.
        scroll = ttk.Scrollbar(root)
        scroll.pack(side="right", fill="y")
        self.sidebar = tk.Canvas(root, width=min(355, max(260, width // 3)),
                                 highlightthickness=0, yscrollcommand=scroll.set)
        self.sidebar.pack(side="right", fill="y")
        scroll.configure(command=self.sidebar.yview)
        self.panel = ttk.Frame(self.sidebar, padding=10)
        window = self.sidebar.create_window(0, 0, window=self.panel, anchor="nw")
        self.sidebar.bind("<Configure>", lambda e: self.sidebar.itemconfigure(window, width=e.width))
        self.panel.bind("<Configure>", lambda e: self.sidebar.configure(scrollregion=self.sidebar.bbox("all")))
        root.bind("<MouseWheel>", lambda e: self.sidebar.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        root.bind("<Button-4>", lambda e: self.sidebar.yview_scroll(-1, "units"))
        root.bind("<Button-5>", lambda e: self.sidebar.yview_scroll(1, "units"))

        self.screen = tk.Canvas(root, background="#121923", highlightthickness=0)
        self.screen.pack(fill="both", expand=True)
        self.image = self.screen.create_image(0, 0)
        self.screen.bind("<Configure>", self.draw)
        root.bind("<KeyPress>", self.key)
        root.bind("<FocusOut>", lambda e: root.after_idle(self.check_focus))
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.select(seed)

    def filter_games(self, event) -> None:
        level = self.level.get()
        options = [title for title, slug in self.titles.items()
                   if level == 'All levels' or CATALOG[slug].level == level]
        if not options:
            self.level.current(0)
            options = list(self.titles)
        self.picker.configure(values=options)
        if self.picker.get() not in options:
            self.picker.current(0)
            self.pick_game(event)

    def pick_game(self, event) -> None:
        self.choice.set(self.titles[self.picker.get()])
        self.switch_game()
        self.screen.focus_set()

    def switch_game(self) -> None:
        if self.modules[self.choice.get()] is not self.session.module:
            self.select(self.session.seed)

    def select(self, seed: int) -> None:
        slug = self.choice.get()
        module = self.modules[slug]
        self.picker.set(module.TITLE)
        self.root.title(f"Forge Studio — {module.TITLE}")
        self.session = Session(module, seed, slug in CLOCK_GAMES)
        for child in self.panel.winfo_children():
            child.destroy()
        self.style = ttk.Button(self.panel, command=self.toggle_style)
        self.style.pack(fill="x", pady=(0, 8))
        ttk.Label(self.panel, text=CATALOG[slug].level + " · How to play",
                  font="TkHeadingFont").pack(anchor="w", pady=(4, 2))
        wrap = int(self.sidebar.cget("width")) - 24
        ttk.Label(self.panel, text=CATALOG[slug].decision, wraplength=wrap).pack(fill="x", pady=(0, 4))
        ttk.Label(self.panel, text=module.HELP, wraplength=wrap, justify="left").pack(fill="x")
        instructions = "Click a move or press its key."
        if self.session.continuous:
            clock = ttk.Frame(self.panel)
            clock.pack(fill="x")
            self.run = ttk.Button(clock, command=self.toggle_clock)
            self.run.pack(side="left")
            for rate in (2, 4, 8):
                ttk.Radiobutton(clock, text=f"{rate} Hz", variable=self.rate, value=rate).pack(side="left")
            instructions += (" With clock on, the last input sets the next tick; otherwise "
                             f"{module.ACTIONS[self.session.neutral]}. Esc pauses.")
        ttk.Label(self.panel, text=instructions, wraplength=wrap).pack(fill="x", pady=8)
        actions = ttk.Frame(self.panel)
        actions.pack(fill="x")
        self.buttons = []
        for index, name in enumerate(module.ACTIONS):
            prefix = f"[{ACTION_KEYS[index].upper()}] " if index < len(ACTION_KEYS) else ""
            button = ttk.Button(actions, text=prefix + name, command=lambda i=index: self.act(i))
            self.buttons.append(button)
        widest = max(button.winfo_reqwidth() for button in self.buttons)
        columns = 2 if widest * 2 <= wrap else 1
        for column in range(columns):
            actions.columnconfigure(column, weight=1, uniform="action")
        for index, button in enumerate(self.buttons):
            button.grid(row=index // columns, column=index % columns, sticky="ew", padx=1, pady=1)
        self.sidebar.yview_moveto(0)
        self.refresh()

    def key(self, event) -> None:
        key = event.keysym.lower()
        commands = {"r": self.reset, "n": self.next_seed, "v": self.toggle_style,
                    "p": self.toggle_clock, "escape": self.pause}
        if key in commands:
            commands[key]()
        elif len(key) == 1 and key in ACTION_KEYS[:len(self.buttons)]:
            self.act(ACTION_KEYS.index(key))

    def reset(self) -> None:
        self.session.reset(self.session.seed)
        self.refresh()

    def next_seed(self) -> None:
        self.session.reset(self.session.seed + 1)
        self.refresh()

    def toggle_style(self) -> None:
        self.session.toggle_style()
        self.refresh()

    def act(self, index: int) -> None:
        self.session.act(index)
        self.refresh(render=not self.session.running)

    def toggle_clock(self) -> None:
        self.session.toggle_clock()
        self.refresh(render=False)

    def pulse(self) -> None:
        self.timer = None
        self.session.pulse()
        self.refresh()

    def check_focus(self) -> None:
        # The combobox popup is created by Tcl, not registered as a Python
        # widget. Only ask whether focus exists, without resolving its path.
        if not self.root.tk.call('focus', '-displayof', self.root):
            self.pause()

    def pause(self) -> None:
        self.session.pause()
        self.refresh(render=False)

    def close(self) -> None:
        self.pause()
        self.root.destroy()

    def refresh(self, render: bool = True) -> None:
        session = self.session
        module, game = session.module, session.game
        if not session.running and self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        if game.done:
            state = "WON" if game.won else "LOST"
        elif session.running:
            state = f"Running   /   Next: {module.ACTIONS[session.pending]}"
        else:
            state = "Paused · single step" if session.continuous else "Single step"
        self.status.configure(text=f"{state}      Seed {session.seed}      Tick {game.tick}/{module.LIMIT}"
                                   f"      Score {game.score:g}")
        self.style.configure(text=f"View: {module.STYLES[session.style]}   [V] Switch")
        if session.continuous:
            self.run.configure(text="Pause [P]" if session.running else "Run [P]",
                               state="disabled" if game.done else "normal")
        if render:
            for button in self.buttons:
                button.configure(state="disabled" if game.done else "normal")
            self.rgb = game.render(session.style)
            self.draw()
        # A queued input must not defer the next pulse or start a second timer.
        if session.running and self.timer is None:
            self.timer = self.root.after(round(1000 / self.rate.get()), self.pulse)

    def draw(self, event=None) -> None:
        width, height = self.screen.winfo_width(), self.screen.winfo_height()
        self.photo = tk.PhotoImage(data=fit_ppm(self.rgb, width, height), format="PPM")
        self.screen.coords(self.image, width // 2, height // 2)
        self.screen.itemconfigure(self.image, image=self.photo)


def main() -> None:
    parser = argparse.ArgumentParser(description="Play a local Forge studio game in a Tk window.")
    parser.add_argument("--game", choices=GAMES, default=GAMES[0], help="initial game")
    parser.add_argument("--seed", type=int, default=0, help="initial nonnegative seed (default: 0)")
    args = parser.parse_args()
    if args.seed < 0:
        parser.error("--seed must be nonnegative")
    if tk is None:
        parser.error("Tkinter is required for interactive play")
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        parser.error(f"Cannot open a Tk window: {exc}")
    Player(root, args.game, args.seed)
    root.mainloop()


if __name__ == "__main__":
    main()
