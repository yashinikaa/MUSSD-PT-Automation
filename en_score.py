import numpy as np


def calculate_en(lab_result, assigned_value,
                 lab_uncertainty, assigned_uncertainty):

    denominator = np.sqrt(
        lab_uncertainty**2 + assigned_uncertainty**2
    )

    if denominator == 0:
        raise ValueError("Combined uncertainty cannot be zero.")

    en = (lab_result - assigned_value) / denominator

    return en


def evaluate_en(en):

    if abs(en) <= 1:
        return "Satisfactory"
    else:
        return "Unsatisfactory"


def calculate_all_en(clean_results, assigned_value,
                     lab_uncertainties, assigned_uncertainty):

    results = []

    for lab_id, lab_result in clean_results.items():

        lab_uncertainty = lab_uncertainties.get(lab_id)

        if lab_uncertainty is None or lab_uncertainty == "":

            results.append({
                "lab_id": lab_id,
                "lab_result": lab_result,
                "uncertainty": "Not provided",
                "en_value": None,
                "performance": "Uncertainty Not Provided"
            })

        else:

            en = calculate_en(
                lab_result,
                assigned_value,
                float(lab_uncertainty),
                float(assigned_uncertainty)
            )

            performance = evaluate_en(en)

            results.append({
                "lab_id": lab_id,
                "lab_result": lab_result,
                "uncertainty": lab_uncertainty,
                "en_value": en,
                "performance": performance
            })

    return results