from django.db import models


class Asset(models.Model):
    class Condition(models.TextChoices):
        NEW = "new", "New"
        GOOD = "good", "Good"
        DAMAGED = "damaged", "Damaged"
        RETIRED = "retired", "Retired"

    asset_tag = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=150)
    category = models.CharField(max_length=60)
    purchase_date = models.DateField()
    purchase_value = models.DecimalField(max_digits=12, decimal_places=2)
    useful_life_years = models.PositiveSmallIntegerField(default=3)
    condition = models.CharField(max_length=20, choices=Condition.choices, default=Condition.NEW)


class AssetAssignment(models.Model):
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="assignments")
    employee = models.ForeignKey("employee.Employee", on_delete=models.CASCADE, related_name="asset_assignments")
    assigned_at = models.DateTimeField(auto_now_add=True)
    returned_at = models.DateTimeField(null=True, blank=True)
    return_condition = models.CharField(max_length=20, choices=Asset.Condition.choices, blank=True)

    class Meta:
        indexes = [models.Index(fields=["asset", "returned_at"])]
