# ANSYS Python Processing Suite - Agent Guide

## 🤖 LLM Agent Architecture Overview

This document provides comprehensive guidance for AI agents working with the ANSYS Python Processing Suite. Understanding this architecture is critical for maintaining, extending, or troubleshooting these tools.

## 📁 Codebase Structure

### Core Files
```
/projects/stable/mchetan/impact/pythonProcessing/
├── strain_energy_analysis.py      # Core analysis engine
├── visualize_ansys_model.py       # 3D visualization tool  
├── benchmark_comparison.py        # Validation and benchmarking
├── requirements.txt               # Python dependencies
├── README.md                      # User documentation
├── IMPLEMENTATION_STATUS.md       # Development status
└── viz_outputs/                   # Visualization output folder
    ├── ansys_model_visualization.html
    ├── ansys_model_visualization.png
    └── element_coordinate_systems.csv
```

### Output Structure
```
<results-folder>/
├── file.rst                      # ANSYS results file
├── file.db                       # ANSYS database file  
└── pyprocess/                     # Analysis outputs
    ├── strain_energy_results.csv
    └── mode_summary.csv
```

## 🧩 Architecture Patterns

### 1. Shared Function Architecture
**CRITICAL**: All tools import core functions from `strain_energy_analysis.py` to ensure consistency.

```python
# visualize_ansys_model.py imports from strain_energy_analysis.py
from strain_energy_analysis import (
    get_element_materials,      # Material extraction with sections
    get_material_info,          # Material information from MAPDL
    extract_element_data,       # Element data with volume filtering
    connect_to_mapdl,          # MAPDL session management
    load_results               # Model and results loading
)
```

**Key Principle**: Never duplicate MAPDL operations - always use shared functions.

### 2. Material Processing Chain
Understanding this chain is crucial for troubleshooting material-related issues:

```python
# Step 1: Get material definitions from MAPDL
material_info = get_material_info(mapdl)
# Returns: {'materials': [{'id': 1, 'name': 'Material_1'}, ...], 'num_materials': 10}

# Step 2: Get effective material assignments (with section overrides)  
element_materials = get_element_materials(mapdl, material_info, debug=False)
# Returns: {element_id: effective_material_id, ...}

# Step 3: Extract element data with filtering
stress, strain, volumes, material_ids = extract_element_data(mapdl, mode_num, element_materials)
# Returns: Arrays for stress, strain, volumes, and effective material IDs
```

### 3. Section Processing Logic
**ACP Composite Handling** - This is the most complex part of the system:

```python
def get_element_materials(mapdl, material_info, debug=False):
    """
    For each element:
    1. Get base material from mesh.material_type
    2. Get section number: mapdl.get('P_SEC', 'ELEM', eid, 'ATTR', 'SECNUM') 
    3. If secnum > 0:
       - Get section material: mapdl.slist(secnum, 'ALL')
       - Parse material from section definition
       - Use section material as effective material
    4. Otherwise use base material
    """
```

**Critical Understanding**: 
- Base materials (MAT 1-8) may be "display only" in ACP models
- **Sections override base materials** with actual composite properties
- Elements with SECNUM > 0 get their material from the section, not base material

### 4. Coordinate System Handling
The tools support dual coordinate systems:

```python
# Global coordinates (RSYS = 0)
stress_global, strain_global, volumes, mats = extract_element_data(mapdl, mode, materials, coord_system=0)

# Element-local coordinates (RSYS = -1) 
stress_local, strain_local, volumes, mats = extract_element_data(mapdl, mode, materials, coord_system=-1)
```

**Important**: Benchmark comparisons expect **element-local** coordinates.

## 🔧 Key Functions Reference

### strain_energy_analysis.py Core Functions

#### connect_to_mapdl(ansys_path)
```python
# Launches MAPDL session with path validation
# Returns: mapdl session object
# Used by: strain_energy_analysis.py, visualize_ansys_model.py
```

#### load_results(mapdl, results_folder, db_file, rst_file)  
```python
# Loads database and results file
# Sets up POST1 processor
# Used by: strain_energy_analysis.py, visualize_ansys_model.py
```

#### get_material_info(mapdl)
```python
# Queries MAPDL for material definitions
# Returns: {'materials': [...], 'num_materials': count}
# Key insight: Uses mapdl.get_value('MAT', 0, 'COUNT') for accurate count
```

