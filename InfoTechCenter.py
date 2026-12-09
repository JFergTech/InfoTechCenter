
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


from tkinter import messagebox
import urllib.request
import urllib.parse
import json
import math
import threading
import webbrowser

# ==========================================
# FUEL DASHBOARD SETTINGS
# ==========================================

MAX_FUEL = 18.0
CURRENT_FUEL = 13.5
FUEL_ECONOMY = 28

BG = "#080808"
PANEL = "#151515"
BORDER = "#414141"
WHITE = "#FFFFFF"
GRAY = "#999999"
GREEN = "#00E676"

stations = []
user_location = None
station_buttons = []

# ==========================================
# INTERNET REQUEST FUNCTION
# ==========================================

def get_json(url, data=None):
    request = urllib.request.Request(
        url,
        data=data,
        headers={
            "User-Agent": "FuelDashboard/1.0"
        }
    )

    with urllib.request.urlopen(
        request, timeout=20
    ) as response:
        return json.loads(response.read().decode())


# ==========================================
# AUTOMATIC APPROXIMATE LOCATION
# ==========================================

def get_location():
    global user_location

    try:
        data = get_json("https://ipapi.co/json/")

        latitude = data.get("latitude")
        longitude = data.get("longitude")

        if latitude is None or longitude is None:
            raise ValueError("Location unavailable")

        user_location = (latitude, longitude)

        return (
            latitude,
            longitude,
            data.get("city", "Unknown location")
        )

    except Exception as error:
        raise Exception(
            "Could not determine location.\n"
            "Check your internet connection."
        )


# ==========================================
# DISTANCE CALCULATION
# ==========================================

def calculate_distance(lat1, lon1, lat2, lon2):

    radius = 3958.8

    lat1 = math.radians(lat1)
    lat2 = math.radians(lat2)

    difference_lat = math.radians(lat2 - lat1)
    difference_lon = math.radians(lon2 - lon1)

    a = (
        math.sin(difference_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(difference_lon / 2) ** 2
    )

    c = 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a)
    )

    return radius * c


# ==========================================
# FIND REAL GAS STATIONS
# ==========================================

def find_stations(latitude, longitude):

    query = f"""
    [out:json][timeout:25];
    (
      node["amenity"="fuel"](around:10000,{latitude},{longitude});
      way["amenity"="fuel"](around:10000,{latitude},{longitude});
      relation["amenity"="fuel"](around:10000,{latitude},{longitude});
    );
    out center tags;
    """

    url = "https://overpass-api.de/api/interpreter"

    data = get_json(
        url,
        data=query.encode("utf-8")
    )

    results = []

    for item in data.get("elements", []):

        tags = item.get("tags", {})

        lat = item.get("lat")
        lon = item.get("lon")

        if "center" in item:
            lat = item["center"]["lat"]
            lon = item["center"]["lon"]

        if lat is None or lon is None:
            continue

        distance = calculate_distance(
            latitude,
            longitude,
            lat,
            lon
        )

        name = (
            tags.get("name")
            or tags.get("brand")
            or "Unnamed Gas Station"
        )

        # Price information is optional in OpenStreetMap.
        price = tags.get("fuel:octane_95:price")

        if price:
            price_text = "$" + str(price) + "/gal"
        else:
            price_text = "Price unavailable"

        # Actual photo links, if provided by the map data.
        photo = (
            tags.get("image")
            or tags.get("wikimedia_commons")
        )

        if photo and photo.startswith("File:"):
            photo = (
                "https://commons.wikimedia.org/wiki/"
                + urllib.parse.quote(photo)
            )

        map_url = (
            "https://www.openstreetmap.org/"
            f"?mlat={lat}&mlon={lon}"
            f"#map=17/{lat}/{lon}"
        )

        results.append({
            "name": name,
            "distance": distance,
            "price": price_text,
            "photo": photo,
            "map": map_url,
            "latitude": lat,
            "longitude": lon
        })

    results.sort(key=lambda x: x["distance"])

    return results[:3]


# ==========================================
# WINDOW
# ==========================================

root = tk.Tk()
root.title("Fuel Dashboard")
root.geometry("1050x850")
root.minsize(850, 700)
root.configure(bg=BG)


# ==========================================
# INTERFACE HELPERS
# ==========================================

def make_label(parent, text, size=12,
               color=WHITE, bold=False):

    return tk.Label(
        parent,
        text=text,
        font=(
            "Arial",
            size,
            "bold" if bold else "normal"
        ),
        fg=color,
        bg=parent["bg"]
    )


