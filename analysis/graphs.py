import os
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from django.conf import settings


def generate_pt_graph(analysis, evaluations):

    laboratories = [
        item.laboratory_name for item in evaluations
    ]

    values = [
        item.measured_value for item in evaluations
    ]

    uncertainties = [
        item.expanded_uncertainty or 0
        for item in evaluations
    ]

    outliers = [
        item.is_outlier for item in evaluations
    ]

    graph_directory = os.path.join(
        settings.MEDIA_ROOT,
        "graphs"
    )

    os.makedirs(graph_directory, exist_ok=True)

    file_name = f"pt_analysis_{analysis.id}.png"
    file_path = os.path.join(graph_directory, file_name)

    fig, ax = plt.subplots(figsize=(11, 7))

    # Laboratory results with vertical uncertainty error bars
    for i, value in enumerate(values):

        ax.errorbar(
            laboratories[i],
            value,
            yerr=uncertainties[i],
            fmt="x" if outliers[i] else "o",
            capsize=3,
            capthick=1,
            elinewidth=1,
            markersize=7,
            label=(
                "Outlier" if outliers[i]
                else "Valid Laboratory Result" if i == 0
                else ""
            )
        )

    assigned_value = analysis.assigned_value
    assigned_uncertainty = analysis.assigned_uncertainty

    # Assigned value
    ax.axhline(
        assigned_value,
        linestyle="--",
        linewidth=1.5,
        label="Assigned Value"
    )

    # Assigned uncertainty limits
    ax.axhline(
        assigned_value + assigned_uncertainty,
        linestyle=":",
        linewidth=1,
        label="Upper Assigned Uncertainty"
    )

    ax.axhline(
        assigned_value - assigned_uncertainty,
        linestyle=":",
        linewidth=1,
        label="Lower Assigned Uncertainty"
    )

    ax.set_xlabel("Participating Laboratories")
    ax.set_ylabel("Measured pH Value")

    ax.set_title(
        "pH Proficiency Testing - Laboratory Results "
        "with Measurement Uncertainty"
    )

    ax.grid(axis="y", alpha=0.3)
    ax.legend()
    fig.tight_layout()

    fig.savefig(file_path, dpi=300, bbox_inches="tight")
    plt.close(fig)

    return settings.MEDIA_URL + "graphs/" + file_name