"""
================================================================================
SUSPICION SCORE - Score Computation, Threshold, and Classification
================================================================================
File: suspicion_score.py
Description:
    Implements the suspicion scoring system for Sybil detection:
    - VDF Score: measures timing deviation from expected VDF computation
    - Spatial Score: measures position consistency against speed data
    - Suspicion Score: weighted combination of VDF and Spatial scores
    - Threshold: average of all suspicion scores
    - Classification: Sybil (above threshold) or Genuine (at/below threshold)

Formulas:
    VDF Score:       min(|t_actual - t_expected| / t_expected, 1)
    Spatial Score:   min(|D_i - E_i| / E_i, 1)
                     where D_i = sqrt((x1-x2)² + (y1-y2)²)
                     and   E_i = Speed_i × Δt
    Suspicion Score: 0.5 × VDF_Score + 0.5 × Spatial_Score
    Threshold:       Σ(SS) / N (average of all suspicion scores)
    Classification:  SS > Threshold → Sybil; SS ≤ Threshold → Genuine

Usage:
    Imported by main.py — not meant to be run standalone.

Exports:
    compute_vdf_score()         - VDF timing score
    compute_spatial_score()     - Spatial consistency score
    compute_suspicion_score()   - Combined suspicion score
    compute_threshold()         - Threshold from score list
    classify_vehicles()         - Classify all vehicles
================================================================================
"""

import math

# -------------------------------------------------------------------------
# SCORE WEIGHTS
# -------------------------------------------------------------------------

VDF_WEIGHT = 0.5       # Weight for VDF score in suspicion score
SPATIAL_WEIGHT = 0.5   # Weight for Spatial score in suspicion score


# -------------------------------------------------------------------------
# VDF SCORE
# -------------------------------------------------------------------------

def compute_vdf_score(t_actual, t_expected):
    """
    Compute the VDF score based on response time deviation.

    Formula: VDF_Score = min(|t_actual - t_expected| / t_expected, 1)

    Interpretation:
    - Score ≈ 0: Vehicle responded near expected time (likely genuine)
    - Score ≈ 1: Vehicle responded much later/earlier (likely Sybil)

    Sybil nodes managing multiple fake identities cannot compute VDF
    puzzles for all identities simultaneously, causing delays.

    Args:
        t_actual: Actual VDF response time (seconds)
        t_expected: Expected VDF response time (seconds)

    Returns:
        VDF score in range [0.0, 1.0]
    """
    if t_expected <= 0:
        return 0.0

    diff = abs(t_actual - t_expected)
    score = diff / t_expected

    return min(score, 1.0)


# -------------------------------------------------------------------------
# SPATIAL SCORE
# -------------------------------------------------------------------------

def compute_spatial_score(pos1, pos2, speed, delta_t):
    """
    Compute the spatial consistency score for a vehicle.

    Compares actual distance traveled with expected distance based on speed.

    Formulas:
        D_i (actual distance)   = sqrt((x1-x2)² + (y1-y2)²)
        E_i (expected distance) = Speed_i × Δt
        Error_i = |D_i - E_i| / E_i
        Spatial_Score = min(Error_i, 1)

    Interpretation:
    - Score ≈ 0: Movement is consistent with reported speed (genuine)
    - Score ≈ 1: Movement contradicts reported speed (suspicious)

    Sybil nodes fabricate positions that don't match their speed data,
    resulting in high spatial scores.

    Args:
        pos1: Tuple (x1, y1) — previous position
        pos2: Tuple (x2, y2) — current position
        speed: Reported speed (m/s)
        delta_t: Time difference between positions (seconds)

    Returns:
        Spatial score in range [0.0, 1.0]
    """
    if delta_t <= 0:
        return 0.0

    # Actual distance traveled (Euclidean)
    dx = pos2[0] - pos1[0]
    dy = pos2[1] - pos1[1]
    D_i = math.sqrt(dx * dx + dy * dy)

    # Expected distance based on speed
    E_i = speed * delta_t

    if E_i <= 0:
        # Vehicle reports zero speed
        if D_i > 1.0:
            # But it moved significantly — suspicious
            return 1.0
        return 0.0

    # Compute movement error
    error = abs(D_i - E_i) / E_i
    score = min(error, 1.0)

    return score


