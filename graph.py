import os

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
from django.conf import settings


def draw_ph_graph(results, outliers, lab_uncertainties,
                  assigned_value, assigned_uncertainty):

    plt.figure(figsize=(10, 5))

    # Laboratory positions
    all_lab_ids = [f"Lab {i:02d}" for i in range(1, 15)]

    lab_positions = {
        lab_id: i for i, lab_id in enumerate(all_lab_ids)
    }

    # Plot valid laboratory results
    for lab_id, ph_value in results.items():

        x_position = lab_positions[lab_id]
        uncertainty = lab_uncertainties.get(lab_id)

        if uncertainty is not None:

            plt.errorbar(
                x_position,
                ph_value,
                yerr=uncertainty,
                fmt='x',
                color='blue',
                markersize=8,
                capsize=4,
                elinewidth=0.8,
                zorder=3
            )

        else:

            plt.scatter(
                x_position,
                ph_value,
                marker='x',
                color='blue',
                s=80,
                zorder=3
            )


    # Plot outliers separately
    for lab_id, ph_value in outliers.items():

        x_position = lab_positions[lab_id]
        uncertainty = lab_uncertainties.get(lab_id)

        if uncertainty is not None:

            plt.errorbar(
                x_position,
                ph_value,
                yerr=uncertainty,
                fmt='x',
                color='gray',
                alpha=0.6,
                markersize=8,
                capsize=4,
                elinewidth=0.8,
                zorder=2
            )

        else:

            plt.scatter(
                x_position,
                ph_value,
                marker='x',
                color='gray',
                alpha=0.6,
                s=80,
                zorder=2
            )


    # Calculate expanded uncertainty limits
    upper_limit = assigned_value + assigned_uncertainty
    lower_limit = assigned_value - assigned_uncertainty


    # Assigned value
    plt.axhline(
        y=assigned_value,
        color='red',
        linestyle='-',
        linewidth=1,
        label='Assigned Value'
    )

    # Upper uncertainty limit
    plt.axhline(
        y=upper_limit,
        color='red',
        linestyle='--',
        linewidth=0.8,
        label='Upper Expanded Uncertainty Limit'
    )

    # Lower uncertainty limit
    plt.axhline(
        y=lower_limit,
        color='red',
        linestyle='--',
        linewidth=0.8,
        label='Lower Expanded Uncertainty Limit'
    )


    # Graph labels and formatting
    plt.xticks(
        range(len(all_lab_ids)),
        all_lab_ids,
        rotation=45
    )

    plt.xlabel("Laboratory ID")
    plt.ylabel("pH Value")

    plt.title(
        "pH Proficiency Testing – Laboratory Measurement Results"
    )

    plt.grid(True, alpha=0.3)

    plt.legend(fontsize=8)

    plt.tight_layout()

    # Save graph inside Django media folder


    graph_folder = os.path.join(settings.MEDIA_ROOT, "graphs")

    os.makedirs(graph_folder, exist_ok=True)

    graph_path = os.path.join(
        graph_folder,
        "ph_proficiency_test_graph.png"
    )

    plt.savefig(
        graph_path,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()

    return graph_path