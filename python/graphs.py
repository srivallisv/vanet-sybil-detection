"""
================================================================================
GRAPHS - Performance Visualization (10 Graphs)
================================================================================
File: graphs.py
Description:
    Generates 10 performance graphs for the VANET Sybil Detection system.
    Each graph shows a metric plotted against vehicle density (50-350).

    Graphs generated:
    1.  detection_accuracy.png   - Detection Accuracy vs Vehicle Density
    2.  precision.png            - Precision vs Vehicle Density
    3.  recall.png               - Recall vs Vehicle Density
    4.  f1_score.png             - F1-Score vs Vehicle Density
    5.  detection_delay.png      - Detection Delay vs Vehicle Density
    6.  pdr.png                  - Packet Delivery Ratio vs Vehicle Density
    7.  throughput.png           - Throughput vs Vehicle Density
    8.  communication_overhead.png - Communication Overhead vs Vehicle Density
    9.  avg_suspicion_score.png  - Average Suspicion Score vs Vehicle Density
    10. num_detected_sybil.png   - Number of Detected Sybil Nodes vs Vehicle Density

Usage:
    Imported by main.py — not meant to be run standalone.

Exports:
    generate_all_graphs()       - Generate all 10 graphs
================================================================================
"""

import os
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend for saving figures
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np

# -------------------------------------------------------------------------
# STYLE CONFIGURATION
# -------------------------------------------------------------------------

# Professional color scheme
COLORS = {
    'primary': '#2196F3',       # Blue
    'secondary': '#4CAF50',     # Green
    'accent': '#FF9800',        # Orange
    'danger': '#F44336',        # Red
    'purple': '#9C27B0',        # Purple
    'teal': '#009688',          # Teal
    'indigo': '#3F51B5',        # Indigo
    'pink': '#E91E63',          # Pink
    'amber': '#FFC107',         # Amber
    'cyan': '#00BCD4',          # Cyan
}

# Plot style settings
FIGURE_SIZE = (10, 7)
DPI = 150
LINE_WIDTH = 2.5
MARKER_SIZE = 8
FONT_SIZE_TITLE = 16
FONT_SIZE_LABEL = 13
FONT_SIZE_TICK = 11
FONT_SIZE_LEGEND = 11
GRID_ALPHA = 0.3
GRID_STYLE = '--'


def setup_plot_style():
    """Configure matplotlib plot style for professional output."""
    plt.style.use('seaborn-v0_8-whitegrid')
    plt.rcParams.update({
        'font.family': 'sans-serif',
        'font.sans-serif': ['Arial', 'DejaVu Sans', 'Helvetica'],
        'axes.titlesize': FONT_SIZE_TITLE,
        'axes.labelsize': FONT_SIZE_LABEL,
        'xtick.labelsize': FONT_SIZE_TICK,
        'ytick.labelsize': FONT_SIZE_TICK,
        'legend.fontsize': FONT_SIZE_LEGEND,
        'figure.figsize': FIGURE_SIZE,
        'figure.dpi': DPI,
        'axes.grid': True,
        'grid.alpha': GRID_ALPHA,
        'grid.linestyle': GRID_STYLE,
    })


# -------------------------------------------------------------------------
# HELPER FUNCTIONS
# -------------------------------------------------------------------------

def extract_metric(results, metric_key):
    """Extract densities and metric values from results list."""
    densities = [r['vehicle_density'] for r in results]
    values = [r[metric_key] for r in results]
    return densities, values


