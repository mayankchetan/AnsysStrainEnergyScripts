#!/usr/bin/env python3
"""
Visualize ANSYS model using PyVista to understand element coordinate systems.

This script imports and uses functions directly from strain_energy_analysis.py to ensure
complete consistency in material extraction, element processing, and MAPDL session management.
Both scripts work on exactly the same elements and materials.

Key imports from strain_energy_analysis.py:
- connect_to_mapdl(): MAPDL session setup
- load_results(): Model and results loading
- get_material_info(): Material information extraction
- get_element_materials(): Element-material mapping with section overrides
- extract_element_data(): Element volume extraction for filtering
"""

import sys
import os
import argparse
import numpy as np
import pandas as pd
import pyvista as pv

# Import functions from strain_energy_analysis.py for complete consistency
from strain_energy_analysis import (
    get_element_materials,
    get_material_info,
    extract_element_data,
    connect_to_mapdl,
    load_results
)


def parse_arguments():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description='Visualize ANSYS model using PyVista to understand element coordinate systems'
    )
    
    parser.add_argument(
        '--results-folder',
        type=str,
        default='/projects/stable/mchetan/impact/ansys/winAnsysAnalysis/barSCBenchmark',
        help='Path to folder containing APDL results (file.rst, file.db, *.inp)'
    )
    
    parser.add_argument(
        '--ansys-path',
        type=str,
        default='/nopt/nrel/apps/software/ansys/25.2/v252/ansys/bin/ansys252',
        help='Path to Ansys executable (default: 2025 R2)'
    )
    
    parser.add_argument(
        '--db-file',
        type=str,
        default='file.db',
        help='Name of database file (default: file.db)'
    )
    
    parser.add_argument(
        '--max-elements',
        type=int,
        default=None,
        help='Maximum number of elements to visualize (default: all elements at Z level)'
    )
    
    parser.add_argument(
        '--z-min',
        type=float,
        default=-10.0,
        help='Minimum Z coordinate for element selection (default: -10.0)'
    )
    
    parser.add_argument(
        '--z-max',
        type=float,
        default=0.0,
        help='Maximum Z coordinate for element selection (default: 0.0)'
    )
    
    parser.add_argument(
        '--interactive',
        action='store_true',
        help='Show interactive plot window (default: save files only)'
    )
    
    return parser.parse_args()








def get_model_info(mapdl):
    """Extract element and node information from ANSYS model using PyVista grid"""
    
    print("\nExtracting Model Information")
    print("="*50)
    
    # Try to get mesh as PyVista grid directly
    try:
        print("  Extracting mesh as PyVista grid...")
        pv_grid = mapdl.mesh.grid
        
        print(f"  Total elements: {pv_grid.n_cells}")
        print(f"  Total nodes: {pv_grid.n_points}")
        print(f"  Node coordinate shape: {pv_grid.points.shape}")
        
        # Get element types
        elem_types = pv_grid.cells_dict
        print(f"  Available element types: {list(elem_types.keys())}")
        
        return pv_grid
        
    except Exception as e:
        print(f"  Error getting PyVista grid: {e}")
        return None


