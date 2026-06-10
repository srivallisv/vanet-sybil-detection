"""
================================================================================
METRICS - Performance Evaluation for Sybil Detection
================================================================================
File: metrics.py
Description:
    Computes performance metrics for the Sybil detection system by comparing
    predictions against ground truth labels.

    Metrics computed:
    - Detection Accuracy:       (TP+TN) / (TP+TN+FP+FN)
    - Precision:                TP / (TP+FP)
    - Recall:                   TP / (TP+FN)
    - F1-Score:                 2 × P × R / (P + R)
    - Detection Delay:          Average time to classify vehicles
    - Packet Delivery Ratio:    Simulated network reliability
    - Throughput:               Simulated data throughput (bytes/sec)
    - Communication Overhead:   Total communication cost (bytes)
    - Average Suspicion Score:  Mean of all suspicion scores
    - Number Detected Sybil:    Count of vehicles classified as Sybil

    Ground truth labels are NEVER used in the detection logic itself —
    they are only used here for evaluation purposes.

Usage:
    Imported by main.py — not meant to be run standalone.

Exports:
    compute_all_metrics()       - Compute all metrics at once
    compute_detection_metrics() - Compute TP, TN, FP, FN and derived metrics
================================================================================
"""

import math


# -------------------------------------------------------------------------
# CONFUSION MATRIX COMPUTATION
# -------------------------------------------------------------------------

def compute_confusion_matrix(ground_truth, predictions):
    """
    Compute the confusion matrix (TP, TN, FP, FN).

    Definitions:
    - TP (True Positive):  Actually Sybil, predicted Sybil
    - TN (True Negative):  Actually Genuine, predicted Genuine
    - FP (False Positive): Actually Genuine, predicted Sybil
    - FN (False Negative): Actually Sybil, predicted Genuine

    Args:
        ground_truth: Dict mapping Vehicle_ID -> 'Genuine' or 'Sybil'
        predictions:  Dict mapping Vehicle_ID -> 'Genuine' or 'Sybil'

    Returns:
        Dict with TP, TN, FP, FN counts
    """
    TP = 0  # True Positive: Sybil correctly detected
    TN = 0  # True Negative: Genuine correctly classified
    FP = 0  # False Positive: Genuine misclassified as Sybil
    FN = 0  # False Negative: Sybil missed (classified as Genuine)

    for vid in ground_truth:
        actual = ground_truth[vid]
        predicted = predictions.get(vid, 'Genuine')

        if actual == 'Sybil' and predicted == 'Sybil':
            TP += 1
        elif actual == 'Genuine' and predicted == 'Genuine':
            TN += 1
        elif actual == 'Genuine' and predicted == 'Sybil':
            FP += 1
        elif actual == 'Sybil' and predicted == 'Genuine':
            FN += 1

    return {'TP': TP, 'TN': TN, 'FP': FP, 'FN': FN}


# -------------------------------------------------------------------------
# DETECTION METRICS
# -------------------------------------------------------------------------

def compute_detection_metrics(ground_truth, predictions):
    """
    Compute detection performance metrics from ground truth and predictions.

    Metrics:
    - Accuracy:  (TP+TN) / (TP+TN+FP+FN) — overall correctness
    - Precision: TP / (TP+FP) — among detected Sybil, how many are real
    - Recall:    TP / (TP+FN) — among real Sybil, how many were detected
    - F1-Score:  2×P×R / (P+R) — harmonic mean of precision and recall

    Args:
        ground_truth: Dict mapping Vehicle_ID -> 'Genuine' or 'Sybil'
        predictions:  Dict mapping Vehicle_ID -> 'Genuine' or 'Sybil'

    Returns:
        Dict with accuracy, precision, recall, f1_score, TP, TN, FP, FN
    """
    cm = compute_confusion_matrix(ground_truth, predictions)
    TP = cm['TP']
    TN = cm['TN']
    FP = cm['FP']
    FN = cm['FN']

    total = TP + TN + FP + FN

    # Accuracy = (TP + TN) / Total
    accuracy = (TP + TN) / total if total > 0 else 0.0

    # Precision = TP / (TP + FP)
    precision = TP / (TP + FP) if (TP + FP) > 0 else 0.0

    # Recall = TP / (TP + FN)
    recall = TP / (TP + FN) if (TP + FN) > 0 else 0.0

    # F1-Score = 2 × Precision × Recall / (Precision + Recall)
    f1_score = (2 * precision * recall / (precision + recall)
                if (precision + recall) > 0 else 0.0)

    return {
        'accuracy': round(accuracy, 6),
        'precision': round(precision, 6),
        'recall': round(recall, 6),
        'f1_score': round(f1_score, 6),
        'TP': TP,
        'TN': TN,
        'FP': FP,
        'FN': FN
    }