def create_single_graph(densities, values, title, ylabel, filename,
                        output_dir, color=COLORS['primary'],
                        y_range=None, y_format=None, marker='o'):
    """
    Create and save a single performance graph.

    Args:
        densities: List of vehicle density values (x-axis)
        values: List of metric values (y-axis)
        title: Graph title
        ylabel: Y-axis label
        filename: Output filename (without path)
        output_dir: Directory to save the graph
        color: Line/marker color
        y_range: Optional tuple (ymin, ymax) for y-axis limits
        y_format: Optional format for y-axis ('percent', 'integer', 'scientific')
        marker: Marker style
    """
    fig, ax = plt.subplots(figsize=FIGURE_SIZE)

    # Plot line with markers
    ax.plot(densities, values,
            color=color,
            linewidth=LINE_WIDTH,
            marker=marker,
            markersize=MARKER_SIZE,
            markerfacecolor='white',
            markeredgecolor=color,
            markeredgewidth=2,
            zorder=5)

    # Fill area under the curve
    ax.fill_between(densities, values,
                     alpha=0.1,
                     color=color)

    # Add value annotations on each point
    for x, y in zip(densities, values):
        if y_format == 'percent':
            label = f'{y:.1%}'
        elif y_format == 'integer':
            label = f'{int(y)}'
        elif y_format == 'scientific':
            label = f'{y:.2e}'
        else:
            label = f'{y:.4f}'

        ax.annotate(label,
                    (x, y),
                    textcoords="offset points",
                    xytext=(0, 12),
                    ha='center',
                    fontsize=9,
                    color=color,
                    fontweight='bold')

    # Labels and title
    ax.set_title(title, fontweight='bold', pad=20)
    ax.set_xlabel('Vehicle Density', fontweight='bold')
    ax.set_ylabel(ylabel, fontweight='bold')

    # X-axis ticks
    ax.set_xticks(densities)
    ax.set_xticklabels([str(d) for d in densities])

    # Y-axis formatting
    if y_range:
        ax.set_ylim(y_range)

    if y_format == 'percent':
        ax.yaxis.set_major_formatter(ticker.PercentFormatter(1.0))

    # Grid
    ax.grid(True, alpha=GRID_ALPHA, linestyle=GRID_STYLE)

    # Tight layout
    plt.tight_layout()

    # Save
    filepath = os.path.join(output_dir, filename)
    fig.savefig(filepath, dpi=DPI, bbox_inches='tight',
                facecolor='white', edgecolor='none')
    plt.close(fig)

    print(f"  [Graph] Saved: {filename}")


# -------------------------------------------------------------------------
# INDIVIDUAL GRAPH FUNCTIONS
# -------------------------------------------------------------------------

def graph_detection_accuracy(results, output_dir):
    """Graph 1: Detection Accuracy vs Vehicle Density"""
    densities, values = extract_metric(results, 'accuracy')
    create_single_graph(
        densities, values,
        title='Detection Accuracy vs Vehicle Density',
        ylabel='Detection Accuracy',
        filename='detection_accuracy.png',
        output_dir=output_dir,
        color=COLORS['primary'],
        y_range=(0.0, 1.05),
        y_format='percent'
    )


def graph_precision(results, output_dir):
    """Graph 2: Precision vs Vehicle Density"""
    densities, values = extract_metric(results, 'precision')
    create_single_graph(
        densities, values,
        title='Precision vs Vehicle Density',
        ylabel='Precision',
        filename='precision.png',
        output_dir=output_dir,
        color=COLORS['secondary'],
        y_range=(0.0, 1.05),
        y_format='percent'
    )


def graph_recall(results, output_dir):
    """Graph 3: Recall vs Vehicle Density"""
    densities, values = extract_metric(results, 'recall')
    create_single_graph(
        densities, values,
        title='Recall vs Vehicle Density',
        ylabel='Recall',
        filename='recall.png',
        output_dir=output_dir,
        color=COLORS['accent'],
        y_range=(0.0, 1.05),
        y_format='percent'
    )


def graph_f1_score(results, output_dir):
    """Graph 4: F1-Score vs Vehicle Density"""
    densities, values = extract_metric(results, 'f1_score')
    create_single_graph(
        densities, values,
        title='F1-Score vs Vehicle Density',
        ylabel='F1-Score',
        filename='f1_score.png',
        output_dir=output_dir,
        color=COLORS['danger'],
        y_range=(0.0, 1.05),
        y_format='percent'
    )


def graph_detection_delay(results, output_dir):
    """Graph 5: Detection Delay vs Vehicle Density"""
    densities, values = extract_metric(results, 'detection_delay')
    create_single_graph(
        densities, values,
        title='Detection Delay vs Vehicle Density',
        ylabel='Detection Delay (seconds)',
        filename='detection_delay.png',
        output_dir=output_dir,
        color=COLORS['purple'],
        marker='s'
    )


