from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.utils import timezone
from django.contrib import messages
from django.db import transaction

from .models import (
    PTProgramme,
    PTRegistration,
    PTInvoice,
    PTFeeConfiguration,
    PTPaymentSubmission,
    PTSampleShipment,
    PTResult,
    PTElectrodeCalibration,
    PTCalibrationReading,
    PTSampleMeasurement,
)

from .forms import (
    PTRegistrationForm,
    SignedApplicationForm,
    PaymentSubmissionForm,
    PTSampleReceiptForm,
    PTResultForm,
    PTElectrodeCalibrationForm,
    PTCalibrationReadingForm,
    PTSampleMeasurementForm,
)
from io import BytesIO

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch

from xml.sax.saxutils import escape


# --------------------------------------------------
# PROGRAMME DETAILS
# --------------------------------------------------

@login_required
def programme_details(request, programme_id):

    programme = get_object_or_404(
        PTProgramme.objects.prefetch_related("custom_fields"),
        id=programme_id,
        is_active=True
    )

    today = timezone.localdate()

    # Check registration dates
    if (
        programme.registration_start_date
        and today < programme.registration_start_date
    ):
        registration_status = "Not Yet Open"
        can_register = False

    elif (
        programme.registration_closing_date
        and today > programme.registration_closing_date
    ):
        registration_status = "Registration Closed"
        can_register = False

    else:
        registration_status = "Registration Open"
        can_register = True

    # Check existing registration
    existing_registration = PTRegistration.objects.filter(
        laboratory=request.user,
        programme=programme
    ).first()

    # Retrieve additional programme information
    custom_fields = programme.custom_fields.all()

    # Retrieve technical protocol sections

    technical_protocol_sections = (
        programme.technical_protocol_sections.filter(
            is_active=True
        )
    )

    # Retrieve invoice and payment submission
    invoice = None
    payment_submission = None

    if existing_registration:

        invoice = PTInvoice.objects.filter(
            registration=existing_registration
        ).first()

        if invoice:
            payment_submission = invoice.payment_submissions.order_by(
                "-uploaded_at"
            ).first()

    # --------------------------------------------------
    # SAMPLE DISPATCH INFORMATION
    # --------------------------------------------------

    sample_shipment = None

    if existing_registration:

        sample_shipment = PTSampleShipment.objects.filter(
            registration=existing_registration
        ).first()

    # --------------------------------------------------
    # PROGRAMME PROGRESS
    # --------------------------------------------------

    registration_completed = (
        existing_registration is not None
        and existing_registration.status == "approved"
    )

    payment_completed = (
        invoice is not None
        and invoice.status == "Paid"
    )

    results_submitted = False

    if existing_registration:
        results_submitted = PTResult.objects.filter(
            registration=existing_registration,
            status="submitted"
        ).exists()


    stages = [
        {
            "number": 1,
            "title": "Registration",
            "description": "Complete laboratory registration and obtain MUSSD approval.",
            "completed": registration_completed,
        },
        {
            "number": 2,
            "title": "Payment",
            "description": "Submit payment details and obtain MUSSD verification.",
            "completed": payment_completed,
        },
        {
            "number": 3,
            "title": "Sample Distribution",
            "description": "Receive the sample and technical protocol.",
            "completed": (
                sample_shipment is not None
                and sample_shipment.receipt_confirmed
            ),
        },
        {
            "number": 4,
            "title": "Results Submission",
            "description": "Enter and submit laboratory measurement results.",
            "completed": results_submitted,
        },
        {
            "number": 5,
            "title": "Analysis & Reporting",
            "description": "View the analysis and download the final PT report.",
            "completed": False,
        },
    ]
    # Identify the first incomplete stage
    current_stage_index = next(
        (
            index for index, stage in enumerate(stages)
            if not stage["completed"]
        ),
        None
    )

    for index, stage in enumerate(stages):

        if stage["completed"]:
            stage["status"] = "Completed"

        elif index == current_stage_index:
            stage["status"] = "Current Stage"

        else:
            stage["status"] = "Upcoming Stage"

    current_stage = (
        stages[current_stage_index]
        if current_stage_index is not None
        else None
    )

    # --------------------------------------------------
    # DISPLAY PROGRAMME DETAILS
    # --------------------------------------------------

    return render(
        request,
        "proficiency_testing/programme_details.html",
        {
            "programme": programme,
            "registration_status": registration_status,
            "can_register": can_register,
            "existing_registration": existing_registration,
            "custom_fields": custom_fields,
            "technical_protocol_sections": technical_protocol_sections,
            "invoice": invoice,
            "payment_submission": payment_submission,
            "sample_shipment": sample_shipment,
            "stages": stages,
            "current_stage": current_stage,
            
            
        }
    )
    


