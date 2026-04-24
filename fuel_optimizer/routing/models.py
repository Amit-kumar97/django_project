from django.db import models


class FuelStation(models.Model):
    name = models.CharField(max_length=150)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=50)
    latitude = models.FloatField(db_index=True)
    longitude = models.FloatField(db_index=True)
    price_per_gallon = models.DecimalField(max_digits=6, decimal_places=3)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["latitude", "longitude"]),
            models.Index(fields=["state", "city"]),
        ]
        unique_together = ("name", "latitude", "longitude")

    def __str__(self):
        return f"{self.name} ({self.city}, {self.state})"


class RouteCache(models.Model):
    start = models.CharField(max_length=255)
    end = models.CharField(max_length=255)
    distance_miles = models.FloatField()
    geometry = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["start", "end"])]
        unique_together = ("start", "end")

    def __str__(self):
        return f"{self.start} -> {self.end}"
