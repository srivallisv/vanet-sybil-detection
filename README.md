# VANET Sybil Attack Detection using VDF and Spatial Scoring

## Project Overview

This project implements a **Sybil attack detection mechanism** for **Vehicular Ad-hoc Networks (VANETs)** using **Verifiable Delay Functions (VDF)** and **Spatial Scoring**. The system detects Sybil nodes — malicious vehicles that forge multiple fake identities — by combining cryptographic puzzle verification with movement consistency analysis.

### Key Contributions

- **VDF-based Identity Verification**: Each vehicle must solve a sequential computational puzzle (VDF) to prove its authenticity. Sybil nodes controlling multiple identities cannot solve puzzles fast enough for all fake identities.
- **Spatial Consistency Scoring**: Vehicles' reported positions are cross-validated against their speed data. Sybil nodes with fabricated positions exhibit spatial inconsistencies.
- **Combined Suspicion Score**: A weighted score combining VDF and Spatial metrics provides robust Sybil detection with threshold-based classification.

---

## Complete Methodology

### Architecture

```
┌────────────┐     Challenge      ┌─────────┐    Broadcast     ┌──────────────┐
│  Fog Node  │ ──────────────────→│   RSU   │ ──────────────→  │   Vehicles   │
│    (F1)    │                    │  (RSU1) │                   │ (V1..V350)   │
│            │ ←──────────────────│         │ ←──────────────── │              │
└────────────┘   VDF Responses    └─────────┘   VDF Solutions   └──────────────┘
      │                                                               │
      │  Computes:                                                    │  Computes:
      │  - VDF Score                                                  │  - Challenge Hash
      │  - Spatial Score                                              │  - VDF Response
      │  - Suspicion Score                                            │    y = x^t mod N
      │  - Threshold                                                  │
      │  - Classification                                             │
      └──────────────────────────────────────────────────────────────  │
```

### Step-by-Step Process

#### Step 1 — Vehicle Registration
- Vehicles are pre-registered with a Certificate Authority
- Each vehicle has: `Certificate_ID`, RSA Key Pair (Public + Private)

