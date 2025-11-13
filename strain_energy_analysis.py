"""
Strain Energy Analysis Tool for Ansys APDL Modal Results

This script extracts strain energy distribution from Ansys modal analysis results
and calculates energy fractions per material across all modes.

Key Features:
- Processes all modes in a results file
- Calculates strain energy in both global and element-local coordinate systems
- Handles ACP composite sections with material overrides
- Outputs detailed CSV files for each mode

Usage:
    python strain_energy_analysis.py --results-folder /path/to/results

Author: Based on approach from read_energy.py
Date: November 2025
"""

import os
import sys
import argparse
import re
import numpy as np
import pandas as pd
import yaml
from pathlib import Path

from ansys.mapdl.core import launch_mapdl
from ansys.tools.path import save_mapdl_path


def parse_arguments():
    """
    Parse command-line arguments.
    
    Returns:
        argparse.Namespace: Parsed arguments
    """
    parser = argparse.ArgumentParser(
        description='Extract strain energy distribution from Ansys APDL modal results'
    )
    
    parser.add_argument(
        '--results-folder',
        type=str,
        required=True,
        help='Path to folder containing APDL results (file.rst, file.db, *.inp)'
    )
    
    parser.add_argument(
        '--ansys-path',
        type=str,
        default='/nopt/nrel/apps/software/ansys/25.2/v252/ansys/bin/ansys252',
        help='Path to Ansys executable (default: 2025 R2)'
    )
    
    parser.add_argument(
        '--results-file',
        type=str,
        default='file.rst',
        help='Name of results file (default: file.rst)'
    )
    
    parser.add_argument(
        '--db-file',
        type=str,
        default='file.db',
        help='Name of database file (default: file.db)'
    )
    

    
    parser.add_argument(
        '--start-mode',
        type=int,
        default=7,
        help='First mode to process (default: 7, skipping 6 rigid body modes)'
    )
    
    parser.add_argument(
        '--end-mode',
        type=int,
        default=None,
        help='Last mode to process (default: all available modes)'
    )
    
    parser.add_argument(
        '--debug',
        action='store_true',
        help='Enable debug output with detailed logging'
    )
    
    return parser.parse_args()


def parse_section_material(slist_output):
    """
    Parse section material from slist output.
    
    Args:
        slist_output (str): Output from mapdl.slist(secnum, 'ALL')
        
    Returns:
        int or None: Material ID from section, or None if not found
    """
    if slist_output is None:
        return None
        
    # Look for pattern like '1        0.4500         9        0.0000     3'
    # where 9 is the material ID
    lines = slist_output.split('\n')
    for line in lines:
        # Match layer definition line: Layer, Thickness, MatID, Angle, IntPts
        match = re.match(r'\s*\d+\s+[\d.]+\s+(\d+)\s+', line)
        if match:
            return int(match.group(1))
    return None


def get_material_info(mapdl):
    """
    Get material information directly from MAPDL session.
    
    This function queries MAPDL directly rather than parsing input files.
    It identifies all materials with properties and creates a simple
    material dictionary for energy analysis.
    
    Args:
        mapdl: MAPDL session object
        
    Returns:
        dict: Material information with keys:
            - 'materials': list of dicts with id and name  
            - 'num_materials': number of materials with properties (from MAPDL COUNT)
    """
    print("\n" + "="*70)
    print("STEP 1: Getting Material Information from MAPDL")
    print("="*70)
    
    # Get the number of defined materials from MAPDL
    try:
        num_materials_count = int(mapdl.get_value('MAT', 0, 'COUNT'))
        print(f"  MAPDL reports {num_materials_count} materials with properties defined")
    except Exception as e:
        print(f"  Error getting material count: {e}")
        return None
    
    # Create material list with simple names
    materials = []
    for mat_id in range(1, num_materials_count + 1):
        materials.append({
            'id': mat_id,
            'name': f'Material_{mat_id}'
        })
    
    print(f"\n  Material definitions (MAT 1-{num_materials_count}):")
    for mat in materials:
        print(f"    MAT {mat['id']}: {mat['name']}")
    
    return {
        'materials': materials,
        'num_materials': num_materials_count
    }


