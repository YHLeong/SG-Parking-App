# Lots Nearby

Find HDB parking near your destination in Singapore.

Search for a place or postal code, compare nearby carparks on a map, and open directions in Google Maps.

## Features

- Location search through OneMap
- HDB car lot availability from data.gov.sg
- Radius of 500 m to 5 km
- Sorting by distance, free lots or occupancy
- Clustered map markers and a mobile layout
- Refresh every 60 seconds, with data age labelled

## Marker colours

| Colour | Meaning |
|---|---|
| Green | Available |
| Yellow | Free lots at or below 10% of total, or 5 lots |
| Red | Full |
| Grey | Missing or stale data |

## Quick start

Requires Python 3.10+ and a [OneMap account](https://www.onemap.gov.sg/apidocs/register).

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env   # add your OneMap email and password
.venv\Scripts\python -m uvicorn app:app
```

Open http://localhost:8000. On macOS or Linux, use `python3`, `.venv/bin/python` and `cp`.

## Project structure

```text
app.py              FastAPI backend
static/index.html   Leaflet frontend
test_app.py         Unit tests
requirements.txt    Python dependencies
.env.example        Configuration template
```

## Tests

```powershell
.venv\Scripts\python -m pytest
```

## Limitations

- HDB car lots only; no roadside, URA, LTA or mall parking
- Distances are straight-line, not driving distances
- In-memory cache; no database
- The public OpenStreetMap tile server is for light use only

## Licence

[AGPL-3.0-or-later](LICENSE). Third-party libraries, map tiles and government data remain under their own terms.
