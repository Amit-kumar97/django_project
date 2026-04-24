import math
from decimal import Decimal
from typing import Dict, List, Sequence, Tuple

from django.db.models import QuerySet

from routing.models import FuelStation
from routing.utils import (
    build_fuel_markers,
    cumulative_route_distances,
    haversine_miles,
    interpolate_point_at_mile,
)

VEHICLE_RANGE_MILES = 500.0
MILES_PER_GALLON = 10.0
SEARCH_RADIUS_MILES = 150.0
FALLBACK_RADIUS_MILES = 300.0


class FuelServiceError(Exception):
    pass


def _bounding_box(lat: float, lon: float, radius_miles: float) -> Tuple[float, float, float, float]:
    lat_delta = radius_miles / 69.0
    lon_divisor = 69.0 * max(math.cos(math.radians(lat)), 0.01)
    lon_delta = radius_miles / lon_divisor
    return lat - lat_delta, lat + lat_delta, lon - lon_delta, lon + lon_delta


def _find_candidate_stations(lat: float, lon: float, radius_miles: float) -> QuerySet[FuelStation]:
    min_lat, max_lat, min_lon, max_lon = _bounding_box(lat, lon, radius_miles)
    return FuelStation.objects.filter(
        latitude__gte=min_lat,
        latitude__lte=max_lat,
        longitude__gte=min_lon,
        longitude__lte=max_lon,
    )


def _find_best_station(lat: float, lon: float) -> Tuple[FuelStation, float]:
    candidates = []
    for station in _find_candidate_stations(lat, lon, SEARCH_RADIUS_MILES):
        distance = haversine_miles(lat, lon, station.latitude, station.longitude)
        if distance <= SEARCH_RADIUS_MILES:
            candidates.append((station, distance))

    if not candidates:
        for station in _find_candidate_stations(lat, lon, FALLBACK_RADIUS_MILES):
            distance = haversine_miles(lat, lon, station.latitude, station.longitude)
            if distance <= FALLBACK_RADIUS_MILES:
                candidates.append((station, distance))

    if not candidates:
        raise FuelServiceError("No fuel stations found near route point")

    # Lowest price first; nearest station breaks ties.
    best_station, best_distance = sorted(
        candidates,
        key=lambda item: (float(item[0].price_per_gallon), item[1]),
    )[0]
    return best_station, best_distance


def _segment_gallons(total_distance: float, marker: float) -> float:
    remaining = max(total_distance - marker, 0.0)
    segment_distance = min(VEHICLE_RANGE_MILES, remaining)
    return round(segment_distance / MILES_PER_GALLON, 2)


def build_fuel_plan(total_distance_miles: float, geometry: Sequence[Sequence[float]]) -> Dict:
    if total_distance_miles <= 0:
        return {"fuel_stops": [], "total_fuel_cost": 0.0}

    if not FuelStation.objects.exists():
        raise FuelServiceError("Fuel station data not loaded")

    cumulative = cumulative_route_distances(geometry)
    fuel_stops: List[Dict] = []
    total_cost = Decimal("0.00")

    for marker in build_fuel_markers(total_distance_miles, VEHICLE_RANGE_MILES):
        stop_lat, stop_lon = interpolate_point_at_mile(geometry, cumulative, marker)
        station, _ = _find_best_station(stop_lat, stop_lon)

        gallons = Decimal(str(_segment_gallons(total_distance_miles, marker)))
        if gallons <= 0:
            continue

        cost = (gallons * station.price_per_gallon).quantize(Decimal("0.01"))
        total_cost += cost

        fuel_stops.append(
            {
                "location": f"{station.city}, {station.state}",
                "coordinates": [station.latitude, station.longitude],
                "price_per_gallon": float(station.price_per_gallon),
                "gallons_filled": float(gallons),
                "cost": float(cost),
            }
        )

    return {"fuel_stops": fuel_stops, "total_fuel_cost": float(total_cost)}
