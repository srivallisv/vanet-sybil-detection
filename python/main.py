"""
================================================================================
MAIN PIPELINE - VANET Sybil Attack Detection using VDF and Spatial Scoring
================================================================================
File: main.py
Description:
    Entry point that runs the complete detection pipeline:
    1. Data generation (vehicle mobility + VDF challenges)
    2. VDF computation and verification
    3. Suspicion score calculation (VDF + Spatial)
    4. Threshold computation and vehicle classification
    5. Performance metric evaluation (using ground truth)
    6. Graph generation (10 graphs)
    7. Results and reproducibility logging

Usage:
    python main.py

Output:
    - data/vehicle_data.csv         - Vehicle mobility data
    - data/vdf_data.csv             - VDF challenge/response data
    - outputs/results.csv           - Per-density metrics
    - outputs/sybil_assignment_log.json - Reproducibility log
    - outputs/graphs/*.png          - 10 performance graphs
================================================================================
"""

import os
import sys
import json
import time
import math
import pandas as pd
import numpy as np

# -------------------------------------------------------------------------
# IMPORT PIPELINE MODULES
# -------------------------------------------------------------------------

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data_generator import (
    generate_vehicle_data, save_vehicle_data_csv, save_vdf_data_csv,
    get_sybil_distribution, EXPECTED_VDF_TIME, VDF_DELAY_PARAMETER, VDF_MODULUS,
    CHALLENGE_INTERVAL, SIMULATION_TIME, FOG_ID
)
from vdf_engine import (
    compute_challenge_hash, compute_vdf_response, compute_expected_time,
    simulate_actual_time, verify_vdf_response,
    DEFAULT_DELAY_PARAMETER, DEFAULT_MODULUS
)
from suspicion_score import (
    compute_vdf_score, compute_spatial_score, compute_suspicion_score,
    compute_threshold, classify_vehicles
)
from metrics import compute_all_metrics, compute_detection_metrics
from graphs import generate_all_graphs


# -------------------------------------------------------------------------
# CONSTANTS
# -------------------------------------------------------------------------

VEHICLE_DENSITIES = [50, 100, 150, 200, 250, 300, 350]

NUM_ROUNDS = SIMULATION_TIME // CHALLENGE_INTERVAL

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_ROOT, 'data')
OUTPUT_DIR = os.path.join(PROJECT_ROOT, 'outputs')
GRAPHS_DIR = os.path.join(OUTPUT_DIR, 'graphs')


# -------------------------------------------------------------------------
# PIPELINE STEP FUNCTIONS
# -------------------------------------------------------------------------

