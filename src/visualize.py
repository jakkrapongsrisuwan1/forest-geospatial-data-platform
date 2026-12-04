"""
Visualization module: generates a 3-panel PNG summary map (NDVI, AGB, Carbon Stock).
"""
from pathlib import Path
from typing import Dict, Any
import matplotlib.pyplot as plt


def plot_results(arrays: Dict[str, Any], summary: Dict[str, Any], output_dir: Path) -> Path:
    """Save a 3-panel map showing NDVI, AGB (t/ha), and Carbon Stock (tC/ha)."""
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8))

    im0 = axes[0].imshow(arrays["ndvi"], cmap="RdYlGn", vmin=0, vmax=1)
    axes[0].set_title("NDVI (Vegetation Index)")
    plt.colorbar(im0, ax=axes[0], fraction=0.046, pad=0.04)

    im1 = axes[1].imshow(arrays["agb"], cmap="YlGn", vmin=0)
    axes[1].set_title("AGB (tonnes/ha) [Demo Model]")
    plt.colorbar(im1, ax=axes[1], fraction=0.046, pad=0.04)

    im2 = axes[2].imshow(arrays["carbon"], cmap="Greens", vmin=0)
    axes[2].set_title("Carbon Stock (tC/ha)")
    plt.colorbar(im2, ax=axes[2], fraction=0.046, pad=0.04)

    for ax in axes:
        ax.set_xticks([])
        ax.set_yticks([])

    fig.suptitle(
        f"Forest Carbon Monitoring | Area: {summary['total_area_ha']} ha | "
        f"Total Carbon: {summary['total_carbon_tC']:,.2f} tC ({summary['total_co2e_tCO2e']:,.2f} tCO2e)",
        fontsize=11,
        fontweight="bold",
    )
    plt.tight_layout()
    out_png = output_dir / "forest_carbon_map.png"
    plt.savefig(out_png, dpi=150)
    plt.close(fig)
    return out_png
