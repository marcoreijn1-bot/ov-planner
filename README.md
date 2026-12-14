# OV Planner

A personal, privacy-conscious public-transit and sleep-planning prototype. Reliable background automation is the primary development goal; the Android alarm component is next. The web dashboard and visual interface are lower priority.

## Status

This project is not yet a production alarm system. Journey data and forecasts can be incomplete or unavailable. Never rely on a generated plan as the sole means of catching a journey, and do not enable real alarms until the target Android device has passed acceptance testing.

Transitous is the preferred source for complete multimodal journey planning. Its public API is community-operated and best-effort; availability and timetable coverage are not guaranteed. Live use is subject to Transitous' current usage policy, including open-source publication, non-commercial/light use, an identifying User-Agent with contact, visible source attribution, and coordination for substantial or automated request volume. Review <https://transitous.org/api/> and <https://transitous.org/sources/> before deployment. OpenStreetMap data attribution requirements also apply.

## Privacy and setup

1. Use Python 3.11+ and install dependencies with `python -m pip install -r requirements.txt`.
2. Copy `config.example.json` to `config.json`.
3. Replace each `.invalid` sample calendar URL with your own private feed URL. Do not commit `config.json`, `.env`, calendar files, generated data, or logs.
4. Restrict private configuration permissions (for example `chmod 600 config.json`; keep `data/` private).
5. Set provider credentials through the process environment or a private environment file; never put secrets in source or issue reports.
6. Set `OV_PLANNER_CONTACT` to a maintainer email address or project website; Transitous requests are blocked unless this identifying contact is configured. Do not use a secret or personal calendar URL as contact metadata.
7. Transitous production use requires an open-source publication and non-commercial/light usage; keep live requests disabled until final publication/approval and policy prerequisites are fulfilled.
8. Run tests with `python -m unittest discover -v`.

The runtime config can be selected with `OV_PLANNER_CONFIG=/private/path/config.json`; otherwise the app reads `config.json` next to `server.py`.

## Transitous attribution

Journey planning uses the community Transitous API when enabled. **Transitous — community public-transport data; best-effort.** [API usage policy](https://transitous.org/api/) · [Data sources and attribution](https://transitous.org/sources/). This project is not affiliated with Transitous or OpenStreetMap.

## License

MIT; see [LICENSE](LICENSE). Third-party transit feeds and map data remain subject to their own terms and licenses.
