from django.shortcuts import render, redirect
from .forms import LaboratorySignUpForm
from django.contrib.auth import authenticate, login
from django.contrib.auth.forms import AuthenticationForm
from django.conf import settings
from analysis.services import run_ph_analysis
from proficiency_testing.models import (
    PTProgramme,
    PTRegistration,
    PTPaymentSubmission,
    PTProgrammeCustomField,
    PTInvoice,
    PTFeeConfiguration,
    PTFeeItem,
    PTInvoiceItem,
    PTTechnicalProtocolSection,
    PTSampleShipment,
)
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from decimal import Decimal
from django.db import transaction
from proficiency_testing.forms import PTTechnicalProtocolSectionForm, PTSampleShipmentForm
from proficiency_testing.models import PTProgramme

def register(request):

    if request.method == "POST":
        form = LaboratorySignUpForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect("login")

    else:
        form = LaboratorySignUpForm()

    return render(request, "accounts/register.html", {"form": form})


def login_view(request):

    if request.method == "POST":

        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():

            user = form.get_user()
            login(request, user)

            if user.is_staff:
                return redirect("mussd_admin_dashboard")
            else:
                return redirect("dashboard")

    else:
        form = AuthenticationForm()

    return render(request, "accounts/login.html", {"form": form})



def dashboard(request):
    programmes = PTProgramme.objects.filter(is_active=True)

    return render(
        request,
        "accounts/dashboard.html",
        {"programmes": programmes}
    )

def analysis_page(request):

    data = run_ph_analysis()

    data["graph_url"] = (
        settings.MEDIA_URL + "graphs/ph_proficiency_test_graph.png"
    )

    return render(
        request,
        "accounts/analysis.html",
        data
    )


@staff_member_required(login_url="login")
def mussd_admin_dashboard(request):

    total_programmes = PTProgramme.objects.count()

    registered_laboratories = (
        PTRegistration.objects
        .values("laboratory")
        .distinct()
        .count()
    )

    applications_awaiting_review = PTRegistration.objects.filter(
        status=PTRegistration.Status.APPLICATION_SUBMITTED
    ).count()

    approved_applications = PTRegistration.objects.filter(
        status=PTRegistration.Status.APPROVED
    ).count()

    payments_awaiting_verification = PTPaymentSubmission.objects.filter(
        status="Pending"
    ).count()

    context = {
        "total_programmes": total_programmes,
        "registered_laboratories": registered_laboratories,
        "applications_awaiting_review": applications_awaiting_review,
        "approved_applications": approved_applications,
        "payments_awaiting_verification": payments_awaiting_verification,
    }

    pt_programmes = PTProgramme.objects.all().order_by("-created_at")

    return render(
    request,
    "accounts/mussd_admin_dashboard.html",
    {
        **context,
        "pt_programmes": pt_programmes,
    }
)


# --------------------------------------------------
# PAYMENT VERIFICATION
# --------------------------------------------------

@staff_member_required(login_url="login")
def payment_verification(request):

    pending_payments = (
        PTPaymentSubmission.objects
        .filter(status="Pending")
        .select_related(
            "invoice__registration__laboratory",
            "invoice__registration__programme"
        )
        .order_by("-uploaded_at")
    )

    context = {
        "pending_payments": pending_payments,
    }

    return render(
        request,
        "accounts/payment_verification.html",
        context
    )


# --------------------------------------------------
# APPROVE OR REJECT PAYMENT
# --------------------------------------------------

@staff_member_required(login_url="login")
def review_payment(request, payment_id):

    if request.method != "POST":
        return redirect("payment_verification")

    with transaction.atomic():

        payment = get_object_or_404(
            PTPaymentSubmission.objects.select_for_update(),
            id=payment_id
        )

        # Only pending payments can be reviewed
        if payment.status != "Pending":
            messages.warning(
                request,
                "This payment submission has already been reviewed."
            )
            return redirect("payment_verification")

        action = request.POST.get("action")
        comments = request.POST.get("admin_comments", "").strip()

        # APPROVE PAYMENT
        if action == "approve":

            # Check whether the amount matches the invoice
            if payment.amount_paid != payment.invoice.grand_total:
                messages.error(
                    request,
                    "The amount paid does not match the invoice total. "
                    "Please investigate before approving."
                )
                return redirect("payment_verification")

            payment.status = "Approved"
            payment.admin_comments = comments
            payment.save()

            payment.invoice.status = "Paid"
            payment.invoice.save(update_fields=["status"])

            messages.success(
                request,
                "Payment successfully verified and approved."
            )

        # REJECT PAYMENT
        elif action == "reject":

            if not comments:
                messages.error(
                    request,
                    "Please provide a reason for rejecting this payment."
                )
                return redirect("payment_verification")

            payment.status = "Rejected"
            payment.admin_comments = comments
            payment.save()

            messages.success(
                request,
                "Payment submission has been rejected."
            )

        else:
            messages.error(request, "Invalid payment action.")

    return redirect("payment_verification")