# -------------------------------------------------------------------------
# SUSPICION SCORE
# -------------------------------------------------------------------------

def compute_suspicion_score(vdf_score, spatial_score,
                            vdf_weight=VDF_WEIGHT,
                            spatial_weight=SPATIAL_WEIGHT):
    """
    Compute the combined suspicion score.

    Formula: Suspicion_Score = vdf_weight × VDF_Score + spatial_weight × Spatial_Score

    Default weights: 0.5 each (equal importance to timing and spatial checks).

    Args:
        vdf_score: VDF timing score [0, 1]
        spatial_score: Spatial consistency score [0, 1]
        vdf_weight: Weight for VDF score (default 0.5)
        spatial_weight: Weight for spatial score (default 0.5)

    Returns:
        Suspicion score in range [0.0, 1.0]
    """
    score = vdf_weight * vdf_score + spatial_weight * spatial_score
    return min(max(score, 0.0), 1.0)


# -------------------------------------------------------------------------
# THRESHOLD COMPUTATION
# -------------------------------------------------------------------------

def compute_threshold(all_scores):
    """
    Compute the classification threshold.

    Formula: Threshold = Σ(SS) / N (average of all suspicion scores)

    The threshold is the mean of all vehicles' suspicion scores.
    Vehicles scoring above this average are classified as Sybil.

    Args:
        all_scores: List of suspicion scores for all vehicles

    Returns:
        Threshold value (float)
    """
    if not all_scores:
        return 0.0

    return sum(all_scores) / len(all_scores)


# -------------------------------------------------------------------------
# VEHICLE CLASSIFICATION
# -------------------------------------------------------------------------

def classify_vehicles(suspicion_scores, threshold):
    """
    Classify vehicles as Sybil or Genuine based on threshold.

    Classification Rule:
    - SS > Threshold  → Sybil (suspicious)
    - SS ≤ Threshold  → Genuine

    Args:
        suspicion_scores: Dict mapping Vehicle_ID -> suspicion_score
        threshold: Classification threshold

    Returns:
        Dict mapping Vehicle_ID -> 'Sybil' or 'Genuine'
    """
    predictions = {}

    for vid, score in suspicion_scores.items():
        if score > threshold:
            predictions[vid] = 'Sybil'
        else:
            predictions[vid] = 'Genuine'

    return predictions


def classify_single_vehicle(suspicion_score, threshold):
    """
    Classify a single vehicle.

    Args:
        suspicion_score: Vehicle's suspicion score
        threshold: Classification threshold

    Returns:
        'Sybil' or 'Genuine'
    """
    return 'Sybil' if suspicion_score > threshold else 'Genuine'


# -------------------------------------------------------------------------
# UTILITY FUNCTIONS
# -------------------------------------------------------------------------

def compute_score_statistics(suspicion_scores):
    """
    Compute statistics about the suspicion scores.

    Args:
        suspicion_scores: Dict mapping Vehicle_ID -> suspicion_score

    Returns:
        Dict with min, max, mean, median, std statistics
    """
    if not suspicion_scores:
        return {'min': 0, 'max': 0, 'mean': 0, 'median': 0, 'std': 0}

    scores = list(suspicion_scores.values())
    scores_sorted = sorted(scores)

    n = len(scores)
    mean = sum(scores) / n
    variance = sum((s - mean) ** 2 for s in scores) / n
    std = math.sqrt(variance)

    if n % 2 == 0:
        median = (scores_sorted[n // 2 - 1] + scores_sorted[n // 2]) / 2
    else:
        median = scores_sorted[n // 2]

    return {
        'min': min(scores),
        'max': max(scores),
        'mean': mean,
        'median': median,
        'std': std,
        'count': n
    }
