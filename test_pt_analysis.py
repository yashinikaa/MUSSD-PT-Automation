from grubbs_test import repeated_grubbs_test
from assigned_value import validate_assigned_value

results = [
    7.01, 7.03, 7.00, 7.02, 7.01,
    7.04, 7.02, 7.01, 7.00, 7.20
]

try:
    assigned_value = input("Enter the assigned value: ")

    assigned_value = validate_assigned_value(assigned_value)

    print("\nAssigned value successfully recorded:", assigned_value)

except ValueError as error:
    print("\nERROR:", error)