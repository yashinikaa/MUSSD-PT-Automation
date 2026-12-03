import numpy as np


def calculate_s_pt(clean_results):

    if len(clean_results) < 2:
        raise ValueError("At least 2 valid results are required.")

    s_pt = np.std(list(clean_results.values()), ddof=1)

    if s_pt == 0:
        raise ValueError("Standard deviation cannot be zero.")

    return s_pt


def calculate_z_score(lab_result, reference_value, s_pt):

    z = (reference_value - lab_result) / s_pt

    return z


def evaluate_z_score(z):

    absolute_z = abs(z)

    if absolute_z <= 2:
        return "Satisfactory"

    elif absolute_z < 3:
        return "Questionable"

    else:
        return "Unsatisfactory"


def calculate_all_z_scores(all_results, clean_results, reference_value):

    # Calculate standard deviation using valid results only
    s_pt = calculate_s_pt(clean_results)

    results = []

    # Calculate z-scores for all laboratories
    for lab_id, lab_result in all_results.items():

        z = calculate_z_score(lab_result, reference_value, s_pt)

        performance = evaluate_z_score(z)

        results.append({
            "lab_id": lab_id,
            "lab_result": lab_result,
            "z_score": z,
            "performance": performance
        })

    return s_pt, results