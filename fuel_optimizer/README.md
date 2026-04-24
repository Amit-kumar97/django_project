# Fuel Optimizer API

Production-ready Django REST API that calculates route fuel cost for U.S. road trips by combining routing data with fuel price data.

Given a start and end location, the API:
- resolves both locations,
- fetches the full route in one routing API call,
- selects cost-optimized fuel stops along the route,
- returns total fuel cost.

## Features

- Django 5 + Django REST Framework
- Routing integration (OSRM)
- Geocoding integration (Nominatim)
- Route caching (Django cache framework)
- Fuel station price ingestion from CSV
- Fuel stop optimization logic
- Swagger/OpenAPI docs
- Unit tests
- Docker support

## Tech Stack

- Python 3.11+
- Django
- Django REST Framework
- SQLite (default)
- Redis (optional cache backend)

## How It Works

1. Input: `start` and `end` locations (U.S.)
2. Geocode locations to coordinates
3. Fetch route once from OSRM
4. Compute distance in miles and extract route geometry
5. Break route into 500-mile segments
6. For each segment marker, find nearby fuel stations and choose the lowest-price option
7. Calculate fuel needed per segment using 10 mpg
8. Sum segment costs and return output

Vehicle assumptions used:
- Range per full tank: 500 miles
- Mileage: 10 miles/gallon

## Project Structure

```text
fuel_optimizer/
  manage.py
  README.md
  requirements.txt
  .env.example
  Dockerfile
  docker-compose.yml
  data/
    fuel_stations.csv
  fuel_optimizer/
    settings.py
    urls.py
    asgi.py
    wsgi.py
  routing/
    models.py
    serializers.py
    views.py
    urls.py
    utils.py
    services/
      route_service.py
      fuel_service.py
    management/
      commands/
        load_fuel_data.py
    tests/
      test_api.py
      test_fuel_service.py
```

## Prerequisites

- Git
- Python 3.11 or newer
- (Optional) Docker Desktop
- Internet access (for OSRM + Nominatim API calls)

## Install and Run from GitHub

Replace `<your-repo-url>` with your repository URL.

### Windows PowerShell

```powershell
git clone <your-repo-url>
cd fuel_optimizer
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py load_fuel_data --file data/fuel_stations.csv
python manage.py runserver
```

### macOS/Linux

```bash
git clone <your-repo-url>
cd fuel_optimizer
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py load_fuel_data --file data/fuel_stations.csv
python manage.py runserver
```

Server will start at:
- `http://127.0.0.1:8000/`

## Environment Variables

You can use defaults or configure via environment variables.

Important settings:
- `DJANGO_SECRET_KEY`
- `DJANGO_DEBUG`
- `DJANGO_ALLOWED_HOSTS`
- `OSRM_BASE_URL` (default: `http://router.project-osrm.org`)
- `NOMINATIM_BASE_URL` (default: `https://nominatim.openstreetmap.org`)
- `GEOCODER_USER_AGENT`
- `REDIS_URL` (optional, enables Redis cache)

Example template: `.env.example`

## API Documentation

- Swagger UI: `GET /api/docs/`
- OpenAPI schema: `GET /api/schema/`

When server is running:
- `http://127.0.0.1:8000/api/docs/`

## API Endpoints

### 1) Calculate Route + Fuel Cost

- Method: `POST`
- Endpoint: `/api/route/`
- Full URL: `http://127.0.0.1:8000/api/route/`

Request body:

```json
{
  "start": "New York, NY",
  "end": "Los Angeles, CA"
}
```

Successful response example:

```json
{
  "route": {
    "distance_miles": 2798.31,
    "geometry": [[40.7128, -74.006], [34.0522, -118.2437]]
  },
  "fuel_stops": [
    {
      "location": "Columbus, OH",
      "coordinates": [39.9612, -82.9988],
      "price_per_gallon": 3.42,
      "gallons_filled": 50.0,
      "cost": 171.0
    }
  ],
  "total_fuel_cost": 949.8
}
```

### 2) Get Cached Routes (Bonus)