def find_elements_in_z_range(pv_grid, mapdl, z_min=0.0, z_max=10.0, max_elements=None):
    """Find ALL elements with centroids between Z=z_min and Z=z_max"""
    
    print(f"\nFinding Elements Between Z={z_min} and Z={z_max}")
    print("="*50)
    
    # Get all point coordinates
    points = pv_grid.points
    z_coords = points[:, 2]
    print(f"  Z coordinate range: {np.min(z_coords):.4f} to {np.max(z_coords):.4f}")
    
    # Get element information from MAPDL
    mesh = mapdl.mesh
    element_ids = mesh.enum
    print(f"  Total elements in model: {len(element_ids)}")
    
    elements_in_range = []
    
    print(f"  Calculating centroid Z for all elements...")
    # Calculate centroid Z for solid elements only
    # VTK cell types: 10=Tetrahedron, 12=Hexahedron, 13=Wedge, 14=Pyramid (solid elements)
    # Skip: 9=Quad, 3=Line, 1=Vertex (non-solid elements)
    solid_vtk_types = {10, 12, 13, 14}  # Only solid element types
    
    for cell_id in range(pv_grid.n_cells):
        cell = pv_grid.get_cell(cell_id)
        cell_type = cell.GetCellType()  # Use VTK method directly
        
        # Skip non-solid elements
        if cell_type not in solid_vtk_types:
            continue
            
        cell_point_ids = cell.point_ids
        cell_points = points[cell_point_ids]
        centroid_z = np.mean(cell_points[:, 2])
        
        # Check if centroid is in the Z range
        if z_min <= centroid_z <= z_max:
            # Map cell_id to actual element ID
            actual_element_id = element_ids[cell_id] if cell_id < len(element_ids) else cell_id
            elements_in_range.append((cell_id, actual_element_id, centroid_z))
    
    # Apply max_elements limit if specified
    if max_elements is not None and len(elements_in_range) > max_elements:
        print(f"  Limiting to {max_elements} elements (from {len(elements_in_range)} found)")
        elements_in_range = elements_in_range[:max_elements]
    
    selected_cell_ids = [elem[0] for elem in elements_in_range]
    selected_element_ids = [elem[1] for elem in elements_in_range]
    reference_z = elements_in_range[0][2] if elements_in_range else 0.0
    
    # Filter out zero-volume constraint elements using strain_energy_analysis approach
    print("  Filtering out zero-volume constraint elements...")
    
    try:
        # Use strain_energy_analysis extract_element_data to get volumes consistently
        print("    Using strain_energy_analysis functions to extract element volumes...")
        
        # Extract element data for mode 1 (just to get volumes, not for analysis)
        stress, strain, volumes, material_ids = extract_element_data(mapdl, 1, {}, coord_system=0)
        
        # Get element IDs from mesh
        all_element_ids = mapdl.mesh.enum
        
        # Create volume lookup for selected elements
        volume_lookup = dict(zip(all_element_ids, volumes))
        
        # Filter selected elements by volume using same criteria as strain_energy_analysis
        valid_elements = []
        valid_cell_ids = []
        
        for i, elem_id in enumerate(selected_element_ids):
            volume = volume_lookup.get(elem_id, np.nan)
            # Keep elements with valid, non-zero volume (same criteria as strain_energy_analysis)
            if not np.isnan(volume) and volume > 1e-12:
                valid_elements.append(elem_id)
                valid_cell_ids.append(selected_cell_ids[i])
        
        n_filtered = len(selected_element_ids) - len(valid_elements)
        print(f"    Filtered out {n_filtered} zero-volume constraint elements")
        
        selected_element_ids = valid_elements
        selected_cell_ids = valid_cell_ids
        
    except Exception as e:
        print(f"    Warning: Could not filter volumes using strain_energy_analysis approach: {e}")
        print(f"    Proceeding with all elements in Z range")
    
    print(f"  Found {len(selected_cell_ids)} valid solid elements in Z range")
    print(f"  Z range: {z_min} to {z_max}")
    print(f"  Reference Z coordinate: {reference_z:.4f}")
    print(f"  Note: Non-solid elements (quads, lines) were filtered out")
    print(f"  Note: Non-solid elements (quads, lines) were filtered out")
    
    return selected_cell_ids, selected_element_ids, reference_z


def get_selected_element_materials(mapdl, selected_element_ids, debug=False):
    """Get material ID for selected elements using strain_energy_analysis functions"""
    
    print("\nGetting Element Material Information")
    print("="*50)
    print("  Using strain_energy_analysis functions for complete consistency...")
    
    # Get material info and all element materials using strain_energy_analysis
    material_info = get_material_info(mapdl)
    all_element_materials = get_element_materials(mapdl, material_info, debug=debug)
    
    # Filter to only selected elements
    selected_materials = {}
    for elem_id in selected_element_ids:
        selected_materials[elem_id] = all_element_materials.get(elem_id, 1)
    
    unique_materials = sorted(set(selected_materials.values()))
    print(f"  Found {len(unique_materials)} unique materials in selection: {unique_materials}")
    
    return selected_materials, unique_materials


