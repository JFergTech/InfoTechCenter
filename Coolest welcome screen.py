
import tkinter as tk
from tkinter import messagebox
from datetime import datetime
import urllib.request
import urllib.parse
import json
import threading
import queue
import time

# ==============================
# DRIVE OS - SETTINGS
# ==============================

APP_NAME = "DRIVE OS"

THEMES = {
    "DARK": {
        "bg": "#101010",
        "panel": "#1b1b1b",
        "nav": "#252525",
        "secondary": "#444444",
        "text": "#f2f2f2",
        "muted": "#999999",
        "border": "#777777"
    },
    "LIGHT": {
        "bg": "#eeeeee",
        "panel": "#ffffff",
        "nav": "#dddddd",
        "secondary": "#bbbbbb",
        "text": "#151515",
        "muted": "#666666",
        "border": "#777777"
    }
}

WEATHER_THEMES = {
    "clear": {
        "bg": "#111820",
        "panel": "#1c2833",
        "nav": "#263746",
        "secondary": "#40566a",
        "text": "#f0f4f7",
        "muted": "#aab8c2",
        "border": "#718493"
    },
    "cloudy": {
        "bg": "#171b20",
        "panel": "#252b32",
        "nav": "#303943",
        "secondary": "#46515d",
        "text": "#f0f0f0",
        "muted": "#aab0b7",
        "border": "#78838d"
    },
    "rain": {
        "bg": "#101820",
        "panel": "#1b2935",
        "nav": "#263847",
        "secondary": "#3c5265",
        "text": "#edf3f6",
        "muted": "#a4b4bf",
        "border": "#718b9b"
    },
    "snow": {
        "bg": "#202830",
        "panel": "#303b46",
        "nav": "#3c4b58",
        "secondary": "#526473",
        "text": "#ffffff",
        "muted": "#c2cbd2",
        "border": "#9aaab5"
    },
    "storm": {
        "bg": "#111216",
        "panel": "#202127",
        "nav": "#2c2d36",
        "secondary": "#41434e",
        "text": "#eeeeee",
        "muted": "#a4a5ae",
        "border": "#777985"
    },
    "fog": {
        "bg": "#25292b",
        "panel": "#343a3c",
        "nav": "#42494b",
        "secondary": "#5a6264",
        "text": "#ffffff",
        "muted": "#c0c5c6",
        "border": "#9ba2a3"
    }
}

VEHICLE = {
    "Model": "Vehicle information unavailable",
    "Status": "System ready",
    "Connection": "Not connected"
}

weather_queue = queue.Queue()
weather_city = ""
weather_info = {
    "description": "Enter a city in Settings",
    "temperature": "--",
    "condition": "cloudy"
}

theme_mode = "DARK"
current_tab = "HOME"
theme = THEMES["DARK"]
tab_buttons = {}

# ==============================
# MAIN WINDOW
# ==============================

root = tk.Tk()
root.title(APP_NAME)
root.geometry("1100x700")
root.minsize(850, 600)
root.configure(bg=theme["bg"])

fullscreen = False

def toggle_fullscreen(event=None):
    global fullscreen
    fullscreen = not fullscreen
    root.attributes("-fullscreen", fullscreen)

def exit_fullscreen(event=None):
    global fullscreen
    fullscreen = False
    root.attributes("-fullscreen", False)

root.bind("<F11>", toggle_fullscreen)
root.bind("<Escape>", exit_fullscreen)

# ==============================
# THEME SYSTEM
# ==============================

def get_time_period():
    hour = datetime.now().hour

    if 5 <= hour < 7:
        return "DAWN"
    elif 7 <= hour < 12:
        return "MORNING"
    elif 12 <= hour < 17:
        return "AFTERNOON"
    elif 17 <= hour < 20:
        return "SUNSET"
    else:
        return "NIGHT"