- Method: `GET`
- Endpoint: `/api/route/cache/`
- Full URL: `http://127.0.0.1:8000/api/route/cache/`
- Returns the latest cached route entries.

Specific cached route:

- `GET /api/route/cache/?start=New York, NY&end=Los Angeles, CA`

## Step-by-Step Postman Testing

### Test A: Route Optimization API

1. Open Postman and create a new request.
2. Set method to `POST`.
3. URL: `http://127.0.0.1:8000/api/route/`
4. Go to **Headers** and add:
   - `Content-Type: application/json`
5. Go to **Body** -> **raw** -> **JSON**.
6. Paste this input:

```json
{
  "start": "New York, NY",
  "end": "Los Angeles, CA"
}
```

7. Click **Send**.
8. Verify response has:
   - `route.distance_miles`
   - `route.geometry`
   - `fuel_stops`
   - `total_fuel_cost`

### Test B: Cached Routes API

1. Create a new request.
2. Set method to `GET`.
3. URL: `http://127.0.0.1:8000/api/route/cache/`
4. Click **Send**.
5. You should see cached route entries.

### Test C: Cached Route by Start/End

1. Set method to `GET`.
2. URL:
   `http://127.0.0.1:8000/api/route/cache/?start=New York, NY&end=Los Angeles, CA`
3. Click **Send**.
4. You should receive one cached route object if it exists.

## CSV Fuel Data Format

The loader supports two formats:

### Legacy format

```csv
name,city,state,latitude,longitude,price_per_gallon
```

### OPIS client format (supported)

```csv
OPIS Truckstop ID,Truckstop Name,Address,City,State,Rack ID,Retail Price
```

Command to load data:

```bash
python manage.py load_fuel_data --file data/fuel_stations.csv
```

Notes:
- If latitude/longitude are not provided (OPIS format), loader geocodes station coordinates from address/city/state.
- Geocode results are cached to reduce repeated external calls.

## Error Codes and Meaning

- `200 OK`: Request successful
- `400 Bad Request`: Input issue or no usable stations found near route points
- `404 Not Found`: Cached route not found (cache endpoint)
- `502 Bad Gateway`: External geocoding/routing provider failed

## Troubleshooting

### 1) `connect ECONNREFUSED 127.0.0.1:8000`

Cause: Django server is not running.

Fix:

```powershell
cd <project-root>
python manage.py runserver
```

Then retry API call.

### 2) `can't open file ... manage.py`

Cause: Running command from wrong directory.

Fix:
- Go to folder that contains `manage.py`, or
- Run with full path:

```powershell
python C:\path\to\fuel_optimizer\manage.py runserver
```

### 3) `400` with `No fuel stations found near route point`

Cause: Fuel stations not loaded, bad coordinates, or sparse dataset.

Fix:
1. Reload data:

```bash
python manage.py load_fuel_data --file data/fuel_stations.csv
```

2. Verify station count in Django shell:

```bash
python manage.py shell
```

```python
from routing.models import FuelStation
FuelStation.objects.count()
```

3. Use a richer station dataset for better nationwide coverage.

### 4) `502` geocoding/routing errors

Cause: External provider timeout/rate-limit/network issue.

Fix:
- Check internet connection.
- Retry request after a short wait.
- Confirm provider URLs in settings/environment.
- Ensure custom `GEOCODER_USER_AGENT` is set.

### 5) Data not updating after CSV changes

Cause: Old rows still in DB or same unique keys.

Fix:
- Re-run loader command.
- If needed, clear `FuelStation` table in admin/shell and load again.

## Run Tests

```bash
python manage.py test
```

## Run with Docker

```bash
docker compose up --build
```

This will:
- build image,
- run migrations,
- load fuel CSV,
- start app on port 8000.

## Production Notes

- Use PostgreSQL instead of SQLite.
- Use Redis cache (`REDIS_URL`) in production.
- Run behind Gunicorn/Uvicorn + reverse proxy.
- Add API rate limiting, structured logging, monitoring, and retries/backoff for external APIs.
- Keep fuel price data refreshed (scheduled import job).

## License

For internal/client assessment use. Add your project license as needed.
