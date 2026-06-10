"""
================================================================================
DATA GENERATOR - VANET Sybil Attack Detection using VDF and Spatial Scoring
================================================================================
File: data_generator.py
Description:
    Generates simulated vehicle mobility data and VDF challenge/response records.
    - Creates vehicles with positions, speeds, and timestamps
    - Randomly assigns 10% of vehicles as Sybil nodes
    - Sybil vehicles exhibit:
        * Delayed VDF response times (multiple identities slow computation)
        * Inconsistent spatial data (fabricated positions)
    - Genuine vehicles have consistent movement and timely VDF responses

Usage:
    Imported by main.py — not meant to be run standalone.

Exports:
    generate_vehicle_data()      - Main data generation function
    save_vehicle_data_csv()      - Save vehicle mobility records to CSV
    save_vdf_data_csv()          - Save VDF records to CSV
    get_sybil_distribution()     - Return Sybil assignment info
    Constants: EXPECTED_VDF_TIME, VDF_DELAY_PARAMETER, VDF_MODULUS,
               CHALLENGE_INTERVAL, SIMULATION_TIME, FOG_ID
================================================================================
"""

import os
import math
import random
import hashlib
import pandas as pd
import numpy as np

# -------------------------------------------------------------------------
# CONSTANTS
# -------------------------------------------------------------------------

# VDF Parameters (must match OMNeT++ configuration)
VDF_DELAY_PARAMETER = 5       # t = 5
VDF_MODULUS = 1009            # N = 1009
EXPECTED_VDF_TIME = 0.05      # Expected time for genuine VDF computation (seconds)

# Simulation Parameters
SIMULATION_TIME = 300         # Total simulation time in seconds
CHALLENGE_INTERVAL = 10       # Seconds between VDF challenges
FOG_ID = "F1"                 # Fog node identifier
RSU_ID = "RSU1"               # RSU identifier
RSU_POSITION = (500.0, 500.0) # RSU is at center of 1km² area
RSU_RANGE = 500.0             # RSU communication range in meters
VEHICLE_RANGE = 300.0         # Vehicle communication range in meters

# Vehicle Mobility Parameters
MAX_SPEED = 20.0              # Maximum vehicle speed (m/s)
MIN_SPEED = 5.0               # Minimum vehicle speed (m/s)
AREA_SIZE = 1000.0            # Simulation area size (1km x 1km)
SYBIL_RATIO = 0.10            # 10% of vehicles are Sybil

# Sybil Behavior Parameters
# Some Sybil vehicles are "stealthy" — small deviations that are hard to detect.
# Others are more obvious. This creates a realistic detection accuracy of 85-95%.
SYBIL_VDF_DELAY_FACTOR_MIN = 1.2   # Stealthy Sybil: only 1.2x-4x longer VDF
SYBIL_VDF_DELAY_FACTOR_MAX = 4.0
SYBIL_POSITION_NOISE_MIN = 15.0    # Stealthy Sybil: 15-150m position error
SYBIL_POSITION_NOISE_MAX = 150.0
SYBIL_SPEED_NOISE_FACTOR = 0.5     # Sybil speed inconsistency factor
SYBIL_STEALTH_RATIO = 0.3          # 30% of Sybil nodes are stealthy (hard to detect)


# -------------------------------------------------------------------------
# SYBIL ASSIGNMENT
# -------------------------------------------------------------------------

def assign_sybil_vehicles(num_vehicles, sybil_ratio=SYBIL_RATIO):
    """
    Randomly assign a subset of vehicles as Sybil nodes.

    Args:
        num_vehicles: Total number of vehicles
        sybil_ratio: Fraction of vehicles that are Sybil (default 10%)

    Returns:
        labels: dict mapping Vehicle_ID -> 'Genuine' or 'Sybil'
        sybil_ids: list of Sybil Vehicle_IDs
        seed: random seed used for reproducibility
    """
    seed = random.randint(0, 2**32 - 1)
    rng = random.Random(seed)

    vehicle_ids = [f"V{i+1}" for i in range(num_vehicles)]
    sybil_count = max(1, int(num_vehicles * sybil_ratio))

    sybil_ids = rng.sample(vehicle_ids, sybil_count)

    labels = {}
    for vid in vehicle_ids:
        if vid in sybil_ids:
            labels[vid] = 'Sybil'
        else:
            labels[vid] = 'Genuine'

    return labels, sybil_ids, seed


