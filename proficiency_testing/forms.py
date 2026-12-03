from django import forms
from .models import (
    PTRegistration,
    PTPaymentSubmission,
    PTTechnicalProtocolSection,
    PTSampleShipment,
    PTResult,
    PTElectrodeCalibration,
    PTCalibrationReading,
    PTSampleMeasurement,
)
# Laboratory PT Registration Form
class PTRegistrationForm(forms.ModelForm):

    class Meta:
        model = PTRegistration

        fields = [
            "laboratory_name",
            "contact_person_name",
            "designation",
            "contact_person_email",
            "postal_address",
            "telephone_number",
            "fax_number",
            "laboratory_email",
            "authorized_person_name",
            "authorized_person_designation",
            "requires_outdoor_pt",
            "requires_transport",
            "requires_officer_subsistence",
        ]

        labels = {
            "laboratory_name": "Laboratory Name",
            "contact_person_name": "Contact Person Name",
            "designation": "Designation",
            "contact_person_email": "Contact Person Email",
            "postal_address": "Postal Address",
            "telephone_number": "Telephone Number",
            "fax_number": "Fax Number",
            "laboratory_email": "Laboratory Email",
            "authorized_person_name": "Authorized Person Name",
            "authorized_person_designation": "Authorized Person Designation",
            "requires_outdoor_pt": "Do you require the outdoor PT service?",
            "requires_transport": "Do you require transport facilities?",
            "requires_officer_subsistence": "Do you require subsistence for officers?",
        }

        widgets = {
            "postal_address": forms.Textarea(attrs={"rows": 3}),

            "requires_outdoor_pt": forms.RadioSelect(
                choices=[(True, "Yes"), (False, "No")]
            ),

            "requires_transport": forms.RadioSelect(
                choices=[(True, "Yes"), (False, "No")]
            ),

            "requires_officer_subsistence": forms.RadioSelect(
                choices=[(True, "Yes"), (False, "No")]
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Fax number is optional
        self.fields["fax_number"].required = False


# Signed Registration Application Upload Form
class SignedApplicationForm(forms.ModelForm):

    class Meta:
        model = PTRegistration

        fields = ["signed_application"]

        labels = {
            "signed_application": "Upload Signed Registration Application"
        }

        widgets = {
            "signed_application": forms.ClearableFileInput(
                attrs={"accept": ".pdf"}
            )
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Require a signed application PDF
        self.fields["signed_application"].required = True

    def clean_signed_application(self):
        file = self.cleaned_data.get("signed_application")

        if not file:
            raise forms.ValidationError(
                "Please upload your signed application PDF before submitting."
            )

        # Check PDF format
        if not file.name.lower().endswith(".pdf"):
            raise forms.ValidationError(
                "Please upload a PDF file."
            )

        # Maximum file size: 10 MB
        if file.size > 10 * 1024 * 1024:
            raise forms.ValidationError(
                "File size must not exceed 10 MB."
            )

        return file



# Laboratory Payment Submission Form
class PaymentSubmissionForm(forms.ModelForm):

    class Meta:
        model = PTPaymentSubmission

        fields = [
            "payment_date",
            "amount_paid",
            "transaction_reference",
            "payment_proof",
        ]

        labels = {
            "payment_date": "Payment Date",
            "amount_paid": "Amount Paid (LKR)",
            "transaction_reference": "Bank Transaction / Reference Number",
            "payment_proof": "Upload Bank Payment Slip",
        }

        widgets = {
            "payment_date": forms.DateInput(
                attrs={"type": "date"}
            ),

            "amount_paid": forms.NumberInput(
                attrs={"step": "0.01", "min": "0.01"}
            ),

            "transaction_reference": forms.TextInput(
                attrs={"placeholder": "Enter transaction reference number"}
            ),

            "payment_proof": forms.ClearableFileInput(
                attrs={"accept": ".pdf,.jpg,.jpeg,.png"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields.values():
            field.required = True

    def clean_amount_paid(self):
        amount = self.cleaned_data.get("amount_paid")

        if amount is not None and amount <= 0:
            raise forms.ValidationError(
                "Please enter an amount greater than zero."
            )

        return amount

    def clean_payment_proof(self):
        file = self.cleaned_data.get("payment_proof")

        if not file:
            raise forms.ValidationError(
                "Please upload your bank payment slip."
            )

        allowed_extensions = [".pdf", ".jpg", ".jpeg", ".png"]

        import os
        extension = os.path.splitext(file.name)[1].lower()

        if extension not in allowed_extensions:
            raise forms.ValidationError(
                "Upload a PDF, JPG or PNG file."
            )

        if file.size > 10 * 1024 * 1024:
            raise forms.ValidationError(
                "File size must not exceed 10 MB."
            )

        return file



class PTTechnicalProtocolSectionForm(forms.ModelForm):

    class Meta:
        model = PTTechnicalProtocolSection

        fields = [
            "heading",
            "content",
            "display_order",
            "is_active",
        ]

        widgets = {
            "heading": forms.TextInput(attrs={
                "placeholder": "Enter section heading"
            }),

            "content": forms.Textarea(attrs={
                "rows": 8,
                "placeholder": "Enter the technical protocol information"
            }),

            "display_order": forms.NumberInput(attrs={
                "min": "1"
            }),
        }

        labels = {
            "heading": "Section Heading",
            "content": "Section Content",
            "display_order": "Display Order",
            "is_active": "Active",
        }



class PTSampleShipmentForm(forms.ModelForm):

    class Meta:
        model = PTSampleShipment

        fields = [
            "delivery_method",
            "dispatch_status",
            "dispatch_date",

            # Courier details
            "courier_service",
            "tracking_number",
            "expected_delivery_date",
            "delivery_date",

            # Laboratory collection details
            "collected_by",
            "collector_contact_number",
            "collection_date",
            "collection_time",
            "collection_reference",

            # MUSSD staff confirmation
            "collection_confirmed_by_staff",
        ]

        widgets = {
            "dispatch_date": forms.DateInput(
                attrs={"type": "date"}
            ),
            "expected_delivery_date": forms.DateInput(
                attrs={"type": "date"}
            ),
            "delivery_date": forms.DateInput(
                attrs={"type": "date"}
            ),
            "collection_date": forms.DateInput(
                attrs={"type": "date"}
            ),
            "collection_time": forms.TimeInput(
                attrs={"type": "time"}
            ),
        }

        labels = {
            "delivery_method": "Delivery Method",
            "dispatch_status": "Sample Dispatch Status",
            "dispatch_date": "Dispatch Date",
            "courier_service": "Courier Service",
            "tracking_number": "Tracking Number",
            "expected_delivery_date": "Expected Delivery Date",
            "delivery_date": "Actual Delivery Date",
            "collected_by": "Name of Person Collecting",
            "collector_contact_number": "Collector Contact Number",
            "collection_date": "Collection Date",
            "collection_time": "Collection Time",
            "collection_reference": "Collection Reference",
            "collection_confirmed_by_staff": "Confirm Sample Handover",
        }


class PTSampleReceiptForm(forms.ModelForm):

    class Meta:
        model = PTSampleShipment

        fields = [
            "sample_condition",
            "damage_description",
            "damage_photo",
            "laboratory_comments",
        ]

        widgets = {
            "sample_condition": forms.Select(),

            "damage_description": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Describe the damage to the sample..."
                }
            ),

            "laboratory_comments": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Enter any additional comments..."
                }
            ),
        }

        labels = {
            "sample_condition": "Sample Condition",
            "damage_description": "Damage Description",
            "damage_photo": "Upload Damage Photo (Optional)",
            "laboratory_comments": "Additional Comments",
        }

    def clean(self):

        cleaned_data = super().clean()

        sample_condition = cleaned_data.get("sample_condition")
        damage_description = cleaned_data.get("damage_description")

        if sample_condition == "damaged" and not damage_description:
            self.add_error(
                "damage_description",
                "Please describe the damage to the sample."
            )

        return cleaned_data



# ==========================================
# PT RESULT SUBMISSION FORMS
# ==========================================

class PTResultForm(forms.ModelForm):

    class Meta:
        model = PTResult

        fields = [
            "sample_code",
            "measurement_date",
            "combined_standard_uncertainty",
            "coverage_factor",
            "expanded_uncertainty",
        ]

        widgets = {
            "measurement_date": forms.DateInput(
                attrs={"type": "date"}
            ),

            "combined_standard_uncertainty": forms.NumberInput(
                attrs={"step": "any"}
            ),

            "coverage_factor": forms.NumberInput(
                attrs={"step": "any"}
            ),

            "expanded_uncertainty": forms.NumberInput(
                attrs={"step": "any"}
            ),
        }

        labels = {
            "sample_code": "Sample Code",
            "measurement_date": "Measurement Date",
            "combined_standard_uncertainty": "Combined Standard Uncertainty",
            "coverage_factor": "Coverage Factor",
            "expanded_uncertainty": "Expanded Uncertainty",
        }


class PTElectrodeCalibrationForm(forms.ModelForm):

    class Meta:
        model = PTElectrodeCalibration

        fields = [
            "measurement_temperature",
            "indicated_slope",
        ]

        labels = {
            "measurement_temperature": "Measurement Temperature (°C)",
            "indicated_slope": "Indicated Slope in the pH Meter",
        }


class PTCalibrationReadingForm(forms.ModelForm):

    class Meta:
        model = PTCalibrationReading

        fields = [
            "standard_buffer_ph",
            "measured_potential",
            "measured_temperature",
            "temperature_unit",
        ]

        labels = {
            "standard_buffer_ph": "Standard Buffer pH",
            "measured_potential": "Measured Potential",
            "measured_temperature": "Measured Temperature",
            "temperature_unit": "Unit of Temperature",
        }


class PTSampleMeasurementForm(forms.ModelForm):

    class Meta:
        model = PTSampleMeasurement

        fields = [
            "measurement_number",
            "measured_ph_value",
            "measured_potential",
            "measured_temperature",
            "temperature_unit",
        ]

        labels = {
            "measurement_number": "Measurement Number",
            "measured_ph_value": "Measured pH Value",
            "measured_potential": "Measured Potential",
            "measured_temperature": "Measured Temperature",
            "temperature_unit": "Unit of Temperature",
        }