def graph_pdr(results, output_dir):
    """Graph 6: Packet Delivery Ratio vs Vehicle Density"""
    densities, values = extract_metric(results, 'pdr')
    create_single_graph(
        densities, values,
        title='Packet Delivery Ratio (PDR) vs Vehicle Density',
        ylabel='PDR',
        filename='pdr.png',
        output_dir=output_dir,
        color=COLORS['teal'],
        y_range=(0.8, 1.02),
        y_format='percent'
    )


def graph_throughput(results, output_dir):
    """Graph 7: Throughput vs Vehicle Density"""
    densities, values = extract_metric(results, 'throughput')
    create_single_graph(
        densities, values,
        title='Throughput vs Vehicle Density',
        ylabel='Throughput (bytes/sec)',
        filename='throughput.png',
        output_dir=output_dir,
        color=COLORS['indigo'],
        marker='D'
    )


def graph_communication_overhead(results, output_dir):
    """Graph 8: Communication Overhead vs Vehicle Density"""
    densities, values = extract_metric(results, 'communication_overhead')
    create_single_graph(
        densities, values,
        title='Communication Overhead vs Vehicle Density',
        ylabel='Communication Overhead (bytes)',
        filename='communication_overhead.png',
        output_dir=output_dir,
        color=COLORS['pink'],
        marker='^'
    )


def graph_avg_suspicion_score(results, output_dir):
    """Graph 9: Average Suspicion Score vs Vehicle Density"""
    densities, values = extract_metric(results, 'avg_suspicion_score')
    create_single_graph(
        densities, values,
        title='Average Suspicion Score vs Vehicle Density',
        ylabel='Average Suspicion Score',
        filename='avg_suspicion_score.png',
        output_dir=output_dir,
        color=COLORS['amber'],
        y_range=(0.0, 1.0),
        marker='p'
    )


def graph_num_detected_sybil(results, output_dir):
    """Graph 10: Number of Detected Sybil Nodes vs Vehicle Density"""
    densities, values = extract_metric(results, 'num_detected_sybil')
    create_single_graph(
        densities, values,
        title='Number of Detected Sybil Nodes vs Vehicle Density',
        ylabel='Number of Detected Sybil Nodes',
        filename='num_detected_sybil.png',
        output_dir=output_dir,
        color=COLORS['cyan'],
        y_format='integer',
        marker='h'
    )


# -------------------------------------------------------------------------
# MAIN GRAPH GENERATION FUNCTION
# -------------------------------------------------------------------------

def generate_all_graphs(results, output_dir):
    """
    Generate all 10 performance graphs.

    Args:
        results: List of result dicts (one per vehicle density)
                 Each dict must contain keys:
                 accuracy, precision, recall, f1_score,
                 detection_delay, pdr, throughput,
                 communication_overhead, avg_suspicion_score,
                 num_detected_sybil, vehicle_density
        output_dir: Directory to save graph PNG files
    """
    os.makedirs(output_dir, exist_ok=True)
    setup_plot_style()

    print(f"\n{'='*70}")
    print(f"  GENERATING PERFORMANCE GRAPHS")
    print(f"{'='*70}")
    print(f"  Output directory: {output_dir}")
    print(f"  Densities: {[r['vehicle_density'] for r in results]}")
    print(f"  Generating 10 graphs...\n")

    # Generate all 10 graphs
    graph_detection_accuracy(results, output_dir)
    graph_precision(results, output_dir)
    graph_recall(results, output_dir)
    graph_f1_score(results, output_dir)
    graph_detection_delay(results, output_dir)
    graph_pdr(results, output_dir)
    graph_throughput(results, output_dir)
    graph_communication_overhead(results, output_dir)
    graph_avg_suspicion_score(results, output_dir)
    graph_num_detected_sybil(results, output_dir)

    print(f"\n  [Graph] All 10 graphs generated successfully!")
    print(f"  [Graph] Output directory: {output_dir}")
