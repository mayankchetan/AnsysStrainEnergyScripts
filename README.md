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

## 🚀 Quick Start

### Installation

```bash
# Load ANSYS environment
module load ansys/2025R2

# Activate Python environment (if using conda)
conda activate /projects/stable/mchetan/env/pyAnsysEnv

# Verify dependencies (should already be installed)
# - ansys-mapdl-core>=0.68.0
# - pyvista>=0.46.0  
# - plotly, pandas, numpy
```

### Complete Analysis Workflow

```bash
# 1. Extract strain energy (all modes)
python strain_energy_analysis.py \
    --results-folder /projects/stable/mchetan/impact/ansys/winAnsysAnalysis/barSCBenchmark \
    --start-mode 7 --end-mode 30

# 2. Create 3D visualization
python visualize_ansys_model.py \
    --results-folder /projects/stable/mchetan/impact/ansys/winAnsysAnalysis/barSCBenchmark \
    --z-min -10 --z-max 0

# 3. Compare against benchmarks (if available)
python benchmark_comparison.py \
    --results-csv barSCBenchmark/pyprocess/strain_energy_results.csv \
    --reference-yaml reference_benchmark.yaml
```

## 📚 Detailed Tool Documentation

---

## 🔬 strain_energy_analysis.py

### Purpose
Extracts strain energy distribution from ANSYS modal analysis results with full ACP composite section support.

### Key Features
- **MAPDL-based material detection** - Direct database queries, no input file parsing needed
- **ACP section processing** - Handles composite sections that override base materials
- **Multi-mode batch processing** - Efficiently processes multiple modes with progress tracking
- **Element filtering** - Automatically excludes constraint elements and invalid volumes
- **Dual coordinate systems** - Calculates energies in both global and element-local coordinates

### Usage

#### Basic Usage
```bash
python strain_energy_analysis.py --results-folder /path/to/results
```

#### Advanced Options
```bash
python strain_energy_analysis.py \
    --results-folder /path/to/results \
    --ansys-path /nopt/nrel/apps/software/ansys/25.2/v252/ansys/bin/ansys252 \
    --results-file file.rst \
    --db-file file.db \
    --start-mode 7 \
    --end-mode 30 \
    --debug
```

### Parameters
- `--results-folder`: **(Required)** Path to folder containing APDL results
- `--ansys-path`: Path to Ansys executable (default: 2025 R2 location)
- `--results-file`: Results file name (default: `file.rst`)
- `--db-file`: Database file name (default: `file.db`)
- `--start-mode`: First mode to process (default: 7, skipping 6 rigid body modes)
- `--end-mode`: Last mode to process (default: all available modes)
- `--debug`: Enable verbose debugging output

### Input Requirements
The results folder must contain:
1. **file.rst** - ANSYS results file with modal solution
2. **file.db** - ANSYS database file with model geometry

**Note**: No input deck required - materials are extracted directly from MAPDL database.

### Output Files
Results saved to `<results-folder>/pyprocess/`:

#### strain_energy_results.csv
Complete energy analysis with columns:
- `material_id`, `material_name`: Material identification
- `total_energy`, `energy_fraction`: Total and relative energy
- `energy_X`, `energy_Y`, `energy_Z`: Directional components
- `energy_YZ`, `energy_XZ`, `energy_XY`: Shear components  
- `num_elements`, `total_volume`: Element counts and volumes
- `mode`, `frequency_hz`: Mode information
- `coordinate_system`: Global or element-local coordinates

#### mode_summary.csv
Per-mode summary with total energy, frequency, element counts.

### Material Processing
The script uses **MAPDL-based material detection**:

1. **Material Count**: `mapdl.get_value('MAT', 0, 'COUNT')` gets total defined materials
2. **Material Names**: Extracted from MAPDL database 
3. **Section Processing**: Handles ACP composite sections that override base materials
   - Processes all elements to check for section assignments
   - Maps section material overrides (e.g., sections 11-26 → materials 9-10)
   - Provides effective material mapping including section overrides

### ACP Composite Handling
For models with ACP (ANSYS Composite PrepPost):
- Base materials (1-8) may be display materials only
- **Sections override base materials** with actual composite properties
- Script processes all element sections to find effective materials
- Example: Elements with MAT=5 + SECNUM=11 → effective material 9

### Performance
**Typical Processing Times** (HPC node):
- Material detection: ~10 seconds
- Section processing: ~2-3 minutes (158k elements)  
- Per mode analysis: ~10-15 seconds
- **Total for 24 modes**: ~8-10 minutes

---

## 🎨 visualize_ansys_model.py

### Purpose
Creates interactive 3D visualizations of ANSYS models with material-based coloring and coordinate system analysis.