@staff_member_required(login_url="login")
def pt_programme_management(request):

    programmes = PTProgramme.objects.all().order_by("-created_at")

    return render(
        request,
        "accounts/pt_programme_management.html",
        {"programmes": programmes}
    )


@staff_member_required(login_url="login")
def deactivate_pt_programme(request, programme_id):

    if request.method == "POST":

        programme = get_object_or_404(
            PTProgramme,
            id=programme_id
        )

        programme.is_active = False
        programme.save()

        messages.success(
            request,
            f"{programme.programme_name} has been deactivated successfully."
        )

    return redirect("pt_programme_management")


@staff_member_required(login_url="login")
def add_pt_programme(request):

    if request.method == "POST":

        programme = PTProgramme.objects.create(
            programme_name=request.POST.get("programme_name"),
            programme_code=request.POST.get("programme_code"),
            description=request.POST.get("description", ""),
            organizer=request.POST.get("organizer", ""),
            sample=request.POST.get("sample", ""),
            instructions=request.POST.get("instructions", ""),
            registration_start_date=request.POST.get("registration_start_date") or None,
            registration_closing_date=request.POST.get("registration_closing_date") or None,
            sample_dispatching_start_date=request.POST.get("sample_dispatching_start_date") or None,
            sample_dispatching_closing_date=request.POST.get("sample_dispatching_closing_date") or None,
            result_submitting_closing_date=request.POST.get("result_submitting_closing_date") or None,
            participation_fee=request.POST.get("participation_fee", ""),
            confidentiality=request.POST.get("confidentiality", ""),
            reference_value=request.POST.get("reference_value", ""),
            evaluation_criteria=request.POST.get("evaluation_criteria", ""),
            is_active=request.POST.get("is_active") == "on",
        )

        field_names = request.POST.getlist("field_name[]")
        field_values = request.POST.getlist("field_value[]")
        field_orders = request.POST.getlist("display_order[]")

        for name, value, order in zip(field_names, field_values, field_orders):

            if name.strip() and value.strip():

                PTProgrammeCustomField.objects.create(
                    programme=programme,
                    field_name=name.strip(),
                    field_value=value.strip(),
                    display_order=int(order) if order else 1,
                )

        return redirect("pt_programme_management")

    return render(
        request,
        "accounts/pt_programme_form.html",
        {"page_title": "Add PT Programme"}
    )


@staff_member_required(login_url="login")
def edit_pt_programme(request, programme_id):

    programme = get_object_or_404(
        PTProgramme,
        id=programme_id
    )

    if request.method == "POST":

        programme.programme_name = request.POST.get("programme_name")
        programme.programme_code = request.POST.get("programme_code")
        programme.description = request.POST.get("description", "")
        programme.organizer = request.POST.get("organizer", "")
        programme.sample = request.POST.get("sample", "")
        programme.instructions = request.POST.get("instructions", "")
        programme.registration_start_date = request.POST.get("registration_start_date") or None
        programme.registration_closing_date = request.POST.get("registration_closing_date") or None
        programme.sample_dispatching_start_date = request.POST.get("sample_dispatching_start_date") or None
        programme.sample_dispatching_closing_date = request.POST.get("sample_dispatching_closing_date") or None
        programme.result_submitting_closing_date = request.POST.get("result_submitting_closing_date") or None
        programme.participation_fee = request.POST.get("participation_fee", "")
        programme.confidentiality = request.POST.get("confidentiality", "")
        programme.reference_value = request.POST.get("reference_value", "")
        programme.evaluation_criteria = request.POST.get("evaluation_criteria", "")
        programme.is_active = request.POST.get("is_active") == "on"

        programme.save()

        # Update custom fields
        programme.custom_fields.all().delete()

        field_names = request.POST.getlist("field_name[]")
        field_values = request.POST.getlist("field_value[]")
        field_orders = request.POST.getlist("display_order[]")

        for name, value, order in zip(field_names, field_values, field_orders):

            if name.strip() and value.strip():

                PTProgrammeCustomField.objects.create(
                    programme=programme,
                    field_name=name.strip(),
                    field_value=value.strip(),
                    display_order=int(order) if order else 1,
                )

        return redirect("pt_programme_management")

    custom_fields = programme.custom_fields.all()

    return render(
        request,
        "accounts/pt_programme_form.html",
        {
            "page_title": "Edit PT Programme",
            "programme": programme,
            "custom_fields": custom_fields,
        }
    )

