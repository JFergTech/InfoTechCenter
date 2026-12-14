
import tkinter as tk
from tkinter import ttk, messagebox
import urllib.request
import urllib.parse
import json
import math
import threading
import webbrowser
import tempfile
import os
import time
import urllib.error

# ---------------- SETTINGS ----------------

MAX_FUEL = 18.0
CURRENT_FUEL = 13.5
FUEL_ECONOMY = 28

LOW_FUEL_PERCENT = 25
CRITICAL_FUEL_PERCENT = 15

current_location = None
current_stations = []

BG = "#101010"
PANEL = "#1b1b1b"
PANEL_LIGHT = "#252525"
WHITE = "#ffffff"
GRAY = "#aaaaaa"
GREEN = "#45d483"
RED = "#ff5555"

root = tk.Tk()
root.title("Fuel Dashboard")
root.geometry("1100x750")
root.configure(bg=BG)

# ---------------- INTERNET DATA ----------------

def get_json(url, data=None, timeout=20, attempts=2):
    """Download JSON and briefly retry temporary network/server failures."""
    last_error = None

    for attempt in range(attempts):
        request = urllib.request.Request(
            url,
            data=data,
            headers={
                "User-Agent": "FuelDashboard/1.1 (personal fuel dashboard)",
                "Accept": "application/json"
            }
        )

        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            last_error = error
            # A 502/503/504 or rate limit can be temporary. Do not retry
            # permanent errors such as a bad request or missing page.
            if error.code not in (429, 500, 502, 503, 504):
                raise
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            last_error = error

        if attempt < attempts - 1:
            time.sleep(1.5 * (attempt + 1))

    raise last_error


def calculate_distance(lat1, lon1, lat2, lon2):
    radius = 3958.8

    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)
    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return radius * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def geocode_location(address):
    query = urllib.parse.urlencode({
        "q": address,
        "format": "json",
        "limit": 1
    })

    url = "https://nominatim.openstreetmap.org/search?" + query
    results = get_json(url)

    if not results:
        raise ValueError("Location could not be found.")

    return float(results[0]["lat"]), float(results[0]["lon"])


def find_nearby_stations(latitude, longitude):
    query = f"""
    [out:json][timeout:25];
    (
      node["amenity"="fuel"](around:15000,{latitude},{longitude});
      way["amenity"="fuel"](around:15000,{latitude},{longitude});
      relation["amenity"="fuel"](around:15000,{latitude},{longitude});
    );
    out center tags;
    """

    data = urllib.parse.urlencode({"data": query}).encode("utf-8")

    # Public Overpass servers can become overloaded. Try several currently
    # listed global instances, moving to the next one after a failure.
    overpass_servers = [
        "https://overpass.private.coffee/api/interpreter",
        "https://maps.vk.com/osm/tools/overpass/api/interpreter",
        "https://overpass-api.de/api/interpreter"
    ]

    results = None
    errors = []

    for server in overpass_servers:
        try:
            results = get_json(server, data, timeout=35, attempts=1)
            break
        except Exception as error:
            errors.append(
                server.split("/")[2] + ": "
                + type(error).__name__ + " - " + str(error)
            )

    if results is None:
        raise RuntimeError(
            "All gas-station data servers failed. This is usually a "
            "temporary server or internet-connection problem.\n\n"
            + "\n".join(errors)
        )

    stations = []

    for item in results.get("elements", []):
        tags = item.get("tags", {})

        if "lat" in item:
            lat = item["lat"]
            lon = item["lon"]
        elif "center" in item:
            lat = item["center"]["lat"]
            lon = item["center"]["lon"]
        else:
            continue

        name = tags.get("name", "Gas Station")

        address_parts = [
            tags.get("addr:housenumber", ""),
            tags.get("addr:street", ""),
            tags.get("addr:city", tags.get("addr:town", "")),
            tags.get("addr:state", ""),
            tags.get("addr:postcode", "")
        ]

        address = ", ".join(
            part for part in address_parts if part
        )

        if not address:
            address = "Address unavailable in map data"

        distance = calculate_distance(
            latitude, longitude, lat, lon
        )

        stations.append({
            "name": name,
            "address": address,
            "latitude": lat,
            "longitude": lon,
            "distance": distance
        })

    stations.sort(key=lambda station: station["distance"])

    return stations[:30]