def make_card(parent):
    return tk.Frame(
        parent,
        bg=PANEL,
        highlightbackground=BORDER,
        highlightthickness=1
    )


def make_button(parent, text, command):

    return tk.Button(
        parent,
        text=text,
        command=command,
        font=("Arial", 10, "bold"),
        fg=WHITE,
        bg="#202020",
        activebackground="#333333",
        activeforeground=GREEN,
        relief="flat",
        highlightbackground=BORDER,
        highlightthickness=1,
        padx=15,
        pady=10,
        cursor="hand2"
    )


# ==========================================
# FUEL GAUGE
# ==========================================

fuel_panel = make_card(root)
fuel_panel.pack(fill="x", padx=25, pady=15)

make_label(
    fuel_panel,
    "FUEL LEVEL",
    15,
    GRAY,
    True
).pack(anchor="w", padx=20, pady=(15, 0))

fuel_percentage = make_label(
    fuel_panel,
    "75%",
    48,
    WHITE,
    True
)
fuel_percentage.pack(anchor="w", padx=20)

gauge = tk.Canvas(
    fuel_panel,
    height=25,
    bg=PANEL,
    highlightthickness=0
)
gauge.pack(fill="x", padx=20, pady=(5, 20))


def update_fuel():

    percentage = CURRENT_FUEL / MAX_FUEL * 100

    fuel_percentage.config(
        text=f"{percentage:.0f}%"
    )

    gauge.delete("all")

    width = gauge.winfo_width()

    if width < 10:
        width = 900

    gauge.create_rectangle(
        0, 3, width, 22,
        fill="#333333",
        outline=""
    )

    gauge.create_rectangle(
        0, 3,
        width * percentage / 100,
        22,
        fill=GREEN,
        outline=""
    )

    if percentage <= 15:
        status_label.config(
            text="LOW FUEL",
            fg="#FF5252"
        )
    else:
        status_label.config(
            text="NORMAL",
            fg=GREEN
        )


# ==========================================
# HEADER
# ==========================================

header = tk.Frame(root, bg=BG)
header.pack(fill="x", padx=25, pady=10)

make_label(
    header,
    "⛽ FUEL DASHBOARD",
    24,
    WHITE,
    True
).pack(side="left")

status_label = make_label(
    header,
    "NORMAL",
    11,
    GREEN,
    True
)
status_label.pack(side="right")


# ==========================================
# FUEL INFORMATION
# ==========================================

info = tk.Frame(root, bg=BG)
info.pack(fill="x", padx=20, pady=5)


def info_card(title, value):

    card = make_card(info)

    card.pack(
        side="left",
        expand=True,
        fill="both",
        padx=5,
        ipady=12
    )

    make_label(
        card,
        title,
        10,
        GRAY,
        True
    ).pack(pady=5)

    label = make_label(
        card,
        value,
        16,
        WHITE,
        True
    )

    label.pack(pady=5)

    return label


max_label = info_card(
    "MAX FUEL",
    "18.0 GAL"
)

current_label = info_card(
    "FUEL TANK",
    "13.5 GAL"
)

range_label = info_card(
    "ESTIMATED RANGE",
    "378 MILES"
)

mpg_label = info_card(
    "FUEL ECONOMY",
    "28 MPG"
)


def update_fuel_info():

    max_label.config(
        text=f"{MAX_FUEL:.1f} GAL"
    )

    current_label.config(
        text=f"{CURRENT_FUEL:.1f} GAL"
    )

    mpg_label.config(
        text=f"{FUEL_ECONOMY} MPG"
    )

    range_label.config(
        text=f"{CURRENT_FUEL * FUEL_ECONOMY:.0f} MILES"
    )

    update_fuel()


# ==========================================
# LOCATION INFORMATION
# ==========================================

location_panel = make_card(root)
location_panel.pack(fill="x", padx=25, pady=10)

location_label = make_label(
    location_panel,
    "LOCATION: Searching...",
    11,
    GRAY
)

location_label.pack(
    anchor="w",
    padx=15,
    pady=12
)


# ==========================================
# GAS STATION SECTION
# ==========================================

station_panel = make_card(root)
station_panel.pack(
    fill="both",
    expand=True,
    padx=25,
    pady=10
)

make_label(
    station_panel,
    "📍 NEARBY GAS STATIONS",
    17,
    WHITE,
    True
).pack(anchor="w", padx=15, pady=12)

