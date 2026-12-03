from grubbs_test import repeated_grubbs_test
from assigned_value import validate_assigned_value
from z_score import calculate_all_z_scores
from en_score import calculate_all_en
from graph import draw_ph_graph

# Sample pH proficiency testing data

PH_RESULTS = {

    "Lab 01": 6.842,
    "Lab 02": 6.855,
    "Lab 03": 6.871,
    "Lab 04": 6.860,
    "Lab 05": 6.834,
    "Lab 06": 6.879,
    "Lab 07": 6.510,
    "Lab 08": 6.866,
    "Lab 09": 6.851,
    "Lab 10": 6.883,
    "Lab 11": 6.875,
    "Lab 12": 6.847,
    "Lab 13": 6.862,
    "Lab 14": 6.868

}

PH_UNCERTAINTIES = {

    "Lab 01": 0.045,
    "Lab 02": None,
    "Lab 03": 0.052,
    "Lab 04": None,
    "Lab 05": 0.038,
    "Lab 06": None,
    "Lab 07": 0.060,
    "Lab 08": 0.041,
    "Lab 09": None,
    "Lab 10": 0.055,
    "Lab 11": None,
    "Lab 12": 0.048,
    "Lab 13": None,
    "Lab 14": 0.043

}

# PH_RESULTS = {
#     "Lab 07": 6.343,
#     "Lab 10": 6.750,
#     "Lab 09": 6.775,
#     "Lab 01": 6.780,
#     "Lab 02": 6.813,
#     "Lab 14": 6.823,
#     "Lab 05": 6.836,
#     "Lab 06": 6.853,
#     "Lab 04": 6.855,
#     "Lab 08": 6.860,
#     "Lab 11": 6.863,
#     "Lab 03": 6.883,
#     "Lab 13": 6.888,
#     "Lab 12": 6.996
# }


# PH_UNCERTAINTIES = {
#     "Lab 07": None,
#     "Lab 10": None,
#     "Lab 09": None,
#     "Lab 01": 0.23308,
#     "Lab 02": None,
#     "Lab 14": 0.6219,
#     "Lab 05": None,
#     "Lab 06": None,
#     "Lab 04": None,
#     "Lab 08": 0.056,
#     "Lab 11": None,
#     "Lab 03": 0.0485,
#     "Lab 13": None,
#     "Lab 12": 0.1487
# }


ASSIGNED_VALUE = 6.858
ASSIGNED_UNCERTAINTY = 0.005

def run_ph_analysis():

    # 1. Detect outliers using the Grubbs test
    clean_results, outliers, grubbs_history = repeated_grubbs_test(PH_RESULTS)

    # 2. Validate assigned value and uncertainty
    assigned_value = validate_assigned_value(ASSIGNED_VALUE)
    assigned_uncertainty = validate_assigned_value(
        ASSIGNED_UNCERTAINTY
    )

    # 3. Calculate z-scores
    s_pt, z_results = calculate_all_z_scores(
        PH_RESULTS,
        clean_results,
        assigned_value
    )

    # 4. Calculate En scores for valid laboratory results
    en_results = calculate_all_en(
        clean_results,
        assigned_value,
        PH_UNCERTAINTIES,
        assigned_uncertainty
    )

    # 5. Create lookup dictionaries
    z_lookup = {
        item["lab_id"]: item for item in z_results
    }

    en_lookup = {
        item["lab_id"]: item for item in en_results
    }

    # 6. Prepare final performance evaluation
    final_results = []

    for lab_id, ph_value in sorted(
    PH_RESULTS.items(),
    key=lambda item: int(item[0].split()[1])
):

        z_data = z_lookup[lab_id]

        if lab_id in outliers:
            en_value = None
            en_performance = "Not Evaluated (Outlier)"

        elif lab_id in en_lookup:
            en_data = en_lookup[lab_id]
            en_value = en_data["en_value"]
            en_performance = en_data["performance"]

        else:
            en_value = None
            en_performance = "Not Available"

        final_results.append({
            "lab_id": lab_id,
            "ph_value": ph_value,
            "z_score": z_data["z_score"],
            "z_performance": z_data["performance"],
            "en_value": en_value,
            "en_performance": en_performance,
            "is_outlier": lab_id in outliers
        })

    # 7. Generate the pH proficiency testing graph
    graph_path = draw_ph_graph(
        clean_results,
        outliers,
        PH_UNCERTAINTIES,
        assigned_value,
        assigned_uncertainty
    )

    return {
    "results": final_results,
    "clean_results": clean_results,
    "outliers": outliers,
    "grubbs_history": grubbs_history,
    "s_pt": s_pt,
    "assigned_value": assigned_value,
    "assigned_uncertainty": assigned_uncertainty,
    "graph_path": graph_path
}