@staff_member_required(login_url="login")
def laboratory_registrations(request):

    registrations = (
        PTRegistration.objects
        .select_related("laboratory", "programme")
        .order_by("-registration_date")
    )

    return render(
        request,
        "accounts/laboratory_registrations.html",
        {"registrations": registrations}
    )



@staff_member_required(login_url="login")
def application_reviews(request):

    if request.method == "POST":

        application_id = request.POST.get("application_id")
        decision = request.POST.get("decision")

        application = get_object_or_404(
            PTRegistration,
            id=application_id
        )

        if application.status in [
            PTRegistration.Status.APPLICATION_SUBMITTED,
            PTRegistration.Status.UNDER_REVIEW
        ]:

            if decision == "approve":
                application.status = PTRegistration.Status.APPROVED

            elif decision == "reject":
                application.status = PTRegistration.Status.REJECTED

            else:
                return redirect("application_reviews")

            application.reviewed_by = request.user
            application.reviewed_at = timezone.now()
            application.save()

        return redirect("application_reviews")

    applications = (
        PTRegistration.objects
        .filter(
            status__in=[
                PTRegistration.Status.APPLICATION_SUBMITTED,
                PTRegistration.Status.UNDER_REVIEW,
                PTRegistration.Status.APPROVED,
                PTRegistration.Status.REJECTED,
            ]
        )
        .select_related("laboratory", "programme", "reviewed_by")
        .order_by("-registration_date")
    )

    return render(
        request,
        "accounts/application_reviews.html",
        {"applications": applications}
    )

@staff_member_required(login_url="login")
def reactivate_pt_programme(request, programme_id):

    if request.method == "POST":

        programme = get_object_or_404(
            PTProgramme,
            id=programme_id
        )

        programme.is_active = True
        programme.save()

        messages.success(
            request,
            f"{programme.programme_name} has been reactivated successfully."
        )

    return redirect("pt_programme_management")


@staff_member_required(login_url="login")
def invoice_management(request):

    invoices = (
        PTInvoice.objects
        .select_related(
            "registration",
            "registration__programme"
        )
        .order_by("-created_at")
    )

    approved_registrations = (
        PTRegistration.objects
        .filter(status=PTRegistration.Status.APPROVED)
        .filter(invoice__isnull=True)
        .select_related("laboratory", "programme")
        .order_by("-registration_date")
    )

    return render(
        request,
        "accounts/invoice_management.html",
        {
            "invoices": invoices,
            "approved_registrations": approved_registrations,
        }
    )



@staff_member_required(login_url="login")
def invoice_management(request):

    invoices = (
        PTInvoice.objects
        .select_related(
            "registration",
            "registration__programme"
        )
        .order_by("-created_at")
    )

    approved_registrations = (
        PTRegistration.objects
        .filter(status=PTRegistration.Status.APPROVED)
        .filter(invoice__isnull=True)
        .select_related("laboratory", "programme")
        .order_by("-registration_date")
    )

    return render(
        request,
        "accounts/invoice_management.html",
        {
            "invoices": invoices,
            "approved_registrations": approved_registrations,
        }
    )

