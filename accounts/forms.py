from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm

from .models import LaboratoryProfile



class LaboratorySignUpForm(UserCreationForm):

    laboratory_name = forms.CharField(
        max_length=200,
        label="Laboratory Name"
    )

    contact_person_name = forms.CharField(
        max_length=150,
        label="Contact Person Name"
    )

    contact_person_email = forms.EmailField(
        label="Contact Person Email"
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["password2"].label = "Confirm Password"

        self.order_fields([
            "laboratory_name",
            "contact_person_name",
            "contact_person_email",
            "username",
            "password1",
            "password2",
        ])

    def save(self, commit=True):
        user = super().save(commit=commit)

        if commit:
            LaboratoryProfile.objects.create(
                user=user,
                laboratory_name=self.cleaned_data["laboratory_name"],
                contact_person_name=self.cleaned_data["contact_person_name"],
                contact_person_email=self.cleaned_data["contact_person_email"],
            )

        return user
    


