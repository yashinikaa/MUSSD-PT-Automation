from django.shortcuts import get_object_or_404, render
from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction

from proficiency_testing.models import PTProgramme, PTResult

from .models import PTAnalysis, PTLaboratoryEvaluation
from .calculations import perform_pt_analysis
from .graphs import generate_pt_graph


@staff_member_required
def run_pt_analysis(request, programme_id):

    # Retrieve the PT programme
    programme = get_object_or_404(
        PTProgramme,
        id=programme_id
    )

    # Retrieve submitted laboratory results
    submitted_results = PTResult.objects.filter(
        registration__programme=programme,
        status="submitted"
    ).select_related(
        "registration",
        "registration__laboratory"
    )

    # At least three submitted results are required
    if submitted_results.count() < 3:

        return render(
            request,
            "analysis/analysis_error.html",
            {
                "programme": programme,
                "error_message": (
                    "At least three submitted laboratory results "
                    "are required for statistical analysis."
                )
            }
        )

    # Check assigned value and uncertainty
    if (
        programme.assigned_value is None
        or programme.assigned_uncertainty is None
    ):

        return render(
            request,
            "analysis/analysis_error.html",
            {
                "programme": programme,
                "error_message": (
                    "Please enter the assigned value and "
                    "assigned uncertainty before running analysis."
                )
            }
        )

    # Prepare laboratory results and uncertainties
    results = {}
    lab_uncertainties = {}
    result_lookup = {}

    for result in submitted_results:

        lab_id = result.registration.laboratory.username

        results[lab_id] = result.measured_value
        lab_uncertainties[lab_id] = result.expanded_uncertainty
        result_lookup[lab_id] = result

    # Run mathematical analysis
    try:

        analysis_data = perform_pt_analysis(
            results=results,
            lab_uncertainties=lab_uncertainties,
            assigned_value=programme.assigned_value,
            assigned_uncertainty=programme.assigned_uncertainty
        )

    except (ValueError, TypeError) as error:

        return render(
            request,
            "analysis/analysis_error.html",
            {
                "programme": programme,
                "error_message": str(error)
            }
        )

    # Save analysis and laboratory evaluations
    with transaction.atomic():

        analysis = PTAnalysis.objects.create(
            programme=programme,
            assigned_value=analysis_data["assigned_value"],
            assigned_uncertainty=analysis_data["assigned_uncertainty"],
            standard_deviation=analysis_data["standard_deviation"],
            number_of_submissions=analysis_data["number_of_submissions"],
            number_of_valid_results=analysis_data["number_of_valid_results"],
            number_of_outliers=analysis_data["number_of_outliers"],
            grubbs_history=analysis_data["grubbs_history"],
            status="completed"
        )

        z_lookup = {
            item["lab_id"]: item
            for item in analysis_data["z_results"]
        }

        en_lookup = {
            item["lab_id"]: item
            for item in analysis_data["en_results"]
        }

        outliers = analysis_data["outliers"]

        evaluations = []

        for lab_id, lab_result in results.items():

            z_data = z_lookup[lab_id]
            en_data = en_lookup[lab_id]

            is_outlier = lab_id in outliers

            remarks = "Outlier" if is_outlier else "-"

            evaluations.append(
                PTLaboratoryEvaluation(
                    analysis=analysis,
                    result=result_lookup[lab_id],
                    laboratory_name=lab_id,
                    measured_value=lab_result,
                    is_outlier=is_outlier,
                    z_score=z_data["z_score"],
                    z_performance=z_data["performance"],
                    expanded_uncertainty=lab_uncertainties[lab_id],
                    en_value=en_data["en_value"],
                    en_performance=en_data["performance"],
                    remarks=remarks
                )
            )

        PTLaboratoryEvaluation.objects.bulk_create(evaluations)

    # Retrieve saved evaluations
    saved_evaluations = list(
        analysis.laboratory_evaluations.all()
    )

    # Generate the statistical analysis graph
    graph_url = generate_pt_graph(
        analysis,
        saved_evaluations
    )

    # Display the final report with the graph
    return render(
        request,
        "analysis/analysis_result.html",
        {
            "programme": programme,
            "analysis": analysis,
            "evaluations": saved_evaluations,
            "grubbs_history": analysis.grubbs_history,
            "graph_url": graph_url,
        }
    )