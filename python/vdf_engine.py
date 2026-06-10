"""
================================================================================
VDF ENGINE - Verifiable Delay Function Computation
================================================================================
File: vdf_engine.py
Description:
    Implements the VDF (Verifiable Delay Function) computation engine:
    - Challenge hash generation using SHA-256
    - VDF response computation: y = x^t mod N
    - Response time simulation and verification
    - Expected time computation

    The VDF ensures that solving the puzzle requires sequential computation.
    Sybil nodes controlling multiple identities cannot solve puzzles fast
    enough for all fake identities simultaneously.

Formula:
    Challenge: x = SHA256(Fog_ID || Timestamp || Nonce || Vehicle_ID || t)
    Response:  y = x^t mod N  where t=5, N=1009

Usage:
    Imported by main.py — not meant to be run standalone.

Exports:
    compute_challenge_hash()    - Generate unique challenge hash
    compute_vdf_response()      - Compute y = x^t mod N
    compute_expected_time()     - Get expected computation time
    simulate_actual_time()      - Simulate actual computation time
    verify_vdf_response()       - Verify a VDF response
    DEFAULT_DELAY_PARAMETER     - Default t value (5)
    DEFAULT_MODULUS             - Default N value (1009)
================================================================================
"""

import hashlib
import math

# -------------------------------------------------------------------------
# CONSTANTS
# -------------------------------------------------------------------------

DEFAULT_DELAY_PARAMETER = 5   # t = 5 (number of sequential squarings)
DEFAULT_MODULUS = 1009        # N = 1009 (prime modulus)
HASH_FUNCTION = "SHA-256"     # Hash function used for challenge generation

# Time constants
BASE_COMPUTATION_TIME = 0.01  # Base time per VDF step (seconds)


# -------------------------------------------------------------------------
# CHALLENGE HASH COMPUTATION
# -------------------------------------------------------------------------

def compute_challenge_hash(fog_id, timestamp, nonce, vehicle_id, delay_param=DEFAULT_DELAY_PARAMETER):
    """
    Compute the unique challenge hash for a vehicle.

    Formula: x = SHA256(Fog_ID || Timestamp || Nonce || Vehicle_ID || t)

    This creates a unique challenge for each vehicle in each round.
    The hash is deterministic — both Fog Node and Vehicle compute the
    same value independently.

    Args:
        fog_id: Fog node identifier (e.g., 'F1')
        timestamp: Challenge timestamp (seconds)
        nonce: Random nonce for this challenge round
        vehicle_id: Vehicle identifier (e.g., 'V1')
        delay_param: VDF delay parameter t (default 5)

    Returns:
        SHA-256 hex digest string (64 hex characters)
    """
    # Concatenate all parameters
    input_str = f"{fog_id}{timestamp}{nonce}{vehicle_id}{delay_param}"

    # Compute SHA-256 hash
    hash_hex = hashlib.sha256(input_str.encode('utf-8')).hexdigest()

    return hash_hex


# -------------------------------------------------------------------------
# VDF RESPONSE COMPUTATION
# -------------------------------------------------------------------------

def compute_vdf_response(challenge_hash, t=DEFAULT_DELAY_PARAMETER, N=DEFAULT_MODULUS):
    """
    Compute the VDF response: y = x^t mod N

    This is a sequential computation that cannot be parallelized.
    Each step depends on the result of the previous step.

    Args:
        challenge_hash: SHA-256 hex string from compute_challenge_hash()
        t: Delay parameter (number of sequential operations)
        N: Prime modulus

    Returns:
        VDF response value y (integer in range [0, N-1])
    """
    # Convert hex hash to integer, then reduce mod N
    x = int(challenge_hash, 16) % N

    # Ensure x is positive and non-zero
    if x <= 0:
        x = 1

    # Sequential computation: y = x^t mod N
    # This is intentionally done step-by-step (not using pow(x,t,N))
    # to simulate the sequential nature of VDF
    y = x
    for _ in range(1, t):
        y = (y * x) % N

    return y


def compute_vdf_response_with_verification(challenge_hash, t=DEFAULT_DELAY_PARAMETER, N=DEFAULT_MODULUS):
    """
    Compute VDF response with intermediate values for verification.

    Args:
        challenge_hash: SHA-256 hex string
        t: Delay parameter
        N: Prime modulus

    Returns:
        Tuple of (final_response, intermediate_values)
        where intermediate_values is a list of values at each step
    """
    x = int(challenge_hash, 16) % N
    if x <= 0:
        x = 1

    intermediates = [x]
    y = x
    for _ in range(1, t):
        y = (y * x) % N
        intermediates.append(y)

    return y, intermediates


# -------------------------------------------------------------------------
# TIME COMPUTATION
# -------------------------------------------------------------------------

def compute_expected_time(delay_param=DEFAULT_DELAY_PARAMETER):
    """
    Compute the expected time for a genuine vehicle to solve the VDF.

    The expected time is proportional to the delay parameter.

    Args:
        delay_param: VDF delay parameter t

    Returns:
        Expected computation time in seconds
    """
    return delay_param * BASE_COMPUTATION_TIME


def simulate_actual_time(is_sybil, delay_param=DEFAULT_DELAY_PARAMETER, rng=None):
    """
    Simulate the actual time a vehicle takes to compute the VDF.

    Genuine vehicles: complete near expected time with small noise.
    Sybil vehicles: significantly delayed due to managing multiple identities.

    Args:
        is_sybil: Whether the vehicle is a Sybil node
        delay_param: VDF delay parameter t
        rng: Random number generator (optional)

    Returns:
        Simulated actual computation time in seconds
    """
    import random as _random

    if rng is None:
        rng = _random

    expected_time = compute_expected_time(delay_param)

    if is_sybil:
        # Sybil vehicles are delayed: 2x-5x the expected time
        delay_factor = rng.uniform(2.0, 5.0)
        actual_time = expected_time * delay_factor
        # Add additional jitter
        actual_time += rng.uniform(0.01, 0.05)
    else:
        # Genuine vehicles complete near expected time
        actual_time = expected_time + rng.gauss(0, 0.005)
        actual_time = max(0.01, actual_time)

    return round(actual_time, 6)


# -------------------------------------------------------------------------
# VDF VERIFICATION
# -------------------------------------------------------------------------

def verify_vdf_response(challenge_hash, received_response, t=DEFAULT_DELAY_PARAMETER, N=DEFAULT_MODULUS):
    """
    Verify a VDF response against the expected value.

    The Fog Node uses this to check if the vehicle computed the correct answer.

    Args:
        challenge_hash: SHA-256 hex string
        received_response: The response value submitted by the vehicle
        t: Delay parameter
        N: Prime modulus

    Returns:
        Tuple of (is_correct, expected_response)
        is_correct: Boolean — True if response matches
        expected_response: The correct VDF response value
    """
    expected_response = compute_vdf_response(challenge_hash, t, N)
    is_correct = (received_response == expected_response)

    return is_correct, expected_response


def compute_vdf_score_from_time(t_actual, t_expected):
    """
    Compute the VDF score based on response time deviation.

    Formula: VDF_Score = min(|t_actual - t_expected| / t_expected, 1)

    A score of 0 means the vehicle responded exactly on time (genuine).
    A score close to 1 means significant delay (suspicious / Sybil).

    Args:
        t_actual: Actual response time (seconds)
        t_expected: Expected response time (seconds)

    Returns:
        VDF score in range [0, 1]
    """
    if t_expected <= 0:
        return 0.0

    diff = abs(t_actual - t_expected)
    score = diff / t_expected

    return min(score, 1.0)