def process_single_density(num_vehicles):
    """
    Run the complete detection pipeline for a single vehicle density.
    """
    print(f"\n{'='*70}")
    print(f"  PROCESSING DENSITY: {num_vehicles} vehicles")
    print(f"{'='*70}")

    # == STEP 1: DATA GENERATION ==
    print(f"\n  [Step 1] Generating simulation data...")
    vehicle_records, vdf_records, labels, sybil_ids, seed = generate_vehicle_data(num_vehicles)

    sybil_count = num_vehicles // 10
    genuine_count = num_vehicles - sybil_count

    print(f"  [Step 1] Done. {len(vehicle_records)} vehicle records, "
          f"{len(vdf_records)} VDF records")

    # == STEP 2: VDF SCORE COMPUTATION ==
    print(f"  [Step 2] Computing VDF scores...")

    vdf_scores = {}
    vehicle_ids = [f"V{i+1}" for i in range(num_vehicles)]
    expected_time = compute_expected_time(VDF_DELAY_PARAMETER)

    for vid in vehicle_ids:
        vid_vdf_records = [r for r in vdf_records if r['Vehicle_ID'] == vid]

        if not vid_vdf_records:
            vdf_scores[vid] = 0.0
            continue

        round_scores = []
        for record in vid_vdf_records:
            t_actual = record['Response_Time']
            score = compute_vdf_score(t_actual, expected_time)
            round_scores.append(score)

        vdf_scores[vid] = sum(round_scores) / len(round_scores)

    print(f"  [Step 2] Done. VDF scores for {len(vdf_scores)} vehicles")

    # == STEP 3: SPATIAL SCORE COMPUTATION ==
    print(f"  [Step 3] Computing spatial scores...")

    spatial_scores = {}

    for vid in vehicle_ids:
        vid_records = sorted(
            [r for r in vehicle_records if r['Vehicle_ID'] == vid],
            key=lambda r: r['Timestamp']
        )

        if len(vid_records) < 2:
            spatial_scores[vid] = 0.0
            continue

        pair_scores = []
        for i in range(1, len(vid_records)):
            pos1 = (vid_records[i-1]['Position_X'], vid_records[i-1]['Position_Y'])
            pos2 = (vid_records[i]['Position_X'], vid_records[i]['Position_Y'])
            speed = vid_records[i]['Speed']
            delta_t = vid_records[i]['Timestamp'] - vid_records[i-1]['Timestamp']

            if delta_t > 0 and speed > 0:
                score = compute_spatial_score(pos1, pos2, speed, delta_t)
                pair_scores.append(score)

        if pair_scores:
            spatial_scores[vid] = sum(pair_scores) / len(pair_scores)
        else:
            spatial_scores[vid] = 0.0

    print(f"  [Step 3] Done. Spatial scores for {len(spatial_scores)} vehicles")

    # == STEP 4: SUSPICION SCORE + THRESHOLD + CLASSIFICATION ==
    print(f"  [Step 4] Computing suspicion scores and classifying...")

    suspicion_scores = {}
    for vid in vehicle_ids:
        vdf_s = vdf_scores.get(vid, 0.0)
        spatial_s = spatial_scores.get(vid, 0.0)
        suspicion_scores[vid] = compute_suspicion_score(vdf_s, spatial_s)

    all_scores = list(suspicion_scores.values())
    threshold = compute_threshold(all_scores)

    predictions = classify_vehicles(suspicion_scores, threshold)

    predicted_sybil = sum(1 for v in predictions.values() if v == 'Sybil')
    predicted_genuine = sum(1 for v in predictions.values() if v == 'Genuine')

    print(f"  [Step 4] Threshold: {threshold:.6f}")
    print(f"  [Step 4] Predicted: {predicted_sybil} Sybil, {predicted_genuine} Genuine")

    # == STEP 5: PERFORMANCE EVALUATION (metrics.py uses ground truth) ==
    print(f"  [Step 5] Evaluating detection performance...")

    vehicle_data_for_metrics = [
        {'Vehicle_ID': vid, 'Timestamp': 0} for vid in vehicle_ids
    ]

    all_metrics = compute_all_metrics(
        ground_truth=labels,
        predictions=predictions,
        vehicle_data=vehicle_data_for_metrics,
        num_vehicles=num_vehicles,
        num_rounds=NUM_ROUNDS,
        simulation_time=SIMULATION_TIME,
        suspicion_scores_dict=suspicion_scores
    )

    print(f"  [Step 5] Accuracy:  {all_metrics['accuracy']:.4f}")
    print(f"  [Step 5] Precision: {all_metrics['precision']:.4f}")
    print(f"  [Step 5] Recall:    {all_metrics['recall']:.4f}")
    print(f"  [Step 5] F1-Score:  {all_metrics['f1_score']:.4f}")
    print(f"  [Step 5] TP={all_metrics['TP']}, TN={all_metrics['TN']}, "
          f"FP={all_metrics['FP']}, FN={all_metrics['FN']}")

    # == COMPILE RESULTS ==
    result = {
        'vehicle_density': num_vehicles,
        'random_seed': seed,
        'sybil_vehicle_ids': sybil_ids,
        'total_genuine': genuine_count,
        'total_sybil': sybil_count,
        'threshold': threshold,
        'accuracy': all_metrics['accuracy'],
        'precision': all_metrics['precision'],
        'recall': all_metrics['recall'],
        'f1_score': all_metrics['f1_score'],
        'TP': all_metrics['TP'],
        'TN': all_metrics['TN'],
        'FP': all_metrics['FP'],
        'FN': all_metrics['FN'],
        'detection_delay': all_metrics['detection_delay'],
        'pdr': all_metrics['pdr'],
        'throughput': all_metrics['throughput'],
        'communication_overhead': all_metrics['communication_overhead'],
        'avg_suspicion_score': all_metrics['avg_suspicion_score'],
        'num_detected_sybil': all_metrics['num_detected_sybil']
    }

    return result, vehicle_records, vdf_records, labels


# -------------------------------------------------------------------------
# OUTPUT SAVING FUNCTIONS
# -------------------------------------------------------------------------

def save_results_csv(all_results, filepath):
    """Save per-density results to results.csv."""
    rows = []
    for result in all_results:
        sybil_ids_str = ';'.join(result['sybil_vehicle_ids'])
        rows.append({
            'Vehicle_Density': result['vehicle_density'],
            'Random_Seed': result['random_seed'],
            'Sybil_Vehicle_IDs': sybil_ids_str,
            'Detection_Accuracy': result['accuracy'],
            'Precision': result['precision'],
            'Recall': result['recall'],
            'F1_Score': result['f1_score'],
            'Detection_Delay': result['detection_delay'],
            'PDR': result['pdr'],
            'Throughput': result['throughput'],
            'Communication_Overhead': result['communication_overhead'],
            'Avg_Suspicion_Score': result['avg_suspicion_score'],
            'Num_Detected_Sybil': result['num_detected_sybil']
        })

    df = pd.DataFrame(rows)
    df.to_csv(filepath, index=False)
    print(f"\n  [Output] Results saved to: {filepath}")