# -------------------------------------------------------------------------
# NETWORK METRICS (SIMULATED)
# -------------------------------------------------------------------------

def compute_detection_delay(vehicle_data, num_rounds, simulation_time):
    """
    Compute the average detection delay.

    Detection delay = average time from challenge issuance to classification.
    Approximated as: simulation_time / (2 × num_rounds)

    In practice, vehicles are classified after each challenge round.
    The delay represents how quickly the system detects Sybil nodes.

    Args:
        vehicle_data: List of vehicle data dicts (with Timestamp)
        num_rounds: Number of challenge rounds
        simulation_time: Total simulation time (seconds)

    Returns:
        Average detection delay in seconds
    """
    if num_rounds <= 0:
        return 0.0

    # Average delay = half the challenge interval (response + processing)
    # This represents the expected time from challenge to classification
    avg_delay = simulation_time / (2.0 * num_rounds)

    return round(avg_delay, 4)


def compute_pdr(num_vehicles, num_rounds):
    """
    Compute the Packet Delivery Ratio (PDR).

    PDR = (Packets Received) / (Packets Sent)

    In VANET, packet loss occurs due to:
    - Wireless channel interference
    - Distance from RSU
    - Network congestion

    We simulate a realistic PDR that decreases slightly with density.

    Args:
        num_vehicles: Number of vehicles
        num_rounds: Number of challenge rounds

    Returns:
        PDR value in range [0, 1]
    """
    # Base PDR is high (95-99%) for nearby vehicles
    # Decreases slightly with network load
    base_pdr = 0.98

    # Congestion factor: more vehicles = slightly lower PDR
    congestion = 1.0 - (num_vehicles / 5000.0)  # Very gradual decrease
    congestion = max(congestion, 0.90)

    pdr = base_pdr * congestion

    return round(pdr, 6)


def compute_throughput(num_vehicles, num_rounds, simulation_time):
    """
    Compute the network throughput.

    Throughput = Total data transferred / Simulation time (bytes/sec)

    Data includes:
    - Challenge broadcasts: ~128 bytes each
    - VDF responses: ~256 bytes each
    - Beacon messages: ~64 bytes each
    - Classification messages: ~64 bytes each

    Args:
        num_vehicles: Number of vehicles
        num_rounds: Number of challenge rounds
        simulation_time: Total simulation time (seconds)

    Returns:
        Throughput in bytes/second
    """
    if simulation_time <= 0:
        return 0.0

    # Message sizes (bytes)
    challenge_size = 128      # Challenge broadcast per round
    vdf_response_size = 256   # VDF response per vehicle per round
    beacon_size = 64          # Beacon message per vehicle per round
    classification_size = 64  # Classification result per vehicle per round

    # Total data per round
    challenge_data = challenge_size * 1  # One broadcast per round
    response_data = vdf_response_size * num_vehicles  # Each vehicle responds
    beacon_data = beacon_size * num_vehicles  # Each vehicle sends beacons
    class_data = classification_size * num_vehicles  # Classification feedback

    data_per_round = challenge_data + response_data + beacon_data + class_data
    total_data = data_per_round * num_rounds

    throughput = total_data / simulation_time

    return round(throughput, 2)