def get_weather_condition(code):
    if code == 0:
        return "clear"
    elif code in (1, 2, 3):
        return "cloudy"
    elif code in (45, 48):
        return "fog"
    elif code in (51, 53, 55, 61, 63, 65, 80, 81, 82):
        return "rain"
    elif code in (71, 73, 75, 77, 85, 86):
        return "snow"
    elif code in (95, 96, 99):
        return "storm"
    return "cloudy"

def apply_theme():
    global theme

    if theme_mode == "DARK":
        theme = THEMES["DARK"]
    elif theme_mode == "LIGHT":
        theme = THEMES["LIGHT"]
    else:
        condition = weather_info["condition"]
        theme = WEATHER_THEMES.get(
            condition,
            THEMES["DARK"]
        )

    root.configure(bg=theme["bg"])
    header.configure(bg=theme["bg"])
    navigation.configure(bg=theme["bg"])
    nav_menu.configure(bg=theme["bg"])
    content.configure(bg=theme["bg"])
    footer.configure(bg=theme["bg"])

    update_navigation_style()

# ==============================
# WEATHER SYSTEM
# ==============================

def fetch_weather(city):
    try:
        encoded_city = urllib.parse.quote(city)

        geo_url = (
            "https://geocoding-api.open-meteo.com/v1/search"
            f"?name={encoded_city}&count=1&language=en&format=json"
        )

        request = urllib.request.Request(
            geo_url,
            headers={"User-Agent": "DRIVE-OS"}
        )

        with urllib.request.urlopen(request, timeout=10) as response:
            geo_data = json.loads(response.read().decode())

        results = geo_data.get("results", [])

        if not results:
            weather_queue.put({
                "error": "City not found. Check the spelling."
            })
            return

        place = results[0]
        latitude = place["latitude"]
        longitude = place["longitude"]

        weather_url = (
            "https://api.open-meteo.com/v1/forecast"
            f"?latitude={latitude}"
            f"&longitude={longitude}"
            "&current=temperature_2m,weather_code"
        )

        request = urllib.request.Request(
            weather_url,
            headers={"User-Agent": "DRIVE-OS"}
        )

        with urllib.request.urlopen(request, timeout=10) as response:
            data = json.loads(response.read().decode())

        current = data["current"]
        condition = get_weather_condition(
            current["weather_code"]
        )

        descriptions = {
            "clear": "Clear skies",
            "cloudy": "Cloudy",
            "rain": "Rain",
            "snow": "Snow",
            "storm": "Thunderstorm",
            "fog": "Fog"
        }

        weather_queue.put({
            "temperature": f'{round(current["temperature_2m"])}°C',
            "description": descriptions[condition],
            "condition": condition,
            "city": place["name"]
        })

    except Exception:
        weather_queue.put({
            "error": "Weather unavailable. Check your internet connection."
        })

def request_weather(city):
    if not city.strip():
        messagebox.showwarning(
            "DRIVE OS",
            "Please enter a city first."
        )
        return

    weather_status.config(text="Updating weather...")

    thread = threading.Thread(
        target=fetch_weather,
        args=(city.strip(),),
        daemon=True
    )
    thread.start()

def check_weather_queue():
    global weather_info

    try:
        while True:
            result = weather_queue.get_nowait()

            if "error" in result:
                weather_status.config(text=result["error"])
            else:
                weather_info = result
                weather_status.config(
                    text=f'Weather updated for {result["city"]}'
                )

                if theme_mode == "AUTO":
                    apply_theme()
                    render_tab(current_tab)

    except queue.Empty:
        pass

    root.after(500, check_weather_queue)

# ==============================
# HEADER
# ==============================

header = tk.Frame(root, bg=theme["bg"])
header.pack(fill="x", padx=35, pady=(25, 5))

brand = tk.Label(
    header,
    text="DRIVE OS",
    font=("Arial", 25, "bold"),
    fg=theme["text"],
    bg=theme["bg"]
)
brand.pack(side="left")

