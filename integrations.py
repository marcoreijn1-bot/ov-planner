"""Deterministic, free-data adapters for the OV-slaapplanner.

External providers are optional. No provider failure is interpreted as a free day.
"""
from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Amsterdam")
# Non-personal sample coordinates only; replace in private config.json
START = (52.0, 5.0)
STATION = (52.01, 5.01)


def route_points(a=START, b=STATION, count=5):
    """Temporary straight-line samples; use routed coordinates when available."""
    if count < 2:
        raise ValueError("count must be at least two")
    return [(a[0] + (b[0] - a[0]) * i / (count - 1),
             a[1] + (b[1] - a[1]) * i / (count - 1)) for i in range(count)]


def bike_route(a=START, b=STATION, timeout=12):
    """Fetch a cycle route geometry from the public FOSSGIS Valhalla demo.

    This is a best-effort public endpoint, not an SLA-backed service. `None`
    means no routed geometry; callers must label straight-line fallback as such.
    """
    body = json.dumps({
        "locations": [{"lat": a[0], "lon": a[1]}, {"lat": b[0], "lon": b[1]}],
        "costing": "bicycle", "units": "kilometers", "format": "osrm",
        "shape_format": "geojson",
    }).encode()
    req = urllib.request.Request(
        "https://valhalla1.openstreetmap.de/route", data=body,
        headers={"Content-Type": "application/json", "User-Agent": "OV-Slaapplanner/0.2 (personal use)"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            data = json.load(response)
        coordinates = data["routes"][0]["geometry"]["coordinates"]
        # Valhalla GeoJSON uses [longitude, latitude]. Reduce to five samples.
        if len(coordinates) < 2:
            return None
        count = min(5, len(coordinates))
        picks = sorted({round(i * (len(coordinates) - 1) / (count - 1)) for i in range(count)})
        return [(coordinates[i][1], coordinates[i][0]) for i in picks]
    except Exception:
        return None


def weather_for_bike_window(train_departure, bike_minutes=30,
                            probability_threshold=40, amount_threshold=0.1,
                            route_provider=bike_route):
    departure = train_departure if train_departure.tzinfo else train_departure.replace(tzinfo=TZ)
    start = departure - timedelta(minutes=bike_minutes)
    points = route_provider() or route_points()
    route_kind = "OSM-fietsroute" if route_provider and points != route_points() else "rechte-lijn-fallback"
    params = {
        "latitude": ",".join(str(p[0]) for p in points),
        "longitude": ",".join(str(p[1]) for p in points),
        "hourly": "precipitation_probability,precipitation",
        "forecast_days": 16, "timezone": "Europe/Amsterdam",
    }
    url = "https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(params)
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "OV-Slaapplanner/0.2"})
        with urllib.request.urlopen(request, timeout=15) as response:
            payload = json.load(response)
        forecasts = payload if isinstance(payload, list) else [payload]
        samples = []
        for forecast in forecasts:
            hourly = forecast["hourly"]
            for i, stamp in enumerate(hourly["time"]):
                observed = datetime.fromisoformat(stamp).replace(tzinfo=TZ)
                if start.replace(minute=0, second=0, microsecond=0) <= observed <= departure.replace(minute=0, second=0, microsecond=0):
                    probabilities = hourly.get("precipitation_probability") or []
                    amounts = hourly.get("precipitation") or []
                    samples.append({
                        "time": observed.isoformat(),
                        "probability_percent": probabilities[i] if i < len(probabilities) else None,
                        "precipitation_mm": amounts[i] if i < len(amounts) else None,
                    })
        rainy = any((s["probability_percent"] is not None and s["probability_percent"] >= probability_threshold)
                    or (s["precipitation_mm"] is not None and s["precipitation_mm"] >= amount_threshold)
                    for s in samples)
        if not samples:
            return {"status": "unknown", "rain_expected": True, "resolution": "uurlijk",
                    "route": route_kind, "route_points": len(points), "window_start": start.isoformat(),
                    "window_end": departure.isoformat(), "samples": [], "reason": "no_forecast_for_window"}
        return {"status": "ok", "rain_expected": rainy, "resolution": "uurlijk", "route": route_kind,
                "route_points": len(points), "window_start": start.isoformat(),
                "window_end": departure.isoformat(), "samples": samples}
    except Exception as exc:
        return {"status": "unknown", "rain_expected": True, "resolution": "unknown", "route": route_kind,
                "route_points": len(points), "window_start": start.isoformat(), "window_end": departure.isoformat(),
                "samples": [], "reason": type(exc).__name__}