# --------------------------------------------------
# DOWNLOAD INVOICE PDF
# --------------------------------------------------

@login_required
def download_invoice(request, invoice_id):

    # Retrieve only the invoice belonging to the logged-in laboratory
    invoice = get_object_or_404(
        PTInvoice,
        id=invoice_id,
        registration__laboratory=request.user
    )

    registration = invoice.registration
    programme = registration.programme

    # Retrieve the fee configuration for this programme
    try:
        fee_configuration = PTFeeConfiguration.objects.get(
            programme=programme
        )
    except PTFeeConfiguration.DoesNotExist:
        fee_configuration = None

    try:

        buffer = BytesIO()

        pdf = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=40,
            leftMargin=40,
            topMargin=40,
            bottomMargin=40
        )

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "InvoiceTitle",
            parent=styles["Title"],
            fontSize=19,
            leading=23,
            alignment=1,
            textColor=colors.HexColor("#17365d"),
            spaceAfter=8
        )

        subtitle_style = ParagraphStyle(
            "InvoiceSubtitle",
            parent=styles["Normal"],
            fontSize=10,
            alignment=1,
            textColor=colors.HexColor("#64748b"),
            spaceAfter=15
        )

        heading_style = ParagraphStyle(
            "InvoiceHeading",
            parent=styles["Heading2"],
            fontSize=11,
            leading=14,
            textColor=colors.HexColor("#17365d"),
            spaceBefore=15,
            spaceAfter=8
        )

        normal_style = ParagraphStyle(
            "InvoiceNormal",
            parent=styles["Normal"],
            fontSize=9,
            leading=13
        )

        small_style = ParagraphStyle(
            "InvoiceSmall",
            parent=styles["Normal"],
            fontSize=8,
            leading=11
        )

        elements = []

        # --------------------------------------------------
        # DEPARTMENT DETAILS
        # --------------------------------------------------

        if fee_configuration:

            department_name = fee_configuration.department_name

            department_details = [
                department_name,
                fee_configuration.department_address,
                f"Telephone: {fee_configuration.telephone}"
                if fee_configuration.telephone else "",
                f"Email: {fee_configuration.email}"
                if fee_configuration.email else "",
                f"VAT Registration No: {fee_configuration.vat_registration_number}"
                if fee_configuration.vat_registration_number else "",
            ]

            for detail in department_details:

                if detail:

                    elements.append(
                        Paragraph(
                            escape(str(detail)).replace("\n", "<br/>"),
                            normal_style
                        )
                    )

        else:

            elements.append(
                Paragraph(
                    "MEASUREMENT UNITS, STANDARDS AND SERVICES DEPARTMENT",
                    normal_style
                )
            )

        elements.append(Spacer(1, 18))

        # --------------------------------------------------
        # INVOICE TITLE
        # --------------------------------------------------

        elements.append(
            Paragraph("INVOICE", title_style)
        )

        elements.append(
            Paragraph(
                "PROFICIENCY TESTING PROGRAMME",
                subtitle_style
            )
        )

        # --------------------------------------------------
        # INVOICE INFORMATION
        # --------------------------------------------------

        elements.append(
            Paragraph("INVOICE INFORMATION", heading_style)
        )

        invoice_information = [
            ["Invoice Number", invoice.invoice_number],
            ["Invoice Date", invoice.invoice_date.strftime("%d %B %Y")],
            ["Payment Status", invoice.status],
            ["Programme", programme.programme_name],
            ["Programme Code", programme.programme_code],
        ]

        invoice_table_data = []

        for label, value in invoice_information:

            invoice_table_data.append([
                Paragraph(f"<b>{escape(str(label))}</b>", normal_style),
                Paragraph(escape(str(value)), normal_style)
            ])

        invoice_table = Table(
            invoice_table_data,
            colWidths=[2 * inch, 4.9 * inch]
        )

        invoice_table.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5df")),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#e8eef5")),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))

        elements.append(invoice_table)

        # --------------------------------------------------
        # LABORATORY DETAILS
        # --------------------------------------------------

        elements.append(
            Paragraph("BILL TO", heading_style)
        )

        laboratory_details = [
            ["Laboratory Name", registration.laboratory_name],
            ["Contact Person", registration.contact_person_name],
            ["Postal Address", registration.postal_address],
            ["Telephone", registration.telephone_number],
            ["Email", registration.laboratory_email],
        ]

        laboratory_table_data = []

        for label, value in laboratory_details:

            laboratory_table_data.append([
                Paragraph(f"<b>{escape(str(label))}</b>", normal_style),
                Paragraph(
                    escape(str(value or "N/A")).replace("\n", "<br/>"),
                    normal_style
                )
            ])

        laboratory_table = Table(
            laboratory_table_data,
            colWidths=[2 * inch, 4.9 * inch]
        )

        laboratory_table.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5df")),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f5f9")),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))

        elements.append(laboratory_table)

        # --------------------------------------------------
        # FEE BREAKDOWN
        # --------------------------------------------------

        elements.append(
            Paragraph("FEE BREAKDOWN", heading_style)
        )

        fee_data = [[
            Paragraph("<b>Description</b>", normal_style),
            Paragraph("<b>Quantity</b>", normal_style),
            Paragraph("<b>Unit Price (Rs.)</b>", normal_style),
            Paragraph("<b>Amount (Rs.)</b>", normal_style),
        ]]

        for item in invoice.items.all():

            fee_data.append([
                Paragraph(escape(str(item.description)), normal_style),
                Paragraph(f"{item.quantity:,.2f}", normal_style),
                Paragraph(f"{item.unit_price:,.2f}", normal_style),
                Paragraph(f"{item.amount:,.2f}", normal_style),
            ])

        fee_table = Table(
            fee_data,
            colWidths=[
                3.1 * inch,
                0.9 * inch,
                1.45 * inch,
                1.45 * inch
            ],
            repeatRows=1
        )

        fee_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17365d")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5df")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
                colors.white,
                colors.HexColor("#f8fafc")
            ]),
            ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
            ("TOPPADDING", (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))

        elements.append(fee_table)

        # --------------------------------------------------
        # TOTALS
        # --------------------------------------------------

        elements.append(Spacer(1, 15))

        totals_data = [
            ["Subtotal", f"Rs. {invoice.subtotal:,.2f}"],
            [
                f"VAT ({invoice.vat_percentage}%)",
                f"Rs. {invoice.vat_amount:,.2f}"
            ],
            ["GRAND TOTAL", f"Rs. {invoice.grand_total:,.2f}"],
        ]

        totals_table = Table(
            totals_data,
            colWidths=[2.5 * inch, 2 * inch],
            hAlign="RIGHT"
        )

        totals_table.setStyle(TableStyle([
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("FONTNAME", (0, 0), (-1, -2), "Helvetica"),
            ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#e8eef5")),
            ("TEXTCOLOR", (0, -1), (-1, -1), colors.HexColor("#17365d")),
            ("LINEABOVE", (0, -1), (-1, -1), 1, colors.HexColor("#17365d")),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))

        elements.append(totals_table)

        # --------------------------------------------------
        # BANK DETAILS AND PAYMENT INSTRUCTIONS
        # --------------------------------------------------

        if fee_configuration:

            elements.append(
                Paragraph("PAYMENT INFORMATION", heading_style)
            )

            bank_details = [
                ["Bank Name", fee_configuration.bank_name],
                ["Branch", fee_configuration.bank_branch],
                ["Account Name", fee_configuration.account_name],
                ["Account Number", fee_configuration.account_number],
            ]

            bank_table_data = []

            for label, value in bank_details:

                if value:

                    bank_table_data.append([
                        Paragraph(f"<b>{escape(label)}</b>", normal_style),
                        Paragraph(escape(str(value)), normal_style)
                    ])

            if bank_table_data:

                bank_table = Table(
                    bank_table_data,
                    colWidths=[2 * inch, 4.9 * inch]
                )

                bank_table.setStyle(TableStyle([
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5df")),
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f5f9")),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ]))

                elements.append(bank_table)

            if fee_configuration.payment_instructions:

                elements.append(Spacer(1, 10))

                elements.append(
                    Paragraph(
                        "<b>Payment Instructions</b>",
                        normal_style
                    )
                )

                elements.append(
                    Paragraph(
                        escape(
                            fee_configuration.payment_instructions
                        ).replace("\n", "<br/>"),
                        small_style
                    )
                )

        # --------------------------------------------------
        # FOOTER NOTE
        # --------------------------------------------------

        elements.append(Spacer(1, 25))

        elements.append(
            Paragraph(
                "Please use the invoice number as the payment reference. "
                "After completing the payment, upload your payment "
                "proof through the laboratory portal.",
                small_style
            )
        )

        elements.append(Spacer(1, 15))

        elements.append(
            Paragraph(
                "Thank you for participating in our Proficiency Testing Programme.",
                subtitle_style
            )
        )

        # --------------------------------------------------
        # BUILD PDF
        # --------------------------------------------------

        pdf.build(elements)

        buffer.seek(0)

        response = HttpResponse(
            buffer.getvalue(),
            content_type="application/pdf"
        )

        response["Content-Disposition"] = (
            f'attachment; filename="{invoice.invoice_number}.pdf"'
        )

        buffer.close()

        return response

    except Exception as e:

        messages.error(
            request,
            f"Unable to generate the invoice PDF: {str(e)}"
        )

        return redirect(
            "programme_details",
            programme_id=programme.id
        )

    
# --------------------------------------------------
# PT REGISTRATION AND APPLICATION PDF
# --------------------------------------------------

@login_required
def register_for_pt(request, programme_id):

    programme = get_object_or_404(
        PTProgramme,
        id=programme_id,
        is_active=True
    )

    today = timezone.localdate()

    # Check registration dates
    if (
        (
            programme.registration_start_date
            and today < programme.registration_start_date
        )
        or
        (
            programme.registration_closing_date
            and today > programme.registration_closing_date
        )
    ):

        messages.warning(
            request,
            "Registration is currently unavailable for this programme."
        )

        return redirect(
            "programme_details",
            programme_id=programme.id
        )

    # Prevent duplicate registrations
    existing_registration = PTRegistration.objects.filter(
        laboratory=request.user,
        programme=programme
    ).first()

    if existing_registration:

        messages.info(
            request,
            "Your laboratory has already registered for this programme."
        )

        return redirect(
            "programme_details",
            programme_id=programme.id
        )

    # Handle registration form submission
    if request.method == "POST":

        form = PTRegistrationForm(request.POST)

        if form.is_valid():

            registration = form.save(commit=False)

            registration.laboratory = request.user
            registration.programme = programme

            registration.save()

            messages.success(
                request,
                "Your laboratory registration was submitted successfully. "
                "You can now download your registration application."
            )

            return redirect(
                "programme_details",
                programme_id=programme.id
            )

        else:

            messages.error(
                request,
                "Please correct the errors in the registration form."
            )

            print("FORM VALIDATION ERRORS:", form.errors)

    else:

        form = PTRegistrationForm()

    return render(
        request,
        "proficiency_testing/registration_form.html",
        {
            "form": form,
            "programme": programme
        }
    )

# --------------------------------------------------
# DOWNLOAD REGISTRATION APPLICATION PDF
# --------------------------------------------------

@login_required
def download_registration_application(request, registration_id):

    registration = get_object_or_404(
        PTRegistration,
        id=registration_id,
        laboratory=request.user
    )

    programme = registration.programme

    try:

        buffer = BytesIO()

        pdf = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=42,
            leftMargin=42,
            topMargin=35,
            bottomMargin=35
        )

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "ApplicationTitle",
            parent=styles["Title"],
            fontSize=15,
            leading=19,
            spaceAfter=8,
            alignment=1,
            textColor=colors.HexColor("#234567")
        )

        subtitle_style = ParagraphStyle(
            "ApplicationSubtitle",
            parent=styles["Normal"],
            fontSize=11,
            leading=14,
            alignment=1,
            spaceAfter=12,
            textColor=colors.HexColor("#444444")
        )

        heading_style = ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading2"],
            fontSize=10.5,
            leading=13,
            spaceBefore=10,
            spaceAfter=7,
            textColor=colors.HexColor("#234567")
        )

        normal_style = ParagraphStyle(
            "ApplicationNormal",
            parent=styles["Normal"],
            fontSize=9.5,
            leading=12
        )

        elements = []

        # DOCUMENT HEADING

        elements.append(
            Paragraph(
                "MEASUREMENT UNITS, STANDARDS AND SERVICES DEPARTMENT",
                title_style
            )
        )

        elements.append(
            Paragraph(
                "PROFICIENCY TESTING PROGRAMME APPLICATION",
                subtitle_style
            )
        )

        programme_info = (
            f"<b>Programme:</b> "
            f"{escape(programme.programme_name)}"
            f"<br/>"
            f"<b>Programme Code:</b> "
            f"{escape(programme.programme_code)}"
        )

        elements.append(
            Paragraph(programme_info, normal_style)
        )

        elements.append(Spacer(1, 10))

        # LABORATORY DETAILS

        elements.append(
            Paragraph(
                "1. LABORATORY AND CONTACT DETAILS",
                heading_style
            )
        )

        details = [
            ["Name of Laboratory", registration.laboratory_name],
            ["Contact Person", registration.contact_person_name],
            ["Designation", registration.designation],
            ["Contact Person Email", registration.contact_person_email],
            ["Postal Address", registration.postal_address],
            ["Telephone Number", registration.telephone_number],
            ["Fax Number", registration.fax_number or "N/A"],
            ["Laboratory Email", registration.laboratory_email],
            [
                "Application Date",
                registration.registration_date.strftime("%Y-%m-%d")
            ],
        ]

        safe_details = []

        for label, value in details:

            safe_details.append([
                Paragraph(
                    f"<b>{escape(str(label))}</b>",
                    normal_style
                ),
                Paragraph(
                    escape(str(value)).replace("\n", "<br/>"),
                    normal_style
                )
            ])

        details_table = Table(
            safe_details,
            colWidths=[2.15 * inch, 4.95 * inch]
        )

        details_table.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5df")),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f5f9")),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))

        elements.append(details_table)

        # ADDITIONAL SERVICES

        elements.append(
            Paragraph(
                "2. ADDITIONAL SERVICES REQUESTED",
                heading_style
            )
        )

        services = [
            ["Additional Service", "Selection"],
            [
                "Outdoor PT Service",
                "Yes" if registration.requires_outdoor_pt else "No"
            ],
            [
                "Transport Facilities",
                "Yes" if registration.requires_transport else "No"
            ],
            [
                "Subsistence for Officers",
                "Yes" if registration.requires_officer_subsistence else "No"
            ],
        ]

        safe_services = [
            [
                Paragraph(escape(str(item)), normal_style)
                for item in row
            ]
            for row in services
        ]

        service_table = Table(
            safe_services,
            colWidths=[4.95 * inch, 2.15 * inch]
        )

        service_table.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5df")),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef5")),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))

        elements.append(service_table)

        # DECLARATION

        elements.append(
            Paragraph(
                "3. DECLARATION",
                heading_style
            )
        )

        elements.append(
            Paragraph(
                "I wish to participate in the above proficiency "
                "testing programme organized by PTU-CMD of the "
                "Measurement Units, Standards and Services Department. "
                "I confirm that the information provided above is correct.",
                normal_style
            )
        )

        elements.append(Spacer(1, 25))

        # SIGNATURE SECTION

        signature_data = [[
            Paragraph(
                "....................................<br/><b>Name</b>",
                normal_style
            ),
            Paragraph(
                "....................................<br/><b>Designation</b>",
                normal_style
            ),
            Paragraph(
                "....................................<br/><b>Signature</b>",
                normal_style
            ),
        ]]

        signature_table = Table(
            signature_data,
            colWidths=[
                2.37 * inch,
                2.37 * inch,
                2.36 * inch
            ]
        )

        signature_table.setStyle(TableStyle([
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ]))

        elements.append(signature_table)

        # BUILD PDF

        pdf.build(elements)

        buffer.seek(0)

        pdf_content = buffer.getvalue()

        buffer.close()

        response = HttpResponse(
            pdf_content,
            content_type="application/pdf"
        )

        response["Content-Disposition"] = (
            f'attachment; filename="{programme.programme_code}_Application.pdf"'
        )

        return response

    except Exception as e:

        messages.error(
            request,
            f"Unable to generate the application PDF: {str(e)}"
        )

        return redirect(
            "programme_details",
            programme_id=programme.id
        )