@staff_member_required(login_url="login")
def preview_invoice(request, registration_id):

    registration = get_object_or_404(
        PTRegistration.objects.select_related("programme"),
        id=registration_id,
        status=PTRegistration.Status.APPROVED
    )

    # Get fee configuration for the selected PT programme
    try:
        configuration = PTFeeConfiguration.objects.get(
            programme=registration.programme
        )

    except PTFeeConfiguration.DoesNotExist:

        messages.error(
            request,
            "Please configure the fees for this programme first."
        )

        return redirect("invoice_management")

    # Get all configured fee items
    all_fee_items = configuration.fee_items.all()

    selected_fee_items = []

    # Select applicable fee items according to the laboratory's registration
    for item in all_fee_items:

        description = item.description.strip().lower()

        # PT Participation Fee - always included
        if description == "pt participation fee":

            selected_fee_items.append({
                "description": item.description,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "total": item.quantity * item.unit_price,
            })

        # Outdoor PT Fee - included only if selected by the laboratory
        elif description == "outdoor pt fee":

            if registration.requires_outdoor_pt:

                selected_fee_items.append({
                    "description": item.description,
                    "quantity": item.quantity,
                    "unit_price": item.unit_price,
                    "total": item.quantity * item.unit_price,
                })

        # Transport Cost - included only if selected by the laboratory
        elif description == "transport cost":

            if registration.requires_transport:

                selected_fee_items.append({
                    "description": item.description,
                    "quantity": item.quantity,
                    "unit_price": item.unit_price,
                    "total": item.quantity * item.unit_price,
                })

        # Subsistence for Officers - included only if selected by the laboratory
        elif description == "subsistence for officers":

            if registration.requires_officer_subsistence:

                selected_fee_items.append({
                    "description": item.description,
                    "quantity": item.quantity,
                    "unit_price": item.unit_price,
                    "total": item.quantity * item.unit_price,
                })

    # Calculate subtotal
    subtotal = sum(
        (item["total"] for item in selected_fee_items),
        Decimal("0.00")
    ).quantize(Decimal("0.01"))

    # Calculate VAT
    vat_amount = (
        subtotal * configuration.vat_percentage / Decimal("100")
    ).quantize(Decimal("0.01"))

    # Calculate grand total
    grand_total = subtotal + vat_amount

    # Display invoice preview
    return render(
        request,
        "accounts/invoice_preview.html",
        {
            "registration": registration,
            "configuration": configuration,
            "fee_items": selected_fee_items,
            "subtotal": subtotal,
            "vat_amount": vat_amount,
            "grand_total": grand_total,
        }
    )


@staff_member_required(login_url="login")
def generate_invoice(request, registration_id):

    if request.method != "POST":
        return redirect("invoice_management")

    registration = get_object_or_404(
        PTRegistration,
        id=registration_id,
        status=PTRegistration.Status.APPROVED
    )

    if PTInvoice.objects.filter(registration=registration).exists():
        messages.warning(
            request,
            "An invoice already exists for this application."
        )
        return redirect("invoice_management")

    try:
        configuration = PTFeeConfiguration.objects.get(
            programme=registration.programme
        )

        all_fee_items = configuration.fee_items.all()

        if not all_fee_items.exists():
            messages.error(
                request,
                "No fee items have been configured for this programme."
            )
            return redirect("invoice_management")

        # Select applicable fee items
        selected_fee_items = []

        for item in all_fee_items:

            description = item.description.strip().lower()

            # Participation fee is always included
            if description == "pt participation fee":
                selected_fee_items.append(item)

            # Outdoor PT fee
            elif description == "outdoor pt fee":
                if registration.requires_outdoor_pt:
                    selected_fee_items.append(item)

            # Transport cost
            elif description == "transport cost":
                if registration.requires_transport:
                    selected_fee_items.append(item)

            # Officer subsistence
            elif description == "subsistence for officers":
                if registration.requires_officer_subsistence:
                    selected_fee_items.append(item)

        if not selected_fee_items:
            messages.error(
                request,
                "No applicable fee items were found for this registration."
            )
            return redirect("invoice_management")

        with transaction.atomic():

            # Calculate subtotal
            subtotal = sum(
                (
                    item.quantity * item.unit_price
                    for item in selected_fee_items
                ),
                Decimal("0.00")
            ).quantize(Decimal("0.01"))

            # Calculate VAT
            vat_amount = (
                subtotal * configuration.vat_percentage / Decimal("100")
            ).quantize(Decimal("0.01"))

            # Calculate grand total
            grand_total = subtotal + vat_amount

            # Create invoice
            invoice = PTInvoice.objects.create(
                registration=registration,
                invoice_number=f"PT-{timezone.now().year}-{registration.id:05d}",
                subtotal=subtotal,
                vat_percentage=configuration.vat_percentage,
                vat_amount=vat_amount,
                grand_total=grand_total,
                status="Unpaid"
            )

            # Save invoice items
            for item in selected_fee_items:

                amount = (
                    item.quantity * item.unit_price
                ).quantize(Decimal("0.01"))

                PTInvoiceItem.objects.create(
                    invoice=invoice,
                    description=item.description,
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                    amount=amount
                )

        messages.success(
            request,
            f"Invoice {invoice.invoice_number} generated successfully."
        )

    except PTFeeConfiguration.DoesNotExist:
        messages.error(
            request,
            "Please configure the fees for this programme before generating an invoice."
        )

    return redirect("invoice_management")