def get_element_materials(mapdl, material_info, debug=False):
    """
    Get the effective material ID for each element, considering sections.
    
    For elements with sections (SECNUM > 0), the section's material overrides
    the base element material. This is important for ACP composites.
    
    Args:
        mapdl: MAPDL session object
        material_info: Material information dict
        debug: Enable debug logging
        
    Returns:
        dict: element_id -> effective_material_id mapping
    """
    print("\n" + "="*70) 
    print("STEP 2: Getting Element Material Assignments")
    print("="*70)
    
    # Get all element IDs
    mesh = mapdl.mesh
    element_ids = mesh.enum  # This gives us the actual element numbers
    base_materials = mesh.material_type
    
    print(f"  Total elements: {len(element_ids)}")
    
    if debug:
        print(f"  DEBUG: First 10 element IDs: {element_ids[:10]}")
        print(f"  DEBUG: First 10 base materials: {base_materials[:10]}")
    
    # Build mapping of element -> effective material
    element_materials = {}
    sections_processed = set()
    section_materials = {}  # Cache for section material lookups
    
    num_with_sections = 0
    num_errors = 0
    
    if debug:
        print(f"  DEBUG: Processing sections for better material accuracy...")
        
        # Sample elements across the model to check sections
        # Include some from beginning, middle, and end
        n_sample = min(200, len(element_ids))
        indices = np.linspace(0, len(element_ids)-1, n_sample, dtype=int)
        sample_elements = element_ids[indices]
        
        for i, eid in enumerate(sample_elements):
            try:
                base_mat = base_materials[element_ids.tolist().index(eid)]
                
                # Get section number
                secnum = int(mapdl.get('P_SEC', 'ELEM', eid, 'ATTR', 'SECNUM'))
                
                if i < 20:  # Only print first 20 for readability
                    print(f"  DEBUG: Element {eid}: Base MAT={base_mat}, SECNUM={secnum}")
                
                if secnum > 0:
                    num_with_sections += 1
                    
                    # Check if we've already processed this section
                    if secnum not in section_materials:
                        # Get section material
                        try:
                            slist_output = mapdl.slist(secnum, 'ALL')
                            sec_mat = parse_section_material(slist_output)
                            section_materials[secnum] = sec_mat
                            sections_processed.add(secnum)
                            
                            print(f"  DEBUG: Section {secnum} -> Material {sec_mat}")
                            if sec_mat is None:
                                print(f"  DEBUG: Failed to parse section {secnum}")
                                if slist_output:
                                    print(f"         slist output: {slist_output[:500]}...")
                                else:
                                    print(f"         slist output is None")
                        except Exception as e:
                            print(f"  DEBUG: Error getting section {secnum} info: {e}")
                            section_materials[secnum] = None
                            sections_processed.add(secnum)
                    
            except Exception as e:
                num_errors += 1
                if i < 10:  # Only print first few errors
                    print(f"  DEBUG: Error processing element {eid}: {e}")
        
        print(f"  DEBUG: Sample processing complete. Found {num_with_sections} elements with sections.")
        print(f"  DEBUG: Sections found: {sorted(sections_processed)}")
        
        # Now apply section mapping to all elements (if any sections found)
        if sections_processed:
            print(f"  DEBUG: Applying section materials to all elements...")
            
            # Get section assignments for all elements (this is slow but necessary)
            for i, eid in enumerate(element_ids):
                try:
                    base_mat = base_materials[i]
                    secnum = int(mapdl.get('P_SEC', 'ELEM', eid, 'ATTR', 'SECNUM'))
                    
                    if secnum > 0 and secnum in section_materials:
                        effective_mat = section_materials[secnum]
                        if effective_mat is not None:
                            element_materials[eid] = effective_mat
                        else:
                            element_materials[eid] = base_mat
                    else:
                        element_materials[eid] = base_mat
                        
                except Exception as e:
                    element_materials[eid] = base_materials[i]
                    
                # Progress indicator for large models
                if (i + 1) % 50000 == 0:
                    print(f"    Processed {i+1}/{len(element_ids)} elements...")
        else:
            # No sections found, use base materials
            for i, eid in enumerate(element_ids):
                element_materials[eid] = base_materials[i]
    else:
        # Non-debug mode: still process sections but with less verbose output
        print(f"  Processing sections (use --debug for detailed output)")
        
        # Process ALL elements to get section information (same as debug mode but less verbose)
        for i, eid in enumerate(element_ids):
            try:
                base_mat = base_materials[i]
                
                # Get section number
                secnum = int(mapdl.get('P_SEC', 'ELEM', eid, 'ATTR', 'SECNUM'))
                
                if secnum > 0:
                    num_with_sections += 1
                    
                    # Check if we've already processed this section
                    if secnum not in section_materials:
                        # Get section material
                        try:
                            slist_output = mapdl.slist(secnum, 'ALL')
                            sec_mat = parse_section_material(slist_output)
                            section_materials[secnum] = sec_mat
                            sections_processed.add(secnum)
                        except Exception as e:
                            section_materials[secnum] = None
                    
                    # Use section material if available, otherwise base material
                    effective_mat = section_materials.get(secnum)
                    if effective_mat is not None:
                        element_materials[eid] = effective_mat
                    else:
                        element_materials[eid] = base_mat
                else:
                    # No section, use base material
                    element_materials[eid] = base_mat
                        
            except Exception as e:
                num_errors += 1
                element_materials[eid] = base_materials[i]
            
            # Progress indicator for large models (less frequent than debug mode)
            if (i + 1) % 50000 == 0:
                print(f"    Processed {i + 1}/{len(element_ids)} elements...")
    
        if sections_processed:
            print(f"  Found {len(sections_processed)} unique sections with materials 9-10")
    
    # Statistics
    material_counts = {}
    for mat_id in element_materials.values():
        material_counts[mat_id] = material_counts.get(mat_id, 0) + 1
    
    print(f"  Element count per effective material:")
    for mat_id in sorted(material_counts.keys()):
        count = material_counts[mat_id]
        print(f"    Material {mat_id}: {count} elements ({count/len(element_materials)*100:.1f}%)")
    
    if debug and sections_processed:
        print(f"  Section -> Material mapping:")
        for secnum in sorted(sections_processed):
            sec_mat = section_materials[secnum]
            print(f"    Section {secnum}: Material {sec_mat}")
    
    print(f"  ✓ Element-material mapping completed")
    
    return element_materials


