from z_score import calculate_s_pt, calculate_z_score, evaluate_z_score, calculate_all_z_scores

clean_results = [
    7.01, 7.03, 7.00, 7.02,
    7.01, 7.04, 7.02, 7.01, 7.00
]

reference_value = 7.015

s_pt, results = calculate_all_z_scores(
    clean_results, reference_value
)

print("Standard deviation (s_pt):", s_pt)

print("\n========== Z-SCORE PERFORMANCE EVALUATION ==========")

for i, result in enumerate(results, start=1):

    print(f"\nLaboratory {i}")
    print("pH Result:", result["lab_result"])
    print("Z-score:", round(result["z_score"], 4))
    print("Performance:", result["performance"])