import json
import unittest
from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

from integrations import NSTrips, TransitousTrips, bike_route, simulated_trips, weather_for_bike_window

Z = ZoneInfo("Europe/Amsterdam")


class TransitAndWeatherTests(unittest.TestCase):
    def test_simulation_is_explicit_and_deterministic(self):
        target = datetime(2026, 12, 14, 9, 0, tzinfo=Z)
        a, b = simulated_trips(target), simulated_trips(target)
        self.assertEqual(a, b)
        self.assertEqual(a["status"], "simulated")
        self.assertIn("werkelijk reisadvies", a["trips"][0]["warning"].lower())
        self.assertEqual(len(a["trips"][0]["legs"]), 3)

    def test_ns_fails_closed_without_key(self):
        with patch.dict("os.environ", {"NS_API_KEY": ""}):
            self.assertEqual(NSTrips(key="").trips(0, 0, 0, 0, datetime.now(Z)),
                             {"status": "blocked_no_api_key", "trips": []})

    def test_transitous_api_response_normal_shape_is_available(self):
        payload = {
            "itineraries": [
                {"duration": 600, "transfers": 0, "legs": [
                    {"from": {"departure": "2026-12-14T08:00:00Z"},
                     "to": {"arrival": "2026-12-14T08:10:00Z"}}
                ]}
            ]
        }
        class Response:
            status = 200
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return json.dumps(payload).encode()
        with patch.dict("os.environ", {"OV_PLANNER_CONTACT": "mailto:planner@example.org"}), \
             patch("integrations.urllib.request.urlopen", return_value=Response()) as open_url:
            result = TransitousTrips().trips(52.09, 5.12, 52.08, 5.13,
                                              datetime(2026, 12, 14, 9, tzinfo=Z))
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["payload"]["itineraries"][0]["duration"], 600)
        self.assertEqual(open_url.call_args.kwargs["timeout"], 15)

    def test_transitous_blocks_when_required_contact_is_missing(self):
        with patch.dict("os.environ", {"OV_PLANNER_CONTACT": ""}), \
             patch("integrations.urllib.request.urlopen") as open_url:
            result = TransitousTrips().trips(52.09, 5.12, 52.08, 5.13,
                                              datetime(2026, 12, 14, 9, tzinfo=Z))
        self.assertEqual(result["status"], "blocked_missing_contact")
        open_url.assert_not_called()

    def test_bike_route_parses_osrm_geojson_response(self):
        payload = {"routes": [{"geometry": {"type": "LineString", "coordinates": [[5.12, 52.09], [5.13, 52.08]]}}]}
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def __iter__(self): return iter(())
        with patch("integrations.urllib.request.urlopen") as open_url:
            open_url.return_value.__enter__.return_value = Response()
            open_url.return_value.__enter__.return_value.read = lambda: json.dumps(payload).encode()
            # json.load calls .read() on the response
            self.assertEqual(bike_route((52.09, 5.12), (52.08, 5.13), timeout=1),
                             [(52.09, 5.12), (52.08, 5.13)])

    def test_weather_falls_back_to_rain_when_provider_fails(self):
        departure = datetime(2026, 12, 14, 9, tzinfo=Z)
        with patch("integrations.urllib.request.urlopen", side_effect=TimeoutError):
            result = weather_for_bike_window(departure, route_provider=lambda: [(52.09, 5.12), (52.08, 5.13)])
        self.assertEqual(result["status"], "unknown")
        self.assertTrue(result["rain_expected"])
        self.assertEqual(result["route"], "OSM-fietsroute")


if __name__ == "__main__":
    unittest.main()
