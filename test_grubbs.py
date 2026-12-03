from grubbs_test import repeated_grubbs_test

results = [
    6.343,6.75,6.775,6.78,6.813,6.823,6.836,6.853,6.855,6.86,6.863,6.883,6.888,6.996
]

try:
    clean_results, outliers = repeated_grubbs_test(results)

    print("\n========== FINAL RESULTS ==========")
    print("Original results:", results)
    print("Valid results:", clean_results)
    print("Detected outliers:", outliers)
    print("Number of valid results:", len(clean_results))

except ValueError as error:
    print("\nERROR:", error)