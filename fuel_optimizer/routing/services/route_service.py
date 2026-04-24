import hashlib
from typing import Dict, Tuple

import requests
from django.conf import settings
from django.core.cache import cache

from routing.models import RouteCache


class RouteServiceError(Exception):
    pass


def _cache_key(prefix: str, *parts: str) -> str:
    digest = hashlib.sha256("|".join(parts).lower().encode("utf-8")).hexdigest()
    return f"{prefix}:{digest}"


def geocode_location(location: str) -> Tuple[float, float]:
    key = _cache_key("geocode", location)
    cached = cache.get(key)
    if cached:
        return cached

    params = {"q": location, "format": "json", "limit": 1, "countrycodes": "us"}
    headers = {"User-Agent": settings.GEOCODER_USER_AGENT}

    try:
        response = requests.get(
            f"{settings.NOMINATIM_BASE_URL}/search",
            params=params,
            headers=headers,
            timeout=12,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise RouteServiceError("Failed to geocode location") from exc

    payload = response.json()
    if not payload:
        raise RouteServiceError(f"Could not resolve location: {location}")

    lat = float(payload[0]["lat"])
    lon = float(payload[0]["lon"])
    cache.set(key, (lat, lon), timeout=settings.GEOCODE_CACHE_TIMEOUT_SECONDS)
    return lat, lon


def get_route(start: str, end: str) -> Dict:
    route_key = _cache_key("route", start, end)
    cached = cache.get(route_key)
    if cached:
        return cached

    start_lat, start_lon = geocode_location(start)
    end_lat, end_lon = geocode_location(end)

    # One routing API call returns the entire route geometry and distance.
    route_url = (
        f"{settings.OSRM_BASE_URL}/route/v1/driving/"
        f"{start_lon},{start_lat};{end_lon},{end_lat}"
    )
    params = {"overview": "full", "geometries": "geojson", "steps": "false"}

    try:
        response = requests.get(route_url, params=params, timeout=20)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise RouteServiceError("Failed to fetch route from routing provider") from exc

    payload = response.json()
    routes = payload.get("routes", [])
    if not routes:
        raise RouteServiceError("No route found for the provided locations")

    route = routes[0]
    distance_miles = round(float(route["distance"]) * 0.000621371, 2)
    # OSRM returns [lon, lat]. Convert to [lat, lon] for downstream logic.
    geometry = [[point[1], point[0]] for point in route["geometry"]["coordinates"]]

    data = {"distance_miles": distance_miles, "geometry": geometry}

    cache.set(route_key, data, timeout=settings.ROUTE_CACHE_TIMEOUT_SECONDS)
    RouteCache.objects.update_or_create(
        start=start,
        end=end,
        defaults={"distance_miles": distance_miles, "geometry": geometry},
    )

    return data