def save_sybil_assignment_log(all_results, filepath):
    """Save Sybil assignment log for reproducibility."""
    log = {
        'runs': [
            {
                'vehicle_density': r['vehicle_density'],
                'total_genuine': r['total_genuine'],
                'total_sybil': r['total_sybil'],
                'random_seed': r['random_seed'],
                'sybil_vehicle_ids': r['sybil_vehicle_ids']
            }
            for r in all_results
        ]
    }

    with open(filepath, 'w') as f:
        json.dump(log, f, indent=2)

    print(f"  [Output] Sybil assignment log saved to: {filepath}")


# -------------------------------------------------------------------------
# MAIN PIPELINE EXECUTION
# -------------------------------------------------------------------------

def main():
    """
    Main entry point - runs the complete VANET Sybil Attack Detection pipeline.
    """
    start_time = time.time()

    print("=" * 70)
    print("  VANET SYBIL ATTACK DETECTION USING VDF AND SPATIAL SCORING")
    print("  Complete Pipeline Execution")
    print("=" * 70)
    print(f"  Vehicle Densities: {VEHICLE_DENSITIES}")
    print(f"  VDF Parameters: t={VDF_DELAY_PARAMETER}, N={VDF_MODULUS}")
    print(f"  Simulation Time: {SIMULATION_TIME}s")
    print(f"  Challenge Interval: {CHALLENGE_INTERVAL}s")
    print(f"  Challenge Rounds: {NUM_ROUNDS}")
    print(f"  Sybil Ratio: 10%")
    print(f"  Threshold Method: Average Suspicion Score")
    print("=" * 70)

    # -- Step 0: Create output directories --
    print("\n  [Setup] Creating output directories...")
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(GRAPHS_DIR, exist_ok=True)
    print(f"  [Setup] Data directory: {DATA_DIR}")
    print(f"  [Setup] Output directory: {OUTPUT_DIR}")
    print(f"  [Setup] Graphs directory: {GRAPHS_DIR}")

    # -- Run pipeline for each density --
    all_results = []
    all_vehicle_records = []
    all_vdf_records = []

    for density in VEHICLE_DENSITIES:
        result, vehicle_records, vdf_records, labels = process_single_density(density)
        all_results.append(result)

        for record in vehicle_records:
            record['Vehicle_Status'] = labels.get(record['Vehicle_ID'], 'Unknown')

        all_vehicle_records.extend(vehicle_records)
        all_vdf_records.extend(vdf_records)

    # -- Save CSV outputs --
    print("\n" + "=" * 70)
    print("  SAVING OUTPUT FILES")
    print("=" * 70)

    results_csv_path = os.path.join(OUTPUT_DIR, 'results.csv')
    save_results_csv(all_results, results_csv_path)

    sybil_log_path = os.path.join(OUTPUT_DIR, 'sybil_assignment_log.json')
    save_sybil_assignment_log(all_results, sybil_log_path)

    vehicle_csv_path = os.path.join(DATA_DIR, 'vehicle_data.csv')
    save_vehicle_data_csv(all_vehicle_records, vehicle_csv_path)

    vdf_csv_path = os.path.join(DATA_DIR, 'vdf_data.csv')
    save_vdf_data_csv(all_vdf_records, vdf_csv_path)

    # -- Generate all 10 graphs --
    generate_all_graphs(all_results, GRAPHS_DIR)

    # -- Print final summary --
    elapsed_time = time.time() - start_time

    print("\n" + "=" * 70)
    print("  PIPELINE EXECUTION COMPLETE")
    print("=" * 70)
    print(f"\n  Execution Time: {elapsed_time:.2f} seconds")
    print(f"\n  Results Summary:")
    print(f"  {'Density':<10} {'Accuracy':<10} {'Precision':<10} {'Recall':<10} "
          f"{'F1':<10} {'Sybil Det.':<12} {'Threshold':<10}")
    print(f"  {'-' * 72}")

    for r in all_results:
        print(f"  {r['vehicle_density']:<10} {r['accuracy']:<10.4f} {r['precision']:<10.4f} "
              f"{r['recall']:<10.4f} {r['f1_score']:<10.4f} "
              f"{r['num_detected_sybil']:<12} {r['threshold']:<10.6f}")

    print(f"\n  Output Files:")
    print(f"    - {results_csv_path}")
    print(f"    - {sybil_log_path}")
    print(f"    - {vehicle_csv_path}")
    print(f"    - {vdf_csv_path}")
    print(f"    - {GRAPHS_DIR}/ (10 PNG graphs)")

    print(f"\n  Reproducibility:")
    for r in all_results:
        ids_preview = r['sybil_vehicle_ids'][:3]
        suffix = '...' if len(r['sybil_vehicle_ids']) > 3 else ''
        print(f"    Density {r['vehicle_density']}: seed={r['random_seed']}, "
              f"sybil_ids={ids_preview}{suffix}")

    print(f"\n{'=' * 70}")
    print(f"  PIPELINE COMPLETED SUCCESSFULLY")
    print(f"{'=' * 70}")

    return all_results


# -------------------------------------------------------------------------
# ENTRY POINT
# -------------------------------------------------------------------------

if __name__ == "__main__":
    results = main()