# --------------------------------------------------
# REGISTRATION SUCCESS
# --------------------------------------------------

@login_required
def registration_success(request, registration_id):

    registration = get_object_or_404(
        PTRegistration,
        id=registration_id,
        laboratory=request.user
    )

    return render(
        request,
        "proficiency_testing/registration_success.html",
        {
            "registration": registration
        }
    )



# --------------------------------------------------
# VIEW REGISTRATION DETAILS
# --------------------------------------------------

@login_required
def view_registration_details(request, registration_id):

    registration = get_object_or_404(
        PTRegistration,
        id=registration_id,
        laboratory=request.user
    )

    return render(
        request,
        "proficiency_testing/registration_details.html",
        {
            "registration": registration
        }
    )



# --------------------------------------------------
# SIGNED APPLICATION UPLOAD
# --------------------------------------------------

@login_required
def upload_signed_application(request, registration_id):

    registration = get_object_or_404(
        PTRegistration,
        id=registration_id,
        laboratory=request.user
    )

    # Allow uploads only for registrations awaiting submission
    # or applications that were previously rejected.

    allowed_statuses = [
        PTRegistration.Status.AWAITING_SIGNED_APPLICATION,
        PTRegistration.Status.REJECTED,
    ]

    if registration.status not in allowed_statuses:

        messages.warning(
            request,
            "Your signed application cannot be uploaded at this stage."
        )

        return redirect(
            "view_registration_details",
            registration_id=registration.id
        )

    if request.method == "POST":

        form = SignedApplicationForm(
            request.POST,
            request.FILES,
            instance=registration
        )

        # Explicitly check whether a NEW file was uploaded.
        if not request.FILES.get("signed_application"):

            form.add_error(
                "signed_application",
                "Please select your signed application PDF before submitting."
            )

        elif form.is_valid():

            registration = form.save(commit=False)

            registration.signed_application_uploaded_at = timezone.now()

            registration.status = (
                PTRegistration.Status.APPLICATION_SUBMITTED
            )

            # Reset previous review information when resubmitting
            registration.reviewed_by = None
            registration.reviewed_at = None
            registration.admin_comments = ""

            registration.save()

            messages.success(
                request,
                "Your signed registration application has been "
                "uploaded successfully. It is now awaiting MUSSD review."
            )

            return redirect(
                "view_registration_details",
                registration_id=registration.id
            )

        else:

            messages.error(
                request,
                "Please correct the errors in your uploaded document."
            )

    else:

        form = SignedApplicationForm(instance=registration)

    return render(
        request,
        "proficiency_testing/upload_signed_application.html",
        {
            "form": form,
            "registration": registration,
        }
    )