def connect_to_mapdl(ansys_path):
    """
    Launch MAPDL session.
    
    Args:
        ansys_path (str): Path to Ansys executable
        
    Returns:
        Mapdl: MAPDL session object
    """
    print("\n" + "="*70)
    print("STEP 3: Launching MAPDL Session")
    print("="*70)
    
    print(f"  Ansys path: {ansys_path}")
    save_mapdl_path(ansys_path)
    
    print("  Launching MAPDL...")
    mapdl = launch_mapdl()
    print("  ✓ MAPDL session launched successfully")
    
    return mapdl


def load_results(mapdl, results_folder, db_file, rst_file):
    """
    Load MAPDL database and results file.
    
    Args:
        mapdl: MAPDL session object
        results_folder (str): Path to results folder
        db_file (str): Database filename
        rst_file (str): Results filename
    """
    print("\n" + "="*70)
    print("STEP 4: Loading Model and Results")
    print("="*70)
    
    db_path = os.path.join(results_folder, db_file)
    rst_path = os.path.join(results_folder, rst_file)
    
    print(f"  Database: {db_path}")
    print(f"  Results:  {rst_path}")
    
    # Resume model database
    print("  Loading model database...")
    mapdl.resume(db_path)
    print("  ✓ Model database loaded")
    
    # Enter post-processing
    mapdl.post1()
    
    # Load results file
    print("  Loading results file...")
    mapdl.file(rst_path)
    print("  ✓ Results file loaded")


