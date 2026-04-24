import csv
import hashlib
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.core.cache import cache

from routing.models import FuelStation
from routing.services.route_service import RouteServiceError, geocode_location


class Command(BaseCommand):
    help = "Load fuel stations and prices from CSV file"

    US_STATE_CODES = {
        "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA", "HI", "ID", "IL",
        "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT",
        "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI",
        "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "DC",
    }
    CANADA_PROVINCES = {"AB", "BC", "MB", "NB", "NL", "NS", "NT", "NU", "ON", "PE", "QC", "SK", "YT"}

    @staticmethod
    def _normalize(row):
        return {
            str(k).strip().lower(): ("" if v is None else str(v).strip())
            for k, v in row.items()
        }

    @staticmethod
    def _cache_key(prefix, value):
        digest = hashlib.sha256(value.lower().encode("utf-8")).hexdigest()
        return f"{prefix}:{digest}"

    def _country_hint(self, state_code):
        code = (state_code or "").strip().upper()
        if code in self.US_STATE_CODES:
            return "USA"
        if code in self.CANADA_PROVINCES:
            return "Canada"
        return ""

    def _resolve_coordinates(self, row):
        # Supports both legacy columns and OPIS client format.
        lat_raw = row.get("latitude", "")
        lon_raw = row.get("longitude", "")
        if lat_raw and lon_raw:
            return float(lat_raw), float(lon_raw)

        address = row.get("address", "")
        city = row.get("city", "")
        state = row.get("state", "")
        country = self._country_hint(state)
        if not any([address, city, state]):
            raise CommandError("Missing coordinates and address/city/state for geocoding")

        queries = []
        if address:
            queries.append(", ".join(part for part in [address, city, state, country] if part))
        queries.append(", ".join(part for part in [city, state, country] if part))
        queries.append(", ".join(part for part in [city, state] if part))

        for query in queries:
            if not query:
                continue
            geocode_cache_key = self._cache_key("fuel-loader-geocode", query)
            cached = cache.get(geocode_cache_key)
            if cached:
                return cached

            try:
                lat, lon = geocode_location(query)
                cache.set(geocode_cache_key, (lat, lon), timeout=60 * 60 * 24 * 30)
                return lat, lon
            except RouteServiceError:
                continue

        raise CommandError(
            f"Geocoding failed for station '{row.get('truckstop name') or row.get('name')}' "
            f"with city/state '{city}, {state}'"
        )

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            type=str,
            default=str(Path("data") / "fuel_stations.csv"),
            help="Path to fuel station CSV file",
        )

    def handle(self, *args, **options):
        file_path = Path(options["file"])
        if not file_path.exists():
            raise CommandError(f"File not found: {file_path}")

        created_count = 0
        updated_count = 0

        with file_path.open("r", encoding="utf-8") as csv_file:
            reader = csv.DictReader(csv_file)
            normalized_fields = {str(field).strip().lower() for field in (reader.fieldnames or [])}
            legacy_required = {"name", "city", "state", "latitude", "longitude", "price_per_gallon"}
            opis_required = {"truckstop name", "city", "state", "retail price"}
            if not (legacy_required.issubset(normalized_fields) or opis_required.issubset(normalized_fields)):
                raise CommandError(
                    "CSV must be either legacy format (name/city/state/latitude/longitude/price_per_gallon) "
                    "or OPIS format (Truckstop Name/City/State/Retail Price with optional Address)."
                )

            for raw_row in reader:
                row = self._normalize(raw_row)
                station_name = row.get("name") or row.get("truckstop name")
                city = row.get("city")
                state = row.get("state")
                price = row.get("price_per_gallon") or row.get("retail price")

                if not station_name or not city or not state or not price:
                    raise CommandError(
                        "Each row must include station name, city, state, and price (price_per_gallon or Retail Price)."
                    )

                latitude, longitude = self._resolve_coordinates(row)
                station, created = FuelStation.objects.update_or_create(
                    name=station_name,
                    latitude=latitude,
                    longitude=longitude,
                    defaults={
                        "city": city,
                        "state": state,
                        "price_per_gallon": price,
                    },
                )
                if created:
                    created_count += 1
                else:
                    updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Fuel data loaded. Created: {created_count}, Updated: {updated_count}"
            )
        )