# ---------------- MAP GENERATION ----------------

def create_navigation_map():
    """Create and open the interactive OpenStreetMap navigation page."""
    if current_location is None:
        messagebox.showinfo(
            "Navigation",
            "Search for your location first."
        )
        return

    latitude, longitude = current_location
    fuel_percent = fuel_percentage()
    station_data = json.dumps(current_stations, ensure_ascii=False)

    station_color = (
        "#ff5555"
        if fuel_percent <= CRITICAL_FUEL_PERCENT
        else "#45d483"
    )

    # The map uses Leaflet from two CDNs, with a fallback if the first
    # provider is unavailable. Map tiles are loaded separately from OSM.
    html = r"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Fuel Dashboard Navigation</title>

<link id="leaflet-css" rel="stylesheet"
 href="https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.css"
 onerror="this.onerror=null;this.href='https://unpkg.com/leaflet@1.9.4/dist/leaflet.css';">

<style>
* { box-sizing: border-box; }
html, body {
    height: 100%;
    width: 100%;
    margin: 0;
    background: #101010;
    color: #ffffff;
    font-family: Arial, sans-serif;
}
#header {
    min-height: 76px;
    padding: 12px 16px;
    background: #171717;
    border-bottom: 1px solid #444;
}
h2 { margin: 0; font-size: 19px; }
#status { margin: 6px 0 0; color: #bbb; font-size: 13px; }
#map {
    height: calc(100% - 76px);
    width: 100%;
    min-height: 300px;
    background: #252525;
}
#notice {
    display: none;
    position: absolute;
    z-index: 1000;
    top: 90px;
    left: 12px;
    right: 12px;
    padding: 12px;
    border: 1px solid #666;
    border-radius: 8px;
    background: rgba(25, 25, 25, .96);
    color: #fff;
    font-size: 13px;
}
#notice a, .leaflet-popup-content a { color: #45d483; }
.leaflet-popup-content-wrapper, .leaflet-popup-tip {
    background: #202020;
    color: #fff;
}
</style>
</head>

<body>
<div id="header">
    <h2>FUEL DASHBOARD | NAVIGATION</h2>
    <div id="status">Starting map...</div>
</div>
<div id="notice"></div>
<div id="map"></div>

