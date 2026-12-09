
import tkinter as tk
import urllib.request
import urllib.parse
import json
import threading
from datetime import datetime

# ==================================================
# SETTINGS
# ==================================================

root = tk.Tk()
root.title("Weather Dashboard")
root.geometry("1100x850")
root.minsize(850, 650)
root.configure(bg="#111820")

# Scrollable dashboard area so lower forecasts remain reachable.
dashboard_canvas = tk.Canvas(root, bg="#111820", highlightthickness=0)
dashboard_scrollbar = tk.Scrollbar(root, orient="vertical",
                                   command=dashboard_canvas.yview)
dashboard_canvas.configure(yscrollcommand=dashboard_scrollbar.set)
dashboard_scrollbar.pack(side="right", fill="y")
dashboard_canvas.pack(side="left", fill="both", expand=True)

content = tk.Frame(dashboard_canvas, bg="#111820")
content_window = dashboard_canvas.create_window((0, 0), window=content, anchor="nw")

def resize_dashboard(event=None):
    dashboard_canvas.configure(scrollregion=dashboard_canvas.bbox("all"))
    dashboard_canvas.itemconfigure(content_window, width=dashboard_canvas.winfo_width())

content.bind("<Configure>", resize_dashboard)
dashboard_canvas.bind("<Configure>", resize_dashboard)

def scroll_dashboard(event):
    dashboard_canvas.yview_scroll(int(-event.delta / 120), "units")

dashboard_canvas.bind_all("<MouseWheel>", scroll_dashboard)

WHITE = "#FFFFFF"
GRAY = "#B8C2CC"
MUTED = "#8795A3"
DATA_CARD = "#F3F6F9"
DATA_CARD_ALT = "#E7EDF2"
DATA_TEXT = "#172635"
DATA_MUTED = "#526575"

current_code = 0
last_result = None
CURRENT_SKY = "#111820"
CARD_BODIES = []
CARD_LABELS = []

# ==================================================
# SKY THEMES
# ==================================================

def get_theme(code, hour):

    if hour >= 20 or hour < 6:
        if code in [61, 63, 65, 80, 81, 82]:
            return "#101820", "#1C2933", DATA_CARD
        return "#101B35", "#1D2B45", DATA_CARD

    if 6 <= hour < 8:
        return "#A76B55", "#825044", DATA_CARD

    if 8 <= hour < 16:
        if code in [0, 1, 2]:
            return "#477FA8", "#315C7A", DATA_CARD
        if code == 3:
            return "#647888", "#405666", DATA_CARD
        if code in [45, 48]:
            return "#727D85", "#505B63", DATA_CARD
        if code in [61, 63, 65, 80, 81, 82, 95, 96, 99]:
            return "#394C5C", "#293C4B", DATA_CARD
        if code in [71, 73, 75, 77, 85, 86]:
            return "#8799A8", "#5C7182", DATA_CARD
        return "#477FA8", "#315C7A", DATA_CARD

    if 16 <= hour < 20:
        return "#A65E42", "#713F36", DATA_CARD

    return "#101B35", "#1D2B45", DATA_CARD


def apply_theme(code):

    global CURRENT_SKY
    sky, panel, card = get_theme(
        code, datetime.now().hour
    )

    CURRENT_SKY = sky
    root.configure(bg=sky)
    dashboard_canvas.configure(bg=sky)
    for body in CARD_BODIES:
        try:
            body.configure(bg=sky)
        except tk.TclError:
            pass
    for label in CARD_LABELS:
        try:
            label.configure(bg=sky)
        except tk.TclError:
            pass

    def recolor(widget):

        try:
            color = widget.cget("bg")

            sky_colors = {
                "#111820", "#101820", "#101B35", "#A76B55",
                "#477FA8", "#647888", "#727D85", "#394C5C",
                "#8799A8", "#A65E42"
            }
            panel_colors = {
                "#1C2630", "#1C2933", "#1D2B45", "#825044",
                "#315C7A", "#405666", "#505B63", "#293C4B",
                "#5C7182", "#713F36"
            }
            if color in sky_colors:
                widget.configure(bg=sky)
            elif color in panel_colors:
                widget.configure(bg=panel)

        except tk.TclError:
            pass

        for child in widget.winfo_children():
            recolor(child)

    recolor(content)


# ==================================================
# WEATHER INFORMATION
# ==================================================

def weather_icon(code):

    icons = {
        0: "☀",
        1: "🌤",
        2: "🌤",
        3: "☁",
        45: "🌫",
        48: "🌫",
        51: "🌧",
        53: "🌧",
        55: "🌧",
        61: "🌧",
        63: "🌧",
        65: "🌧",
        71: "❄",
        73: "❄",
        75: "❄",
        77: "❄",
        80: "🌦",
        81: "🌦",
        82: "🌧",
        85: "❄",
        86: "❄",
        95: "⛈",
        96: "⛈",
        99: "⛈"
    }

    return icons.get(code, "☁")