def create_material_color_map(unique_materials):
    """Create color mapping for materials"""
    
    # Define a set of distinguishable colors
    colors = [
        'red', 'blue', 'green', 'orange', 'purple', 'brown', 'pink', 'gray',
        'olive', 'cyan', 'magenta', 'yellow', 'navy', 'lime', 'teal', 'silver',
        'maroon', 'fuchsia', 'aqua', 'darkgreen', 'darkblue', 'darkred'
    ]
    
    # Create mapping
    color_map = {}
    for i, mat_id in enumerate(unique_materials):
        color_map[mat_id] = colors[i % len(colors)]
    
    return color_map


def create_element_coordinate_system(pv_grid, cell_id):
    """Create element coordinate system from cell geometry"""
    
    # Get cell points
    cell = pv_grid.get_cell(cell_id)
    cell_point_ids = cell.point_ids
    cell_points = pv_grid.points[cell_point_ids]
    
    # Calculate centroid
    centroid = np.mean(cell_points, axis=0)
    
    if len(cell_points) >= 3:
        # Use first three points to define local axes
        v1 = cell_points[1] - cell_points[0]  # X-direction
        v2 = cell_points[2] - cell_points[0]  # temp vector for Y-direction
        
        # Normalize and create orthogonal system
        x_axis = v1 / np.linalg.norm(v1) if np.linalg.norm(v1) > 0 else np.array([1, 0, 0])
        
        # Z-axis (normal to element plane)
        z_axis = np.cross(x_axis, v2)
        z_axis = z_axis / np.linalg.norm(z_axis) if np.linalg.norm(z_axis) > 0 else np.array([0, 0, 1])
        
        # Y-axis (orthogonal to X and Z)
        y_axis = np.cross(z_axis, x_axis)
        
        return centroid, x_axis, y_axis, z_axis
    else:
        # Default coordinate system
        return centroid, np.array([1, 0, 0]), np.array([0, 1, 0]), np.array([0, 0, 1])