# --------------------------------------------------
# LABORATORY PAYMENT PROOF SUBMISSION
# --------------------------------------------------

@login_required
def submit_payment_proof(request, invoice_id):

    # Retrieve the invoice belonging to the logged-in laboratory
    invoice = get_object_or_404(
        PTInvoice,
        id=invoice_id,
        registration__laboratory=request.user
    )

    # Prevent payment submission if already paid
    if invoice.status == "Paid":

        messages.info(
            request,
            "This invoice has already been paid and verified."
        )

        return redirect(
            "programme_details",
            programme_id=invoice.registration.programme.id
        )

    # Prevent another submission while one is pending
    pending_submission = PTPaymentSubmission.objects.filter(
        invoice=invoice,
        status="Pending"
    ).exists()

    if pending_submission:

        messages.warning(
            request,
            "Your payment proof is already awaiting MUSSD verification."
        )

        return redirect(
            "programme_details",
            programme_id=invoice.registration.programme.id
        )

    if request.method == "POST":

        form = PaymentSubmissionForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            payment_submission = form.save(commit=False)

            payment_submission.invoice = invoice
            payment_submission.status = "Pending"

            payment_submission.save()

            messages.success(
                request,
                "Your payment details and payment proof were submitted "
                "successfully. They are now awaiting MUSSD verification."
            )

            return redirect(
                "programme_details",
                programme_id=invoice.registration.programme.id
            )

    else:

        form = PaymentSubmissionForm()

    return render(
        request,
        "proficiency_testing/submit_payment_proof.html",
        {
            "form": form,
            "invoice": invoice,
        }
    )


