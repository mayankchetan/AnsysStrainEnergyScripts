#!/bin/bash
# Test script for strain energy analysis on benchmark case

echo "=============================================="
echo "Testing Strain Energy Analysis Tool"
echo "=============================================="
echo ""

# Set paths
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
RESULTS_FOLDER="/projects/stable/mchetan/impact/ansys/winAnsysAnalysis/barSCBenchmark"

echo "Script directory: $SCRIPT_DIR"
echo "Results folder: $RESULTS_FOLDER"
echo ""

# Check if results folder exists
if [ ! -d "$RESULTS_FOLDER" ]; then
    echo "ERROR: Results folder not found: $RESULTS_FOLDER"
    exit 1
fi

# Check for required files
echo "Checking for required files..."
if [ ! -f "$RESULTS_FOLDER/file.rst" ]; then
    echo "ERROR: file.rst not found"
    exit 1
fi
echo "  ✓ file.rst found"

if [ ! -f "$RESULTS_FOLDER/file.db" ]; then
    echo "ERROR: file.db not found"
    exit 1
fi
echo "  ✓ file.db found"

# Find input file
INP_FILE=$(ls $RESULTS_FOLDER/*.inp 2>/dev/null | head -1)
if [ -z "$INP_FILE" ]; then
    echo "ERROR: No .inp file found"
    exit 1
fi
echo "  ✓ $(basename $INP_FILE) found"
echo ""

# Activate conda environment
echo "Activating conda environment..."
source activate /kfs2/projects/stable/mchetan/env/pyAnsysEnv
echo ""

# Run the analysis
echo "Starting analysis (processing first 3 modes only for testing)..."
echo ""

python3 $SCRIPT_DIR/strain_energy_analysis.py \
    --results-folder "$RESULTS_FOLDER" \
    --start-mode 7 \
    --end-mode 9 \
    --ansys-path /nopt/nrel/apps/software/ansys/25.2/v252/ansys/bin/ansys252

EXIT_CODE=$?

echo ""
if [ $EXIT_CODE -eq 0 ]; then
    echo "=============================================="
    echo "✓ Test completed successfully!"
    echo "=============================================="
    echo ""
    echo "Check results in: $RESULTS_FOLDER/pyprocess/"
    ls -lh $RESULTS_FOLDER/pyprocess/
else
    echo "=============================================="
    echo "✗ Test failed with exit code: $EXIT_CODE"
    echo "=============================================="
fi

exit $EXIT_CODE