def create_pyvista_visualization(pv_grid, selected_cell_ids, selected_element_ids, element_materials, material_color_map, interactive=False):
    """Create PyVista visualization with material-based coloring and coordinate systems"""
    
    print("\nCreating PyVista Visualization")
    print("="*50)
    
    # Set up for headless operation if not interactive
    if not interactive:
        try:
            pv.start_xvfb()
        except:
            pass  # Already started or not available
        pv.set_plot_theme('document')
    
    # Create PyVista plotter - offscreen for headless, onscreen for interactive
    plotter = pv.Plotter(off_screen=not interactive)
    
    # Extract just the elements we want to visualize
    cell_indices = np.array(selected_cell_ids)
    
    # Create a subset grid with just these elements
    subset_grid = pv_grid.extract_cells(cell_indices)
    
    # Check element types and render accordingly
    print(f"  Subset grid info: {subset_grid.n_cells} cells, {subset_grid.n_points} points")
    print(f"  Cell types in subset: {list(subset_grid.cells_dict.keys())}")
    
    # Analyze element types using the subset grid
    cell_types_in_subset = subset_grid.celltypes
    unique_types, type_counts = np.unique(cell_types_in_subset, return_counts=True)
    element_type_counts = dict(zip(unique_types, type_counts))
    
    # VTK cell type reference: 9=Quad, 12=Hexahedron, 10=Tetrahedron, etc.
    vtk_type_names = {9: 'Quad', 10: 'Tetrahedron', 12: 'Hexahedron', 13: 'Wedge', 14: 'Pyramid'}
    type_name_list = [f'{t}={vtk_type_names.get(t, "Unknown")}' for t in unique_types]
    
    print(f"  Element types found: {element_type_counts}")
    print(f"  Element type names: {type_name_list}")
    
    # Add elements by material with different colors
    print(f"  Rendering elements by material...")
    
    for mat_id, color in material_color_map.items():
        # Find elements with this material
        elements_with_mat = [elem_id for elem_id in selected_element_ids if element_materials.get(elem_id) == mat_id]
        
        if not elements_with_mat:
            continue
            
        # Find corresponding cell indices for this material
        material_cell_indices = []
        for i, elem_id in enumerate(selected_element_ids):
            if element_materials.get(elem_id) == mat_id:
                material_cell_indices.append(selected_cell_ids[i])
        
        if material_cell_indices:
            # Extract cells for this material
            material_cells = np.array(material_cell_indices)
            material_subset = pv_grid.extract_cells(material_cells)
            
            # Add to plotter with material-specific color
            plotter.add_mesh(material_subset, 
                           color=color, 
                           opacity=0.7, 
                           show_edges=True,
                           edge_color='black',
                           line_width=1,
                           label=f'Material {mat_id} ({len(elements_with_mat)} elements)')
            
            print(f"    Material {mat_id}: {len(elements_with_mat)} elements in {color}")
    
    coordinate_systems = []
    
    # Limit and randomize coordinate system processing
    max_coord_systems = 100  # Process at most 100 coordinate systems
    n_coord_systems = min(len(selected_cell_ids), max_coord_systems)
    
    # Randomize selection of elements for coordinate systems
    if len(selected_cell_ids) > max_coord_systems:
        import random
        random.seed(42)  # Reproducible randomization
        indices = random.sample(range(len(selected_cell_ids)), max_coord_systems)
        coord_cell_ids = [selected_cell_ids[i] for i in indices]
        coord_element_ids = [selected_element_ids[i] for i in indices]
        print(f"  Processing {n_coord_systems} randomly selected elements for coordinate systems (from {len(selected_cell_ids)})...")
    else:
        coord_cell_ids = selected_cell_ids
        coord_element_ids = selected_element_ids
        print(f"  Processing {n_coord_systems} elements for coordinate systems...")
    
    # Analyze element types using the subset grid
    cell_types_in_subset = subset_grid.celltypes
    unique_types, type_counts = np.unique(cell_types_in_subset, return_counts=True)
    element_type_counts = dict(zip(unique_types, type_counts))
    
    print(f"  Element types found: {element_type_counts}")
    
    # VTK cell type reference: 9=Quad, 12=Hexahedron, 10=Tetrahedron, etc.
    vtk_type_names = {9: 'Quad', 10: 'Tetrahedron', 12: 'Hexahedron', 13: 'Wedge', 14: 'Pyramid'}
    type_name_list = [f'{t}={vtk_type_names.get(t, "Unknown")}' for t in unique_types]
    print(f"  Element type names: {type_name_list}")
    
    # Calculate appropriate arrow length based on model scale
    model_bounds = subset_grid.bounds
    model_size = max(model_bounds[1] - model_bounds[0], 
                    model_bounds[3] - model_bounds[2], 
                    model_bounds[5] - model_bounds[4])
    arrow_length = model_size * 0.02  # Smaller arrows for better visibility with many elements
    
    # Add coordinate system arrows for randomized elements
    for i in range(n_coord_systems):
        cell_id = coord_cell_ids[i]
        elem_id = coord_element_ids[i]
        mat_id = element_materials.get(elem_id, 1)
        
        # Get element coordinate system
        centroid, x_axis, y_axis, z_axis = create_element_coordinate_system(pv_grid, cell_id)
        coordinate_systems.append((elem_id, mat_id, centroid, x_axis, y_axis, z_axis))
        
        # X-axis (red)
        x_end = centroid + x_axis * arrow_length
        plotter.add_mesh(pv.Line(centroid, x_end), color='red', line_width=5)
        
        # Y-axis (green) 
        y_end = centroid + y_axis * arrow_length
        plotter.add_mesh(pv.Line(centroid, y_end), color='green', line_width=5)
        
        # Z-axis (blue)
        z_end = centroid + z_axis * arrow_length
        plotter.add_mesh(pv.Line(centroid, z_end), color='blue', line_width=5)
        
        # Add element ID and material label
        plotter.add_point_labels([centroid], [f'E{elem_id}\nM{mat_id}'], font_size=10, point_size=0)
        
        # Progress indicator for long processing
        if (i + 1) % 10 == 0:
            print(f"    Processed {i + 1}/{n_coord_systems} coordinate systems...")
    
    # Add global coordinate system triad with labels
    print("  Adding global coordinate system reference...")
    
    # Calculate appropriate position and size for global triad
    triad_origin = np.array([model_bounds[0], model_bounds[2], model_bounds[4]])  # Bottom-left-front corner
    triad_length = model_size * 0.1  # 10% of model size
    
    # Global X-axis (RED) - extend labels further out for visibility
    global_x_end = triad_origin + np.array([triad_length, 0, 0])
    global_x_label_pos = triad_origin + np.array([triad_length * 1.2, 0, 0])
    plotter.add_mesh(pv.Line(triad_origin, global_x_end), color='red', line_width=10)
    plotter.add_point_labels([global_x_label_pos], ['X'], font_size=18, point_size=8, 
                           text_color='red', font_family='arial', bold=True)
    
    # Global Y-axis (GREEN)
    global_y_end = triad_origin + np.array([0, triad_length, 0])
    global_y_label_pos = triad_origin + np.array([0, triad_length * 1.2, 0])
    plotter.add_mesh(pv.Line(triad_origin, global_y_end), color='green', line_width=10)
    plotter.add_point_labels([global_y_label_pos], ['Y'], font_size=18, point_size=8,
                           text_color='green', font_family='arial', bold=True)
    
    # Global Z-axis (BLUE)
    global_z_end = triad_origin + np.array([0, 0, triad_length])
    global_z_label_pos = triad_origin + np.array([0, 0, triad_length * 1.2])
    plotter.add_mesh(pv.Line(triad_origin, global_z_end), color='blue', line_width=10)
    plotter.add_point_labels([global_z_label_pos], ['Z'], font_size=18, point_size=8,
                           text_color='blue', font_family='arial', bold=True)
    
    # Add origin label with better visibility
    plotter.add_point_labels([triad_origin], ['ORIGIN'], font_size=14, point_size=6,
                           text_color='black', font_family='arial', bold=True)
    
    # Create material legend
    legend_text = "Material Legend:\\n"
    for mat_id, color in material_color_map.items():
        count = sum(1 for elem_id in selected_element_ids if element_materials.get(elem_id) == mat_id)
        if count > 0:
            legend_text += f"Material {mat_id}: {count} elements\\n"
    
    # Add title and legend
    plotter.add_text(f'ANSYS Model - Solid Elements with Material Coloring\nElement Axes: Red=X, Green=Y, Blue=Z ({n_coord_systems} coordinate systems)', 
                    position='upper_left', font_size=14, color='black')
                    
    plotter.add_text(legend_text.strip(), 
                    position='lower_left', font_size=12, color='black')
    
    # Add enhanced global coordinate system at model center for better visibility
    model_center = np.array([(model_bounds[0] + model_bounds[1])/2, 
                            (model_bounds[2] + model_bounds[3])/2, 
                            (model_bounds[4] + model_bounds[5])/2])
    
    # Make global coordinate system larger and more prominent
    global_length = arrow_length * 3
    
    # Global X-axis (red, thicker)
    global_x_end = model_center + np.array([global_length, 0, 0])
    plotter.add_mesh(pv.Line(model_center, global_x_end), color='darkred', line_width=12)
    plotter.add_point_labels([global_x_end], ['Global X'], font_size=16, point_size=0)
    
    # Global Y-axis (green, thicker) 
    global_y_end = model_center + np.array([0, global_length, 0])
    plotter.add_mesh(pv.Line(model_center, global_y_end), color='darkgreen', line_width=12)
    plotter.add_point_labels([global_y_end], ['Global Y'], font_size=16, point_size=0)
    
    # Global Z-axis (blue, thicker)
    global_z_end = model_center + np.array([0, 0, global_length])
    plotter.add_mesh(pv.Line(model_center, global_z_end), color='darkblue', line_width=12)
    plotter.add_point_labels([global_z_end], ['Global Z'], font_size=16, point_size=0)
    
    # Add a sphere at global origin for reference
    global_origin_sphere = pv.Sphere(radius=arrow_length*0.3, center=model_center)
    plotter.add_mesh(global_origin_sphere, color='yellow', opacity=0.8)
    plotter.add_point_labels([model_center], ['GLOBAL\nORIGIN'], font_size=18, point_size=0)
    
    # Set a good viewing angle
    plotter.camera_position = 'iso'
    plotter.camera.zoom(1.2)
    
    print("  ✓ Visualization created")
    
    return plotter, coordinate_systems


