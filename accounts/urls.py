from django.urls import path
from . import views

urlpatterns = [
    path("register/", views.register, name="register"),
    path("login/", views.login_view, name="login"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("analysis/", views.analysis_page, name="analysis"),
    path("mussd-dashboard/", views.mussd_admin_dashboard,name="mussd_admin_dashboard"),

    path(
    "mussd-programmes/",
    views.pt_programme_management,
    name="pt_programme_management"
    ),

    path(
    "mussd-laboratories/",
    views.laboratory_registrations,
    name="laboratory_registrations"
    ),

    path(
    "mussd-application-reviews/",
    views.application_reviews,
    name="application_reviews"
    ),

    path(
    "mussd-programmes/add/",
    views.add_pt_programme,
    name="add_pt_programme"
    ),

    path(
        "mussd-programmes/<int:programme_id>/edit/",
        views.edit_pt_programme,
        name="edit_pt_programme"
    ),

    path(
    "mussd-programmes/<int:programme_id>/deactivate/",
    views.deactivate_pt_programme,
    name="deactivate_pt_programme"
    ),

    path(
    "mussd-programmes/<int:programme_id>/reactivate/",
    views.reactivate_pt_programme,
    name="reactivate_pt_programme"
),

    path(
    "mussd-invoices/",
    views.invoice_management,
    name="invoice_management"
),

    path(
    "mussd-invoices/generate/<int:registration_id>/",
    views.generate_invoice,
    name="generate_invoice"
),

    path(
    "mussd-fees/",
    views.fee_configuration_management,
    name="fee_configuration_management"
),

    path(
        "mussd-fees/<int:programme_id>/",
        views.edit_fee_configuration,
        name="edit_fee_configuration"
    ),

    path(
    "mussd-invoices/preview/<int:registration_id>/",
    views.preview_invoice,
    name="preview_invoice"
),

    path(
    "mussd-payment-verification/",
    views.payment_verification,
    name="payment_verification"
),

    path(
    "mussd-payment-verification/<int:payment_id>/review/",
    views.review_payment,
    name="review_payment"
),

path(
    "mussd-technical-protocols/",
    views.technical_protocol_management,
    name="technical_protocol_management"
),

path(
    "mussd-technical-protocols/<int:programme_id>/",
    views.manage_technical_protocol_sections,
    name="manage_technical_protocol_sections"
),

path(
    "mussd-technical-protocol-sections/<int:section_id>/edit/",
    views.edit_technical_protocol_section,
    name="edit_technical_protocol_section"
),

path(
    "mussd-technical-protocol-sections/<int:section_id>/delete/",
    views.delete_technical_protocol_section,
    name="delete_technical_protocol_section"
),

path(
    "sample-dispatch-management/",
    views.sample_dispatch_management,
    name="sample_dispatch_management"
),

path(
    "sample-dispatch/<int:shipment_id>/edit/",
    views.edit_sample_dispatch,
    name="edit_sample_dispatch"
),

path(
    "sample-dispatch-management/<int:programme_id>/",
    views.programme_sample_dispatch,
    name="programme_sample_dispatch"
),
]