### Key Features
- **Material-based element coloring** - Different colors for each material type
- **Z-range filtering** - Visualize elements in specific Z coordinate ranges
- **Coordinate system triads** - Shows element-local coordinate systems with RGB axes
- **Interactive 3D output** - HTML files for browser-based exploration
- **Integration consistency** - Uses same material extraction functions as strain_energy_analysis

### Usage

#### Basic Usage
```bash
python visualize_ansys_model.py \
    --results-folder /path/to/results
```

#### Advanced Options
```bash
python visualize_ansys_model.py \
    --results-folder /path/to/results \
    --z-min -10.0 \
    --z-max 0.0 \
    --max-elements 500 \
    --interactive
```

### Parameters
- `--results-folder`: Path to folder containing APDL results
- `--ansys-path`: Path to Ansys executable
- `--db-file`: Database file name (default: `file.db`)
- `--z-min`: Minimum Z coordinate for element selection (default: -10.0)
- `--z-max`: Maximum Z coordinate for element selection (default: 0.0)
- `--max-elements`: Maximum elements to visualize (default: all in Z range)
- `--interactive`: Show interactive plot window (default: save files only)

### Output Files
Results saved to `viz_outputs/`:

1. **ansys_model_visualization.html** - Interactive 3D visualization for browsers
2. **ansys_model_visualization.png** - Static screenshot
3. **element_coordinate_systems.csv** - Coordinate system data for analyzed elements

### Visualization Features
- **Material coloring**: Each material gets a distinct color (red, blue, green, etc.)
- **Coordinate triads**: 100 randomly selected elements show RGB coordinate axes
  - Red = Element X-axis
  - Green = Element Y-axis  
  - Blue = Element Z-axis
- **Global reference**: Large coordinate system showing global axes
- **Element filtering**: Only solid elements (hexahedra, tetrahedra) are visualized
- **Volume filtering**: Automatically excludes zero-volume constraint elements

### Integration with strain_energy_analysis
The visualization tool imports and uses the following functions directly:
- `get_element_materials()`: Material extraction with section processing
- `get_material_info()`: Material information from MAPDL
- `extract_element_data()`: Element volume extraction for filtering
- `connect_to_mapdl()`: MAPDL session management
- `load_results()`: Model and results loading

This ensures **complete consistency** between visualization and analysis.

---

## 📊 benchmark_comparison.py

### Purpose
Compares strain energy analysis results against reference benchmark data with statistical analysis and interactive visualizations.

### Key Features
- **Mode name matching** - Matches analysis modes to reference modes by name
- **Statistical comparison** - Calculates absolute differences, RMS errors
- **Interactive plots** - Plotly-based HTML visualizations with hover data
- **Comprehensive reporting** - HTML reports with embedded plots and statistics
- **Material grouping** - Maps individual materials to benchmark categories

### Usage

```bash
python benchmark_comparison.py \
    --results-csv /path/to/strain_energy_results.csv \
    --reference-yaml /path/to/reference_benchmark.yaml \
    --output-dir benchmark_comparison
```

### Parameters
- `--results-csv`: **(Required)** Path to strain_energy_results.csv from analysis
- `--reference-yaml`: **(Required)** Path to reference benchmark YAML file
- `--output-dir`: Output directory for plots and reports (default: benchmark_comparison)

### Reference YAML Format
Expected structure:
```yaml
component_order: [11, 22, 33, 23, 13, 12]  # Stress/strain components
modes: ["Mode1", "Mode2", ...]              # Mode names for matching
adhesive: [[...], [...], ...]               # Energy fractions [6 components × N modes]
biaxial: [[...], [...], ...]                # Material 9 energy fractions  
uniaxial: [[...], [...], ...]               # Material 10 energy fractions
```

### Material Mapping
The tool automatically groups analysis materials to benchmark categories:
- **adhesive**: Materials 1-4 combined
- **biaxial**: Material 9 
- **uniaxial**: Material 10

### Output Files
Results saved to `<output-dir>/`:

1. **benchmark_comparison_report.html** - Main interactive report
2. **adhesive_comparison.html** - Adhesive material interactive plots
3. **biaxial_comparison.html** - Biaxial material interactive plots  
4. **uniaxial_comparison.html** - Uniaxial material interactive plots

### Statistical Metrics
For each material and component direction:
- **Maximum absolute difference**: Worst-case error across all modes
- **Mean absolute difference**: Average error across modes
- **RMS difference**: Root-mean-square error

### Assessment Criteria
- ✅ **EXCELLENT**: All differences < 0.001
- ✅ **GOOD**: All differences < 0.01  
- ⚠️ **ACCEPTABLE**: Some differences < 0.05
- ❌ **NEEDS INVESTIGATION**: Large differences > 0.05

---

## 🛠 System Requirements

### Environment Setup
```bash
# Required ANSYS environment
module load ansys/2025R2

# Python environment with required packages
conda activate /projects/stable/mchetan/env/pyAnsysEnv
```