<script>
(function () {
    const latitude = __LATITUDE__;
    const longitude = __LONGITUDE__;
    const stations = __STATIONS__;
    const fuelPercent = __FUEL_PERCENT__;
    const markerColor = "__MARKER_COLOR__";

    function showNotice(message) {
        const notice = document.getElementById("notice");
        notice.style.display = "block";
        notice.textContent = message;
    }

    function startMap() {
        if (typeof L === "undefined") {
            document.getElementById("status").textContent =
                "Map library unavailable.";
            showNotice(
                "The map controls could not load. Check your internet connection "
                + "or network restrictions, then refresh this page."
            );
            return;
        }

        const map = L.map("map").setView([latitude, longitude], 14);

        const tileStatus = document.getElementById("status");
        let tilesLoaded = false;

        const osmTiles = L.tileLayer(
            "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
            {
                maxZoom: 19,
                attribution: "&copy; OpenStreetMap contributors"
            }
        );

        const alternateTiles = L.tileLayer(
            "https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png",
            {
                maxZoom: 19,
                subdomains: "abcd",
                attribution:
                    "&copy; OpenStreetMap contributors &copy; CARTO"
            }
        );

        osmTiles.on("tileload", function () {
            tilesLoaded = true;
            tileStatus.textContent =
                stations.length + " nearby gas stations | Fuel: "
                + fuelPercent.toFixed(0) + "%";
        });

        osmTiles.on("tileerror", function () {
            if (!tilesLoaded && !map.hasLayer(alternateTiles)) {
                map.removeLayer(osmTiles);
                alternateTiles.addTo(map);
                tileStatus.textContent = "Trying alternate map tiles...";
            }
        });

        alternateTiles.on("tileerror", function () {
            showNotice(
                "Map roads could not be downloaded. Check your internet "
                + "connection or network restrictions. You can still use "
                + "the Google Maps link below."
            );
        });

        osmTiles.addTo(map);

        L.marker([latitude, longitude])
            .addTo(map)
            .bindPopup("Your searched location")
            .openPopup();

        stations.forEach(function (station) {
            const marker = L.circleMarker(
                [station.latitude, station.longitude],
                {
                    radius: 8,
                    color: "#ffffff",
                    weight: 2,
                    fillColor: markerColor,
                    fillOpacity: 1
                }
            ).addTo(map);

            const destination =
                station.latitude + "," + station.longitude;

            const directions =
                "https://www.google.com/maps/dir/?api=1"
                + "&destination=" + encodeURIComponent(destination)
                + "&travelmode=driving";

            const popup = document.createElement("div");
            const name = document.createElement("strong");
            name.textContent = station.name || "Gas Station";
            popup.appendChild(name);
            popup.appendChild(document.createElement("br"));

            const address = document.createElement("span");
            address.textContent =
                station.address || "Address unavailable";
            popup.appendChild(address);
            popup.appendChild(document.createElement("br"));

            const distance = document.createElement("span");
            distance.textContent =
                Number(station.distance).toFixed(1) + " miles away";
            popup.appendChild(distance);
            popup.appendChild(document.createElement("br"));
            popup.appendChild(document.createElement("br"));

            const link = document.createElement("a");
            link.href = directions;
            link.target = "_blank";
            link.rel = "noopener";
            link.textContent = "Get driving directions";
            popup.appendChild(link);

            marker.bindPopup(popup);
        });

        if (stations.length === 0) {
            tileStatus.textContent =
                "Map loaded | No gas stations were returned for this search.";
        } else {
            tileStatus.textContent =
                stations.length + " nearby gas stations | Fuel: "
                + fuelPercent.toFixed(0) + "%";
        }

        setTimeout(function () {
            map.invalidateSize();
        }, 250);
    }

    function loadLeafletFallback() {
        const script = document.createElement("script");
        script.src =
            "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js";
        script.onload = startMap;
        script.onerror = function () {
            document.getElementById("status").textContent =
                "Could not connect to map services.";
            showNotice(
                "The map library could not be downloaded from either map "
                + "provider. Check your internet connection, firewall, or "
                + "network restrictions. You can open Google Maps using "
                + "the link below."
            );
        };
        document.head.appendChild(script);
    }

    const primaryScript = document.createElement("script");
    primaryScript.src =
        "https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.js";
    primaryScript.onload = startMap;
    primaryScript.onerror = loadLeafletFallback;
    document.head.appendChild(primaryScript);
})();
</script>

<div style="position:fixed;right:12px;bottom:12px;z-index:1200;
            background:#171717;padding:10px 14px;border:1px solid #555;
            border-radius:8px;font:13px Arial;">
  <a id="google-link" target="_blank" rel="noopener"
     style="color:#45d483;text-decoration:none;">Open this location in Google Maps</a>
</div>

<script>
document.getElementById("google-link").href =
    "https://www.google.com/maps/search/?api=1&query="
    + encodeURIComponent(__LATITUDE__ + "," + __LONGITUDE__);