# --------------------------------------------------
# LABORATORY SAMPLE RECEIPT CONFIRMATION
# --------------------------------------------------

@login_required
def confirm_sample_receipt(request, programme_id):

    registration = get_object_or_404(
        PTRegistration,
        laboratory=request.user,
        programme_id=programme_id
    )

    shipment = get_object_or_404(
        PTSampleShipment,
        registration=registration
    )

    # Prevent duplicate confirmations
    if shipment.receipt_confirmed:
        messages.info(
            request,
            "You have already confirmed receipt of this sample."
        )
        return redirect(
            "programme_details",
            programme_id=programme_id
        )

    # Allow confirmation only after delivery or collection
    if shipment.dispatch_status not in ["delivered", "collected"]:
        messages.warning(
            request,
            "Sample receipt confirmation is available after the sample has been delivered or collected."
        )
        return redirect(
            "programme_details",
            programme_id=programme_id
        )

    if request.method == "POST":

        form = PTSampleReceiptForm(
            request.POST,
            request.FILES,
            instance=shipment
        )

        if form.is_valid():

            shipment = form.save(commit=False)

            shipment.receipt_confirmed = True
            shipment.receipt_confirmed_at = timezone.now()

            shipment.save()

            messages.success(
                request,
                "Sample receipt confirmation submitted successfully."
            )

            return redirect(
                "programme_details",
                programme_id=programme_id
            )

    else:
        form = PTSampleReceiptForm()

    return render(
        request,
        "proficiency_testing/confirm_sample_receipt.html",
        {
            "form": form,
            "shipment": shipment,
            "programme": registration.programme,
        }
    )



    # --------------------------------------------------