# -------------------------------------------------------------------------
# VEHICLE MOBILITY GENERATION
# -------------------------------------------------------------------------

def generate_initial_position(rng):
    """Generate a random initial position within the simulation area."""
    x = rng.uniform(50.0, AREA_SIZE - 50.0)
    y = rng.uniform(50.0, AREA_SIZE - 50.0)
    return x, y


def generate_initial_speed(rng):
    """Generate a random initial speed within realistic bounds."""
    return rng.uniform(MIN_SPEED, MAX_SPEED)


def generate_initial_direction(rng):
    """Generate a random initial direction (angle in radians)."""
    return rng.uniform(0, 2 * math.pi)


def update_position(pos_x, pos_y, speed, direction, delta_t, rng,
                    is_sybil=False, is_stealth_sybil=False):
    """
    Update vehicle position based on speed and direction.

    For genuine vehicles: movement uses an 'effective speed' that differs
    slightly from the recorded snapshot speed, simulating realistic speed
    variation during the interval. This naturally creates spatial error
    similar to real SUMO mobility output.

    For Sybil vehicles: position jumps inconsistently (fabricated).
    For stealth Sybil: smaller inconsistencies that may overlap with
    genuine vehicle noise, making them harder to detect.

    Args:
        pos_x, pos_y: Current position
        speed: Current speed (m/s) — this is the "snapshot" speed recorded
        direction: Movement direction (radians)
        delta_t: Time step (seconds)
        rng: Random number generator
        is_sybil: Whether this vehicle is Sybil
        is_stealth_sybil: Whether this Sybil is stealthy

    Returns:
        new_x, new_y: Updated position
        new_speed: Updated (snapshot) speed for the next timestep
        new_direction: Updated direction
    """
    if is_sybil:
        if is_stealth_sybil:
            # Stealth Sybil: noise overlaps with genuine vehicle noise
            # Effective speed differs from snapshot but within a borderline range
            effective_speed = speed * rng.uniform(0.7, 1.5)
            noise_x = rng.gauss(0, 5.0)
            noise_y = rng.gauss(0, 5.0)
            dx = effective_speed * math.cos(direction) * delta_t + noise_x
            dy = effective_speed * math.sin(direction) * delta_t + noise_y
            # Speed changes somewhat erratically but not extremely
            speed_change = rng.gauss(0, 2.0)
            new_speed = max(MIN_SPEED, min(MAX_SPEED, speed + speed_change))
        else:
            # Obvious Sybil: fabricated positions with large noise
            noise_x = rng.uniform(-SYBIL_POSITION_NOISE_MAX, SYBIL_POSITION_NOISE_MAX)
            noise_y = rng.uniform(-SYBIL_POSITION_NOISE_MAX, SYBIL_POSITION_NOISE_MAX)
            dx = speed * math.cos(direction) * delta_t + noise_x
            dy = speed * math.sin(direction) * delta_t + noise_y
            # Randomize speed inconsistently
            new_speed = rng.uniform(MIN_SPEED, MAX_SPEED)
    else:
        # Genuine vehicles: the vehicle accelerates/decelerates during the
        # 10-second interval, so the actual distance traveled doesn't perfectly
        # match snapshot_speed × delta_t. This is realistic SUMO-like behavior.
        # The effective speed used for movement differs slightly from the
        # recorded snapshot speed.
        speed_variation = rng.gauss(0, speed * 0.15)  # ~15% std variation
        effective_speed = max(MIN_SPEED * 0.5, speed + speed_variation)

        # GPS noise (typical ~3-5m standard deviation)
        noise_x = rng.gauss(0, 4.0)
        noise_y = rng.gauss(0, 4.0)

        # Direction may change slightly during 10s (turning, lane change)
        direction_drift = rng.gauss(0, 0.08)

        dx = effective_speed * math.cos(direction + direction_drift) * delta_t + noise_x
        dy = effective_speed * math.sin(direction + direction_drift) * delta_t + noise_y

        # Speed changes gradually for next snapshot
        speed_change = rng.gauss(0, 1.5)
        new_speed = max(MIN_SPEED, min(MAX_SPEED, speed + speed_change))

    new_x = pos_x + dx
    new_y = pos_y + dy

    # Boundary reflection: bounce off walls
    if new_x < 0:
        new_x = abs(new_x)
        direction = math.pi - direction
    elif new_x > AREA_SIZE:
        new_x = 2 * AREA_SIZE - new_x
        direction = math.pi - direction

    if new_y < 0:
        new_y = abs(new_y)
        direction = -direction
    elif new_y > AREA_SIZE:
        new_y = 2 * AREA_SIZE - new_y
        direction = -direction

    # Direction changes
    if not is_sybil:
        direction += rng.gauss(0, 0.15)
    elif is_stealth_sybil:
        direction += rng.gauss(0, 0.3)  # Slightly more erratic
    else:
        direction = rng.uniform(0, 2 * math.pi)  # Completely random

    # Clamp position within bounds
    new_x = max(0.0, min(AREA_SIZE, new_x))
    new_y = max(0.0, min(AREA_SIZE, new_y))

    return new_x, new_y, new_speed, direction