def compute_communication_overhead(num_vehicles, num_rounds):
    """
    Compute the total communication overhead.

    Communication overhead = total bytes exchanged during the simulation.

    Args:
        num_vehicles: Number of vehicles
        num_rounds: Number of challenge rounds

    Returns:
        Total communication overhead in bytes
    """
    # Message sizes (bytes)
    challenge_size = 128
    vdf_response_size = 256
    beacon_size = 64
    classification_size = 64

    # Per round costs
    challenge_cost = challenge_size * 1
    response_cost = vdf_response_size * num_vehicles
    beacon_cost = beacon_size * num_vehicles
    classification_cost = classification_size * num_vehicles

    per_round_total = challenge_cost + response_cost + beacon_cost + classification_cost
    total_overhead = per_round_total * num_rounds

    return total_overhead


# -------------------------------------------------------------------------
# SUSPICION SCORE METRICS
# -------------------------------------------------------------------------

def compute_avg_suspicion_score(suspicion_scores_dict):
    """
    Compute the average suspicion score across all vehicles.

    Args:
        suspicion_scores_dict: Dict mapping Vehicle_ID -> suspicion_score

    Returns:
        Average suspicion score
    """
    if not suspicion_scores_dict:
        return 0.0

    scores = list(suspicion_scores_dict.values())
    return round(sum(scores) / len(scores), 6)


def compute_num_detected_sybil(predictions):
    """
    Count the number of vehicles classified as Sybil.

    Args:
        predictions: Dict mapping Vehicle_ID -> 'Sybil' or 'Genuine'

    Returns:
        Count of vehicles predicted as Sybil
    """
    return sum(1 for v in predictions.values() if v == 'Sybil')


# -------------------------------------------------------------------------
# COMBINED METRICS FUNCTION
# -------------------------------------------------------------------------

def compute_all_metrics(ground_truth, predictions, vehicle_data,
                        num_vehicles, num_rounds, simulation_time,
                        suspicion_scores_dict):
    """
    Compute ALL performance metrics for a single density run.

    This is the main function called by main.py. It computes:
    1. Detection metrics (accuracy, precision, recall, F1)
    2. Network metrics (detection delay, PDR, throughput, overhead)
    3. Score metrics (avg suspicion score, detected Sybil count)

    Args:
        ground_truth: Dict mapping Vehicle_ID -> 'Genuine'/'Sybil'
        predictions: Dict mapping Vehicle_ID -> 'Genuine'/'Sybil'
        vehicle_data: List of vehicle data dicts
        num_vehicles: Number of vehicles
        num_rounds: Number of challenge rounds
        simulation_time: Total simulation time (seconds)
        suspicion_scores_dict: Dict mapping Vehicle_ID -> suspicion_score

    Returns:
        Dict with all metric values
    """
    # 1. Detection metrics
    detection = compute_detection_metrics(ground_truth, predictions)

    # 2. Network metrics
    det_delay = compute_detection_delay(vehicle_data, num_rounds, simulation_time)
    pdr = compute_pdr(num_vehicles, num_rounds)
    throughput = compute_throughput(num_vehicles, num_rounds, simulation_time)
    comm_overhead = compute_communication_overhead(num_vehicles, num_rounds)

    # 3. Score metrics
    avg_ss = compute_avg_suspicion_score(suspicion_scores_dict)
    num_detected = compute_num_detected_sybil(predictions)

    # Combine all metrics
    all_metrics = {
        # Detection metrics
        'accuracy': detection['accuracy'],
        'precision': detection['precision'],
        'recall': detection['recall'],
        'f1_score': detection['f1_score'],
        'TP': detection['TP'],
        'TN': detection['TN'],
        'FP': detection['FP'],
        'FN': detection['FN'],

        # Network metrics
        'detection_delay': det_delay,
        'pdr': pdr,
        'throughput': throughput,
        'communication_overhead': comm_overhead,

        # Score metrics
        'avg_suspicion_score': avg_ss,
        'num_detected_sybil': num_detected
    }

    return all_metrics
