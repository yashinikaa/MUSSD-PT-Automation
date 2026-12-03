from django.db import models


class PTAnalysis(models.Model):

    class AnalysisStatus(models.TextChoices):
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    programme = models.ForeignKey(
        "proficiency_testing.PTProgramme",
        on_delete=models.CASCADE,
        related_name="analyses"
    )

    assigned_value = models.FloatField()

    assigned_uncertainty = models.FloatField()

    standard_deviation = models.FloatField(
        null=True,
        blank=True
    )

    number_of_submissions = models.PositiveIntegerField(default=0)

    number_of_valid_results = models.PositiveIntegerField(default=0)

    number_of_outliers = models.PositiveIntegerField(default=0)

    grubbs_history = models.JSONField(
        default=list,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=AnalysisStatus.choices,
        default=AnalysisStatus.COMPLETED
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f"Analysis - {self.programme.programme_name} "
            f"({self.created_at:%Y-%m-%d})"
        )


class PTLaboratoryEvaluation(models.Model):

    analysis = models.ForeignKey(
        PTAnalysis,
        on_delete=models.CASCADE,
        related_name="laboratory_evaluations"
    )

    result = models.ForeignKey(
        "proficiency_testing.PTResult",
        on_delete=models.CASCADE,
        related_name="evaluations"
    )

    laboratory_name = models.CharField(max_length=200)

    measured_value = models.FloatField()

    is_outlier = models.BooleanField(default=False)

    z_score = models.FloatField(
        null=True,
        blank=True
    )

    z_performance = models.CharField(
        max_length=30,
        blank=True
    )

    expanded_uncertainty = models.FloatField(
        null=True,
        blank=True
    )

    en_value = models.FloatField(
        null=True,
        blank=True
    )

    en_performance = models.CharField(
        max_length=40,
        blank=True
    )

    remarks = models.CharField(
        max_length=100,
        blank=True
    )

    class Meta:
        ordering = ["laboratory_name"]
        unique_together = ("analysis", "result")

    def __str__(self):
        return (
            f"{self.laboratory_name} - "
            f"{self.analysis.programme.programme_name}"
        )