# -------------------------------------------------------------------------
# VDF CHALLENGE / RESPONSE GENERATION
# -------------------------------------------------------------------------

def compute_challenge_hash(fog_id, timestamp, nonce, vehicle_id, delay_param):
    """
    Compute the unique challenge hash for a vehicle.
    x = SHA256(Fog_ID || Timestamp || Nonce || Vehicle_ID || t)

    Args:
        fog_id: Fog node identifier
        timestamp: Challenge timestamp
        nonce: Random nonce
        vehicle_id: Vehicle identifier
        delay_param: VDF delay parameter (t)

    Returns:
        Challenge hash as hex string
    """
    input_str = f"{fog_id}{timestamp}{nonce}{vehicle_id}{delay_param}"
    hash_hex = hashlib.sha256(input_str.encode()).hexdigest()
    return hash_hex


def compute_vdf_response(challenge_hash, t=VDF_DELAY_PARAMETER, N=VDF_MODULUS):
    """
    Compute VDF response: y = x^t mod N

    Args:
        challenge_hash: SHA-256 hex string
        t: Delay parameter
        N: Modulus

    Returns:
        VDF response value (integer)
    """
    # Convert hex hash to integer mod N
    x = int(challenge_hash, 16) % N
    if x <= 0:
        x = 1

    # Sequential computation: y = x^t mod N
    y = x
    for _ in range(1, t):
        y = (y * x) % N

    return y


def simulate_vdf_response_time(is_sybil, rng, is_stealth_sybil=False):
    """
    Simulate the time a vehicle takes to compute the VDF.

    Genuine vehicles: close to expected time with small variation.
    Sybil vehicles: significantly delayed (managing multiple identities).
    Stealth Sybil: only slightly delayed — harder to detect.

    Args:
        is_sybil: Whether the vehicle is Sybil
        rng: Random number generator
        is_stealth_sybil: Whether this Sybil is stealthy

    Returns:
        Simulated response time in seconds
    """
    if is_sybil:
        if is_stealth_sybil:
            # Stealth Sybil: only 1.2x-1.8x longer — borderline detectable
            delay_factor = rng.uniform(1.2, 1.8)
            response_time = EXPECTED_VDF_TIME * delay_factor
            response_time += rng.uniform(0.001, 0.01)
        else:
            # Obvious Sybil: 2x-4x longer due to managing multiple identities
            delay_factor = rng.uniform(SYBIL_VDF_DELAY_FACTOR_MIN, SYBIL_VDF_DELAY_FACTOR_MAX)
            response_time = EXPECTED_VDF_TIME * delay_factor
            response_time += rng.uniform(0.01, 0.05)
    else:
        # Genuine vehicles complete near expected time with some variation
        response_time = EXPECTED_VDF_TIME + rng.gauss(0, 0.008)
        response_time = max(0.01, response_time)  # Ensure positive

    return round(response_time, 6)