def save_visualization_files(plotter, coordinate_systems, output_dir):
    """Save visualization files and coordinate system data"""
    
    print("\nSaving Visualization Files")
    print("="*50)
    
    # Save coordinate system information
    coord_df = pd.DataFrame([
        {
            'element_id': elem_id,
            'material_id': mat_id,
            'centroid_x': centroid[0], 'centroid_y': centroid[1], 'centroid_z': centroid[2],
            'x_axis_x': x_axis[0], 'x_axis_y': x_axis[1], 'x_axis_z': x_axis[2],
            'y_axis_x': y_axis[0], 'y_axis_y': y_axis[1], 'y_axis_z': y_axis[2],
            'z_axis_x': z_axis[0], 'z_axis_y': z_axis[1], 'z_axis_z': z_axis[2]
        }
        for elem_id, mat_id, centroid, x_axis, y_axis, z_axis in coordinate_systems
    ])
    
    coord_file = os.path.join(output_dir, 'element_coordinate_systems.csv')
    coord_df.to_csv(coord_file, index=False)
    print(f"  ✓ Saved coordinate system data: {coord_file}")
    
    # Save screenshot
    try:
        screenshot_file = os.path.join(output_dir, 'ansys_model_visualization.png')
        plotter.screenshot(screenshot_file, transparent_background=False)
        print(f"  ✓ Saved screenshot: {screenshot_file}")
    except Exception as e:
        print(f"  ⚠ Could not save screenshot: {e}")
    
    # Save as HTML for interactive viewing - this is the key addition!
    try:
        html_file = os.path.join(output_dir, 'ansys_model_visualization.html')
        plotter.export_html(html_file)
        print(f"  ✓ Saved interactive HTML: {html_file}")
        print(f"    → Download this file to view the 3D model interactively in your browser")
    except Exception as e:
        print(f"  ⚠ Could not save HTML: {e}")
    
    return coord_df