system_status = tk.Label(
    header,
    text="● SYSTEM ONLINE",
    font=("Arial", 9, "bold"),
    fg=theme["muted"],
    bg=theme["bg"]
)
system_status.pack(side="right", pady=10)

# ==============================
# CENTERED NAVIGATION
# ==============================

navigation = tk.Frame(root, bg=theme["bg"])
navigation.pack(fill="x", pady=20)

nav_menu = tk.Frame(navigation, bg=theme["bg"])
nav_menu.pack(anchor="center")

# ==============================
# MAIN CONTENT
# ==============================

content = tk.Frame(root, bg=theme["bg"])
content.pack(
    fill="both",
    expand=True,
    padx=35,
    pady=10
)

# ==============================
# FOOTER
# ==============================

footer = tk.Frame(root, bg=theme["bg"])
footer.pack(fill="x", padx=35, pady=15)

footer_text = tk.Label(
    footer,
    text="DRIVE OS   |   DRIVE SAFE   |   ENJOY THE EXPERIENCE",
    font=("Arial", 8, "bold"),
    fg=theme["muted"],
    bg=theme["bg"]
)
footer_text.pack()

# ==============================
# CONTENT HELPERS
# ==============================

def clear_content():
    for widget in content.winfo_children():
        widget.destroy()

def make_label(parent, text, size=12, bold=False, color=None):
    return tk.Label(
        parent,
        text=text,
        font=("Arial", size, "bold" if bold else "normal"),
        fg=color or theme["text"],
        bg=theme["bg"]
    )

def make_card(parent, title, value):
    card = tk.Frame(
        parent,
        bg=theme["panel"],
        highlightthickness=1,
        highlightbackground=theme["border"],
        padx=20,
        pady=18
    )

    tk.Label(
        card,
        text=title,
        font=("Arial", 10, "bold"),
        fg=theme["muted"],
        bg=theme["panel"]
    ).pack(anchor="w")

    tk.Label(
        card,
        text=value,
        font=("Arial", 17, "bold"),
        fg=theme["text"],
        bg=theme["panel"],
        wraplength=250
    ).pack(anchor="w", pady=(10, 0))

    return card

# ==============================
# TAB PAGES
# ==============================

def show_home():
    clear_content()

    tk.Label(
        content,
        text="WELCOME BACK",
        font=("Arial", 12, "bold"),
        fg=theme["muted"],
        bg=theme["bg"]
    ).pack(pady=(30, 5))

    tk.Label(
        content,
        text="Your Drive. Your Experience.",
        font=("Arial", 27, "bold"),
        fg=theme["text"],
        bg=theme["bg"]
    ).pack(pady=5)

    clock_label = tk.Label(
        content,
        text="",
        font=("Arial", 19),
        fg=theme["text"],
        bg=theme["bg"]
    )
    clock_label.pack(pady=12)

    def update_clock():
        if not clock_label.winfo_exists():
            return

        now = datetime.now()
        clock_label.config(
            text=now.strftime("%A, %B %d  |  %I:%M:%S %p")
        )
        root.after(1000, update_clock)

    update_clock()

    cards = tk.Frame(content, bg=theme["bg"])
    cards.pack(pady=35)

    time_card = make_card(
        cards,
        "TIME OF DAY",
        get_time_period()
    )
    weather_card = make_card(
        cards,
        "CURRENT WEATHER",
        weather_info["description"]
    )
    temp_card = make_card(
        cards,
        "TEMPERATURE",
        weather_info["temperature"]
    )

    for card in (time_card, weather_card, temp_card):
        card.pack(side="left", padx=10, fill="both")

    tk.Label(
        content,
        text="DRIVE OS IS READY",
        font=("Arial", 10, "bold"),
        fg=theme["muted"],
        bg=theme["bg"]
    ).pack(pady=20)

