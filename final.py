from grubbs_test import repeated_grubbs_test
from assigned_value import validate_assigned_value
from z_score import calculate_all_z_scores
from en_score import calculate_all_en
from graph import draw_ph_graph


results = {
    "Lab 07": 6.343,
    "Lab 10": 6.75,
    "Lab 09": 6.775,
    "Lab 01": 6.78,
    "Lab 02": 6.813,
    "Lab 14": 6.823,
    "Lab 05": 6.836,
    "Lab 06": 6.853,
    "Lab 04": 6.855,
    "Lab 08": 6.86,
    "Lab 11": 6.863,
    "Lab 03": 6.883,
    "Lab 13": 6.888,
    "Lab 12": 6.996
}


lab_uncertainties = {
    "Lab 07": None,
    "Lab 10": None,
    "Lab 09": None,
    "Lab 01": 0.23308,
    "Lab 02": None,
    "Lab 14": 0.6219,
    "Lab 05": None,
    "Lab 06": None,
    "Lab 04": None,
    "Lab 08": 0.056,
    "Lab 11": None,
    "Lab 03": 0.0485,
    "Lab 13": None,
    "Lab 12": 0.1487
}


try:

    # 1. Grubbs test
    clean_results, outliers = repeated_grubbs_test(results)

    print("\nDetected outliers:", outliers)
    print("Number of valid results:", len(clean_results))


    # 2. Assigned value and uncertainty
    entered_value = input("\nEnter the assigned value: ")
    assigned_value = validate_assigned_value(entered_value)

    entered_uncertainty = input("\nEnter the assigned uncertainty: ")
    assigned_uncertainty = validate_assigned_value(entered_uncertainty)


    # 3. Z-score calculation
    # Standard deviation is calculated using clean results.
    # Z-scores are calculated for all laboratories.

    s_pt, z_results = calculate_all_z_scores(
        results,
        clean_results,
        assigned_value
    )

    print("\nStandard deviation (s_pt):", s_pt)


    # 4. En calculation
    en_results = calculate_all_en(
        results,
        assigned_value,
        lab_uncertainties,
        assigned_uncertainty
    )


    # 5. Create lookup dictionaries
    z_lookup = {
        result["lab_id"]: result
        for result in z_results
    }

    en_lookup = {
        result["lab_id"]: result
        for result in en_results
    }


    # 6. Final performance evaluation table

    print("\n")
    print("=" * 125)
    print("                  FINAL LABORATORY PERFORMANCE EVALUATION")
    print("=" * 125)

    print(
        f"{'Laboratory':<13}"
        f"{'pH Value':<12}"
        f"{'Z-score':<12}"
        f"{'Z Evaluation':<19}"
        f"{'En Value':<12}"
        f"{'En Evaluation':<25}"
        f"{'Remarks':<15}"
    )

    print("-" * 125)


    # Display all laboratories, including outliers
    for lab_id in sorted(
        results.keys(),
        key=lambda x: int(x.split()[1])
    ):

        lab_result = results[lab_id]

        z_data = z_lookup[lab_id]
        en_data = en_lookup[lab_id]

        # Z-score information
        z_value = f"{z_data['z_score']:.4f}"
        z_evaluation = z_data["performance"]

        # En-score information
        if lab_uncertainties.get(lab_id) is None:

            en_value = "N/A"
            en_evaluation = "Not Provided"

        else:

            en_value = f"{en_data['en_value']:.4f}"
            en_evaluation = en_data["performance"]


        # Identify outliers
        if lab_id in outliers:
            remarks = "Outlier"
        else:
            remarks = "-"


        print(
            f"{lab_id:<13}"
            f"{lab_result:<12.4f}"
            f"{z_value:<12}"
            f"{z_evaluation:<19}"
            f"{en_value:<12}"
            f"{en_evaluation:<25}"
            f"{remarks:<15}"
        )


    print("-" * 125)
    print("\nPerformance evaluation completed successfully.")


    # 7. Draw pH graph
    draw_ph_graph(
        clean_results,
        outliers,
        lab_uncertainties,
        assigned_value,
        assigned_uncertainty
    )


except ValueError as error:

    print("\nERROR:", error)
