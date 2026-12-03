from django.db import models
from django.contrib.auth.models import User


class PTProgramme(models.Model):

    programme_name = models.CharField(max_length=200)
    programme_code = models.CharField(max_length=50, unique=True)
    description = models.TextField()

    organizer = models.TextField(blank=True)
    sample = models.TextField(blank=True)
    instructions = models.TextField(blank=True)

    registration_start_date = models.DateField(null=True, blank=True)
    registration_closing_date = models.DateField(null=True, blank=True)
    
    sample_dispatching_start_date = models.DateField(null=True, blank=True)
    sample_dispatching_closing_date = models.DateField(null=True, blank=True)
    
    result_submitting_closing_date = models.DateField(null=True, blank=True)

    participation_fee = models.TextField(blank=True)

    confidentiality = models.TextField(blank=True)
    reference_value = models.TextField(blank=True)

    # Numerical values used for statistical analysis
    assigned_value = models.FloatField(
        null=True,
        blank=True
    )

    assigned_uncertainty = models.FloatField(
        null=True,
        blank=True
    )

    evaluation_criteria = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.programme_name




class PTRegistration(models.Model):

    class Status(models.TextChoices):
        AWAITING_SIGNED_APPLICATION = (
            "awaiting_signed_application",
            "Awaiting Signed Application"
        )
        APPLICATION_SUBMITTED = (
            "application_submitted",
            "Application Submitted"
        )
        UNDER_REVIEW = (
            "under_review",
            "Under Review"
        )
        APPROVED = (
            "approved",
            "Approved"
        )
        REJECTED = (
            "rejected",
            "Rejected"
        )

    laboratory = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )

    programme = models.ForeignKey(
        PTProgramme,
        on_delete=models.CASCADE
    )

    # Laboratory details
    laboratory_name = models.CharField(
        max_length=200,
        blank=True
    )

    # Contact person details
    contact_person_name = models.CharField(
        max_length=150,
        blank=True
    )

    designation = models.CharField(
        max_length=150,
        blank=True
    )

    contact_person_email = models.EmailField(
        blank=True
    )

    # Authorized person details
    authorized_person_name = models.CharField(
        max_length=150,
        blank=True
    )

    authorized_person_designation = models.CharField(
        max_length=150,
        blank=True
    ) 

    # Laboratory contact details
    postal_address = models.TextField(
        blank=True
    )

    telephone_number = models.CharField(
        max_length=30,
        blank=True
    )

    fax_number = models.CharField(
        max_length=30,
        blank=True
    )

    laboratory_email = models.EmailField(
        blank=True
    )

    # Optional services
    requires_outdoor_pt = models.BooleanField(
        default=False
    )

    requires_transport = models.BooleanField(
        default=False
    )

    requires_officer_subsistence = models.BooleanField(
        default=False
    )

    # Signed application
    signed_application = models.FileField(
        upload_to="signed_applications/",
        blank=True,
        null=True
    )

    signed_application_uploaded_at = models.DateTimeField(
        null=True,
        blank=True
    )

    # Application review
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.AWAITING_SIGNED_APPLICATION
    )

    admin_comments = models.TextField(
        blank=True
    )

    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_pt_registrations"
    )

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    registration_date = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return (
            f"{self.laboratory_name} - "
            f"{self.programme.programme_name}"
        )
    

class PTResult(models.Model):

    class SubmissionStatus(models.TextChoices):
        DRAFT = "draft", "Draft"
        SUBMITTED = "submitted", "Submitted"

    registration = models.ForeignKey(
        PTRegistration,
        on_delete=models.CASCADE,
        related_name="results"
    )

    sample_code = models.CharField(
    max_length=100,
    null=True,
    blank=True
)

    measurement_date = models.DateField(
    null=True,
    blank=True
)

    # Automatically calculated measurement result
    measured_value = models.FloatField(
        null=True,
        blank=True
    )

    # Final uncertainty results
    combined_standard_uncertainty = models.FloatField(
        null=True,
        blank=True
    )

    coverage_factor = models.FloatField(
        null=True,
        blank=True
    )

    expanded_uncertainty = models.FloatField(
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=SubmissionStatus.choices,
        default=SubmissionStatus.DRAFT
    )

    submitted_at = models.DateTimeField(
        null=True,
        blank=True
    )


    def __str__(self):
        return (
            f"{self.registration.laboratory.username} - "
            f"{self.registration.programme.programme_name}"
        )


