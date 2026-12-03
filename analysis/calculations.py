import numpy as np
from scipy.stats import t


# ==========================================
# 1. VALIDATE LABORATORY RESULTS
# ==========================================

def validate_results(results):

    if not isinstance(results, dict):
        raise ValueError("Results must be provided as a dictionary.")

    if len(results) < 1:
        raise ValueError("At least 1 laboratory result is required.")

    validated_results = {}

    for lab_id, value in results.items():

        try:
            value = float(value)
        except (ValueError, TypeError):
            raise ValueError(f"Invalid result for {lab_id}.")

        if not np.isfinite(value):
            raise ValueError(f"Invalid result for {lab_id}.")

        validated_results[lab_id] = value

    return validated_results


# ==========================================
# 2. GRUBBS TEST
# ==========================================

def grubbs_test(results):

    values = np.array(list(results.values()), dtype=float)

    mean = np.mean(values)
    s = np.std(values, ddof=1)

    if s == 0:
        raise ValueError("Standard deviation is zero.")

    xmin = np.min(values)
    xmax = np.max(values)

    G_min = (mean - xmin) / s
    G_max = (xmax - mean) / s

    G = max(G_min, G_max)

    return mean, s, xmin, xmax, G_min, G_max, G


def calculate_critical_value(n, alpha=0.05):

    if n < 3:
        raise ValueError("At least 3 observations are required.")

    t_value = t.ppf(1 - alpha / (2 * n), n - 2)

    G_critical = (
        (n - 1) / np.sqrt(n)
    ) * np.sqrt(
        t_value ** 2 / (n - 2 + t_value ** 2)
    )

    return G_critical


def repeated_grubbs_test(results, alpha=0.05):

    valid_results = validate_results(results)

    outliers = {}
    history = []

    while len(valid_results) >= 3:

        mean, s, xmin, xmax, G_min, G_max, G = (
            grubbs_test(valid_results)
        )

        n = len(valid_results)
        G_critical = calculate_critical_value(n, alpha)

        iteration = {
            "number_of_observations": n,
            "mean": float(mean),
            "standard_deviation": float(s),
            "calculated_G": float(G),
            "critical_G": float(G_critical),
            "potential_outlier": None,
            "outlier_value": None,
            "decision": ""
        }

        if G > G_critical:

            if len(valid_results) <= 3:

                iteration["decision"] = (
                    "Potential outlier detected, but cannot remove it."
                )

                history.append(iteration)
                break

            if G_max >= G_min:
                outlier_lab = max(
                    valid_results,
                    key=valid_results.get
                )
            else:
                outlier_lab = min(
                    valid_results,
                    key=valid_results.get
                )

            outlier_value = valid_results.pop(outlier_lab)

            outliers[outlier_lab] = outlier_value

            iteration["potential_outlier"] = outlier_lab
            iteration["outlier_value"] = float(outlier_value)
            iteration["decision"] = "Outlier detected and removed"

        else:

            iteration["decision"] = "No more outliers detected"

        history.append(iteration)

        if G <= G_critical:
            break

    return valid_results, outliers, history


# ==========================================
# 3. STANDARD DEVIATION
# ==========================================

def calculate_s_pt(clean_results):

    if len(clean_results) < 2:
        raise ValueError(
            "At least 2 valid results are required."
        )

    s_pt = np.std(
        list(clean_results.values()),
        ddof=1
    )

    if s_pt == 0:
        raise ValueError(
            "Standard deviation cannot be zero."
        )

    return float(s_pt)


# ==========================================
# 4. Z-SCORE CALCULATION
# ==========================================

def calculate_z_score(lab_result, assigned_value, s_pt):

    return (lab_result - assigned_value) / s_pt


def evaluate_z_score(z):

    absolute_z = abs(z)

    if absolute_z <= 2:
        return "Satisfactory"

    elif absolute_z < 3:
        return "Questionable"

    return "Unsatisfactory"


def calculate_all_z_scores(
    all_results,
    clean_results,
    assigned_value
):

    s_pt = calculate_s_pt(clean_results)

    results = []

    for lab_id, lab_result in all_results.items():

        z = calculate_z_score(
            lab_result,
            assigned_value,
            s_pt
        )

        results.append({
            "lab_id": lab_id,
            "lab_result": lab_result,
            "z_score": float(z),
            "performance": evaluate_z_score(z)
        })

    return s_pt, results


# ==========================================
# 5. EN NUMBER CALCULATION
# ==========================================

def calculate_en(
    lab_result,
    assigned_value,
    lab_uncertainty,
    assigned_uncertainty
):

    denominator = np.sqrt(
        lab_uncertainty ** 2
        + assigned_uncertainty ** 2
    )

    if denominator == 0:
        raise ValueError(
            "Combined uncertainty cannot be zero."
        )

    return (
        lab_result - assigned_value
    ) / denominator


def evaluate_en(en):

    if abs(en) <= 1:
        return "Satisfactory"

    return "Unsatisfactory"


def calculate_all_en(
    all_results,
    assigned_value,
    lab_uncertainties,
    assigned_uncertainty
):

    results = []

    for lab_id, lab_result in all_results.items():

        lab_uncertainty = lab_uncertainties.get(lab_id)

        if lab_uncertainty is None:

            results.append({
                "lab_id": lab_id,
                "lab_result": lab_result,
                "uncertainty": None,
                "en_value": None,
                "performance": "Uncertainty Not Provided"
            })

            continue

        en = calculate_en(
            lab_result,
            assigned_value,
            lab_uncertainty,
            assigned_uncertainty
        )

        results.append({
            "lab_id": lab_id,
            "lab_result": lab_result,
            "uncertainty": lab_uncertainty,
            "en_value": float(en),
            "performance": evaluate_en(en)
        })

    return results


# ==========================================
# 6. COMPLETE PT STATISTICAL ANALYSIS
# ==========================================

def perform_pt_analysis(
    results,
    lab_uncertainties,
    assigned_value,
    assigned_uncertainty
):

    if assigned_value is None:
        raise ValueError("Assigned value has not been entered.")

    if assigned_uncertainty is None:
        raise ValueError("Assigned uncertainty has not been entered.")

    assigned_value = float(assigned_value)
    assigned_uncertainty = float(assigned_uncertainty)

    if not np.isfinite(assigned_value):
        raise ValueError("Invalid assigned value.")

    if not np.isfinite(assigned_uncertainty) or assigned_uncertainty < 0:
        raise ValueError("Invalid assigned uncertainty.")

    if not results:
        raise ValueError("No submitted laboratory results found.")

    # 1. Grubbs test
    clean_results, outliers, history = repeated_grubbs_test(results)

    # 2. Standard deviation and z-scores
    s_pt, z_results = calculate_all_z_scores(
        results,
        clean_results,
        assigned_value
    )

    # 3. En numbers
    en_results = calculate_all_en(
        results,
        assigned_value,
        lab_uncertainties,
        assigned_uncertainty
    )

    return {
        "clean_results": clean_results,
        "outliers": outliers,
        "grubbs_history": history,
        "standard_deviation": s_pt,
        "z_results": z_results,
        "en_results": en_results,
        "assigned_value": assigned_value,
        "assigned_uncertainty": assigned_uncertainty,
        "number_of_submissions": len(results),
        "number_of_valid_results": len(clean_results),
        "number_of_outliers": len(outliers),
    }