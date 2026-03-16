from __future__ import annotations
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
from PIL import Image, ImageTk

from tournament import Tournament

SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}
IMG_MAX = 420  # max width or height for each displayed image
BG = "#1e1e2e"
FG = "#cdd6f4"
ACCENT = "#89b4fa"
BTN_BG = "#313244"
BTN_ACTIVE = "#45475a"
WINNER_COLOR = "#a6e3a1"


def _load_images_from_path(folder: str, count: int | None) -> list[str]:
    folder_path = Path(folder)
    if not folder_path.is_dir():
        raise ValueError(f"Not a valid directory:\n{folder}")

    paths = [
        str(p) for p in sorted(folder_path.iterdir())
        if p.suffix.lower() in SUPPORTED_EXTS
    ]

    if len(paths) < 2:
        raise ValueError(
            f"Found only {len(paths)} supported image(s) in the folder.\n"
            "Need at least 2."
        )

    if count is not None:
        if count < 2 or count > 1024:
            raise ValueError("Count must be between 2 and 1024.")
        if count > len(paths):
            raise ValueError(
                f"You asked for {count} images but only {len(paths)} "
                "supported images were found."
            )
        paths = paths[:count]
    else:
        paths = paths[:1024]

    return paths


def _fit_image(path: str, max_size: int) -> ImageTk.PhotoImage:
    img = Image.open(path)
    img.thumbnail((max_size, max_size), Image.LANCZOS)
    return ImageTk.PhotoImage(img)


# ---------------------------------------------------------------------------
# Main application
# ---------------------------------------------------------------------------

class FavoriteDeciderApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Favorite Decider")
        self.configure(bg=BG)
        self.resizable(True, True)
        self._current_frame: tk.Frame | None = None
        self._show_setup()

    def _swap(self, frame: tk.Frame):
        if self._current_frame is not None:
            self._current_frame.destroy()
        self._current_frame = frame
        frame.pack(fill="both", expand=True)

    # -----------------------------------------------------------------------
    # Screen: Setup
    # -----------------------------------------------------------------------

    def _show_setup(self):
        frame = tk.Frame(self, bg=BG, padx=40, pady=40)

        tk.Label(frame, text="Favorite Decider", font=("Helvetica", 28, "bold"),
                 bg=BG, fg=ACCENT).pack(pady=(0, 30))

        # Folder row
        folder_var = tk.StringVar()
        tk.Label(frame, text="Image folder:", font=("Helvetica", 13),
                 bg=BG, fg=FG).pack(anchor="w")

        folder_row = tk.Frame(frame, bg=BG)
        folder_row.pack(fill="x", pady=(4, 16))
        folder_entry = tk.Entry(folder_row, textvariable=folder_var,
                                font=("Helvetica", 12), bg=BTN_BG, fg=FG,
                                insertbackground=FG, relief="flat", bd=6)
        folder_entry.pack(side="left", fill="x", expand=True)

        def browse():
            d = filedialog.askdirectory(title="Select image folder")
            if d:
                folder_var.set(d)

        tk.Button(folder_row, text="Browse", command=browse,
                  bg=BTN_BG, fg=FG, activebackground=BTN_ACTIVE,
                  relief="flat", padx=10, font=("Helvetica", 12)).pack(side="left", padx=(8, 0))

        # Count row
        tk.Label(frame, text="Number of images (2–1024, leave blank for all):",
                 font=("Helvetica", 13), bg=BG, fg=FG).pack(anchor="w")

        count_var = tk.StringVar()
        tk.Entry(frame, textvariable=count_var, font=("Helvetica", 12),
                 bg=BTN_BG, fg=FG, insertbackground=FG, relief="flat", bd=6,
                 width=10).pack(anchor="w", pady=(4, 24))

        def start():
            folder = folder_var.get().strip().strip("'\"").strip()
            raw_count = count_var.get().strip()
            count = None
            if raw_count:
                try:
                    count = int(raw_count)
                except ValueError:
                    messagebox.showerror("Invalid input", "Count must be a whole number.")
                    return
            try:
                paths = _load_images_from_path(folder, count)
            except ValueError as e:
                messagebox.showerror("Error", str(e))
                return

            tournament = Tournament(paths)
            self._show_match(tournament)

        tk.Button(frame, text="Start Tournament", command=start,
                  bg=ACCENT, fg=BG, activebackground="#74c7ec",
                  relief="flat", padx=20, pady=10,
                  font=("Helvetica", 14, "bold")).pack()

        self._swap(frame)

    # -----------------------------------------------------------------------
    # Screen: Match
    # -----------------------------------------------------------------------

    def _show_match(self, tournament: Tournament):
        if tournament.is_finished:
            self._show_winner(tournament.winner)
            return

        if tournament.is_round_over:
            tournament.advance_round()
            if tournament.is_finished:
                self._show_winner(tournament.winner)
                return

        left_path, right_path = tournament.current_pair()

        frame = tk.Frame(self, bg=BG)

        # Round label
        round_label_text = (
            f"{tournament.round_label}  —  "
            f"Match {tournament.current_match_number} / {tournament.total_matches}"
        )
        tk.Label(frame, text=round_label_text, font=("Helvetica", 18, "bold"),
                 bg=BG, fg=ACCENT).pack(pady=(20, 10))

        tk.Label(frame, text="Click the image you prefer",
                 font=("Helvetica", 12), bg=BG, fg=FG).pack(pady=(0, 16))

        # Images row
        img_row = tk.Frame(frame, bg=BG)
        img_row.pack(padx=30, pady=10)

        # Keep references so GC doesn't collect them
        frame._photo_refs = []

        def make_pick(winner_path, loser_path):
            tournament.pick(winner_path)
            self._show_match(tournament)

        for path in (left_path, right_path):
            card = tk.Frame(img_row, bg=BTN_BG, bd=0, relief="flat",
                            cursor="hand2")
            card.pack(side="left", padx=20, pady=10)

            try:
                photo = _fit_image(path, IMG_MAX)
            except Exception:
                photo = None

            other = right_path if path == left_path else left_path

            if photo:
                frame._photo_refs.append(photo)
                lbl = tk.Label(card, image=photo, bg=BTN_BG, cursor="hand2",
                               relief="flat", bd=0)
                lbl.pack(padx=10, pady=10)
                lbl.bind("<Button-1>", lambda e, p=path, o=other: make_pick(p, o))
                lbl.bind("<Enter>", lambda e, c=card: c.configure(bg=BTN_ACTIVE))
                lbl.bind("<Leave>", lambda e, c=card: c.configure(bg=BTN_BG))
            else:
                tk.Label(card, text="(cannot load)", bg=BTN_BG, fg=FG,
                         font=("Helvetica", 12), width=20, height=10).pack(padx=10, pady=10)

            name_lbl = tk.Label(card, text=Path(path).name,
                                font=("Helvetica", 10), bg=BTN_BG, fg=FG,
                                wraplength=IMG_MAX)
            name_lbl.pack(padx=10, pady=(0, 10))

            card.bind("<Button-1>", lambda e, p=path, o=other: make_pick(p, o))

        self._swap(frame)

    # -----------------------------------------------------------------------
    # Screen: Winner
    # -----------------------------------------------------------------------

    def _show_winner(self, path: str):
        frame = tk.Frame(self, bg=BG, padx=40, pady=40)

        tk.Label(frame, text="Winner!", font=("Helvetica", 32, "bold"),
                 bg=BG, fg=WINNER_COLOR).pack(pady=(0, 20))

        try:
            photo = _fit_image(path, 600)
            frame._photo_ref = photo
            tk.Label(frame, image=photo, bg=BG, relief="flat", bd=0).pack()
        except Exception:
            tk.Label(frame, text="(cannot load image)", bg=BG, fg=FG,
                     font=("Helvetica", 14)).pack()

        tk.Label(frame, text=Path(path).name,
                 font=("Helvetica", 13), bg=BG, fg=FG,
                 wraplength=700).pack(pady=(16, 24))

        def play_again():
            self._show_setup()

        tk.Button(frame, text="Play Again", command=play_again,
                  bg=ACCENT, fg=BG, activebackground="#74c7ec",
                  relief="flat", padx=20, pady=10,
                  font=("Helvetica", 14, "bold")).pack()

        self._swap(frame)