class PTElectrodeCalibration(models.Model):

    result = models.ForeignKey(
        PTResult,
        on_delete=models.CASCADE,
        related_name="calibrations"
    )

    calibration_number = models.PositiveIntegerField()

    measurement_temperature = models.FloatField(
        null=True,
        blank=True
    )

    indicated_slope = models.FloatField(
        null=True,
        blank=True
    )

    def __str__(self):
        return f"Calibration {self.calibration_number}"


class PTCalibrationReading(models.Model):

    calibration = models.ForeignKey(
        PTElectrodeCalibration,
        on_delete=models.CASCADE,
        related_name="readings"
    )

    standard_buffer_ph = models.FloatField()

    measured_potential = models.FloatField()

    measured_temperature = models.FloatField()

    temperature_unit = models.CharField(
        max_length=20,
        blank=True
    )


class PTSampleMeasurement(models.Model):

    calibration = models.ForeignKey(
        PTElectrodeCalibration,
        on_delete=models.CASCADE,
        related_name="sample_measurements"
    )

    measurement_number = models.PositiveIntegerField()

    measured_ph_value = models.FloatField()

    measured_potential = models.FloatField()

    measured_temperature = models.FloatField()

    temperature_unit = models.CharField(
        max_length=20,
        blank=True
    )


from decimal import Decimal


class PTFeeConfiguration(models.Model):

    programme = models.OneToOneField(
        PTProgramme,
        on_delete=models.CASCADE,
        related_name="fee_configuration"
    )

    # Department information
    department_name = models.CharField(max_length=250)
    department_address = models.TextField(blank=True)
    telephone = models.CharField(max_length=100, blank=True)
    email = models.EmailField(blank=True)
    vat_registration_number = models.CharField(
        max_length=100,
        blank=True
    )

    # Tax information
    vat_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00")
    )

    # Payment information
    payment_instructions = models.TextField(blank=True)
    bank_name = models.CharField(max_length=150, blank=True)
    bank_branch = models.CharField(max_length=150, blank=True)
    account_name = models.CharField(max_length=200, blank=True)
    account_number = models.CharField(max_length=100, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Fee Configuration - {self.programme.programme_name}"


class PTFeeItem(models.Model):

    configuration = models.ForeignKey(
        PTFeeConfiguration,
        on_delete=models.CASCADE,
        related_name="fee_items"
    )

    description = models.CharField(max_length=250)

    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("1.00")
    )

    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    def __str__(self):
        return self.description


class PTInvoice(models.Model):

    registration = models.OneToOneField(
        PTRegistration,
        on_delete=models.PROTECT,
        related_name="invoice"
    )

    invoice_number = models.CharField(
        max_length=50,
        unique=True
    )

    invoice_date = models.DateField(auto_now_add=True)

    # Invoice amount snapshots
    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00")
    )

    vat_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00")
    )

    vat_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00")
    )

    grand_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00")
    )

    status = models.CharField(
        max_length=30,
        default="Unpaid"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.invoice_number


class PTInvoiceItem(models.Model):

    invoice = models.ForeignKey(
        PTInvoice,
        on_delete=models.CASCADE,
        related_name="items"
    )

    description = models.CharField(max_length=250)

    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    def __str__(self):
        return self.description


class PTPaymentSubmission(models.Model):

    invoice = models.ForeignKey(
        PTInvoice,
        on_delete=models.PROTECT,
        related_name="payment_submissions"
    )

    payment_proof = models.FileField(
        upload_to="payment_proofs/"
    )

    uploaded_at = models.DateTimeField(auto_now_add=True)

    status = models.CharField(
        max_length=30,
        default="Pending"
    )

    admin_comments = models.TextField(blank=True)

    def __str__(self):
        return f"Payment Proof - {self.invoice.invoice_number}"

    payment_date = models.DateField(null=True, blank=True)

    amount_paid = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )

    transaction_reference = models.CharField(
        max_length=100,
        blank=True
    )




class PTProgrammeCustomField(models.Model):

    programme = models.ForeignKey(
        PTProgramme,
        on_delete=models.CASCADE,
        related_name="custom_fields"
    )

    field_name = models.CharField(
        max_length=200
    )

    field_value = models.TextField()

    display_order = models.PositiveIntegerField(
        default=1
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.field_name} - {self.programme.programme_name}"

    class Meta:
        ordering = ["display_order", "id"]



