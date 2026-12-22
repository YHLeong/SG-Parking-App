# Lots Nearby (HDB parking finder MVP)
Requires Python 3.10+.

    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env    # add a OneMap account: https://www.onemap.gov.sg/apidocs/register
    uvicorn app:app         # open http://localhost:8000
    pytest

- LIVE: current API data. CACHED: last snapshot (API failed or record over 30 min old). UNAVAILABLE: no data.
- Yellow: free lots <= max(5, 10% of total). Stale records are grey.
- Scope: HDB car lots only. No database (in-memory cache), URA/LTA/mall data, satellite layer,
  favourites, history, filters, dark mode or notifications.
- The public OpenStreetMap tile server is for light use; choose a tile provider before deploying.