# LABORATORY TECHNICAL PROTOCOL
# --------------------------------------------------

@login_required
def view_technical_protocol(request, programme_id):

    registration = get_object_or_404(
        PTRegistration,
        laboratory=request.user,
        programme_id=programme_id
)

    if registration.status != "approved":
        messages.warning(
            request,
            "Your registration must be approved to access the technical protocol."
        )
        return redirect(
            "programme_details",
            programme_id=programme_id
        )

    shipment = get_object_or_404(
        PTSampleShipment,
        registration=registration
    )

    # Allow access only after MUSSD dispatches the sample

    allowed_statuses = [
        "dispatched",
        "in_transit",
        "delivered",
        "collected",
    ]

    if shipment.dispatch_status not in allowed_statuses:
        messages.warning(
            request,
            "The technical protocol will be available once MUSSD dispatches your sample."
        )

        return redirect(
            "programme_details",
            programme_id=programme_id
        )

    technical_protocol_sections = (
        registration.programme.technical_protocol_sections.filter(
            is_active=True
        )
    )

    return render(
        request,
        "proficiency_testing/view_technical_protocol.html",
        {
            "programme": registration.programme,
            "technical_protocol_sections": technical_protocol_sections,
        }
    )


# ==========================================
# PT RESULT SUBMISSION
# ==========================================

