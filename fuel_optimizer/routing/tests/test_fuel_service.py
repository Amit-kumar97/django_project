from django.test import TestCase

from routing.models import FuelStation
from routing.services.fuel_service import build_fuel_plan


class FuelServiceTests(TestCase):
    def setUp(self):
        FuelStation.objects.create(
            name="Cheap Fuel 1",
            city="Point A",
            state="TX",
            latitude=30.0,
            longitude=-97.0,
            price_per_gallon=3.100,
        )
        FuelStation.objects.create(
            name="Cheap Fuel 2",
            city="Point B",
            state="TX",
            latitude=31.0,
            longitude=-98.0,
            price_per_gallon=3.000,
        )

    def test_build_fuel_plan(self):
        geometry = [
            [30.0, -97.0],
            [30.5, -97.5],
            [31.0, -98.0],
        ]
        result = build_fuel_plan(total_distance_miles=520.0, geometry=geometry)

        self.assertIn("fuel_stops", result)
        self.assertIn("total_fuel_cost", result)
        self.assertGreaterEqual(len(result["fuel_stops"]), 1)