def weather_description(code):

    descriptions = {
        0: "Clear Sky",
        1: "Mainly Clear",
        2: "Partly Cloudy",
        3: "Overcast",
        45: "Foggy",
        48: "Foggy",
        51: "Light Drizzle",
        53: "Drizzle",
        55: "Heavy Drizzle",
        61: "Light Rain",
        63: "Moderate Rain",
        65: "Heavy Rain",
        71: "Light Snow",
        73: "Snow",
        75: "Heavy Snow",
        77: "Snow Grains",
        80: "Rain Showers",
        81: "Rain Showers",
        82: "Heavy Showers",
        85: "Snow Showers",
        86: "Heavy Snow",
        95: "Thunderstorm",
        96: "Thunderstorm",
        99: "Thunderstorm"
    }

    return descriptions.get(code, "Unknown")


# ==================================================
# WEATHER API
# ==================================================

def get_weather(city):

    location_url = (
        "https://geocoding-api.open-meteo.com/v1/search?"
        + urllib.parse.urlencode({
            "name": city,
            "count": 1,
            "language": "en",
            "format": "json"
        })
    )

    request = urllib.request.Request(
        location_url,
        headers={"User-Agent": "WeatherDashboard/1.0"}
    )

    with urllib.request.urlopen(
        request, timeout=15
    ) as response:

        location_data = json.loads(response.read())

    if not location_data.get("results"):
        raise ValueError("Location not found.")

    place = location_data["results"][0]

    weather_url = (
        "https://api.open-meteo.com/v1/forecast?"
        + urllib.parse.urlencode({

            "latitude": place["latitude"],
            "longitude": place["longitude"],

            "current": (
                "temperature_2m,"
                "apparent_temperature,"
                "relative_humidity_2m,"
                "weather_code,"
                "wind_speed_10m,"
                "wind_direction_10m,"
                "wind_gusts_10m"
            ),

            "hourly": (
                "temperature_2m,"
                "weather_code,"
                "precipitation_probability,"
                "precipitation,"
                "wind_speed_10m,"
                "wind_gusts_10m"
            ),

            "daily": (
                "temperature_2m_max,"
                "temperature_2m_min,"
                "precipitation_probability_max,"
                "sunrise,"
                "sunset"
            ),

            "temperature_unit": "fahrenheit",
            "wind_speed_unit": "mph",
            "precipitation_unit": "mm",
            "timezone": "auto",
            "forecast_days": 1
        })
    )

    with urllib.request.urlopen(
        weather_url, timeout=15
    ) as response:

        weather_data = json.loads(response.read())

    return {
        "city": place["name"],
        "region": place.get("admin1", ""),
        "country": place.get("country", ""),
        "data": weather_data
    }


# ==================================================
# REUSABLE DESIGN COMPONENTS
# ==================================================

def section_title(parent, title):

    tk.Label(
        parent,
        text=title,
        bg="#111820",
        fg=WHITE,
        font=("Arial", 13, "bold")
    ).pack(anchor="w", pady=(18, 10))


def make_transparent_card(parent):
    """Create a clear card with two thin outline borders."""
    outer_border = tk.Frame(parent, bg="#D9E1E8", padx=2, pady=2)
    outer_border.pack(
        side="left", expand=True, fill="both", padx=5, pady=3
    )

    inner_border = tk.Frame(outer_border, bg="#8293A2", padx=1, pady=1)
    inner_border.pack(fill="both", expand=True)

    body = tk.Frame(inner_border, bg=CURRENT_SKY, padx=12, pady=13)
    body.pack(fill="both", expand=True)
    CARD_BODIES.append(body)
    return body


def make_card_label(parent, **kwargs):
    label = tk.Label(parent, bg=CURRENT_SKY, **kwargs)
    CARD_LABELS.append(label)
    return label


def detail_card(parent, title, value):
    card = make_transparent_card(parent)

    make_card_label(
        card, text=title, fg=WHITE, font=("Arial", 9, "bold")
    ).pack(anchor="w")

    label = make_card_label(
        card, text=value, fg=WHITE, font=("Arial", 18, "bold")
    )
    label.pack(anchor="w", pady=(8, 0))
    return label


def forecast_card(parent, time, icon, value, subtitle):
    card = make_transparent_card(parent)

    make_card_label(
        card, text=time, fg=WHITE, font=("Arial", 9)
    ).pack()

    make_card_label(
        card, text=icon, fg=WHITE, font=("Arial", 23)
    ).pack(pady=8)

    make_card_label(
        card, text=value, fg=WHITE, font=("Arial", 15, "bold")
    ).pack()

    make_card_label(
        card, text=subtitle, fg=WHITE, font=("Arial", 9)
    ).pack(pady=(5, 0))