class NSTrips:
    """Official NS Reisinformatie API adapter; fails closed without a key."""
    def __init__(self, key=None):
        self.key = key or os.environ.get("NS_API_KEY")

    def trips(self, origin_lat, origin_lng, dest_lat, dest_lng, arrive_by):
        if not self.key:
            return {"status": "blocked_no_api_key", "trips": []}
        params = {"originLat": origin_lat, "originLng": origin_lng,
                  "destinationLat": dest_lat, "destinationLng": dest_lng,
                  "dateTime": arrive_by.isoformat(), "searchForArrival": True, "lang": "nl"}
        url = "https://gateway.apiportal.ns.nl/reisinformatie-api/api/v3/trips?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"Ocp-Apim-Subscription-Key": self.key,
                                                    "User-Agent": "OV-Slaapplanner/0.2"})
        try:
            with urllib.request.urlopen(req, timeout=20) as response:
                return {"status": "ok", "payload": json.load(response)}
        except Exception as exc:
            return {"status": "error", "error_type": type(exc).__name__}


class TransitousTrips:
    """Optional keyless trip search; best effort, community operated.

    Production use is conditional on publishing this non-commercial project
    under an open-source licence, as required by Transitous usage policy.
    """
    endpoint = "https://api.transitous.org/api/v6/plan"

    def trips(self, origin_lat, origin_lng, dest_lat, dest_lng, arrive_by, timeout=15):
        params = {
            "fromPlace": f"{origin_lat},{origin_lng}",
            "toPlace": f"{dest_lat},{dest_lng}",
            "time": arrive_by.astimezone(TZ).isoformat(),
            "arriveBy": "true", "timetableView": "false",
            "transitModes": "TRANSIT", "detailedLegs": "true",
        }
        contact = os.environ.get("OV_PLANNER_CONTACT", "").strip()
        if not contact or " " in contact:
            return {"status": "blocked_missing_contact", "trips": [], "provider": "Transitous"}
        req = urllib.request.Request(self.endpoint + "?" + urllib.parse.urlencode(params),
                                     headers={"User-Agent": f"OV-Planner/0.1 (contact: {contact})",
                                              "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                payload = json.load(response)
            if not isinstance(payload, dict) or not payload.get("itineraries"):
                return {"status": "no_routes", "trips": [], "provider": "Transitous"}
            return {"status": "ok", "payload": payload, "provider": "Transitous"}
        except Exception as exc:
            return {"status": "error", "error_type": type(exc).__name__, "trips": [], "provider": "Transitous"}


def simulated_trips(arrive_by):
    """Deterministic fixture; explicitly not a live timetable or disruption feed."""
    arrival = arrive_by.astimezone(TZ)
    departure = arrival - timedelta(minutes=48)
    return {"status": "simulated", "provider": "fixture", "trips": [{
        "departure": departure.isoformat(), "arrival": arrival.isoformat(),
        "duration_minutes": 48, "transfers": 1,
        "legs": [
            {"mode": "WALK", "from": "Start", "to": "Veenendaal-De Klomp", "minutes": 8},
            {"mode": "RAIL", "from": "Veenendaal-De Klomp", "to": "Utrecht Centraal", "minutes": 30,
                 "line": "SIMULATIE"},
            {"mode": "RAIL", "from": "Utrecht Centraal", "to": "Bestemming", "minutes": 10,
                 "line": "SIMULATIE"},
        ],
        "disruptions": [], "warning": "Gesimuleerde reisgegevens; niet gebruiken als werkelijk reisadvies.",
    }]}