</script>
</body>
</html>
"""

    html = html.replace("__LATITUDE__", repr(latitude))
    html = html.replace("__LONGITUDE__", repr(longitude))
    html = html.replace("__STATIONS__", station_data)
    html = html.replace("__FUEL_PERCENT__", repr(fuel_percent))
    html = html.replace("__MARKER_COLOR__", station_color)

    try:
        import pathlib
        import subprocess
        import sys

        file_path = pathlib.Path(tempfile.gettempdir()) / "fuel_dashboard_navigation.html"
        file_path.write_text(html, encoding="utf-8")

        opened = False

        # Try the system's default browser first.
        try:
            opened = webbrowser.open(file_path.resolve().as_uri(), new=2)
        except Exception:
            opened = False

        # Windows fallback: ask the operating system to open the HTML file.
        if not opened and os.name == "nt":
            try:
                os.startfile(str(file_path))
                opened = True
            except Exception:
                opened = False

        if not opened:
            messagebox.showinfo(
                "Open Navigation Map",
                "The map page was created, but your browser did not open "
                "automatically.\n\nOpen this file in Chrome or Edge:\n"
                + str(file_path)
            )

    except Exception as error:
        messagebox.showerror(
            "Navigation Error",
            "Could not create the map page:\n" + str(error)
        )


# ---------------- FUEL SYSTEM ----------------

def fuel_percentage():
    return (CURRENT_FUEL / MAX_FUEL) * 100


def update_fuel_display():
    percentage = fuel_percentage()
    estimated_range = CURRENT_FUEL * FUEL_ECONOMY

    fuel_value_label.config(
        text=f"{CURRENT_FUEL:.1f} / {MAX_FUEL:.1f} gallons"
    )

    fuel_percent_label.config(
        text=f"{percentage:.0f}%"
    )

    range_label.config(
        text=f"{estimated_range:.0f} miles"
    )

    fuel_canvas.delete("all")

    width = 400
    height = 22

    fuel_canvas.create_rectangle(
        0, 0, width, height,
        fill="#333333",
        outline=""
    )

    fill_width = width * percentage / 100

    color = GREEN

    if percentage <= CRITICAL_FUEL_PERCENT:
        color = RED
    elif percentage <= LOW_FUEL_PERCENT:
        color = "#e0a34a"

    fuel_canvas.create_rectangle(
        0, 0, fill_width, height,
        fill=color,
        outline=""
    )

    if percentage <= CRITICAL_FUEL_PERCENT:
        fuel_status_label.config(
            text="CRITICAL FUEL LEVEL",
            fg=RED
        )
    elif percentage <= LOW_FUEL_PERCENT:
        fuel_status_label.config(
            text="LOW FUEL - NEARBY STATIONS AVAILABLE",
            fg="#e0a34a"
        )
    else:
        fuel_status_label.config(
            text="FUEL LEVEL NORMAL",
            fg=GREEN
        )

    update_station_list()


def change_fuel(amount):
    global CURRENT_FUEL

    CURRENT_FUEL = max(
        0,
        min(MAX_FUEL, CURRENT_FUEL + amount)
    )

    update_fuel_display()


# ---------------- LOCATION SEARCH ----------------

def search_location():
    address = location_entry.get().strip()

    if not address:
        messagebox.showwarning(
            "Location",
            "Enter a street address, city, or ZIP code."
        )
        return

    search_button.config(
        state="disabled",
        text="SEARCHING..."
    )

    location_status.config(
        text="Finding location and nearby gas stations..."
    )

    threading.Thread(
        target=location_search_worker,
        args=(address,),
        daemon=True
    ).start()


def location_search_worker(address):
    global current_location, current_stations

    # Find the typed location first. A temporary gas-station API outage
    # should not discard a location that was successfully found.
    try:
        location = geocode_location(address)
    except Exception as error:
        error_message = f"{type(error).__name__}: {error}"
        root.after(
            0,
            lambda message=error_message: location_search_failed(message)
        )
        return

    station_warning = ""
    try:
        stations = find_nearby_stations(location[0], location[1])
    except Exception as error:
        stations = []
        station_warning = (
            "Location found, but gas-station data is temporarily unavailable. "
            "Try searching again shortly. (" + str(error) + ")"
        )

    current_location = location
    current_stations = stations

    root.after(
        0,
        lambda warning=station_warning: location_search_complete(address, warning)
    )


def location_search_complete(address, station_warning=""):
    search_button.config(
        state="normal",
        text="SEARCH LOCATION"
    )

    if station_warning:
        location_status.config(
            text=f"Location found: {address} | Gas station service unavailable"
        )
    else:
        location_status.config(
            text=f"Location found: {address} | {len(current_stations)} stations found"
        )

    update_station_list()

    if station_warning:
        messagebox.showwarning("Gas Station Search", station_warning)

    if fuel_percentage() <= LOW_FUEL_PERCENT:
        messagebox.showinfo(
            "Low Fuel",
            "Your fuel is low. Nearby gas stations are available "
            "in the Navigation section."
        )


def location_search_failed(error):
    search_button.config(
        state="normal",
        text="SEARCH LOCATION"
    )

    location_status.config(
        text="Location search failed."
    )

    messagebox.showerror(
        "Search Error",
        "Could not load location or gas stations.\n\n" + error
    )


# ---------------- GAS STATION LIST ----------------

def update_station_list():
    for widget in station_container.winfo_children():
        widget.destroy()

    if not current_stations:
        tk.Label(
            station_container,
            text="Search for a location to find nearby stations.",
            bg=PANEL,
            fg=GRAY,
            font=("Arial", 11)
        ).pack(anchor="w", padx=10, pady=12)

        return

    low_fuel = fuel_percentage() <= LOW_FUEL_PERCENT

    for index, station in enumerate(current_stations[:10]):
        card = tk.Frame(
            station_container,
            bg=PANEL_LIGHT,
            padx=12,
            pady=10
        )
        card.pack(fill="x", padx=8, pady=5)

        title = station["name"]

        if low_fuel and index == 0:
            title = "NEAREST: " + title

        tk.Label(
            card,
            text=title,
            bg=PANEL_LIGHT,
            fg=GREEN if low_fuel and index == 0 else WHITE,
            font=("Arial", 11, "bold")
        ).pack(anchor="w")

        tk.Label(
            card,
            text=station["address"],
            bg=PANEL_LIGHT,
            fg=GRAY,
            font=("Arial", 9),
            wraplength=650,
            justify="left"
        ).pack(anchor="w", pady=3)

        tk.Label(
            card,
            text=f"{station['distance']:.1f} miles away",
            bg=PANEL_LIGHT,
            fg=GREEN,
            font=("Arial", 10)
        ).pack(anchor="w")

        button_row = tk.Frame(card, bg=PANEL_LIGHT)
        button_row.pack(anchor="w", pady=5)

        tk.Button(
            button_row,
            text="GOOGLE MAPS",
            command=lambda s=station: open_station_maps(s),
            bg="#333333",
            fg=WHITE,
            relief="solid",
            bd=1
        ).pack(side="left", padx=(0, 7))

        tk.Button(
            button_row,
            text="DIRECTIONS",
            command=lambda s=station: open_station_directions(s),
            bg="#333333",
            fg=WHITE,
            relief="solid",
            bd=1
        ).pack(side="left")


def open_station_maps(station):
    query = urllib.parse.quote(
        station["name"] + " " + station["address"]
    )

    webbrowser.open(
        "https://www.google.com/maps/search/?api=1&query=" + query
    )


def open_station_directions(station):
    destination = (
        f"{station['latitude']},{station['longitude']}"
    )

    url = (
        "https://www.google.com/maps/dir/?api=1"
        f"&destination={destination}"
        "&travelmode=driving"
    )

    webbrowser.open(url)


# ---------------- PAGE SYSTEM ----------------

def show_page(page):
    for frame in pages.values():
        frame.pack_forget()

    pages[page].pack(
        fill="both",
        expand=True
    )

    for name, button in nav_buttons.items():
        button.config(
            bg=GREEN if name == page else PANEL_LIGHT,
            fg="#101010" if name == page else WHITE
        )


# ---------------- MAIN LAYOUT ----------------

header = tk.Frame(root, bg=BG)
header.pack(fill="x", padx=25, pady=20)

tk.Label(
    header,
    text="FUEL DASHBOARD",
    bg=BG,
    fg=WHITE,
    font=("Arial", 23, "bold")
).pack(side="left")

tk.Label(
    header,
    text="FUEL MANAGEMENT SYSTEM",
    bg=BG,
    fg=GRAY,
    font=("Arial", 10)
).pack(side="right", pady=8)


navigation_bar = tk.Frame(root, bg=BG)
navigation_bar.pack(fill="x", padx=25, pady=(0, 15))

pages = {}
nav_buttons = {}

for page_name in ["Dashboard", "Navigation"]:
    pages[page_name] = tk.Frame(root, bg=BG)

    button = tk.Button(
        navigation_bar,
        text=page_name.upper(),
        command=lambda p=page_name: show_page(p),
        bg=PANEL_LIGHT,
        fg=WHITE,
        font=("Arial", 10, "bold"),
        relief="solid",
        bd=1,
        padx=22,
        pady=10
    )

    button.pack(side="left", padx=(0, 10))
    nav_buttons[page_name] = button


# ---------------- DASHBOARD PAGE ----------------

dashboard = pages["Dashboard"]

tk.Label(
    dashboard,
    text="FUEL OVERVIEW",
    bg=BG,
    fg=WHITE,
    font=("Arial", 16, "bold")
).pack(anchor="w", padx=25, pady=10)

stats = tk.Frame(dashboard, bg=BG)
stats.pack(fill="x", padx=20)

def make_stat(parent, title, value):
    card = tk.Frame(
        parent,
        bg=PANEL,
        padx=18,
        pady=18
    )

    card.pack(
        side="left",
        fill="both",
        expand=True,
        padx=5
    )

    tk.Label(
        card,
        text=title,
        bg=PANEL,
        fg=GRAY,
        font=("Arial", 10)
    ).pack(anchor="w")

    label = tk.Label(
        card,
        text=value,
        bg=PANEL,
        fg=WHITE,
        font=("Arial", 20, "bold")
    )

    label.pack(anchor="w", pady=8)

    return label


fuel_value_label = make_stat(
    stats, "CURRENT FUEL", "13.5 gallons"
)

range_label = make_stat(
    stats, "ESTIMATED RANGE", "378 miles"
)

fuel_percent_label = make_stat(
    stats, "FUEL REMAINING", "75%"
)

fuel_section = tk.Frame(
    dashboard,
    bg=PANEL,
    padx=20,
    pady=18
)

fuel_section.pack(fill="x", padx=25, pady=20)

tk.Label(
    fuel_section,
    text="FUEL LEVEL",
    bg=PANEL,
    fg=WHITE,
    font=("Arial", 13, "bold")
).pack(anchor="w")

fuel_canvas = tk.Canvas(
    fuel_section,
    height=22,
    bg=PANEL,
    highlightthickness=0
)

fuel_canvas.pack(fill="x", pady=12)

fuel_status_label = tk.Label(
    fuel_section,
    text="FUEL LEVEL NORMAL",
    bg=PANEL,
    fg=GREEN,
    font=("Arial", 10, "bold")
)

fuel_status_label.pack(anchor="w")

fuel_controls = tk.Frame(fuel_section, bg=PANEL)
fuel_controls.pack(anchor="w", pady=12)

tk.Button(
    fuel_controls,
    text="- 1 GALLON",
    command=lambda: change_fuel(-1),
    bg="#333333",
    fg=WHITE,
    padx=15,
    pady=8
).pack(side="left", padx=(0, 8))

tk.Button(
    fuel_controls,
    text="+ 1 GALLON",
    command=lambda: change_fuel(1),
    bg="#333333",
    fg=WHITE,
    padx=15,
    pady=8
).pack(side="left")

tk.Button(
    fuel_controls,
    text="FULL TANK",
    command=lambda: set_full_tank(),
    bg="#333333",
    fg=WHITE,
    padx=15,
    pady=8
).pack(side="left", padx=8)


def set_full_tank():
    global CURRENT_FUEL
    CURRENT_FUEL = MAX_FUEL
    update_fuel_display()


# ---------------- LOCATION SECTION ----------------

location_section = tk.Frame(
    dashboard,
    bg=PANEL,
    padx=20,
    pady=18
)

location_section.pack(fill="x", padx=25, pady=5)

tk.Label(
    location_section,
    text="YOUR LOCATION",
    bg=PANEL,
    fg=WHITE,
    font=("Arial", 12, "bold")
).pack(anchor="w")

location_entry = tk.Entry(
    location_section,
    bg=PANEL_LIGHT,
    fg=WHITE,
    insertbackground=WHITE,
    relief="flat",
    font=("Arial", 12)
)

location_entry.pack(
    fill="x",
    pady=10,
    ipady=8
)

location_entry.insert(0, "Enter address, city, or ZIP code")

def clear_placeholder(event):
    if location_entry.get() == "Enter address, city, or ZIP code":
        location_entry.delete(0, "end")

location_entry.bind("<FocusIn>", clear_placeholder)
location_entry.bind("<Return>", lambda event: search_location())

search_button = tk.Button(
    location_section,
    text="SEARCH LOCATION",
    command=search_location,
    bg=GREEN,
    fg="#101010",
    font=("Arial", 10, "bold"),
    padx=18,
    pady=8
)

search_button.pack(anchor="w")

location_status = tk.Label(
    location_section,
    text="Enter a location to find nearby gas stations.",
    bg=PANEL,
    fg=GRAY,
    font=("Arial", 9)
)

location_status.pack(anchor="w", pady=8)


# ---------------- NAVIGATION PAGE ----------------

navigation_page = pages["Navigation"]

tk.Label(
    navigation_page,
    text="NAVIGATION",
    bg=BG,
    fg=WHITE,
    font=("Arial", 20, "bold")
).pack(anchor="w", padx=25, pady=(10, 5))

tk.Label(
    navigation_page,
    text="Real-world roads, buildings, and nearby fuel stations.",
    bg=BG,
    fg=GRAY,
    font=("Arial", 10)
).pack(anchor="w", padx=25)

map_panel = tk.Frame(
    navigation_page,
    bg=PANEL,
    padx=20,
    pady=20
)

map_panel.pack(fill="x", padx=25, pady=18)

tk.Label(
    map_panel,
    text="LIVE MAP",
    bg=PANEL,
    fg=WHITE,
    font=("Arial", 14, "bold")
).pack(anchor="w")

tk.Label(
    map_panel,
    text=(
        "Open the interactive map to see real-world roads, "
        "buildings, your searched location, and gas station markers."
    ),
    bg=PANEL,
    fg=GRAY,
    wraplength=800,
    justify="left"
).pack(anchor="w", pady=10)

tk.Button(
    map_panel,
    text="OPEN INTERACTIVE MAP",
    command=create_navigation_map,
    bg=GREEN,
    fg="#101010",
    font=("Arial", 11, "bold"),
    padx=20,
    pady=12
).pack(anchor="w", pady=8)

tk.Label(
    navigation_page,
    text="NEARBY GAS STATIONS",
    bg=BG,
    fg=WHITE,
    font=("Arial", 14, "bold")
).pack(anchor="w", padx=25, pady=(5, 8))

station_container = tk.Frame(
    navigation_page,
    bg=BG
)

station_container.pack(
    fill="both",
    expand=True,
    padx=18,
    pady=(0, 15)
)

# ---------------- START ----------------

update_fuel_display()
show_page("Dashboard")

root.mainloop()
