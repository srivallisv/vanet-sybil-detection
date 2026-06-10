# ============================================
# VANET Sybil Attack Detection - Makefile
# ============================================
# Build system for OMNeT++ 6.0.2 + Veins 5.3.1
#
# Prerequisites:
#   - OMNeT++ 6.0.2 installed and in PATH
#   - Veins 5.3.1 built and available
#   - SUMO 1.20.0 installed and SUMO_HOME set
#
# Usage:
#   make all          - Build the OMNeT++ project
#   make clean        - Clean build artifacts
#   make run          - Run the simulation (GUI mode)
#   make run-cmdenv   - Run the simulation (command-line mode)
#   make python       - Run the Python pipeline
#   make graphs       - Generate graphs only
#   make cleandata    - Clean generated data files
# ============================================

# --- Configuration ---
# Adjust these paths to match your installation
VEINS_DIR ?= $(HOME)/src/veins
OMNETPP_DIR ?= $(HOME)/src/omnetpp

# Project directories
OMNETPP_SRC = omnetpp
PYTHON_SRC = python
SUMO_DIR = sumo
DATA_DIR = data
OUTPUT_DIR = outputs

# OMNeT++ tools
CXX = g++
MSGC = opp_msgc
MAKEMAKE = opp_makemake

# Compiler flags
CXXFLAGS = -std=c++14 -O2
INCLUDE_FLAGS = -I$(VEINS_DIR)/src -I$(OMNETPP_SRC)
LIBRARY_FLAGS = -L$(VEINS_DIR)/src -lveins

# --- Targets ---

.PHONY: all clean run run-cmdenv python graphs cleandata makefiles checkmsg

# Default target
all: makefiles
	cd $(OMNETPP_SRC) && $(MAKE)

# Generate Makefiles using opp_makemake
makefiles: checkmsg
	cd $(OMNETPP_SRC) && $(MAKEMAKE) -f --deep \
		-O out \
		-I$(VEINS_DIR)/src \
		-L$(VEINS_DIR)/src \
		-lveins \
		-KVEINS_PROJ=$(VEINS_DIR)

# Compile message files
checkmsg: $(OMNETPP_SRC)/messages_m.h $(OMNETPP_SRC)/messages_m.cc

$(OMNETPP_SRC)/messages_m.h $(OMNETPP_SRC)/messages_m.cc: $(OMNETPP_SRC)/messages.msg
	cd $(OMNETPP_SRC) && $(MSGC) messages.msg

# Run simulation in GUI mode
run:
	cd $(OMNETPP_SRC) && opp_run -r 0 -n ".:$(VEINS_DIR)/src/veins" \
		-l $(VEINS_DIR)/src/veins \
		omnetpp.ini

# Run simulation in command-line mode
run-cmdenv:
	cd $(OMNETPP_SRC) && opp_run -r 0 -u Cmdenv \
		-n ".:$(VEINS_DIR)/src/veins" \
		-l $(VEINS_DIR)/src/veins \
		omnetpp.ini

# Run Python pipeline
python:
	@echo "=== Running VANET Sybil Detection Python Pipeline ==="
	cd $(PYTHON_SRC) && python main.py

# Generate graphs only (requires existing results)
graphs:
	cd $(PYTHON_SRC) && python -c "from graphs import *; print('Graph module loaded successfully')"

# Clean OMNeT++ build artifacts
clean:
	cd $(OMNETPP_SRC) && $(MAKE) clean 2>/dev/null || true
	rm -f $(OMNETPP_SRC)/*_m.h $(OMNETPP_SRC)/*_m.cc
	rm -rf $(OMNETPP_SRC)/out

# Clean generated data
cleandata:
	rm -f $(DATA_DIR)/*.csv
	rm -f $(OUTPUT_DIR)/results.csv
	rm -f $(OUTPUT_DIR)/sybil_assignment_log.json
	rm -rf $(OUTPUT_DIR)/graphs/*.png

# Full clean
distclean: clean cleandata
	rm -f $(OMNETPP_SRC)/Makefile

# Help target
help:
	@echo "VANET Sybil Attack Detection - Build System"
	@echo "============================================"
	@echo ""
	@echo "Targets:"
	@echo "  all          - Build the OMNeT++ simulation project"
	@echo "  clean        - Remove OMNeT++ build artifacts"
	@echo "  run          - Run simulation in GUI mode"
	@echo "  run-cmdenv   - Run simulation in command-line mode"
	@echo "  python       - Run the Python analysis pipeline"
	@echo "  graphs       - Test graph generation module"
	@echo "  cleandata    - Remove generated CSV and PNG files"
	@echo "  distclean    - Full clean (build + data)"
	@echo "  help         - Show this help message"
	@echo ""
	@echo "Configuration:"
	@echo "  VEINS_DIR    - Path to Veins 5.3.1 (default: $(VEINS_DIR))"
	@echo "  OMNETPP_DIR  - Path to OMNeT++ 6.0.2 (default: $(OMNETPP_DIR))"