def get_mode_info(mapdl):
    """
    Get information about available modes in results file.
    
    Args:
        mapdl: MAPDL session object
        
    Returns:
        tuple: (num_sets, frequencies)
    """
    print("\n" + "="*70)
    print("STEP 5: Analyzing Available Modes")
    print("="*70)
    
    num_sets = mapdl.post_processing.nsets
    print(f"  Total result sets: {num_sets}")
    
    try:
        frequencies = mapdl.post_processing.frequency_values
        print(f"  Frequency range: {frequencies[0]:.2f} - {frequencies[-1]:.2f} Hz")
    except:
        frequencies = None
        print("  Note: Frequency values not available")
    
    return num_sets, frequencies


def extract_element_data(mapdl, mode_number, element_materials, coord_system=0):
    """
    Extract stress, strain, and volume for all elements in a given mode.
    
    This uses the element_values API which internally uses ETABLE.
    
    Args:
        mapdl: MAPDL session object
        mode_number (int): Mode number to extract
        element_materials (dict): element_id -> effective_material_id mapping
        coord_system (int): Coordinate system for results (0=global)
        
    Returns:
        tuple: (stress, strain, volumes, effective_material_ids)
            - stress: (6, n_elem) array [SX, SY, SZ, SXY, SYZ, SXZ]
            - strain: (6, n_elem) array [EX, EY, EZ, EXY, EYZ, EXZ]
            - volumes: (n_elem,) array
            - effective_material_ids: (n_elem,) array with section materials applied
    """
    # Set the mode (load step 1, substep = mode_number)
    mapdl.set(1, mode_number)
    
    # Set coordinate system for results
    mapdl.rsys(coord_system)
    
    # Extract stress components
    # Using element_values which is cleaner than the older API
    stress = np.vstack([
        mapdl.post_processing.element_values('S', 'X'),
        mapdl.post_processing.element_values('S', 'Y'),
        mapdl.post_processing.element_values('S', 'Z'),
        mapdl.post_processing.element_values('S', 'YZ'),
        mapdl.post_processing.element_values('S', 'XZ'),
        mapdl.post_processing.element_values('S', 'XY'),
    ])
    
    # Extract elastic strain components
    strain = np.vstack([
        mapdl.post_processing.element_values('EPEL', 'X'),
        mapdl.post_processing.element_values('EPEL', 'Y'),
        mapdl.post_processing.element_values('EPEL', 'Z'),
        mapdl.post_processing.element_values('EPEL', 'YZ'),
        mapdl.post_processing.element_values('EPEL', 'XZ'),
        mapdl.post_processing.element_values('EPEL', 'XY'),
    ])
    
    # Extract element volumes using result object
    # This is more reliable than element_values for volume
    result = mapdl.result
    _, element_data, _ = result.element_solution_data(0, datatype='ENG')
    volumes = np.array([tmp[0] if tmp is not None else np.nan for tmp in element_data])
    
    # Get element IDs and map to effective materials
    element_ids = mapdl.mesh.enum
    effective_material_ids = np.array([element_materials.get(eid, 1) for eid in element_ids])
    
    return stress, strain, volumes, effective_material_ids