def print_summary(coord_df, reference_z):
    """Print summary of coordinate system analysis"""
    
    print("\nCoordinate System Analysis Summary")
    print("="*50)
    
    print(f"  Elements analyzed: {len(coord_df)}")
    print(f"  Reference Z level (closest to 0): {reference_z:.4f}")
    
    # Show Z-distance from zero for all elements
    print("\n  Element distances from Z=0:")
    for _, row in coord_df.iterrows():
        z_distance = abs(row['centroid_z'])
        print(f"    Element {row['element_id']:>6}: Z={row['centroid_z']:8.4f} (distance from 0: {z_distance:6.4f})")
    
    # Analyze coordinate system orientations
    print("\n  X-axis orientations (angle from global X):")
    for _, row in coord_df.iterrows():
        x_vec = np.array([row['x_axis_x'], row['x_axis_y'], row['x_axis_z']])
        angle_with_global_x = np.arccos(np.clip(np.dot(x_vec, [1, 0, 0]), -1, 1)) * 180 / np.pi
        print(f"    Element {row['element_id']:>6}: {angle_with_global_x:6.1f}°")
    
    print("\n  Y-axis orientations (angle from global Y):")
    for _, row in coord_df.iterrows():
        y_vec = np.array([row['y_axis_x'], row['y_axis_y'], row['y_axis_z']])
        angle_with_global_y = np.arccos(np.clip(np.dot(y_vec, [0, 1, 0]), -1, 1)) * 180 / np.pi
        print(f"    Element {row['element_id']:>6}: {angle_with_global_y:6.1f}°")
    
    print("\n  Z-axis orientations (angle from global Z):")
    for _, row in coord_df.iterrows():
        z_vec = np.array([row['z_axis_x'], row['z_axis_y'], row['z_axis_z']])
        angle_with_global_z = np.arccos(np.clip(np.dot(z_vec, [0, 0, 1]), -1, 1)) * 180 / np.pi
        print(f"    Element {row['element_id']:>6}: {angle_with_global_z:6.1f}°")


