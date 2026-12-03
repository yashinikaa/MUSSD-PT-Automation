from scipy.stats import t
import numpy as np

def grubbs_test(results):
    mean = np.mean(results)
    s = np.std(results, ddof=1)

    if s == 0:
        raise ValueError(
            "Grubbs test cannot be performed because "
            "the standard deviation is zero."
        )

    xmin = np.min(results)
    xmax = np.max(results)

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
        t_value**2 / (n - 2 + t_value**2)
    )

    return G_critical



def repeated_grubbs_test(results, alpha=0.05):

    valid_results = validate_results(results)
    outliers = {}
    grubbs_history = []

    while True:

        if len(valid_results) < 3:
            break

        values = list(valid_results.values())

        mean, s, xmin, xmax, G_min, G_max, G = grubbs_test(values)

        n = len(values)
        G_critical = calculate_critical_value(n, alpha)

        iteration = {
            "number_of_observations": n,
            "mean": mean,
            "standard_deviation": s,
            "calculated_G": G,
            "critical_G": G_critical,
            "potential_outlier": None,
            "outlier_value": None,
            "decision": ""
        }

        if G > G_critical:

            if len(valid_results) <= 3:

                iteration["decision"] = (
                    "Potential outlier detected, but cannot remove it."
                )

                grubbs_history.append(iteration)
                break

            if G_max >= G_min:
                outlier_lab = max(valid_results, key=valid_results.get)
            else:
                outlier_lab = min(valid_results, key=valid_results.get)

            outlier_value = valid_results.pop(outlier_lab)

            outliers[outlier_lab] = outlier_value

            iteration["potential_outlier"] = outlier_lab
            iteration["outlier_value"] = outlier_value
            iteration["decision"] = "Outlier detected and removed"

        else:

            iteration["decision"] = "No more outliers detected"

        grubbs_history.append(iteration)

        if G <= G_critical:
            break

    return valid_results, outliers, grubbs_history


def validate_results(results):

    if not isinstance(results, dict):
        raise ValueError("Results must be provided as a dictionary.")

    if len(results) == 0:
        raise ValueError("The dataset is empty.")

    validated_results = {}

    for lab_id, value in results.items():

        try:
            value = float(value)
        except (ValueError, TypeError):
            raise ValueError(f"Invalid result for {lab_id}.")

        if not np.isfinite(value):
            raise ValueError(f"Invalid result for {lab_id}.")

        validated_results[lab_id] = value

    if len(validated_results) < 3:
        raise ValueError("At least 3 observations are required.")

    return validated_results