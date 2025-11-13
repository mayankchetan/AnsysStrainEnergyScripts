# ANSYS Python Processing Suite

Comprehensive Python toolkit for ANSYS modal analysis processing, strain energy analysis, and 3D visualization with full ACP composite support.

## 📦 Suite Overview

This suite contains three integrated Python tools that work together to provide complete analysis and visualization capabilities for ANSYS modal analysis results:

### 🔬 strain_energy_analysis.py
**Core strain energy extraction and analysis tool**
- MAPDL-based material detection with section processing
- Multi-mode batch processing with ACP composite support
- Comprehensive CSV output with energy distributions

### 📊 benchmark_comparison.py
**Validation and benchmarking tool**
- Compares analysis results against reference YAML benchmarks
- Interactive HTML reports with Plotly visualizations
- Statistical analysis and difference reporting

### 🎨 visualize_ansys_model.py  
**3D model visualization and coordinate system analysis**
- Material-based element coloring with PyVista
- Interactive 3D visualization with coordinate system triads
- Integrates with strain_energy_analysis for consistency



## 🚀 Key Features

### 🔧 **Unified Architecture**
- **Shared MAPDL functions** - All tools use identical material extraction and session management
- **ACP composite processing** - Section material overrides handled consistently across all tools  
- **Large model support** - Tested on 150k+ element models with optimized processing
- **Production ready** - Comprehensive error handling and validation capabilities

### 🎯 **Advanced Capabilities**
- **Material-based analysis** - Automatic detection with section processing for composites
- **Interactive visualization** - 3D models with coordinate systems and material coloring
- **Benchmark validation** - Statistical comparison against reference data with HTML reports
- **Multi-coordinate systems** - Global and element-local analysis with validation

## Quick Start

## Installation

```bash

# Ensure Ansys environment is loaded```bash

module load ansys/2025R2# Install dependencies

pip install -r requirements.txt

# Run analysis on benchmark case

python3 strain_energy_analysis.py \# Ensure Ansys environment is loaded

    --results-folder /projects/stable/mchetan/impact/ansys/winAnsysAnalysis/barSCBenchmark \module load ansys/2025R2

    --start-mode 7 \

    --end-mode 30# Activate conda environment (if using)

```conda activate /path/to/pyAnsysEnv

```

## Installation

## Usage

```bash

# Install Python dependencies### Basic Usage

pip install -r requirements.txt

```bash

# Requirements:python strain_energy_analysis.py --results-folder /path/to/results

# - ansys-mapdl-core>=0.68.0```

# - numpy, pandas

# - Access to Ansys 2025R2### Advanced Options

```

```bash

## Usagepython strain_energy_analysis.py \

    --results-folder /path/to/results \

### Basic Usage    --ansys-path /nopt/nrel/apps/software/ansys/25.2/v252/ansys/bin/ansys252 \

```bash    --results-file file.rst \

python3 strain_energy_analysis.py --results-folder /path/to/results    --db-file file.db \

```    --start-mode 7 \

    --end-mode 30 \

### Full Options    --debug

```bash```

python3 strain_energy_analysis.py \

    --results-folder /path/to/results \### Parameters

    --ansys-path /nopt/nrel/apps/software/ansys/25.2/v252/ansys/bin/ansys252 \

    --results-file file.rst \- `--results-folder`: **(Required)** Path to folder containing APDL results

    --db-file file.db \- `--ansys-path`: Path to Ansys executable (default: 2025 R2 location)

    --start-mode 7 \- `--results-file`: Results file name (default: `file.rst`)

    --end-mode 30 \- `--db-file`: Database file name (default: `file.db`)

    --debug- `--start-mode`: First mode to process (default: 7, skipping 6 rigid body modes)