def main():
    """Main function to visualize the ANSYS model"""
    
    print("\nANSYS MODEL VISUALIZATION")
    print("="*50)
    
    # Parse arguments
    args = parse_arguments()
    
    results_folder = args.results_folder
    print(f"\nResults folder: {results_folder}")
    
    # Connect to MAPDL using strain_energy_analysis function directly
    print("\\nLaunching MAPDL Session")
    print("="*50)
    print(f"  Ansys path: {args.ansys_path}")
    print("  Using strain_energy_analysis connection function...")
    
    mapdl = connect_to_mapdl(args.ansys_path)
    print("  ✓ MAPDL session launched successfully")
    
    try:
        # Load model using strain_energy_analysis function directly
        print("\\nLoading Model")
        print("="*50)
        print("  Using strain_energy_analysis loading function...")
        
        load_results(mapdl, results_folder, args.db_file, 'file.rst')
        print("  ✓ Model and results loaded using strain_energy_analysis functions")
        
        # Get model information as PyVista grid
        pv_grid = get_model_info(mapdl)
        
        if pv_grid is None:
            print("ERROR: Failed to extract PyVista grid")
            return
        
        # Find elements in specified Z range
        selected_cell_ids, selected_element_ids, reference_z = find_elements_in_z_range(
            pv_grid, mapdl, z_min=args.z_min, z_max=args.z_max, max_elements=args.max_elements
        )
        
        if not selected_cell_ids:
            print("ERROR: No elements found in Z range")
            return
        
        # Get material information for selected elements using strain_energy_analysis functions
        element_materials, unique_materials = get_selected_element_materials(mapdl, selected_element_ids)
        
        # Create material color mapping
        material_color_map = create_material_color_map(unique_materials)
        
        # Create PyVista visualization
        plotter, coordinate_systems = create_pyvista_visualization(
            pv_grid, selected_cell_ids, selected_element_ids, element_materials, 
            material_color_map, interactive=args.interactive
        )
        
        # Save visualization files and coordinate system data
        output_dir = '/projects/stable/mchetan/impact/pythonProcessing/viz_outputs'
        os.makedirs(output_dir, exist_ok=True)
        coord_df = save_visualization_files(plotter, coordinate_systems, output_dir)
        
        # Print analysis summary
        print_summary(coord_df, reference_z)
        
        # Show plot if interactive mode
        if args.interactive:
            print("\n✓ Displaying interactive visualization...")
            plotter.show()
        else:
            print("\n✓ Files saved - check the HTML file for interactive viewing")
        
    finally:
        # Clean up
        mapdl.exit()


if __name__ == "__main__":
    main()