import math
from typing import Iterable, List, Sequence, Tuple

EARTH_RADIUS_MILES = 3958.8


def haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    lat1_rad, lon1_rad = math.radians(lat1), math.radians(lon1)
    lat2_rad, lon2_rad = math.radians(lat2), math.radians(lon2)

    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return EARTH_RADIUS_MILES * c


def cumulative_route_distances(geometry: Sequence[Sequence[float]]) -> List[float]:
    if len(geometry) < 2:
        return [0.0]

    cumulative = [0.0]
    running = 0.0
    for i in range(1, len(geometry)):
        prev_lat, prev_lon = geometry[i - 1]
        curr_lat, curr_lon = geometry[i]
        running += haversine_miles(prev_lat, prev_lon, curr_lat, curr_lon)
        cumulative.append(running)
    return cumulative


def interpolate_point_at_mile(
    geometry: Sequence[Sequence[float]],
    cumulative: Sequence[float],
    mile_marker: float,
) -> Tuple[float, float]:
    if not geometry:
        raise ValueError("Geometry is empty")
    if len(geometry) == 1:
        return float(geometry[0][0]), float(geometry[0][1])

    if mile_marker <= 0:
        return float(geometry[0][0]), float(geometry[0][1])
    if mile_marker >= cumulative[-1]:
        return float(geometry[-1][0]), float(geometry[-1][1])

    for i in range(1, len(cumulative)):
        if cumulative[i] >= mile_marker:
            prev_mile = cumulative[i - 1]
            next_mile = cumulative[i]
            if math.isclose(next_mile, prev_mile):
                return float(geometry[i][0]), float(geometry[i][1])

            ratio = (mile_marker - prev_mile) / (next_mile - prev_mile)
            lat1, lon1 = geometry[i - 1]
            lat2, lon2 = geometry[i]
            lat = lat1 + (lat2 - lat1) * ratio
            lon = lon1 + (lon2 - lon1) * ratio
            return float(lat), float(lon)

    return float(geometry[-1][0]), float(geometry[-1][1])


def build_fuel_markers(total_distance_miles: float, range_miles: float) -> Iterable[float]:
    marker = 0.0
    while marker < total_distance_miles:
        yield marker
        marker += range_miles