```- `--end-mode`: Last mode to process (default: all available modes)

- `--debug`: Enable verbose debugging output

### Parameters

- `--results-folder` **(Required)**: Path to folder with .rst and .db files## Input Files Required

- `--ansys-path`: Ansys executable path (default: 2025R2 location)  

- `--results-file`: Results filename (default: `file.rst`)The results folder must contain:

- `--db-file`: Database filename (default: `file.db`)1. **file.rst** - Ansys results file with modal solution

- `--start-mode`: First mode to process (default: 7)2. **file.db** - Ansys database file with model geometry

- `--end-mode`: Last mode to process (default: all available)

- `--debug`: Enable detailed debugging output**Note**: No input deck required - materials are extracted directly from MAPDL database.



## Required Files## Output



Your results folder must contain:Results are saved in `<results-folder>/pyprocess/`:

- **file.rst** - Ansys results file with modal solution

- **file.db** - Ansys database file with model geometry### CSV Files



**No input deck required** - all material information extracted from MAPDL database.1. **strain_energy_results.csv** - Complete energy analysis results

   - Columns: material_id, material_name, total_energy, energy_fraction, 

## How It Works     energy_X, energy_Y, energy_Z, energy_YZ, energy_XZ, energy_XY, 

     num_elements, total_volume, mode, frequency_hz, coordinate_system

### 1. Material Detection

- Uses `mapdl.get_value('MAT', 0, 'COUNT')` to get accurate material count2. **mode_summary.csv** - Summary statistics per mode

- Extracts material names from MAPDL database   - Columns: mode, frequency_hz, total_energy, num_elements, total_volume

- Identifies constraint elements (MAT > material_count) for filtering

## Methodology

### 2. ACP Section Processing  

- Processes all elements to check for section assignments### Material Detection

- Maps section material overrides (e.g., sections 11-26 → materials 9-10)

- Handles cases where base materials are display-only and sections contain real propertiesThe script uses **MAPDL-based material detection** rather than input file parsing:



### 3. Strain Energy Calculation1. **Material Count**: `mapdl.get_value('MAT', 0, 'COUNT')` gets total defined materials

```2. **Material Names**: Extracted from MAPDL database using MP commands

Energy_density = 0.5 × Σ(σᵢ × εᵢ)    [i = X, Y, Z, XY, YZ, XZ]3. **Section Processing**: Handles ACP composite sections that override base materials

Energy_element = Energy_density × Volume     - Processes all 158k+ elements to check for section assignments

Energy_material = Σ(Energy_element)   [all elements of that material]   - Maps section material overrides (e.g., sections 11-26 → materials 9-10)

```   - Provides effective material mapping including section overrides



### 4. Filtering & Validation### ACP Composite Handling

- Excludes elements with invalid volumes

- Filters constraint elements (typically MAT 28+)For models with ACP (Ansys Composite PrepPost):

- Validates results with debug statistics- Base materials (1-8) may be display materials only

- **Sections override base materials** with actual composite properties

## Output Files- Script processes all element sections to find effective materials

- Example: Elements with MAT=5 + SECNUM=11 → effective material 9

Results saved to `<results-folder>/pyprocess/`:

### Strain Energy Calculation

### strain_energy_results.csv

Complete energy analysis with columns:Strain energy is calculated using the classical formula:

- `material_id`, `material_name`: Material identification

- `total_energy`, `energy_fraction`: Total and relative energy```

- `energy_X`, `energy_Y`, `energy_Z`: Directional componentsEnergy_density = 0.5 * Σ(σᵢ * εᵢ)

- `energy_YZ`, `energy_XZ`, `energy_XY`: Shear components  Energy_element = Energy_density * Volume

- `num_elements`, `total_volume`: Element counts and volumes```

- `mode`, `frequency_hz`: Mode information

- `coordinate_system`: Global or element-local coordinatesWhere:

- σᵢ = stress components (SX, SY, SZ, SXY, SYZ, SXZ)

### mode_summary.csv- εᵢ = elastic strain components (EX, EY, EZ, EXY, EYZ, EXZ)

Per-mode summary with total energy, frequency, element counts- Volume = element volume



## Benchmark Results### Material Filtering



**Test Case**: barSCBenchmark (158,240 elements, modes 7-30)- Automatically identifies real materials vs. constraint elements

- Filters out elements with invalid volumes (contact elements, etc.)

### Material Distribution Found:- Only real materials (MAT ≤ num_materials) are included in analysis

```- **Constraint materials** (typically MAT 28+) are automatically excluded

Material definitions (MAT 1-10):

    MAT 1-4: Adhesive materials (1032 elements each)## Example: Benchmark Case

    MAT 5-8: Base GFRP materials (replaced by sections)  

    MAT 9-10: ACP composite materials (from sections)```bash

python strain_energy_analysis.py \

Effective Material Usage:    --results-folder /projects/stable/mchetan/impact/ansys/winAnsysAnalysis/barSCBenchmark \

    Materials 1-4: 4,128 elements (Adhesives, ~0.5% energy each)    --start-mode 7 \

    Material 9: 41,280 elements (26.1%, ACP Composite A)    --end-mode 30

    Material 10: 52,288 elements (33.0%, ACP Composite B)```

    Materials 28-35: Constraint elements (filtered out)

```**Results from successful run (modes 7-30):**



### Energy Distribution Across Frequency:```