station_container = tk.Frame(
    station_panel,
    bg=PANEL
)

station_container.pack(
    fill="both",
    expand=True,
    padx=10
)


def display_stations():

    global station_buttons

    for widget in station_container.winfo_children():
        widget.destroy()

    station_buttons = []

    if not stations:

        make_label(
            station_container,
            "No gas stations found nearby.",
            12,
            GRAY
        ).pack(pady=20)

        return

    for station in stations:

        row = tk.Frame(
            station_container,
            bg="#101010",
            highlightbackground=BORDER,
            highlightthickness=1
        )

        row.pack(
            fill="x",
            pady=5,
            ipady=7
        )

        station_buttons.append(row)

        details = tk.Frame(
            row,
            bg="#101010"
        )

        details.pack(
            side="left",
            fill="both",
            expand=True,
            padx=12
        )

        make_label(
            details,
            station["name"],
            15,
            WHITE,
            True
        ).pack(anchor="w")

        make_label(
            details,
            f'{station["distance"]:.1f} miles away',
            10,
            GRAY
        ).pack(anchor="w", pady=3)

        make_label(
            details,
            station["price"],
            12,
            GREEN,
            True
        ).pack(anchor="w")

        controls = tk.Frame(
            row,
            bg="#101010"
        )

        controls.pack(side="right", padx=10)

        make_button(
            controls,
            "MAP",
            lambda s=station: webbrowser.open(s["map"])
        ).pack(pady=3)

        if station["photo"]:

            make_button(
                controls,
                "VIEW PHOTO",
                lambda s=station: webbrowser.open(
                    s["photo"]
                )
            ).pack(pady=3)

        else:

            make_label(
                controls,
                "No photo",
                9,
                GRAY
            ).pack(pady=3)


# ==========================================
# LOCATION SEARCH
# ==========================================

def search_worker():

    try:

        lat, lon, city = get_location()

        found = find_stations(lat, lon)

        root.after(
            0,
            lambda: show_results(city, found)
        )

    except Exception as error:

        root.after(
            0,
            lambda: show_error(str(error))
        )


def show_results(city, found):

    global stations

    stations = found

    location_label.config(
        text=f"LOCATION: {city} (Approximate IP location)",
        fg=GREEN
    )

    display_stations()


def show_error(error):

    location_label.config(
        text="LOCATION: Unavailable",
        fg="#FF5252"
    )

    messagebox.showerror(
        "Location Error",
        error
    )


def refresh_location():

    location_label.config(
        text="LOCATION: Searching...",
        fg=GRAY
    )

    for widget in station_container.winfo_children():
        widget.destroy()

    make_label(
        station_container,
        "Finding nearby gas stations...",
        12,
        GRAY
    ).pack(pady=25)

    threading.Thread(
        target=search_worker,
        daemon=True
    ).start()


# ==========================================
# QUICK ACTIONS
# ==========================================

actions = tk.Frame(root, bg=BG)
actions.pack(fill="x", padx=25, pady=12)


def find_cheapest():

    available = [
        s for s in stations
        if s["price"].startswith("$")
    ]

    if not available:

        messagebox.showinfo(
            "Fuel Prices",
            "No verified fuel prices are available."
        )

        return

    cheapest = min(
        available,
        key=lambda s: float(
            s["price"].replace("$", "").split("/")[0]
        )
    )

    messagebox.showinfo(
        "Cheapest Station",
        f'{cheapest["name"]}\n'
        f'{cheapest["price"]}\n'
        f'{cheapest["distance"]:.1f} miles away'
    )


def open_map():

    if not stations:
        messagebox.showinfo(
            "Map",
            "Find nearby stations first."
        )
        return

    url = (
        "https://www.openstreetmap.org/"
        f"?mlat={user_location[0]}"
        f"&mlon={user_location[1]}"
        f"#map=13/{user_location[0]}/{user_location[1]}"
    )

    webbrowser.open(url)


make_button(
    actions,
    "FIND CHEAPEST",
    find_cheapest
).pack(side="left", expand=True, fill="x", padx=4)

make_button(
    actions,
    "OPEN MAP",
    open_map
).pack(side="left", expand=True, fill="x", padx=4)

make_button(
    actions,
    "REFRESH LOCATION",
    refresh_location
).pack(side="left", expand=True, fill="x", padx=4)


# ==========================================
# START
# ==========================================

update_fuel_info()

root.after(500, refresh_location)

root.mainloop()