#### Step 2 — Vehicle Initialization
- Vehicle encrypts its details (`Vehicle_ID`, `Position`, `Timestamp`) with RSU's public key
- RSU decrypts and forwards to Fog Node (encrypted with Fog Node's public key)

#### Step 3 — Puzzle Creation (VDF Challenge)
- Fog Node creates a new VDF puzzle **every 10 seconds**
- RSU broadcasts challenge parameters: `Fog_ID`, `Timestamp`, `Nonce`, `Delay Parameter (t=5)`
- Each vehicle generates its unique challenge:
  ```
  x = SHA256(Fog_ID || Timestamp || Nonce || Vehicle_ID || t)
  ```

#### Step 4 — Vehicle Solves VDF
- Sequential computation: `y = x^t mod N` where `t=5`, `N=1009`
- Response sent to RSU → Fog Node (with RSA encryption)

#### Step 5 — Suspicion Score Calculation (at Fog Node)
- **VDF Score**: `min(|t_actual - t_expected| / t_expected, 1)`
- **Spatial Score**:
  - Actual distance: `D_i = sqrt((x1-x2)² + (y1-y2)²)`
  - Expected distance: `E_i = Speed_i × Δt`
  - Movement error: `Error_i = |D_i - E_i| / E_i`
  - Score: `min(Error_i, 1)`
- **Suspicion Score**: `0.5 × VDF_Score + 0.5 × Spatial_Score`

#### Step 6 — Threshold & Classification
- **Threshold** = Average of all suspicion scores: `Σ(SS) / N`
- **Classification**:
  - `SS > Threshold` → **Sybil** (suspicious)
  - `SS ≤ Threshold` → **Genuine**

### Parameters

| Parameter | Value |
|-----------|-------|
| Vehicle Densities | 50, 100, 150, 200, 250, 300, 350 |
| Sybil Ratio | 10% (randomly assigned) |
| Delay Parameter (t) | 5 |
| Modulus (N) | 1009 |
| Hash Function | SHA-256 |
| RSU Position | (500, 500) |
| RSU Communication Range | 500 m |
| Vehicle Communication Range | 300 m |
| Challenge Interval | 10 seconds |
| Broadcast Interval | 10 seconds |
| Threshold Method | Average Suspicion Score |

---

## Folder Structure

```
vanet-sybil-detection/
│
├── sumo/
│   ├── map.net.xml              # SUMO road network (5×5 grid, 1km²)
│   ├── vehicles.rou.xml         # Vehicle routes (up to 350 vehicles)
│   └── simulation.sumocfg       # SUMO configuration
│
├── omnetpp/
│   ├── vanet.ned                # Network description (Veins 5.3.1)
│   ├── messages.msg             # Message definitions (MSG6 format)
│   ├── VehicleApp.h             # Vehicle application header
│   ├── VehicleApp.cc            # Vehicle application logic
│   ├── RSU.h                    # RSU module header
│   ├── RSU.cc                   # RSU module logic
│   ├── FogNode.h                # Fog Node module header
│   ├── FogNode.cc               # Fog Node module logic
│   └── omnetpp.ini              # OMNeT++ simulation configuration
│
├── veins/
│   └── veins_config.xml         # Veins TraCI bridge configuration
│
├── data/
│   ├── vehicle_data.csv         # Vehicle mobility data (generated)
│   └── vdf_data.csv             # VDF challenge/response data (generated)
│
├── python/
│   ├── data_generator.py        # Simulates vehicle data + Sybil assignment
│   ├── vdf_engine.py            # VDF computation (SHA-256 + modular exp)
│   ├── suspicion_score.py       # Suspicion score + threshold logic
│   ├── metrics.py               # Performance evaluation (Accuracy, F1, etc.)
│   ├── graphs.py                # Graph generation (10 plots)
│   └── main.py                  # Entry point — runs full pipeline
│
├── outputs/
│   ├── graphs/                  # Generated graph PNGs (10 graphs)
│   ├── results.csv              # Per-density results with metrics
│   └── sybil_assignment_log.json # Reproducibility log
│
├── .gitignore
├── .omnetpp
├── Makefile
└── README.md
```

---

## Software Version Requirements

| Software | Version | Purpose |
|----------|---------|---------|
| **OMNeT++** | 6.0.2 | Network simulation framework |
| **SUMO** | 1.20.0 | Traffic/vehicle mobility simulation |
| **Veins** | 5.3.1 | Bridge between OMNeT++ and SUMO |
| **Python** | 3.10+ | Post-processing and analysis |
| **GCC/G++** | 9+ | C++14 compiler for OMNeT++ modules |

---

## Installation Guide

### 1. OMNeT++ 6.0.2 Installation

#### Linux (Ubuntu/Debian):
```bash
# Download OMNeT++ 6.0.2
wget https://github.com/omnetpp/omnetpp/releases/download/omnetpp-6.0.2/omnetpp-6.0.2-linux-x86_64.tgz
tar xzf omnetpp-6.0.2-linux-x86_64.tgz
cd omnetpp-6.0.2

# Install dependencies
sudo apt install build-essential gcc g++ bison flex perl \
    python3 python3-pip qtbase5-dev qtchooser qt5-qmake \
    qtbase5-dev-tools libqt5opengl5-dev libxml2-dev zlib1g-dev \
    doxygen graphviz libwebkit2gtk-4.0-dev xdg-utils

# Build
source setenv
./configure
make -j$(nproc)

# Add to PATH
echo 'source ~/omnetpp-6.0.2/setenv' >> ~/.bashrc
source ~/.bashrc
```

#### Windows (WSL recommended):
1. Install WSL2 with Ubuntu 22.04
2. Follow the Linux instructions above inside WSL
3. Install an X server (VcXsrv, X410) for GUI support

#### Windows (Native — MinGW):
1. Download OMNeT++ 6.0.2 Windows package from [omnetpp.org](https://omnetpp.org)
2. Extract to a directory (e.g., `C:\omnetpp-6.0.2`)
3. Run `mingwenv.cmd` to open the build environment
4. Run `./configure && make -j4`

### 2. SUMO 1.20.0 Installation

#### Linux:
```bash
sudo add-apt-repository ppa:sumo/stable
sudo apt update
sudo apt install sumo sumo-tools sumo-doc

# Or build from source for exact version
wget https://github.com/eclipse-sumo/sumo/archive/refs/tags/v1_20_0.tar.gz
tar xzf v1_20_0.tar.gz
cd sumo-1_20_0
mkdir build && cd build
cmake ..
make -j$(nproc)
sudo make install

# Set environment
export SUMO_HOME=/usr/share/sumo
```

#### Windows:
1. Download SUMO 1.20.0 installer from [sumo.dlr.de](https://sumo.dlr.de/docs/Downloads.php)
2. Run the installer
3. Set `SUMO_HOME` environment variable to the installation directory

### 3. Veins 5.3.1 Installation

```bash
# Clone Veins 5.3.1
git clone -b veins-5.3.1 https://github.com/sommer/veins.git
cd veins

# Build Veins
./configure
make -j$(nproc)

# Verify build
ls src/veins/libveins.so  # Should exist
```

### 4. Python Environment Setup

```bash
# Create virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate  # Linux
# or: venv\Scripts\activate  # Windows

# Install dependencies
pip install pandas numpy matplotlib seaborn pycryptodome
```

---

## Workspace Setup

### 1. Import Project into OMNeT++ IDE

1. Open OMNeT++ IDE: `omnetpp`
2. File → Import → General → Existing Projects into Workspace
3. Select the `vanet-sybil-detection` directory
4. Click Finish

### 2. Configure Project Dependencies

1. Right-click project → Properties → Project References
2. Check the `veins` project
3. Apply and Close

### 3. Configure NED Paths

1. Right-click project → Properties → OMNeT++ → NED Source Folders
2. Add: `omnetpp` folder
3. Also ensure Veins NED path is included: `${VEINS_DIR}/src/veins`

### 4. Configure Build

1. Right-click project → Properties → C/C++ Build → Settings
2. Under GCC C++ Compiler → Includes:
   - Add: `${VEINS_DIR}/src`
3. Under GCC C++ Linker → Libraries:
   - Add library: `veins`
   - Add library search path: `${VEINS_DIR}/src`

---

## Building the Project

### Using Makefile:
```bash
cd vanet-sybil-detection

# Build OMNeT++ modules
make all

# Or manually:
cd omnetpp
opp_makemake -f --deep -I../../veins/src -L../../veins/src -lveins
make
```

### Using OMNeT++ IDE:
1. Right-click project → Build Project
2. Check the Console view for build output

---

## Running the Simulation

### Option 1: Full Simulation (SUMO + OMNeT++ + Veins)

#### Step 1: Start Veins Launch Daemon
```bash
cd /path/to/veins
python3 sumo-launchd.py -vv -c sumo
```

#### Step 2: Run OMNeT++ Simulation
```bash
cd vanet-sybil-detection/omnetpp
opp_run -r 0 -n ".:../../veins/src/veins" -l ../../veins/src/veins omnetpp.ini
```

Or use the Makefile:
```bash
make run        # GUI mode
make run-cmdenv # Command-line mode
```

### Option 2: Python Pipeline Only (Standalone)

The Python pipeline generates simulated data internally and can run without SUMO/OMNeT++:

```bash
cd vanet-sybil-detection/python
python main.py
```

This will:
1. Generate vehicle data for all 7 densities (50–350)
2. Compute VDF challenges and responses
3. Calculate suspicion scores and threshold
4. Classify vehicles as Sybil or Genuine
5. Compute performance metrics
6. Generate all 10 graphs
7. Save results to CSV and JSON

---

## SUMO Configuration

### Network File (`sumo/map.net.xml`)
- 5×5 grid of junctions
- 200m between junctions
- Centered at (500, 500) — RSU location
- Total area: ~800m × 800m

### Route File (`sumo/vehicles.rou.xml`)
- Up to 350 vehicles with staggered departures
- 8 different routes passing through the center
- Vehicle type: car (maxSpeed=20 m/s, accel=2.6, decel=4.5)

### Simulation Config (`sumo/simulation.sumocfg`)
- Duration: 300 seconds
- Step length: 0.1 seconds

---

## Veins Configuration

### TraCI Bridge (`veins/veins_config.xml`)
- Copies SUMO files to working directory
- Links `simulation.sumocfg` as config file
- TraCIScenarioManagerLaunchd manages the connection

---

## Output Files

### CSV Outputs

#### `data/vehicle_data.csv`
| Column | Description |
|--------|-------------|
| Vehicle_ID | Unique vehicle identifier (V1, V2, ...) |
| Timestamp | Simulation time (seconds) |
| Position_X | X coordinate from mobility model |
| Position_Y | Y coordinate from mobility model |
| Speed | Vehicle speed (m/s) |
| RSU_ID | Associated RSU identifier |
| Vehicle_Status | Ground truth: Genuine or Sybil |

#### `data/vdf_data.csv`
| Column | Description |
|--------|-------------|
| Vehicle_ID | Unique vehicle identifier |
| Fog_ID | Fog node identifier (F1) |
| Timestamp | Challenge timestamp |
| Nonce | Random nonce for this round |
| Challenge_Hash | SHA-256 hash output (hex) |
| Expected_Response | Fog Node's computed y = x^t mod N |
| Received_Response | Vehicle's computed y |
| Response_Time | Time taken to solve VDF (seconds) |

#### `outputs/results.csv`
| Column | Description |
|--------|-------------|
| Vehicle_Density | Number of vehicles (50–350) |
| Random_Seed | Seed used for Sybil assignment |
| Sybil_Vehicle_IDs | Semicolon-separated Sybil IDs |
| Detection_Accuracy | (TP+TN)/(TP+TN+FP+FN) |
| Precision | TP/(TP+FP) |
| Recall | TP/(TP+FN) |
| F1_Score | 2×P×R/(P+R) |
| Detection_Delay | Average detection delay (sec) |
| PDR | Packet Delivery Ratio |
| Throughput | Data throughput (bytes/sec) |
| Communication_Overhead | Total communication cost (bytes) |
| Avg_Suspicion_Score | Mean suspicion score |
| Num_Detected_Sybil | Count of detected Sybil nodes |

### Graph Outputs (`outputs/graphs/`)

1. `detection_accuracy.png` — Detection Accuracy vs Vehicle Density
2. `precision.png` — Precision vs Vehicle Density
3. `recall.png` — Recall vs Vehicle Density
4. `f1_score.png` — F1-Score vs Vehicle Density
5. `detection_delay.png` — Detection Delay vs Vehicle Density
6. `pdr.png` — Packet Delivery Ratio vs Vehicle Density
7. `throughput.png` — Throughput vs Vehicle Density
8. `communication_overhead.png` — Communication Overhead vs Vehicle Density
9. `avg_suspicion_score.png` — Average Suspicion Score vs Vehicle Density
10. `num_detected_sybil.png` — Number of Detected Sybil Nodes vs Vehicle Density

### Reproducibility Log (`outputs/sybil_assignment_log.json`)
Contains the random seed and selected Sybil IDs for each run, enabling exact reproduction of experiments.

---

## Performance Metrics

| Metric | Formula | Description |
|--------|---------|-------------|
| **Detection Accuracy** | (TP+TN)/(TP+TN+FP+FN) | Overall correctness |
| **Precision** | TP/(TP+FP) | Among detected Sybil, how many are real Sybil |
| **Recall** | TP/(TP+FN) | Among real Sybil, how many were detected |
| **F1-Score** | 2×P×R/(P+R) | Harmonic mean of Precision and Recall |
| **Detection Delay** | Avg time to classify | Responsiveness of detection |
| **PDR** | Received/Sent | Network reliability |
| **Throughput** | Data/Time | Network capacity utilization |
| **Comm. Overhead** | Total bytes exchanged | Communication cost |

---

## Troubleshooting Guide

### Common OMNeT++ Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `NED type not found` | Missing NED path | Add Veins NED path in project settings |
| `Cannot find module type` | Wrong module reference in INI | Verify `*.node[*].applType` matches NED |
| `Undefined symbol: veins::*` | Missing Veins library | Link `-lveins` and set library path |
| `msg compiler error` | Wrong MSG format | Ensure MSG6 format for OMNeT++ 6.x |

### Common Veins Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `Connection refused (port 9999)` | SUMO launch daemon not running | Start `sumo-launchd.py` first |
| `TraCI: command not supported` | SUMO version mismatch | Use SUMO 1.20.0 (TraCI API v21) |
| `No vehicles in simulation` | Route file issue | Check edge IDs match network file |

### Common SUMO Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `Edge not found` | Route references invalid edge | Verify edge IDs in `.rou.xml` match `.net.xml` |
| `Vehicle departs too late` | End time too short | Increase `<end>` in `.sumocfg` |
| `Schema validation error` | Invalid XML structure | Set `<xml-validation value="never"/>` |

### Common Build Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `messages_m.h: No such file` | MSG not compiled | Run `opp_msgc messages.msg` first |
| `C++14 features unavailable` | Old compiler | Update GCC to 9+ |
| `multiple definition of...` | Header included twice | Check `#ifndef` guards |

### Common NED Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `Package mismatch` | Wrong package declaration | Match NED `package` to folder structure |
| `Unknown module type` | Import missing | Add correct `import` statement |
| `Gate not connected` | Gate mismatch | Use `connections allowunconnected` |

### Runtime Debugging

1. **Enable verbose logging**: Set `*.*.cmdenv-log-level = detail` in `omnetpp.ini`
2. **Check TraCI connection**: Verify SUMO is running on port 9999
3. **Inspect vehicle data**: Check `data/vehicle_data.csv` for reasonable values
4. **Validate scores**: Check that suspicion scores are between 0 and 1

---

## Validation Checklist

- [ ] OMNeT++ 6.0.2 installed and in PATH
- [ ] SUMO 1.20.0 installed and `SUMO_HOME` set
- [ ] Veins 5.3.1 built successfully
- [ ] Python 3.10+ with all dependencies installed
- [ ] Project builds without errors (`make all`)
- [ ] SUMO launch daemon starts (`sumo-launchd.py`)
- [ ] OMNeT++ simulation runs without crashes
- [ ] Python pipeline completes (`python main.py`)
- [ ] All 10 graphs generated in `outputs/graphs/`
- [ ] `results.csv` contains data for all 7 densities
- [ ] `sybil_assignment_log.json` has reproducibility data
- [ ] Sybil assignment is random (not sequential)
- [ ] VDF formula: `y = x^t mod N` with `t=5`, `N=1009`
- [ ] Challenge: `x = SHA256(Fog_ID || Timestamp || Nonce || Vehicle_ID || t)`
- [ ] Suspicion Score: `0.5 × VDF_Score + 0.5 × Spatial_Score`
- [ ] Threshold: Average of all suspicion scores
- [ ] Ground truth labels isolated from detection logic

---

## Expected Results

The detection system should achieve:
- **Detection Accuracy**: 85–95% across vehicle densities
- **Precision**: 70–90% (varies with density)
- **Recall**: 75–95% (Sybil nodes detected)
- **F1-Score**: 75–90%
- **Communication Overhead**: Increases linearly with vehicle density

---

## Reproducibility Instructions

### Reproducing a Specific Run

1. Find the `random_seed` for the target run in `outputs/sybil_assignment_log.json`
2. Use the seed to regenerate the exact Sybil assignment:

```python
import random

seed = 2847361024  # From the log
vehicle_ids = [f"V{i}" for i in range(1, 51)]  # For 50 vehicles
sybil_count = 5

rng = random.Random(seed)
sybil_ids = rng.sample(vehicle_ids, sybil_count)
print(sybil_ids)  # Must match the logged Sybil IDs exactly
```

3. Verify the output matches `sybil_vehicle_ids` in the log.

---

## GitHub Publication

### Initialize and Push to GitHub

```bash
cd vanet-sybil-detection

# Initialize Git
git init
git add .
git commit -m "Initial VANET Sybil Detection Implementation"

# Create branch and push
git branch -M main
git remote add origin https://github.com/srivallisv/vanet-sybil-detection.git
git push -u origin main
```

### Creating the GitHub Repository

1. Go to [github.com/new](https://github.com/new)
2. Repository name: `vanet-sybil-detection`
3. Description: "VANET Sybil Attack Detection using VDF and Spatial Scoring"
4. Visibility: Public (or Private)
5. Do NOT initialize with README (we already have one)
6. Click "Create repository"
7. Follow the push instructions above

---

## Dependencies Summary

### OMNeT++ / C++
- OMNeT++ 6.0.2 (simulation framework)
- Veins 5.3.1 (VANET framework)
- SUMO 1.20.0 (traffic simulator)
- GCC 9+ or Clang 10+ (C++14 compiler)

### Python
```
pandas>=1.5
numpy>=1.23
matplotlib>=3.6
seaborn>=0.12
pycryptodome>=3.15
```

Install all Python dependencies:
```bash
pip install pandas numpy matplotlib seaborn pycryptodome
```

---

## License

This project is developed for academic research purposes.

---

## Authors

- **GitHub**: [srivallisv](https://github.com/srivallisv)

---

## References

- Verifiable Delay Functions (VDF) — Boneh et al.
- VANET Security — Sybil Attack Detection Mechanisms
- SUMO Traffic Simulator — [sumo.dlr.de](https://sumo.dlr.de)
- OMNeT++ — [omnetpp.org](https://omnetpp.org)
- Veins — [veins.car2x.org](https://veins.car2x.org)