```Material definitions (MAT 1-10):

Mode  7 (59.8 Hz):  Material 9 = 11.2%, Material 10 = 88.3%    MAT 1: Material_1    MAT 6: Material_6

Mode 13 (198.4 Hz): Material 9 = 54.8%, Material 10 = 44.7%  ← Peak Material 9    MAT 2: Material_2    MAT 7: Material_7  

Mode 30 (299.3 Hz): Material 9 = 50.8%, Material 10 = 48.7%    MAT 3: Material_3    MAT 8: Material_8

    MAT 4: Material_4    MAT 9: Material_9

Energy Growth: 70.3 kJ → 1556.0 kJ (22× increase across frequency spectrum)    MAT 5: Material_5    MAT 10: Material_10

```

Found 20 unique sections with materials 9-10

## Debug ModeElement count per effective material:

    Material 1-4: 1032 elements each (Adhesives, ~0.7% each)

Enable with `--debug` for detailed output:    Material 9: 41280 elements (26.1% - ACP Composite)

```bash    Material 10: 52288 elements (33.0% - ACP Composite)

python3 strain_energy_analysis.py --results-folder /path/to/results --debug    Materials 28-35: Constraint elements (filtered out)

```

Energy Distribution Analysis:

Shows:    Mode 7 (59.8 Hz): Material 9 = 11.2%, Material 10 = 88.3%

- Section processing details for all 158k elements    Mode 13 (198.4 Hz): Material 9 = 54.8%, Material 10 = 44.7% (Peak Material 9)

- Material mapping from sections to effective materials    Mode 30 (299.3 Hz): Material 9 = 50.8%, Material 10 = 48.7%

- Element filtering statistics    

- Progress indicators for long operations    Energy Growth: 70.3 kJ → 1556.0 kJ (22x increase across frequency range)

```

## Performance

## Notes

**Typical Processing Times** (HPC node):

- Material detection: ~10 seconds- **Processing Time**: Large models may take significant time (minutes per mode)

- Section processing: ~2-3 minutes (158k elements)  - **Memory**: Ensure sufficient memory for large result files

- Per mode analysis: ~10-15 seconds- **Rigid Body Modes**: Default starts at mode 7 to skip typical 6 rigid body modes

- **Total for 24 modes**: ~8-10 minutes- **Parallel Processing**: Currently serial; parallel implementation possible for future



**Memory Requirements**:## Troubleshooting

- ~2-4 GB RAM for large models (stress/strain arrays)

- Temporary MAPDL session files### "No .inp file found"

- Ensure the APDL input deck is in the results folder

## Troubleshooting- Or specify explicitly with `--input-file`



### MAPDL Connection Issues### "Failed to parse material information"

```bash- Check that input deck contains MAT and ESYS commands

# Verify Ansys module is loaded- Verify input deck format matches Workbench APDL export

module load ansys/2025R2

### MAPDL connection issues

# Check Ansys path- Verify Ansys installation path

ls -la /nopt/nrel/apps/software/ansys/25.2/v252/ansys/bin/ansys252- Check Ansys license availability

- Ensure sufficient system resources

# Verify license

ansys -check## Based On

```

This implementation is based on the approach from:

### Section Processing Problems- `/projects/stable/mchetan/tools/blade-damping/coupons/ansys-energy/read_energy.py`

- Use `--debug` to see section processing details

- Check if `mapdl.slist()` shows section definitionsSimplified and extended for:

- Verify sections have valid material assignments- Multi-mode processing

- Dual coordinate system analysis

### Memory/Performance Issues  - Automated material parsing

- Large models may need more RAM- Structured CSV output

- Use `--debug` to monitor progress
- Consider processing fewer modes per run

## Development History

**Current Implementation** (Nov 2025):
- ✅ MAPDL-based material detection (replaces input file parsing)
- ✅ Full ACP section processing with material override mapping
- ✅ Multi-mode batch processing with progress indicators
- ✅ Comprehensive debug and validation system
- ✅ Successfully tested on 158k element models

**Evolved from**: `/projects/stable/mchetan/tools/blade-damping/coupons/ansys-energy/read_energy.py`

**Key Improvements**:
- Eliminated input file dependency (MAPDL-only approach)
- Added ACP composite section support
- Implemented robust element filtering
- Added comprehensive debugging capabilities
- Optimized for large model processing

## Validation Status

✅ **Tested and validated** on barSCBenchmark:
- 158,240 elements across 10 materials  
- 30 modal frequencies (59.8 - 299.3 Hz)
- ACP sections properly mapped to materials 9-10
- Energy conservation verified across all modes
- Material distribution trends validated across frequency spectrum

This tool is production-ready for strain energy analysis of complex composite structures with ACP preprocessing.