### Dependencies
- **ansys-mapdl-core** >= 0.68.0
- **pyvista** >= 0.46.0 (for visualization)
- **plotly** (for interactive benchmark plots)
- **pandas**, **numpy** (data processing)
- **pyyaml** (configuration file parsing)

### Hardware Requirements
- **Memory**: 2-4 GB RAM for large models (150k+ elements)
- **Storage**: Temporary MAPDL session files require adequate disk space
- **Display**: X11 forwarding or headless environment for visualization

---

## 🧪 Validation Results

### Benchmark Case: barSCBenchmark
**Model Details:**
- Elements: 158,240 total
- Materials: 10 defined (MAT 1-10)
- Effective materials: 6 used (MAT 1-4, 9-10)
- Constraint elements: 60,544 (automatically filtered)

**Processing Results:**
```
Material Distribution:
  Materials 1-4: 1,032 elements each (Adhesives, ~0.7% energy each)
  Material 9: 41,280 elements (26.1% - ACP Composite A)
  Material 10: 52,288 elements (33.0% - ACP Composite B)

Energy Analysis (Modes 7-30):
  Frequency Range: 59.8 Hz → 299.3 Hz
  Energy Growth: 70.3 kJ → 1,556.0 kJ (22× increase)
  
Material Competition Across Frequency:
  Mode 7 (59.8 Hz): Material 9 = 11.2%, Material 10 = 88.3%
  Mode 13 (198.4 Hz): Material 9 = 54.8%, Material 10 = 44.7% (Peak for Mat 9)
  Mode 30 (299.3 Hz): Material 9 = 50.8%, Material 10 = 48.7%
```

**Performance Metrics:**
- Total processing time: 8-10 minutes (24 modes)
- Section processing: 20 unique sections identified
- Material mapping: All ACP sections correctly mapped to materials 9-10
- Visualization: 284 solid elements rendered with coordinate systems

---

## 🔧 Troubleshooting

### Common Issues

#### MAPDL Connection Problems
```bash
# Verify ANSYS installation
ls -la /nopt/nrel/apps/software/ansys/25.2/v252/ansys/bin/ansys252

# Check license availability
ansys -check

# Ensure module is loaded
module load ansys/2025R2
```

#### Memory/Performance Issues
- Large models may need more RAM allocation
- Use `--debug` to monitor progress and identify bottlenecks
- Consider processing fewer modes per run for very large models

#### Visualization Display Issues
- For headless environments, visualization automatically uses off-screen rendering
- Interactive mode requires X11 forwarding: `ssh -X username@host`
- HTML output works on any system for browser-based viewing

#### Material Processing Errors
- Use `--debug` to see detailed section processing
- Verify that model contains section definitions if ACP composites are expected
- Check that material assignments are valid in ANSYS model

### Debug Mode
Enable comprehensive logging:
```bash
python strain_energy_analysis.py --results-folder /path/to/results --debug
```

Shows:
- Section processing details for all elements
- Material mapping from sections to effective materials  
- Element filtering statistics
- Progress indicators for long operations

---

## 📈 Development History

### Current Implementation (November 2025)
- ✅ **Unified architecture** - All tools share common MAPDL functions
- ✅ **Interactive visualization** - 3D models with material coloring and coordinate systems
- ✅ **Benchmark validation** - Statistical comparison with interactive reports  
- ✅ **Production deployment** - Comprehensive error handling and documentation

### Evolution from Legacy Tools
**Base foundation**: `/projects/stable/mchetan/tools/blade-damping/coupons/ansys-energy/read_energy.py`

**Key improvements**:
- **Eliminated input file dependency** - MAPDL-only material extraction
- **Added ACP composite support** - Full section processing with overrides
- **Integrated visualization** - 3D models with coordinate system analysis
- **Enhanced validation** - Benchmark comparison with statistical analysis
- **Optimized performance** - Large model processing with progress indicators

### Architecture Benefits
1. **Consistency** - All tools use identical material extraction logic
2. **Maintainability** - Single source of truth for MAPDL operations  
3. **Extensibility** - Easy to add new analysis or visualization features
4. **Reliability** - Comprehensive validation and error handling

---

## 🎯 Production Status

### ✅ Ready for Production Use
- **Validated** on complex composite models (150k+ elements)
- **Performance tested** on HPC systems
- **Error handling** for common failure modes
- **Documentation** complete with examples and troubleshooting

### Typical Use Cases
- Modal analysis post-processing for composite structures
- Strain energy distribution analysis across frequency ranges
- Material contribution assessment in multi-material models
- Coordinate system validation and visualization
- Benchmark validation against reference data

### Next Steps (Optional Enhancements)
- Parallel processing for faster multi-mode analysis
- Additional output formats (HDF5, Parquet)
- Integration with other ANSYS analysis types
- Web-based dashboard for result exploration

**The suite is production-ready and actively used for composite structure analysis.**