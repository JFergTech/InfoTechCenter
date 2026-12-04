
import tkinter as tk
from datetime import datetime

# -----------------------------
# WINDOW SETTINGS
# -----------------------------

window = tk.Tk()
window.title("CAR OS - Welcome")
window.geometry("1100x700")
window.configure(bg="#080E18")

# -----------------------------
# COLORS
# -----------------------------

BACKGROUND = "#080E18"
PANEL = "#111D2D"
BLUE = "#00C8FF"
WHITE = "#FFFFFF"
GRAY = "#8495A9"

# -----------------------------
# TOP BAR
# -----------------------------

top_bar = tk.Frame(window, bg=BACKGROUND)
top_bar.pack(fill="x", padx=40, pady=25)

logo = tk.Label(
    top_bar,
    text="◆  DRIVE OS",
    font=("Arial", 18, "bold"),
    fg=BLUE,
    bg=BACKGROUND
)
logo.pack(side="left")

status = tk.Label(
    top_bar,
    text="● SYSTEM ONLINE",
    font=("Arial", 11, "bold"),
    fg="#35E6A0",
    bg=BACKGROUND
)
status.pack(side="right")

# -----------------------------
# MAIN WELCOME AREA
# -----------------------------

main = tk.Frame(window, bg=BACKGROUND)
main.pack(expand=True)

subtitle = tk.Label(
    main,
    text="YOUR JOURNEY STARTS HERE",
    font=("Arial", 12, "bold"),
    fg=BLUE,
    bg=BACKGROUND
)
subtitle.pack(pady=10)

welcome = tk.Label(
    main,
    text="WELCOME ABOARD",
    font=("Arial", 42, "bold"),
    fg=WHITE,
    bg=BACKGROUND
)
welcome.pack(pady=15)

message = tk.Label(
    main,
    text="Sit back, relax, and enjoy the ride.",
    font=("Arial", 17),
    fg=GRAY,
    bg=BACKGROUND
)
message.pack(pady=10)

# -----------------------------
# DIGITAL CLOCK
# -----------------------------

clock = tk.Label(
    main,
    font=("Arial", 38, "bold"),
    fg=BLUE,
    bg=BACKGROUND
)
clock.pack(pady=25)

date_label = tk.Label(
    main,
    font=("Arial", 13),
    fg=GRAY,
    bg=BACKGROUND
)
date_label.pack()

def update_clock():
    now = datetime.now()

    clock.config(text=now.strftime("%I:%M:%S %p"))
    date_label.config(
        text=now.strftime("%A, %B %d, %Y")
    )

    window.after(1000, update_clock)

update_clock()

# -----------------------------
# BOTTOM INFORMATION PANEL
# -----------------------------

bottom = tk.Frame(
    window,
    bg=PANEL,
    height=90
)
bottom.pack(fill="x", padx=40, pady=30)

bottom.pack_propagate(False)

music = tk.Label(
    bottom,
    text="♫  ENJOY YOUR FAVORITE MUSIC",
    font=("Arial", 12, "bold"),
    fg=WHITE,
    bg=PANEL
)
music.pack(side="left", padx=25, pady=30)

drive = tk.Label(
    bottom,
    text="DRIVE SAFE  •  ENJOY THE EXPERIENCE",
    font=("Arial", 10, "bold"),
    fg=BLUE,
    bg=PANEL
)
drive.pack(side="right", padx=25, pady=30)

# -----------------------------
# RUN APPLICATION
# -----------------------------

window.mainloop()