def calculate_strain_energy(stress, strain, volumes, material_ids, material_info, debug=False):
    """
    Calculate strain energy per material.
    
    Strain energy density = 0.5 * sum(stress_i * strain_i)
    Total energy per element = strain_energy_density * volume
    
    Args:
        stress: (6, n_elem) stress components
        strain: (6, n_elem) strain components  
        volumes: (n_elem,) element volumes
        material_ids: (n_elem,) material ID per element
        material_info: dict with material definitions
        debug: Enable debug logging
        
    Returns:
        pandas.DataFrame: Energy results per material with columns:
            - material_id
            - material_name
            - total_energy
            - energy_fraction
            - energy_X, energy_Y, energy_Z, energy_XY, energy_YZ, energy_XZ
            - num_elements
            - total_volume
    """
    if debug:
        print(f"    DEBUG: Input data shapes:")
        print(f"      stress: {stress.shape}")
        print(f"      strain: {strain.shape}")
        print(f"      volumes: {volumes.shape}")
        print(f"      material_ids: {material_ids.shape}")
        print(f"      unique material_ids: {np.unique(material_ids)}")
    
    # Filter out elements with invalid volumes or constraint materials
    # Note: material_ids > num_materials are typically contact/constraint elements
    # without physical material properties, so they should be excluded
    num_real_materials = material_info['num_materials']
    valid_mask = np.logical_and(
        ~np.isnan(volumes),                  # Valid element volume
        material_ids <= num_real_materials   # Real material (not constraint)
    )
    
    # Count filtered elements for information
    n_invalid_volume = np.isnan(volumes).sum()
    n_constraint = (material_ids > num_real_materials).sum()
    n_total = len(volumes)
    n_valid = valid_mask.sum()
    
    if debug or n_invalid_volume > 0 or n_constraint > 0:
        print(f"    DEBUG: Element filtering:")
        print(f"      Total elements: {n_total}")
        print(f"      Invalid volumes: {n_invalid_volume}")
        print(f"      Constraint materials (MAT > {num_real_materials}): {n_constraint}")
        print(f"      Valid elements: {n_valid}")
    
    # Reduce to valid elements only
    stress_valid = stress[:, valid_mask]
    strain_valid = strain[:, valid_mask]
    volumes_valid = volumes[valid_mask]
    mats_valid = material_ids[valid_mask]
    
    if debug:
        print(f"    DEBUG: Valid data shapes:")
        print(f"      stress_valid: {stress_valid.shape}")
        print(f"      strain_valid: {strain_valid.shape}")
        print(f"      volumes_valid: {volumes_valid.shape}")
        print(f"      mats_valid: {mats_valid.shape}")
        print(f"      unique valid materials: {np.unique(mats_valid)}")
    
    # Calculate directional strain energy contributions
    # Factor of 0.5 is included in strain energy formula
    directional_energy = 0.5 * (stress_valid * strain_valid) * volumes_valid
    
    # Total energy across all elements
    total_energy = directional_energy.sum()
    
    if debug:
        print(f"    DEBUG: Total strain energy: {total_energy:.6e}")
    
    # Aggregate by material
    results = []
    for mat in material_info['materials']:
        mat_id = mat['id']
        mat_name = mat['name']
        
        # Mask for this material
        mat_mask = mats_valid == mat_id
        
        if not mat_mask.any():
            if debug:
                print(f"    DEBUG: Material {mat_id} has no elements")
            continue
        
        # Sum energy for this material
        mat_energy_dirs = directional_energy[:, mat_mask].sum(axis=1)
        mat_total_energy = mat_energy_dirs.sum()
        mat_fraction = mat_total_energy / total_energy if total_energy > 0 else 0
        
        if debug:
            print(f"    DEBUG: Material {mat_id} ({mat_name}):")
            print(f"      Elements: {mat_mask.sum()}")
            print(f"      Total energy: {mat_total_energy:.6e}")
            print(f"      Fraction: {mat_fraction:.4f}")
        
        results.append({
            'material_id': mat_id,
            'material_name': mat_name,
            'total_energy': mat_total_energy,
            'energy_fraction': mat_fraction,
            'energy_X': mat_energy_dirs[0],
            'energy_Y': mat_energy_dirs[1],
            'energy_Z': mat_energy_dirs[2],
            'energy_YZ': mat_energy_dirs[3],
            'energy_XZ': mat_energy_dirs[4],
            'energy_XY': mat_energy_dirs[5],
            'num_elements': mat_mask.sum(),
            'total_volume': volumes_valid[mat_mask].sum(),
        })
    
    return pd.DataFrame(results)


