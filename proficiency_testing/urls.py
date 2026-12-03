from django.urls import path
from . import views

urlpatterns = [

    path(
        "programme/<int:programme_id>/",
        views.programme_details,
        name="programme_details"
    ),

    path(
        "programme/<int:programme_id>/register/",
        views.register_for_pt,
        name="register_for_pt"
    ),

    # Download registration application PDF
    path(
        "registration/<int:registration_id>/download-application/",
        views.download_registration_application,
        name="download_registration_application"
    ),

    # Download invoice PDF
path(
    "invoice/<int:invoice_id>/download/",
    views.download_invoice,
    name="download_invoice"
),

    path(
        "registration-success/<int:registration_id>/",
        views.registration_success,
        name="registration_success"
    ),

    path(
        "registration/<int:registration_id>/details/",
        views.view_registration_details,
        name="view_registration_details"
    ),

    # Signed application upload
    path(
        "registration/<int:registration_id>/upload-signed-application/",
        views.upload_signed_application,
        name="upload_signed_application"
    ),

    path(
    "invoice/<int:invoice_id>/submit-payment/",
    views.submit_payment_proof,
    name="submit_payment_proof"
    ),

    path(
    "programme/<int:programme_id>/confirm-sample-receipt/",
    views.confirm_sample_receipt,
    name="confirm_sample_receipt"
),

    path(
    "programme/<int:programme_id>/technical-protocol/",
    views.view_technical_protocol,
    name="view_technical_protocol"
),

    path(
        "programme/<int:programme_id>/submit-results/",
        views.submit_pt_results,
        name="submit_pt_results"
    ),
]