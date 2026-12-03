from django.db import models
from django.contrib.auth.models import User


class LaboratoryProfile(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE
    )

    laboratory_name = models.CharField(max_length=200)

    contact_person_name = models.CharField(max_length=150)

    contact_person_email = models.EmailField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.laboratory_name