#### get_element_materials(mapdl, material_info, debug=False)
```python
# MOST COMPLEX FUNCTION - handles ACP section processing
# Returns: {element_id: effective_material_id} mapping
# Critical for: All material-based analysis and visualization
```

#### extract_element_data(mapdl, mode_number, element_materials, coord_system=0)
```python
# Extracts stress, strain, volume for specified mode
# Applies element filtering (removes constraint elements)
# Returns: stress, strain, volumes, effective_material_ids arrays
```

### visualize_ansys_model.py Specific Functions

#### find_elements_in_z_range(pv_grid, mapdl, z_min, z_max, max_elements)
```python
# Filters elements by Z coordinate range
# Only processes solid elements (VTK types 10, 12, 13, 14)
# Uses extract_element_data() for volume filtering consistency
```

#### create_pyvista_visualization(pv_grid, selected_cell_ids, selected_element_ids, element_materials, material_color_map, interactive)
```python
# Creates 3D visualization with:
# - Material-based element coloring
# - 100 randomized coordinate system triads  
# - Global coordinate system reference
# Returns: plotter object and coordinate_systems list
```

### benchmark_comparison.py Specific Functions

#### calculate_directional_energy_fractions(df_local)
```python
# Converts analysis results to benchmark format
# Maps CSV columns to component indices:
# energy_X -> component 0 (11), energy_Y -> component 1 (22), etc.
# Calculates fractions relative to TOTAL MODAL ENERGY
```

## 🐛 Common Debugging Scenarios

### Material Processing Issues

**Symptom**: Wrong material counts or missing materials
```python
# Debug steps:
1. Enable debug mode: --debug
2. Check material_info output for accurate count
3. Verify section processing finds expected sections
4. Check element_materials mapping for ACP overrides
```

**Symptom**: Sections not processed correctly
```python
# Investigate:
1. mapdl.slist(secnum, 'ALL') output format
2. parse_section_material() regex matching
3. Section material assignments in section_materials dict
```

### Visualization Issues

**Symptom**: No elements shown or wrong materials displayed
```python
# Check:
1. Z-range filtering: find_elements_in_z_range() output
2. Element type filtering: Only solid elements (VTK 10,12,13,14) rendered
3. Material mapping: get_selected_element_materials() consistency
4. Volume filtering: extract_element_data() excluding zero-volume elements
```

**Symptom**: Coordinate systems wrong or missing
```python
# Verify:
1. create_element_coordinate_system() calculation
2. Randomization seed (42) for reproducible selection
3. Arrow length scaling based on model bounds
```

### Benchmark Comparison Issues

**Symptom**: No mode matches found
```python
# Check:
1. Mode name extraction from analysis CSV
2. Reference YAML mode names format
3. Mode name matching logic in compare_results()
```

**Symptom**: Large differences in comparison
```python
# Investigate:
1. Coordinate system mismatch (global vs element-local)
2. Material grouping: adhesive=[1,2,3,4], biaxial=[9], uniaxial=[10]
3. Energy fraction calculation: component_energy / total_modal_energy
```

## 🔄 Workflow Integration Patterns

### Sequential Processing Pattern
```python
# 1. Run strain energy analysis
python strain_energy_analysis.py --results-folder <path>

# 2. Use same results folder for visualization  
python visualize_ansys_model.py --results-folder <path>

# 3. Compare results if benchmark available
python benchmark_comparison.py --results-csv <path>/pyprocess/strain_energy_results.csv
```

### Function Reuse Pattern
```python
# Both scripts use identical MAPDL operations:
mapdl = connect_to_mapdl(ansys_path)           # Same session setup
load_results(mapdl, folder, db_file, rst_file) # Same model loading  
material_info = get_material_info(mapdl)       # Same material extraction
element_materials = get_element_materials(mapdl, material_info) # Same section processing
```

## 📊 Data Flow Architecture

### Input Data Flow
```
ANSYS Results (.rst, .db) 
    ↓
MAPDL Session Launch
    ↓  
Material Info Extraction (with ACP sections)
    ↓
Element Data Extraction (stress, strain, volume)
    ↓
Analysis/Visualization Processing
    ↓
Output Generation (CSV, HTML, PNG)
```

### Material Processing Flow  
```
MAPDL Database Query
    ↓
Base Materials (mesh.material_type)
    ↓
Section Processing (mapdl.get + mapdl.slist)  
    ↓
Section Material Override Application
    ↓
Effective Material Mapping {element_id: material_id}
    ↓
Analysis/Visualization Using Effective Materials
```