# ==========================================
# PT RESULT SUBMISSION
# ==========================================

@login_required
def submit_pt_results(request, programme_id):

    registration = get_object_or_404(
        PTRegistration,
        laboratory=request.user,
        programme_id=programme_id
    )

    programme = registration.programme

    # --------------------------------------
    # CHECK SUBMISSION ELIGIBILITY
    # --------------------------------------

    if registration.status != "approved":
        messages.warning(request, "Your registration must be approved by MUSSD.")
        return redirect("programme_details", programme_id=programme_id)

    invoice = PTInvoice.objects.filter(
        registration=registration
    ).first()

    if not invoice or invoice.status != "Paid":
        messages.warning(request, "Please wait until MUSSD verifies your payment.")
        return redirect("programme_details", programme_id=programme_id)

    shipment = PTSampleShipment.objects.filter(
        registration=registration
    ).first()

    if not shipment or shipment.dispatch_status not in ["delivered", "collected"]:
        messages.warning(request, "MUSSD must mark your sample as delivered or collected.")
        return redirect("programme_details", programme_id=programme_id)

    if not shipment.receipt_confirmed:
        messages.warning(request, "Please confirm receipt of your sample first.")
        return redirect("programme_details", programme_id=programme_id)

    today = timezone.localdate()

    if (
        programme.result_submitting_closing_date
        and today > programme.result_submitting_closing_date
    ):
        messages.warning(request, "The result submission deadline has passed.")
        return redirect("programme_details", programme_id=programme_id)

    # --------------------------------------
    # CHECK EXISTING RESULT
    # --------------------------------------

    submitted_result = PTResult.objects.filter(
        registration=registration,
        status="submitted"
    ).first()

    if submitted_result:

        return render(
            request,
            "proficiency_testing/submit_pt_results.html",
            {
                "registration": registration,
                "programme": programme,
                "read_only": True,
                "result": submitted_result,
            }
        )

    result = PTResult.objects.filter(
        registration=registration,
        status="draft"
    ).first()

    if not result:
        result = PTResult(registration=registration)

    result_form = PTResultForm(
        request.POST or None,
        instance=result
    )

    # --------------------------------------
    # GET REQUEST
    # --------------------------------------

    if request.method == "GET":

        return render(
            request,
            "proficiency_testing/submit_pt_results.html",
            {
                "registration": registration,
                "programme": programme,
                "result_form": result_form,
                "read_only": False,
            }
        )

    # --------------------------------------
    # POST REQUEST
    # --------------------------------------

    action = request.POST.get("action", "draft")

    if action not in ["draft", "submit"]:
        messages.error(request, "Invalid submission action.")
        return redirect("submit_pt_results", programme_id=programme_id)

    if not result_form.is_valid():

        messages.error(
            request,
            "Please correct the laboratory details and uncertainty fields."
        )

        return render(
            request,
            "proficiency_testing/submit_pt_results.html",
            {
                "registration": registration,
                "programme": programme,
                "result_form": result_form,
                "read_only": False,
            }
        )

    # --------------------------------------
    # READ CALIBRATION COUNT
    # --------------------------------------

    try:
        calibration_count = int(
            request.POST.get("calibration_count", "0")
        )
    except (ValueError, TypeError):
        calibration_count = -1

    if not 0 <= calibration_count <= 20:
        messages.error(request, "Invalid number of calibrations.")
        return redirect("submit_pt_results", programme_id=programme_id)

    calibration_data = []
    all_sample_values = []

    total_readings = 0
    total_measurements = 0

    validation_error = False

    # --------------------------------------
    # READ CALIBRATIONS
    # --------------------------------------

    for i in range(calibration_count):

        calibration_form = PTElectrodeCalibrationForm(
            request.POST,
            prefix=f"calibration-{i}"
        )

        if not calibration_form.is_valid():
            validation_error = True
            continue

        calibration_values = calibration_form.cleaned_data

        try:
            reading_count = int(
                request.POST.get(f"reading_count_{i}", "0")
            )

            measurement_count = int(
                request.POST.get(f"measurement_count_{i}", "0")
            )

        except (ValueError, TypeError):
            validation_error = True
            continue

        if not (
            0 <= reading_count <= 30
            and 0 <= measurement_count <= 100
        ):
            validation_error = True
            continue

        readings = []
        measurements = []

        calibration_has_data = any(
            value not in (None, "")
            for value in calibration_values.values()
        )

        # ----------------------------------
        # STANDARD BUFFER READINGS
        # ----------------------------------

        for j in range(reading_count):

            prefix = f"reading-{i}-{j}"

            raw_values = [
                request.POST.get(f"{prefix}-{field}", "").strip()
                for field in [
                    "standard_buffer_ph",
                    "measured_potential",
                    "measured_temperature",
                    "temperature_unit",
                ]
            ]

            # Ignore completely empty rows
            if not any(raw_values):
                continue

            reading_form = PTCalibrationReadingForm(
                request.POST,
                prefix=prefix
            )

            if not reading_form.is_valid():
                validation_error = True
                continue

            readings.append(reading_form.cleaned_data)

            calibration_has_data = True
            total_readings += 1

        # ----------------------------------
        # SAMPLE MEASUREMENTS
        # ----------------------------------

        for j in range(measurement_count):

            prefix = f"measurement-{i}-{j}"

            raw_values = [
                request.POST.get(f"{prefix}-{field}", "").strip()
                for field in [
                    "measured_ph_value",
                    "measured_potential",
                    "measured_temperature",
                ]
            ]

            # Ignore empty rows, including their
            # automatically populated measurement number.
            if not any(raw_values):
                continue

            measurement_form = PTSampleMeasurementForm(
                request.POST,
                prefix=prefix
            )

            if not measurement_form.is_valid():
                validation_error = True
                continue

            measurement = measurement_form.cleaned_data

            measurements.append(measurement)

            all_sample_values.append(
                measurement["measured_ph_value"]
            )

            calibration_has_data = True
            total_measurements += 1

        if calibration_has_data:

            calibration_data.append({
                "values": calibration_values,
                "readings": readings,
                "measurements": measurements,
            })

    # --------------------------------------
    # VALIDATION
    # --------------------------------------

    if validation_error:

        messages.error(
            request,
            "Some measurement rows are incomplete or invalid. "
            "Please check the entered values."
        )

        return redirect(
            "submit_pt_results",
            programme_id=programme_id
        )

    if action == "submit":

        if not calibration_data or not total_readings or not total_measurements:

            messages.error(
                request,
                "Final submission requires at least one calibration, "
                "one standard buffer reading and one sample measurement."
            )

            return redirect(
                "submit_pt_results",
                programme_id=programme_id
            )

        required_fields = [
            "sample_code",
            "measurement_date",
            "combined_standard_uncertainty",
            "coverage_factor",
            "expanded_uncertainty",
        ]

        if any(
            result_form.cleaned_data.get(field) in (None, "")
            for field in required_fields
        ):

            messages.error(
                request,
                "Please complete all laboratory details and final uncertainty results."
            )

            return redirect(
                "submit_pt_results",
                programme_id=programme_id
            )

        uncertainty_fields = [
            "combined_standard_uncertainty",
            "coverage_factor",
            "expanded_uncertainty",
        ]

        if any(
            result_form.cleaned_data[field] < 0
            for field in uncertainty_fields
        ):

            messages.error(
                request,
                "Uncertainty values and coverage factor cannot be negative."
            )

            return redirect(
                "submit_pt_results",
                programme_id=programme_id
            )

    # --------------------------------------
    # SAVE RESULTS
    # --------------------------------------

    with transaction.atomic():

        result = result_form.save(commit=False)

        result.registration = registration

        if all_sample_values:

            result.measured_value = round(
                sum(all_sample_values) / len(all_sample_values),
                4
            )

        result.status = "draft"
        result.submitted_at = None

        if action == "submit":

            result.status = "submitted"
            result.submitted_at = timezone.now()

        result.save()

        # Delete old draft calibration records
        result.calibrations.all().delete()

        # Save new calibration records
        for i, data in enumerate(calibration_data, start=1):

            calibration = PTElectrodeCalibration.objects.create(
                result=result,
                calibration_number=i,
                **data["values"]
            )

            # Save buffer readings
            for reading in data["readings"]:

                PTCalibrationReading.objects.create(
                    calibration=calibration,
                    **reading
                )

            # Save sample measurements
            for measurement in data["measurements"]:

                PTSampleMeasurement.objects.create(
                    calibration=calibration,
                    **measurement
                )

    # --------------------------------------
    # SUCCESS MESSAGES
    # --------------------------------------

    if action == "draft":

        messages.success(
            request,
            "Your PT results have been saved as a draft."
        )

    else:

        messages.success(
            request,
            "Your PT results have been successfully submitted to MUSSD."
        )

    return redirect(
        "submit_pt_results",
        programme_id=programme_id
    )