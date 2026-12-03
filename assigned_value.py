import numpy as np


def validate_assigned_value(value):

    try:
        value = float(value)

    except (ValueError, TypeError):
        raise ValueError("Assigned value must be numeric.")

    if not np.isfinite(value):
        raise ValueError("Please enter a valid assigned value.")

    return value