def show_map():
    clear_content()

    make_label(
        content,
        "NAVIGATION",
        23,
        True
    ).pack(pady=(35, 10))

    make_label(
        content,
        "MAP DISPLAY",
        11,
        True,
        theme["muted"]
    ).pack(pady=5)

    map_frame = tk.Frame(
        content,
        bg="#20262c",
        highlightthickness=1,
        highlightbackground=theme["border"],
        height=300
    )
    map_frame.pack(fill="both", expand=True, pady=20)
    map_frame.pack_propagate(False)

    canvas = tk.Canvas(
        map_frame,
        bg="#20262c",
        highlightthickness=0
    )
    canvas.pack(fill="both", expand=True)

    def draw_map(event=None):
        canvas.delete("all")
        width = canvas.winfo_width()
        height = canvas.winfo_height()

        for x in range(0, width, 55):
            canvas.create_line(
                x, 0, x, height,
                fill="#39434c",
                width=1
            )

        for y in range(0, height, 55):
            canvas.create_line(
                0, y, width, y,
                fill="#39434c",
                width=1
            )

        canvas.create_line(
            0, height * 0.65,
            width * 0.35, height * 0.3,
            width * 0.7, height * 0.55,
            width, height * 0.2,
            fill="#aab4bd",
            width=5,
            smooth=True
        )

        canvas.create_line(
            width * 0.2, 0,
            width * 0.4, height * 0.45,
            width * 0.55, height,
            fill="#758795",
            width=3,
            smooth=True
        )

        canvas.create_oval(
            width * 0.48 - 7,
            height * 0.48 - 7,
            width * 0.48 + 7,
            height * 0.48 + 7,
            fill="#ffffff",
            outline=""
        )

        canvas.create_text(
            width / 2,
            height - 25,
            text="MAP PREVIEW - NOT LIVE GPS",
            fill="#d0d0d0",
            font=("Arial", 10, "bold")
        )

    canvas.bind("<Configure>", draw_map)

def show_vehicle():
    clear_content()

    make_label(
        content,
        "VEHICLE STATUS",
        23,
        True
    ).pack(pady=(35, 25))

    for key, value in VEHICLE.items():
        card = make_card(content, key.upper(), value)
        card.pack(fill="x", pady=8, padx=80)

    make_label(
        content,
        "Vehicle information is currently a display placeholder.",
        10,
        False,
        theme["muted"]
    ).pack(pady=20)

def show_settings():
    clear_content()

    make_label(
        content,
        "SETTINGS",
        23,
        True
    ).pack(pady=(25, 20))

    make_label(
        content,
        "COLOR THEME",
        10,
        True,
        theme["muted"]
    ).pack(pady=(5, 10))

    theme_frame = tk.Frame(content, bg=theme["bg"])
    theme_frame.pack()

    for mode in ("DARK", "LIGHT", "AUTO"):
        button = tk.Button(
            theme_frame,
            text=mode,
            command=lambda m=mode: set_theme_mode(m),
            font=("Arial", 10, "bold"),
            width=12,
            height=2,
            fg=theme["text"],
            bg=theme["nav"],
            activebackground=theme["secondary"],
            activeforeground=theme["text"],
            relief="solid",
            bd=1,
            highlightthickness=1,
            highlightbackground=theme["border"],
            cursor="hand2"
        )
        button.pack(side="left", padx=7)

    make_label(
        content,
        "WEATHER LOCATION",
        10,
        True,
        theme["muted"]
    ).pack(pady=(30, 10))

    city_input = tk.Entry(
        content,
        font=("Arial", 12),
        width=30,
        bg=theme["panel"],
        fg=theme["text"],
        insertbackground=theme["text"],
        relief="solid",
        bd=1
    )
    city_input.pack(ipady=8)

    if weather_city:
        city_input.insert(0, weather_city)

    def save_city():
        global weather_city
        weather_city = city_input.get().strip()
        request_weather(weather_city)

    tk.Button(
        content,
        text="UPDATE WEATHER",
        command=save_city,
        font=("Arial", 10, "bold"),
        width=20,
        height=2,
        fg=theme["text"],
        bg=theme["nav"],
        activebackground=theme["secondary"],
        activeforeground=theme["text"],
        relief="solid",
        bd=1,
        highlightthickness=1,
        highlightbackground=theme["border"],
        cursor="hand2"
    ).pack(pady=12)

    global weather_status
    weather_status = make_label(
        content,
        weather_info["description"],
        9,
        False,
        theme["muted"]
    )
    weather_status.pack(pady=5)

    make_label(
        content,
        "AUTO adjusts the theme using local time and current weather.",
        9,
        False,
        theme["muted"]
    ).pack(pady=15)

