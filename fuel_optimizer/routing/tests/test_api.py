from unittest.mock import patch

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from routing.models import RouteCache


class RouteApiTests(APITestCase):
    @patch("routing.views.build_fuel_plan")
    @patch("routing.views.get_route")
    def test_route_post_success(self, mock_get_route, mock_build_fuel_plan):
        mock_get_route.return_value = {
            "distance_miles": 2800.0,
            "geometry": [[40.7128, -74.0060], [34.0522, -118.2437]],
        }
        mock_build_fuel_plan.return_value = {
            "fuel_stops": [
                {
                    "location": "Columbus, OH",
                    "coordinates": [39.9612, -82.9988],
                    "price_per_gallon": 3.45,
                    "gallons_filled": 50.0,
                    "cost": 172.5,
                }
            ],
            "total_fuel_cost": 172.5,
        }

        response = self.client.post(
            reverse("route-api"),
            {"start": "New York, NY", "end": "Los Angeles, CA"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("route", response.data)
        self.assertIn("fuel_stops", response.data)
        self.assertIn("total_fuel_cost", response.data)

    def test_route_post_validation(self):
        response = self.client.post(reverse("route-api"), {"start": "Only one"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_get_cached_route(self):
        RouteCache.objects.create(
            start="New York, NY",
            end="Los Angeles, CA",
            distance_miles=2800,
            geometry=[[40.7128, -74.0060], [34.0522, -118.2437]],
        )

        response = self.client.get(
            reverse("route-cache-api"),
            {"start": "New York, NY", "end": "Los Angeles, CA"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("route", response.data)