## 🧪 Testing and Validation Patterns

### Validation Dataset: barSCBenchmark
```python
# Known characteristics for testing:
EXPECTED_ELEMENTS = 158240
EXPECTED_MATERIALS = 10  # MAT 1-10 defined
EFFECTIVE_MATERIALS = 6  # MAT 1-4, 9-10 actually used
CONSTRAINT_MATERIALS = [28, 29, 30, 31, 32, 33, 34, 35]  # Filtered out
ACP_SECTIONS = 20  # Sections with materials 9-10 overrides

# Expected material distribution:
# MAT 1-4: 1032 elements each (adhesives)
# MAT 9: 41280 elements (ACP composite A)  
# MAT 10: 52288 elements (ACP composite B)
```

### Performance Benchmarks
```python
# Expected processing times (HPC node):
MATERIAL_DETECTION_TIME = "~10 seconds"
SECTION_PROCESSING_TIME = "~2-3 minutes" # for 158k elements
PER_MODE_ANALYSIS_TIME = "~10-15 seconds"
VISUALIZATION_TIME = "~1-2 minutes"
TOTAL_24_MODES = "~8-10 minutes"
```

## 🚨 Critical Implementation Notes

### 1. **Never Duplicate MAPDL Operations**
```python
# ❌ WRONG - Creates inconsistency
def my_material_function(mapdl):
    # Custom material extraction logic
    
# ✅ CORRECT - Use shared functions
from strain_energy_analysis import get_material_info
material_info = get_material_info(mapdl)
```

### 2. **Always Handle ACP Sections**
```python
# ❌ WRONG - Ignores section overrides
material_id = mesh.material_type[element_index]

# ✅ CORRECT - Uses effective materials with section processing  
element_materials = get_element_materials(mapdl, material_info)
material_id = element_materials[element_id]
```

### 3. **Coordinate System Consistency**
```python
# For benchmark comparisons, always use element-local:
coord_system = -1  # Element-local coordinates

# For visualization, either works but be consistent:
coord_system = 0   # Global coordinates (easier to interpret)
```

### 4. **Output Organization**
```python
# Strain energy analysis outputs
output_dir = Path(results_folder) / 'pyprocess'

# Visualization outputs  
output_dir = Path(results_folder) / '../pythonProcessing/viz_outputs'  

# Benchmark outputs
output_dir = Path(args.output_dir)  # User-specified
```

## 🔧 Extension Guidelines

### Adding New Analysis Features
1. **Import shared functions** from `strain_energy_analysis.py`
2. **Use existing material extraction** - never reimplement
3. **Follow coordinate system conventions** 
4. **Add appropriate error handling** and debug output
5. **Update documentation** including this agent guide

### Adding New Visualization Features
1. **Maintain material consistency** with strain energy analysis
2. **Use PyVista best practices** for 3D rendering
3. **Support both interactive and headless modes**
4. **Organize outputs** in dedicated folders
5. **Include progress indicators** for long operations

### Performance Optimization
1. **Profile MAPDL operations** - they're usually the bottleneck
2. **Cache section material lookups** to avoid repeated queries  
3. **Use numpy vectorization** for large array operations
4. **Consider parallel processing** for multi-mode analysis
5. **Monitor memory usage** for large models

## 📚 Agent Learning Resources

### Key Files to Understand
1. **strain_energy_analysis.py** - Master this for MAPDL operations
2. **visualize_ansys_model.py** - Learn PyVista integration patterns  
3. **benchmark_comparison.py** - Understand validation methodology

### ANSYS/MAPDL Concepts
- **Element types**: Solid (10,12,13,14) vs Shell (9) vs Line (3)
- **Coordinate systems**: Global (0) vs Element-local (-1)
- **Material vs Section**: Sections can override element base materials
- **Constraint elements**: High material numbers (28+), zero volume

### Python Library Patterns
- **ansys-mapdl-core**: Session management, result extraction
- **PyVista**: 3D mesh visualization, cell extraction  
- **Plotly**: Interactive plots with hover data
- **Pandas**: Structured data analysis and CSV I/O

This guide provides the foundational knowledge needed to work effectively with the ANSYS Python Processing Suite. Understanding these patterns and architectures is essential for maintaining code quality and consistency.