@staff_member_required(login_url="login")
def fee_configuration_management(request):

    programmes = PTProgramme.objects.all().order_by("-created_at")

    configurations = PTFeeConfiguration.objects.all()

    configured_programmes = {
        configuration.programme_id
        for configuration in configurations
    }

    return render(
        request,
        "accounts/fee_configuration_management.html",
        {
            "programmes": programmes,
            "configured_programmes": configured_programmes,
        }
    )

@staff_member_required(login_url="login")
def edit_fee_configuration(request, programme_id):

    programme = get_object_or_404(
        PTProgramme,
        id=programme_id
    )

    configuration = PTFeeConfiguration.objects.filter(
        programme=programme
    ).first()

    if request.method == "POST":

        department_name = request.POST.get("department_name", "").strip()

        if not department_name:
            messages.error(request, "Department name is required.")
            return redirect("edit_fee_configuration", programme_id=programme.id)

        try:
            vat_percentage = Decimal(
                request.POST.get("vat_percentage", "0") or "0"
            )

            if vat_percentage < 0 or vat_percentage > 100:
                raise ValueError

            descriptions = request.POST.getlist("description[]")
            quantities = request.POST.getlist("quantity[]")
            prices = request.POST.getlist("unit_price[]")

            fee_data = []

            for description, quantity, price in zip(
                descriptions, quantities, prices
            ):

                description = description.strip()

                if not description:
                    continue

                quantity = Decimal(quantity)
                price = Decimal(price)

                if quantity <= 0 or price < 0:
                    raise ValueError

                fee_data.append({
                    "description": description,
                    "quantity": quantity,
                    "unit_price": price,
                })

            if not fee_data:
                messages.error(request, "Please add at least one fee item.")
                return redirect("edit_fee_configuration", programme_id=programme.id)

        except (ValueError, TypeError, ArithmeticError):
            messages.error(
                request,
                "Please enter valid VAT, quantity and price values."
            )
            return redirect("edit_fee_configuration", programme_id=programme.id)

        with transaction.atomic():

            if configuration is None:

                configuration = PTFeeConfiguration(
                    programme=programme
                )

            configuration.department_name = department_name
            configuration.department_address = request.POST.get(
                "department_address", ""
            )
            configuration.telephone = request.POST.get("telephone", "")
            configuration.email = request.POST.get("email", "")
            configuration.vat_registration_number = request.POST.get(
                "vat_registration_number", ""
            )
            configuration.vat_percentage = vat_percentage
            configuration.payment_instructions = request.POST.get(
                "payment_instructions", ""
            )
            configuration.bank_name = request.POST.get("bank_name", "")
            configuration.bank_branch = request.POST.get("bank_branch", "")
            configuration.account_name = request.POST.get("account_name", "")
            configuration.account_number = request.POST.get(
                "account_number", ""
            )

            configuration.save()

            # Replace previous fee items with updated items
            configuration.fee_items.all().delete()

            for item in fee_data:

                PTFeeItem.objects.create(
                    configuration=configuration,
                    description=item["description"],
                    quantity=item["quantity"],
                    unit_price=item["unit_price"],
                )

        messages.success(
            request,
            "Fee configuration saved successfully!"
        )

        return redirect("fee_configuration_management")

    fee_items = (
        configuration.fee_items.all()
        if configuration
        else []
    )

    return render(
        request,
        "accounts/fee_configuration_form.html",
        {
            "programme": programme,
            "configuration": configuration,
            "fee_items": fee_items,
        }
    )