def process_single_mode(mapdl, mode_number, material_info, element_materials, frequency=None, debug=False):
    """
    Process a single mode and calculate energies in element-local coordinate systems.
    
    Args:
        mapdl: MAPDL session object
        mode_number (int): Mode number
        material_info (dict): Material information
        element_materials (dict): element_id -> effective_material_id mapping
        frequency (float): Mode frequency in Hz
        debug: Enable debug logging
        
    Returns:
        pandas.DataFrame: Energy results for this mode
    """
    print(f"\n  Processing Mode {mode_number}", end='')
    if frequency is not None:
        print(f" (f = {frequency:.2f} Hz)", end='')
    print("...")
    
    # Extract data in ELEMENT-LOCAL coordinates (RSYS = -1 for element coordinate system)
    print(f"    Extracting data in element-local coordinates...")
    stress_local, strain_local, volumes, effective_material_ids = extract_element_data(
        mapdl, mode_number, element_materials, coord_system=-1
    )
    
    if debug:
        print(f"    DEBUG: Extracted data for mode {mode_number}")
        print(f"      Stress shape: {stress_local.shape}")
        print(f"      Strain shape: {strain_local.shape}")
        print(f"      Volumes shape: {volumes.shape}")
        print(f"      Material IDs shape: {effective_material_ids.shape}")
        print(f"      Unique material IDs: {np.unique(effective_material_ids)}")
    
    # Calculate energies in element-local coordinates
    df_local = calculate_strain_energy(
        stress_local, strain_local, volumes, effective_material_ids, material_info, debug=debug
    )
    df_local['mode'] = mode_number
    df_local['frequency_hz'] = frequency if frequency is not None else np.nan
    df_local['coordinate_system'] = 'element_local'
    
    print(f"    ✓ Mode {mode_number} processed")
    print(f"       Total energy: {df_local['total_energy'].sum():.6e}")
    
    if debug:
        print(f"    DEBUG: Results for mode {mode_number}:")
        for _, row in df_local.iterrows():
            print(f"      Material {row['material_id']}: {row['total_energy']:.6e} J ({row['energy_fraction']:.1%})")
    
    return df_local


def load_mode_names(results_folder):
    """
    Load mode names from modes.yaml file if available.
    
    Args:
        results_folder (str): Path to results folder
        
    Returns:
        dict: Mode number -> mode name mapping, empty dict if file not found
    """
    modes_file = Path(results_folder) / 'modes.yaml'
    mode_names = {}
    
    if modes_file.exists():
        try:
            with open(modes_file, 'r') as f:
                data = yaml.safe_load(f)
                if 'modes' in data and isinstance(data['modes'], list):
                    # Create mapping: mode number (1-based) -> mode name
                    for i, name in enumerate(data['modes'], 1):
                        mode_names[i] = str(name)
                    print(f"  ✓ Loaded {len(mode_names)} mode names from modes.yaml")
                else:
                    print("  ⚠ modes.yaml found but invalid format (expected 'modes' list)")
        except Exception as e:
            print(f"  ⚠ Error reading modes.yaml: {e}")
    else:
        print("  ℹ No modes.yaml file found - mode names will be blank")
    
    return mode_names