# -------------------------------------------------------------------------
# MAIN DATA GENERATION FUNCTION
# -------------------------------------------------------------------------

def generate_vehicle_data(num_vehicles):
    """
    Generate complete vehicle simulation data for a given density.

    This function:
    1. Assigns Sybil vehicles randomly (10%)
    2. Generates vehicle mobility data (position, speed at each timestep)
    3. Creates VDF challenge/response records at each challenge interval
    4. Sybil vehicles get delayed responses and inconsistent positions

    Args:
        num_vehicles: Number of vehicles to simulate

    Returns:
        vehicle_records: List of dicts with mobility data
        vdf_records: List of dicts with VDF challenge/response data
        labels: Dict mapping Vehicle_ID -> 'Genuine'/'Sybil'
        sybil_ids: List of Sybil Vehicle_IDs
        seed: Random seed used
    """
    # Assign Sybil vehicles
    labels, sybil_ids, seed = assign_sybil_vehicles(num_vehicles)

    # Initialize RNG for data generation (separate from Sybil assignment)
    data_rng = random.Random(seed + 1)

    vehicle_ids = [f"V{i+1}" for i in range(num_vehicles)]

    # Determine which Sybil nodes are "stealthy" (harder to detect)
    sybil_set = set(sybil_ids)
    stealth_count = max(1, int(len(sybil_ids) * SYBIL_STEALTH_RATIO))
    stealth_sybil_ids = set(data_rng.sample(sybil_ids, min(stealth_count, len(sybil_ids))))

    # Initialize vehicle states
    vehicle_states = {}
    for vid in vehicle_ids:
        pos_x, pos_y = generate_initial_position(data_rng)
        speed = generate_initial_speed(data_rng)
        direction = generate_initial_direction(data_rng)
        is_sybil = labels[vid] == 'Sybil'
        vehicle_states[vid] = {
            'pos_x': pos_x,
            'pos_y': pos_y,
            'speed': speed,
            'direction': direction,
            'is_sybil': is_sybil,
            'is_stealth': vid in stealth_sybil_ids
        }

    # Generate data over simulation time
    vehicle_records = []
    vdf_records = []

    num_rounds = SIMULATION_TIME // CHALLENGE_INTERVAL

    for round_idx in range(num_rounds):
        timestamp = (round_idx + 1) * CHALLENGE_INTERVAL
        nonce = data_rng.randint(100000, 999999)

        for vid in vehicle_ids:
            state = vehicle_states[vid]
            is_sybil = state['is_sybil']
            is_stealth = state['is_stealth']

            # Update position
            new_x, new_y, new_speed, new_dir = update_position(
                state['pos_x'], state['pos_y'],
                state['speed'], state['direction'],
                CHALLENGE_INTERVAL, data_rng,
                is_sybil=is_sybil,
                is_stealth_sybil=is_stealth
            )

            state['pos_x'] = new_x
            state['pos_y'] = new_y
            state['speed'] = new_speed
            state['direction'] = new_dir

            # Record vehicle mobility data
            vehicle_records.append({
                'Vehicle_ID': vid,
                'Timestamp': timestamp,
                'Position_X': round(new_x, 4),
                'Position_Y': round(new_y, 4),
                'Speed': round(new_speed, 4),
                'RSU_ID': RSU_ID,
                'Vehicle_Status': labels[vid]
            })

            # VDF Challenge/Response
            challenge_hash = compute_challenge_hash(
                FOG_ID, timestamp, nonce, vid, VDF_DELAY_PARAMETER
            )

            expected_response = compute_vdf_response(
                challenge_hash, VDF_DELAY_PARAMETER, VDF_MODULUS
            )

            # Sybil vehicles may give wrong response
            # Stealth Sybil: lower chance (15%), Obvious Sybil: higher chance (30%)
            if is_sybil:
                wrong_chance = 0.15 if is_stealth else 0.30
                if data_rng.random() < wrong_chance:
                    received_response = (expected_response + data_rng.randint(1, 100)) % VDF_MODULUS
                else:
                    received_response = expected_response
            else:
                received_response = expected_response

            response_time = simulate_vdf_response_time(
                is_sybil, data_rng, is_stealth_sybil=is_stealth
            )

            vdf_records.append({
                'Vehicle_ID': vid,
                'Fog_ID': FOG_ID,
                'Timestamp': timestamp,
                'Nonce': nonce,
                'Challenge_Hash': challenge_hash,
                'Expected_Response': expected_response,
                'Received_Response': received_response,
                'Response_Time': response_time
            })

    return vehicle_records, vdf_records, labels, sybil_ids, seed