@staff_member_required(login_url="login")
def technical_protocol_management(request):

    programmes = PTProgramme.objects.all().order_by("-created_at")

    return render(
        request,
        "accounts/technical_protocol_management.html",
        {"programmes": programmes}
    )


@staff_member_required(login_url="login")
def manage_technical_protocol_sections(request, programme_id):

    programme = get_object_or_404(PTProgramme, id=programme_id)

    sections = PTTechnicalProtocolSection.objects.filter(
        programme=programme
    ).order_by("display_order", "id")

    if request.method == "POST":
        form = PTTechnicalProtocolSectionForm(request.POST)

        if form.is_valid():
            section = form.save(commit=False)
            section.programme = programme
            section.save()

            messages.success(
                request,
                "Technical protocol section added successfully."
            )

            return redirect(
                "manage_technical_protocol_sections",
                programme_id=programme.id
            )

    else:
        form = PTTechnicalProtocolSectionForm()

    return render(
        request,
        "accounts/manage_technical_protocol_sections.html",
        {
            "programme": programme,
            "sections": sections,
            "form": form,
        }
    )


@staff_member_required(login_url="login")
def edit_technical_protocol_section(request, section_id):

    section = get_object_or_404(
        PTTechnicalProtocolSection,
        id=section_id
    )

    if request.method == "POST":
        form = PTTechnicalProtocolSectionForm(
            request.POST,
            instance=section
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Technical protocol section updated successfully."
            )

            return redirect(
                "manage_technical_protocol_sections",
                programme_id=section.programme.id
            )

    else:
        form = PTTechnicalProtocolSectionForm(instance=section)

    return render(
        request,
        "accounts/edit_technical_protocol_section.html",
        {
            "form": form,
            "section": section,
        }
    )

@staff_member_required(login_url="login")
def delete_technical_protocol_section(request, section_id):

    section = get_object_or_404(
        PTTechnicalProtocolSection,
        id=section_id
    )

    programme_id = section.programme.id

    if request.method == "POST":
        section.delete()

        messages.success(
            request,
            "Technical protocol section deleted successfully."
        )

    return redirect(
        "manage_technical_protocol_sections",
        programme_id=programme_id
    )

@staff_member_required(login_url="login")
def sample_dispatch_management(request):

    programmes = PTProgramme.objects.all().order_by("-id")

    programme_data = []

    for programme in programmes:

        registrations = PTRegistration.objects.filter(
            programme=programme,
            status=PTRegistration.Status.APPROVED,
            invoice__status="Paid"
        )

        registered_count = registrations.count()

        programme_data.append({
            "programme": programme,
            "registered_count": registered_count,
        })

    return render(
        request,
        "accounts/sample_dispatch_management.html",
        {
            "programme_data": programme_data,
        }
    )

@staff_member_required(login_url="login")
def programme_sample_dispatch(request, programme_id):

    programme = get_object_or_404(
        PTProgramme,
        id=programme_id
    )

    registrations = (
        PTRegistration.objects
        .filter(
            programme=programme,
            status=PTRegistration.Status.APPROVED,
            invoice__status__iexact="Paid"
        )
        .select_related(
            "laboratory",
            "programme",
            "invoice"
        )
        .order_by("-id")
    )

    shipments = []

    for registration in registrations:

        shipment, created = PTSampleShipment.objects.get_or_create(
            registration=registration
        )

        shipments.append(shipment)

    return render(
        request,
        "accounts/programme_sample_dispatch.html",
        {
            "programme": programme,
            "shipments": shipments,
        }
    )

@staff_member_required(login_url="login")
def edit_sample_dispatch(request, shipment_id):

    shipment = get_object_or_404(
        PTSampleShipment,
        id=shipment_id
    )

    if request.method == "POST":
        form = PTSampleShipmentForm(
            request.POST,
            instance=shipment
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Sample dispatch details updated successfully."
            )

            return redirect(
                "programme_sample_dispatch",
                programme_id=shipment.registration.programme_id
            )

    else:
        form = PTSampleShipmentForm(instance=shipment)

    return render(
        request,
        "accounts/edit_sample_dispatch.html",
        {
            "form": form,
            "shipment": shipment,
        }
    )