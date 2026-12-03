
from django.contrib import admin
from .models import (
    PTProgramme,
    PTRegistration,
    PTResult,
    PTFeeConfiguration,
    PTFeeItem,
    PTInvoice,
    PTInvoiceItem,
    PTPaymentSubmission,
    PTProgrammeCustomField
)


@admin.register(PTRegistration)
class PTRegistrationAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "laboratory_name",
        "programme",
        "contact_person_name",
        "contact_person_email",
        "status",
        "registration_date",
        "signed_application_uploaded_at",
    )

    list_filter = (
        "status",
        "programme",
        "registration_date",
    )

    search_fields = (
        "laboratory_name",
        "contact_person_name",
        "contact_person_email",
        "laboratory__username",
        "laboratory__email",
        "programme__programme_name",
        "programme__programme_code",
    )

    readonly_fields = (
        "registration_date",
        "signed_application_uploaded_at",
        "reviewed_at",
    )

    ordering = ("-registration_date",)

    list_select_related = (
        "laboratory",
        "programme",
        "reviewed_by",
    )
admin.site.register(PTResult)


# Fee Configuration

class PTFeeItemInline(admin.TabularInline):
    model = PTFeeItem
    extra = 1


@admin.register(PTFeeConfiguration)
class PTFeeConfigurationAdmin(admin.ModelAdmin):
    list_display = (
        "programme",
        "vat_percentage",
    )

    inlines = [PTFeeItemInline]


# Invoice Items

class PTInvoiceItemInline(admin.TabularInline):
    model = PTInvoiceItem
    extra = 0


@admin.register(PTInvoice)
class PTInvoiceAdmin(admin.ModelAdmin):
    list_display = (
        "invoice_number",
        "registration",
        "invoice_date",
        "grand_total",
        "status",
    )

    inlines = [PTInvoiceItemInline]


@admin.register(PTPaymentSubmission)
class PTPaymentSubmissionAdmin(admin.ModelAdmin):
    list_display = (
        "invoice",
        "uploaded_at",
        "status",
    )

    list_filter = ("status",)



class PTProgrammeCustomFieldInline(admin.TabularInline):
    model = PTProgrammeCustomField
    extra = 1


@admin.register(PTProgramme)
class PTProgrammeAdmin(admin.ModelAdmin):

    inlines = [PTProgrammeCustomFieldInline]


@admin.register(PTProgrammeCustomField)
class PTProgrammeCustomFieldAdmin(admin.ModelAdmin):

    list_display = (
        "programme",
        "field_name",
        "display_order",
    )

    list_filter = (
        "programme",
    )

    search_fields = (
        "field_name",
        "programme__programme_name",
    )

    ordering = (
        "programme",
        "display_order",
    )