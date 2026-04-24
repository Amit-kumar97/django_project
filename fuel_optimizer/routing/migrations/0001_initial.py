from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="FuelStation",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=150)),
                ("city", models.CharField(max_length=100)),
                ("state", models.CharField(max_length=50)),
                ("latitude", models.FloatField(db_index=True)),
                ("longitude", models.FloatField(db_index=True)),
                ("price_per_gallon", models.DecimalField(decimal_places=3, max_digits=6)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "indexes": [
                    models.Index(fields=["latitude", "longitude"], name="routing_fuel_lat_lon"),
                    models.Index(fields=["state", "city"], name="routing_fuel_state_city"),
                ],
                "unique_together": {("name", "latitude", "longitude")},
            },
        ),
        migrations.CreateModel(
            name="RouteCache",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("start", models.CharField(max_length=255)),
                ("end", models.CharField(max_length=255)),
                ("distance_miles", models.FloatField()),
                ("geometry", models.JSONField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "indexes": [models.Index(fields=["start", "end"], name="routing_route_start_end")],
                "unique_together": {("start", "end")},
            },
        ),
    ]