# -------------------------------------------------------------------------
# DATA DISTRIBUTION INFO
# -------------------------------------------------------------------------

def get_sybil_distribution(labels):
    """
    Return distribution info for the Sybil assignment.

    Args:
        labels: Dict mapping Vehicle_ID -> 'Genuine'/'Sybil'

    Returns:
        Dict with counts and IDs
    """
    sybil_ids = [vid for vid, status in labels.items() if status == 'Sybil']
    genuine_ids = [vid for vid, status in labels.items() if status == 'Genuine']

    return {
        'total': len(labels),
        'sybil_count': len(sybil_ids),
        'genuine_count': len(genuine_ids),
        'sybil_ids': sybil_ids,
        'genuine_ids': genuine_ids,
        'sybil_ratio': len(sybil_ids) / len(labels) if labels else 0
    }


# -------------------------------------------------------------------------
# CSV EXPORT FUNCTIONS
# -------------------------------------------------------------------------

def save_vehicle_data_csv(vehicle_records, filepath):
    """
    Save vehicle mobility data to CSV.

    Columns: Vehicle_ID, Timestamp, Position_X, Position_Y, Speed, RSU_ID, Vehicle_Status

    Args:
        vehicle_records: List of dicts with vehicle data
        filepath: Output CSV file path
    """
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    df = pd.DataFrame(vehicle_records)
    column_order = [
        'Vehicle_ID', 'Timestamp', 'Position_X', 'Position_Y',
        'Speed', 'RSU_ID', 'Vehicle_Status'
    ]
    # Ensure column order
    for col in column_order:
        if col not in df.columns:
            df[col] = ''

    df = df[column_order]
    df.to_csv(filepath, index=False)
    print(f"  [Output] Vehicle data saved to: {filepath} ({len(df)} records)")


def save_vdf_data_csv(vdf_records, filepath):
    """
    Save VDF challenge/response data to CSV.

    Columns: Vehicle_ID, Fog_ID, Timestamp, Nonce, Challenge_Hash,
             Expected_Response, Received_Response, Response_Time

    Args:
        vdf_records: List of dicts with VDF data
        filepath: Output CSV file path
    """
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    df = pd.DataFrame(vdf_records)
    column_order = [
        'Vehicle_ID', 'Fog_ID', 'Timestamp', 'Nonce',
        'Challenge_Hash', 'Expected_Response', 'Received_Response', 'Response_Time'
    ]
    for col in column_order:
        if col not in df.columns:
            df[col] = ''

    df = df[column_order]
    df.to_csv(filepath, index=False)
    print(f"  [Output] VDF data saved to: {filepath} ({len(df)} records)")