# ==============================
# TAB SWITCHING + FADE
# ==============================

def render_tab(tab):
    global current_tab
    current_tab = tab

    if tab == "HOME":
        show_home()
    elif tab == "MAP":
        show_map()
    elif tab == "VEHICLE":
        show_vehicle()
    elif tab == "SETTINGS":
        show_settings()

    update_navigation_style()

def select_tab(tab):
    if tab == current_tab:
        return

    # Fade overlay is a child of root, not content,
    # so clearing the page won't destroy the overlay.
    overlay = tk.Frame(root, bg="#000000")
    overlay.place(
        x=0,
        y=0,
        relwidth=1,
        relheight=1
    )
    overlay.lift()

    steps = 30
    delay = 65

    def fade_out(step=0):
        if step < steps:
            try:
                overlay.configure(
                    bg="#%02x%02x%02x" % (
                        int(16 * step / steps),
                        int(16 * step / steps),
                        int(16 * step / steps)
                    )
                )
                root.after(delay, lambda: fade_out(step + 1))
            except tk.TclError:
                return
        else:
            render_tab(tab)
            fade_in(steps)

    def fade_in(step):
        if step >= 0:
            try:
                shade = int(16 * step / steps)
                overlay.configure(
                    bg="#%02x%02x%02x" % (
                        shade, shade, shade
                    )
                )
                root.after(
                    delay,
                    lambda: fade_in(step - 1)
                )
            except tk.TclError:
                return
        else:
            overlay.destroy()

    fade_out()

# ==============================
# NAVIGATION BUTTONS
# ==============================

def make_button(name):
    button = tk.Button(
        nav_menu,
        text=name,
        command=lambda: select_tab(name),
        font=("Arial", 10, "bold"),
        fg=theme["text"],
        bg=theme["nav"],
        activeforeground=theme["text"],
        activebackground=theme["secondary"],
        relief="solid",
        bd=1,
        highlightthickness=1,
        highlightbackground=theme["border"],
        highlightcolor=theme["text"],
        width=14,
        height=2,
        cursor="hand2"
    )

    button.pack(
        side="left",
        padx=7,
        pady=5
    )

    tab_buttons[name] = button

def update_navigation_style():
    for name, button in tab_buttons.items():
        button.configure(
            fg=theme["text"],
            bg=theme["secondary"] if name == current_tab else theme["nav"],
            activeforeground=theme["text"],
            activebackground=theme["secondary"],
            highlightbackground=theme["border"]
        )

for tab in ("HOME", "MAP", "VEHICLE", "SETTINGS"):
    make_button(tab)

# ==============================
# THEME MODE
# ==============================

def set_theme_mode(mode):
    global theme_mode
    theme_mode = mode
    apply_theme()
    render_tab(current_tab)

# ==============================
# STARTUP
# ==============================

render_tab("HOME")
apply_theme()

def update_auto_theme():
    if theme_mode == "AUTO":
        apply_theme()
        render_tab(current_tab)

    root.after(60000, update_auto_theme)

def start_app():
    check_weather_queue()
    update_auto_theme()

start_app()

root.mainloop()