def save_results(results_folder, all_results):
    """
    Save results to CSV files in pyprocess subfolder.
    
    Args:
        results_folder (str): Path to results folder
        all_results (pd.DataFrame): All strain energy results
    """
    print("\n" + "="*70)
    print("STEP 6: Saving Results")
    print("="*70)
    
    # Create output directory
    output_dir = Path(results_folder) / 'pyprocess'
    output_dir.mkdir(exist_ok=True)
    print(f"  Output directory: {output_dir}")
    
    # Load mode names if available
    mode_names = load_mode_names(results_folder)
    
    # Add normalized energy columns
    print("  Adding normalized energy data...")
    
    # Create a copy to avoid modifying the original DataFrame
    results_with_normalized = all_results.copy()
    
    # Add mode names column
    results_with_normalized['mode_name'] = results_with_normalized['mode'].map(
        lambda x: mode_names.get(x, '')
    )
    
    # Calculate normalization: sum of all energy components for each mode
    mode_totals = results_with_normalized.groupby('mode')[
        ['energy_X', 'energy_Y', 'energy_Z', 'energy_YZ', 'energy_XZ', 'energy_XY', 'total_energy']
    ].sum()
    
    # Add normalized columns
    for mode in results_with_normalized['mode'].unique():
        mode_mask = results_with_normalized['mode'] == mode
        mode_total_energy = mode_totals.loc[mode, 'total_energy']
        
        # Normalize each energy component by the total energy for that mode
        results_with_normalized.loc[mode_mask, 'normalized_energy_X'] = (
            results_with_normalized.loc[mode_mask, 'energy_X'] / mode_total_energy
        )
        results_with_normalized.loc[mode_mask, 'normalized_energy_Y'] = (
            results_with_normalized.loc[mode_mask, 'energy_Y'] / mode_total_energy
        )
        results_with_normalized.loc[mode_mask, 'normalized_energy_Z'] = (
            results_with_normalized.loc[mode_mask, 'energy_Z'] / mode_total_energy
        )
        results_with_normalized.loc[mode_mask, 'normalized_energy_YZ'] = (
            results_with_normalized.loc[mode_mask, 'energy_YZ'] / mode_total_energy
        )
        results_with_normalized.loc[mode_mask, 'normalized_energy_XZ'] = (
            results_with_normalized.loc[mode_mask, 'energy_XZ'] / mode_total_energy
        )
        results_with_normalized.loc[mode_mask, 'normalized_energy_XY'] = (
            results_with_normalized.loc[mode_mask, 'energy_XY'] / mode_total_energy
        )
        results_with_normalized.loc[mode_mask, 'normalized_total_energy'] = (
            results_with_normalized.loc[mode_mask, 'total_energy'] / mode_total_energy
        )
    
    print(f"  ✓ Normalized energy columns added")
    
    # Save main results with normalized data
    results_file = output_dir / 'strain_energy_results.csv'
    results_with_normalized.to_csv(results_file, index=False)
    print(f"  ✓ Saved: {results_file.name}")
    
    # Save summary per mode
    summary = all_results.groupby(['mode', 'frequency_hz']).agg({
        'total_energy': 'sum',
        'num_elements': 'sum',
        'total_volume': 'sum'
    }).reset_index()
    summary_file = output_dir / 'mode_summary.csv'
    summary.to_csv(summary_file, index=False)
    print(f"  ✓ Saved: {summary_file.name}")
    
    print(f"\n  All results saved to: {output_dir}")


def main():
    """Main execution function."""
    
    print("\n" + "="*70)
    print("ANSYS APDL STRAIN ENERGY ANALYSIS")
    print("="*70)
    
    # Parse arguments
    args = parse_arguments()
    
    results_folder = args.results_folder
    print(f"\nResults folder: {results_folder}")
    
    # Connect to MAPDL
    mapdl = connect_to_mapdl(args.ansys_path)
    
    # Load results
    load_results(mapdl, results_folder, args.db_file, args.results_file)
    
    # Get material information from MAPDL
    material_info = get_material_info(mapdl)
    if not material_info:
        print("ERROR: Failed to get material information")
        sys.exit(1)
    
    # Get element material assignments (considering sections)
    element_materials = get_element_materials(mapdl, material_info, debug=args.debug)
    
    # Get mode information
    num_sets, frequencies = get_mode_info(mapdl)
    
    # Determine mode range
    start_mode = args.start_mode
    end_mode = args.end_mode if args.end_mode else num_sets
    
    print("\n" + "="*70)
    print(f"STEP 5: Processing Modes {start_mode} to {end_mode}")
    print("="*70)
    
    # Process all modes
    all_results = []
    
    for mode_num in range(start_mode, end_mode + 1):
        freq = frequencies[mode_num - 1] if frequencies is not None else None
        
        df_mode = process_single_mode(
            mapdl, mode_num, material_info, element_materials, frequency=freq, debug=args.debug
        )
        
        all_results.append(df_mode)
    
    # Combine all results
    combined_results = pd.concat(all_results, ignore_index=True)
    
    # Save results
    save_results(results_folder, combined_results)
    
    print("\n" + "="*70)
    print("ANALYSIS COMPLETE")
    print("="*70)
    print(f"  Processed {len(all_results)} modes")
    print(f"  Materials analyzed: {material_info['num_materials']}")
    print("\n✓ Done!\n")


if __name__ == '__main__':
    main()