# ==================================================
# MAIN WEATHER UPDATE
# ==================================================

def update_weather(result):

    global current_code, last_result

    last_result = result

    data = result["data"]
    current = data["current"]
    daily = data["daily"]

    current_code = current["weather_code"]

    city = result["city"]

    if result["region"]:
        city += ", " + result["region"]

    city += ", " + result["country"]

    location_label.config(text=city)

    temperature_label.config(
        text=f"{round(current['temperature_2m'])}°"
    )

    condition_label.config(
        text=weather_description(current_code)
    )

    feels_label.config(
        text=f"Feels like {round(current['apparent_temperature'])}°F"
    )

    icon_label.config(
        text=weather_icon(current_code)
    )

    high_value.config(
        text=f"{round(daily['temperature_2m_max'][0])}°"
    )

    low_value.config(
        text=f"{round(daily['temperature_2m_min'][0])}°"
    )

    rain_value.config(
        text=f"{daily['precipitation_probability_max'][0]}%"
    )

    humidity_value.config(
        text=f"{current['relative_humidity_2m']}%"
    )

    wind_value.config(
        text=f"{round(current['wind_speed_10m'])} mph"
    )

    direction_value.config(
        text=f"{round(current['wind_direction_10m'])}°"
    )

    gust_value.config(
        text=f"{round(current['wind_gusts_10m'])} mph"
    )

    sunrise_value.config(
        text=datetime.fromisoformat(
            daily["sunrise"][0]
        ).strftime("%I:%M %p").lstrip("0")
    )

    sunset_value.config(
        text=datetime.fromisoformat(
            daily["sunset"][0]
        ).strftime("%I:%M %p").lstrip("0")
    )

    update_forecasts(data)
    apply_theme(current_code)

    status_label.config(text="Weather updated")


# ==================================================
# FORECASTS
# ==================================================

def update_forecasts(data):

    hourly = data["hourly"]

    current_time = datetime.fromisoformat(
        data["current"]["time"]
    )

    containers = [
        hourly_frame,
        precipitation_frame,
        wind_frame
    ]

    for container in containers:
        for widget in container.winfo_children():
            widget.destroy()

    shown = 0

    for i, time_string in enumerate(hourly["time"]):

        hour = datetime.fromisoformat(time_string)

        if hour < current_time:
            continue

        if shown >= 6:
            break

        time_text = hour.strftime(
            "%I %p"
        ).lstrip("0")

        forecast_card(
            hourly_frame,
            time_text,
            weather_icon(hourly["weather_code"][i]),
            f"{round(hourly['temperature_2m'][i])}°",
            weather_description(hourly["weather_code"][i])
        )

        forecast_card(
            precipitation_frame,
            time_text,
            "☔",
            f"{hourly['precipitation_probability'][i]}%",
            f"{hourly['precipitation'][i]:.2f} mm"
        )

        forecast_card(
            wind_frame,
            time_text,
            "➤",
            f"{round(hourly['wind_speed_10m'][i])} mph",
            f"Gusts {round(hourly['wind_gusts_10m'][i])} mph"
        )

        shown += 1


# ==================================================
# SEARCH
# ==================================================

def search_weather():

    city = city_entry.get().strip()

    if not city:
        status_label.config(text="Enter a location first.")
        return

    search_button.config(state="disabled")
    status_label.config(text="Loading weather...")

    def worker():

        try:
            result = get_weather(city)

            root.after(
                0,
                lambda: update_weather(result)
            )

        except Exception as error:

            message = str(error)

            root.after(
                0,
                lambda: status_label.config(
                    text="Unable to load: " + message
                )
            )

        finally:

            root.after(
                0,
                lambda: search_button.config(
                    state="normal"
                )
            )

    threading.Thread(
        target=worker,
        daemon=True
    ).start()


# ==================================================
# CLOCK
# ==================================================

def update_clock():

    now = datetime.now()

    clock_label.config(
        text=now.strftime("%I:%M:%S %p")
    )

    date_label.config(
        text=now.strftime("%A, %B %d, %Y")
    )

    if current_code is not None:
        apply_theme(current_code)

    root.after(1000, update_clock)


# ==================================================
# HEADER
# ==================================================

header = tk.Frame(content, bg="#111820")
header.pack(fill="x", padx=35, pady=(22, 5))

tk.Label(
    header,
    text="WEATHER",
    bg="#111820",
    fg=WHITE,
    font=("Arial", 25, "bold")
).pack(side="left")

clock_label = tk.Label(
    header,
    text="--:--:--",
    bg="#111820",
    fg=WHITE,
    font=("Arial", 21, "bold")
)

clock_label.pack(side="right")

