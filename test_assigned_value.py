from assigned_value import validate_assigned_value

try:
    assigned_value = input("Enter the assigned value: ")

    assigned_value = validate_assigned_value(assigned_value)

    print("\nAssigned value successfully recorded:", assigned_value)

except ValueError as error:
    print("\nERROR:", error)