class PTTechnicalProtocolSection(models.Model):

    programme = models.ForeignKey(
        PTProgramme,
        on_delete=models.CASCADE,
        related_name="technical_protocol_sections"
    )

    heading = models.CharField(max_length=200)

    content = models.TextField()

    display_order = models.PositiveIntegerField(default=1)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["display_order", "id"]

    def __str__(self):
        return f"{self.programme.programme_name} - {self.heading}"
    

class PTSampleShipment(models.Model):

    # --------------------------------------------------
    # DELIVERY METHOD
    # --------------------------------------------------

    class DeliveryMethod(models.TextChoices):
        COURIER = "courier", "Courier Delivery"
        COLLECTION = "collection", "Laboratory Collection"

    # --------------------------------------------------
    # DISPATCH STATUS
    # --------------------------------------------------

    class DispatchStatus(models.TextChoices):
        NOT_PREPARED = "not_prepared", "Not Prepared"
        PREPARING = "preparing", "Preparing Sample"
        DISPATCHED = "dispatched", "Dispatched"
        IN_TRANSIT = "in_transit", "In Transit"
        DELIVERED = "delivered", "Delivered"
        COLLECTED = "collected", "Collected by Laboratory"

    # --------------------------------------------------
    # SAMPLE CONDITION
    # --------------------------------------------------

    class SampleCondition(models.TextChoices):
        GOOD = "good", "Received in Good Condition"
        DAMAGED = "damaged", "Received with Damage"

    # --------------------------------------------------
    # REGISTRATION
    # --------------------------------------------------

    registration = models.OneToOneField(
        PTRegistration,
        on_delete=models.CASCADE,
        related_name="sample_shipment"
    )

    # --------------------------------------------------
    # DELIVERY METHOD
    # --------------------------------------------------

    delivery_method = models.CharField(
        max_length=20,
        choices=DeliveryMethod.choices,
        default=DeliveryMethod.COURIER
    )

    # --------------------------------------------------
    # DISPATCH INFORMATION
    # --------------------------------------------------

    dispatch_status = models.CharField(
        max_length=30,
        choices=DispatchStatus.choices,
        default=DispatchStatus.NOT_PREPARED
    )

    dispatch_date = models.DateField(
        null=True,
        blank=True
    )

    # --------------------------------------------------
    # COURIER DELIVERY DETAILS
    # --------------------------------------------------

    courier_service = models.CharField(
        max_length=150,
        blank=True
    )

    tracking_number = models.CharField(
        max_length=100,
        blank=True
    )

    expected_delivery_date = models.DateField(
        null=True,
        blank=True
    )

    delivery_date = models.DateField(
        null=True,
        blank=True
    )

    # --------------------------------------------------
    # LABORATORY COLLECTION DETAILS
    # --------------------------------------------------

    collected_by = models.CharField(
        max_length=150,
        blank=True
    )

    collector_contact_number = models.CharField(
        max_length=30,
        blank=True
    )

    collection_date = models.DateField(
        null=True,
        blank=True
    )

    collection_time = models.TimeField(
        null=True,
        blank=True
    )

    collection_reference = models.CharField(
        max_length=150,
        blank=True
    )

    # --------------------------------------------------
    # MUSSD STAFF COLLECTION CONFIRMATION
    # --------------------------------------------------

    collection_confirmed_by_staff = models.BooleanField(
        default=False
    )

    collection_confirmed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    # --------------------------------------------------
    # LABORATORY RECEIPT CONFIRMATION
    # --------------------------------------------------

    receipt_confirmed = models.BooleanField(
        default=False
    )

    receipt_confirmed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    sample_condition = models.CharField(
        max_length=20,
        choices=SampleCondition.choices,
        blank=True
    )

    damage_description = models.TextField(
        blank=True
    )

    damage_photo = models.ImageField(
        upload_to="sample_damage_reports/",
        null=True,
        blank=True
    )

    laboratory_comments = models.TextField(
        blank=True
    )

    # --------------------------------------------------
    # LAST UPDATED
    # --------------------------------------------------

    updated_at = models.DateTimeField(
        auto_now=True
    )

    # --------------------------------------------------
    # STRING REPRESENTATION
    # --------------------------------------------------

    def __str__(self):
        return (
            f"Sample Shipment - "
            f"{self.registration.laboratory.username} - "
            f"{self.registration.programme.programme_name}"
        )