date_label = tk.Label(
    content,
    text="",
    bg="#111820",
    fg=WHITE,
    font=("Arial", 11)
)

date_label.pack(anchor="e", padx=38)


# ==================================================
# SEARCH BAR
# ==================================================

search_frame = tk.Frame(content, bg="#111820")

search_frame.pack(
    fill="x",
    padx=35,
    pady=18
)

city_entry = tk.Entry(
    search_frame,
    bg="#263746",
    fg=WHITE,
    insertbackground=WHITE,
    relief="flat",
    font=("Arial", 13),
    width=35
)

city_entry.pack(
    side="left",
    ipady=13,
    padx=(0, 10)
)

city_entry.insert(0, "Grand Rapids")

search_button = tk.Button(
    search_frame,
    text="SEARCH",
    bg="#263746",
    fg=WHITE,
    activebackground="#405363",
    activeforeground=WHITE,
    relief="flat",
    font=("Arial", 10, "bold"),
    padx=24,
    pady=12,
    command=search_weather,
    cursor="hand2"
)

search_button.pack(side="left")


# ==================================================
# MAIN WEATHER DISPLAY
# ==================================================

main_panel = tk.Frame(
    content,
    bg="#1C2630",
    padx=30,
    pady=24
)

main_panel.pack(
    fill="x",
    padx=35,
    pady=8
)

location_label = tk.Label(
    main_panel,
    text="Waiting for location...",
    bg="#1C2630",
    fg=WHITE,
    font=("Arial", 12)
)

location_label.pack(anchor="w")

weather_content = tk.Frame(
    main_panel,
    bg="#1C2630"
)

weather_content.pack(
    fill="x",
    pady=10
)

weather_left = tk.Frame(
    weather_content,
    bg="#1C2630"
)

weather_left.pack(
    side="left",
    fill="x",
    expand=True
)

temperature_label = tk.Label(
    weather_left,
    text="--°",
    bg="#1C2630",
    fg=WHITE,
    font=("Arial", 66, "bold")
)

temperature_label.pack(anchor="w")

condition_label = tk.Label(
    weather_left,
    text="Loading...",
    bg="#1C2630",
    fg=WHITE,
    font=("Arial", 18)
)

condition_label.pack(anchor="w")

feels_label = tk.Label(
    weather_left,
    text="Feels like --°F",
    bg="#1C2630",
    fg=WHITE,
    font=("Arial", 11)
)

feels_label.pack(anchor="w", pady=5)

icon_label = tk.Label(
    weather_content,
    text="☀",
    bg="#1C2630",
    fg=WHITE,
    font=("Arial", 75)
)

icon_label.pack(side="right", padx=30)


# ==================================================
# CONDITIONS
# ==================================================

section_title(content, "TODAY'S CONDITIONS")

details = tk.Frame(content, bg="#111820")

details.pack(
    fill="x",
    padx=30
)

high_value = detail_card(details, "HIGH", "--°")
low_value = detail_card(details, "LOW", "--°")
rain_value = detail_card(details, "PRECIPITATION", "--%")
humidity_value = detail_card(details, "HUMIDITY", "--%")

# ==================================================
# WIND AND SUN
# ==================================================

section_title(content, "WIND & SUN")

extra_details = tk.Frame(content, bg="#111820")

extra_details.pack(
    fill="x",
    padx=30
)

wind_value = detail_card(extra_details, "WIND", "-- mph")
direction_value = detail_card(extra_details, "DIRECTION", "--°")
gust_value = detail_card(extra_details, "GUSTS", "-- mph")
sunrise_value = detail_card(extra_details, "SUNRISE", "--:--")
sunset_value = detail_card(extra_details, "SUNSET", "--:--")


# ==================================================
# PRECIPITATION
# ==================================================

section_title(content, "PRECIPITATION FORECAST")

precipitation_frame = tk.Frame(content, bg="#111820")

precipitation_frame.pack(
    fill="x",
    padx=25
)


# ==================================================
# HOURLY FORECAST
# ==================================================

section_title(content, "HOURLY WEATHER")

hourly_frame = tk.Frame(content, bg="#111820")

hourly_frame.pack(
    fill="x",
    padx=25
)


# ==================================================
# WIND FORECAST
# ==================================================

section_title(content, "WIND FORECAST")

wind_frame = tk.Frame(content, bg="#111820")

wind_frame.pack(
    fill="x",
    padx=25,
    pady=(0, 15)
)


# ==================================================
# STATUS
# ==================================================

status_label = tk.Label(
    content,
    text="Ready",
    bg="#111820",
    fg=WHITE,
    font=("Arial", 9)
)

status_label.pack(pady=12)


# ==================================================
# START
# ==================================================

city_entry.bind(
    "<Return>",
    lambda event: search_weather()
)

update_clock()

root.after(500, search_weather)

root.mainloop()
