#!/usr/bin/env python3
"""
Benchmark Comparison Tool for Strain Energy Analysis

Compares strain energy results from strain_energy_analysis.py against reference YAML benchmark data.

Reference data structure:
- Materials: adhesive (1-4 combined), biaxial (9), uniaxial (10)
- Format: [material][direction][mode_index] where mode_index is 0-based for modes 7+
- Directions: 11, 22, 33, 23, 13, 12 (stress/strain components)

Usage:
    python3 benchmark_comparison.py --results-csv /path/to/strain_energy_results.csv --reference-yaml /path/to/reference.yaml
"""

import argparse
import yaml
import pandas as pd
import numpy as np
from pathlib import Path
import plotly.graph_objects as go
import plotly.subplots as sp
from plotly.offline import plot
import sys

def load_reference_data(yaml_path):
    """Load reference benchmark data from YAML file."""
    with open(yaml_path, 'r') as f:
        data = yaml.safe_load(f)
    
    print(f"Loading reference data from: {yaml_path}")
    
    # Extract component order
    component_order = data['component_order']
    print(f"Component order: {component_order}")
    
    # Extract mode names if available
    mode_names = []
    if 'modes' in data and isinstance(data['modes'], list):
        mode_names = data['modes']
        print(f"Reference mode names: {mode_names}")
    else:
        print("No mode names found in reference YAML")
    
    # Extract material data
    materials = {}
    for mat_name in ['adhesive', 'biaxial', 'uniaxial']:
        if mat_name in data:
            materials[mat_name] = np.array(data[mat_name])
            shape = materials[mat_name].shape
            print(f"Material '{mat_name}': {shape[0]} directions × {shape[1]} modes")
    
    return materials, component_order, mode_names

def load_analysis_results(csv_path):
    """Load strain energy analysis results from CSV."""
    df = pd.read_csv(csv_path)
    
    # Filter for ELEMENT-LOCAL coordinate system only
    # The reference benchmark data is in element-local coordinates!
    df_local = df[df['coordinate_system'] == 'element_local'].copy()
    
    print(f"Loaded analysis results: {len(df_local)} records")
    
    # Get unique modes and materials
    modes = sorted(df_local['mode'].unique())
    materials = sorted(df_local['material_id'].unique())
    
    print(f"Modes available: {modes}")
    print(f"Materials available: {materials}")
    
    return df_local

def calculate_directional_energy_fractions(df_local):
    """
    Calculate directional energy fractions from analysis results.
    
    IMPORTANT: The reference YAML contains fractions of TOTAL MODAL ENERGY
    calculated in ELEMENT-LOCAL coordinate systems.
    For any given mode, the sum of all materials and all directions = 1.0
    
    Maps CSV columns to component order [11, 22, 33, 23, 13, 12]:
    - energy_X -> 11 (σ11, ε11) - LOCAL X direction
    - energy_Y -> 22 (σ22, ε22) - LOCAL Y direction
    - energy_Z -> 33 (σ33, ε33) - LOCAL Z direction  
    - energy_YZ -> 23 (σ23, ε23) - LOCAL YZ shear
    - energy_XZ -> 13 (σ13, ε13) - LOCAL XZ shear
    - energy_XY -> 12 (σ12, ε12) - LOCAL XY shear
    """
    
    # Define mapping from CSV columns to component indices
    component_mapping = {
        'energy_X': 0,    # 11 component
        'energy_Y': 1,    # 22 component  
        'energy_Z': 2,    # 33 component
        'energy_YZ': 3,   # 23 component
        'energy_XZ': 4,   # 13 component
        'energy_XY': 5    # 12 component
    }
    
    results = {}
    modes = sorted(df_local['mode'].unique())
    mode_names_dict = {}
    
    for mode in modes:
        mode_data = df_local[df_local['mode'] == mode]
        
        # Get mode name if available
        if 'mode_name' in mode_data.columns and not mode_data['mode_name'].empty:
            mode_name = mode_data['mode_name'].iloc[0]
            mode_names_dict[mode] = mode_name
        
        # Calculate TOTAL modal energy (across all materials) in LOCAL coordinates
        total_modal_energy = mode_data['total_energy'].sum()
        
        # Group materials according to benchmark categories
        material_groups = {
            'adhesive': [1, 2, 3, 4],    # Combine materials 1-4
            'biaxial': [9],              # Material 9
            'uniaxial': [10]             # Material 10
        }
        
        for group_name, mat_ids in material_groups.items():
            group_data = mode_data[mode_data['material_id'].isin(mat_ids)]
            
            if group_data.empty:
                continue
                
            if group_name not in results:
                results[group_name] = {comp: [] for comp in component_mapping.keys()}
            
            # Calculate directional fractions as fraction of TOTAL MODAL ENERGY
            # This matches the YAML format where all materials/directions sum to 1.0
            for csv_col, comp_idx in component_mapping.items():
                component_energy = group_data[csv_col].sum()
                fraction = component_energy / total_modal_energy if total_modal_energy > 0 else 0
                results[group_name][csv_col].append(fraction)
    
    return results, modes, mode_names_dict

def compare_results(analysis_results, reference_data, modes, mode_names_dict, reference_mode_names, component_order):
    """Compare analysis results against reference benchmark data using mode name matching."""
    
    print("\n" + "="*80)
    print("BENCHMARK COMPARISON RESULTS (MODE NAME MATCHING)")
    print("="*80)
    
    # Create mapping from mode names to indices in reference data
    ref_mode_to_idx = {name: idx for idx, name in enumerate(reference_mode_names)}
    
    # Map CSV column names to component order indices
    csv_to_comp = {
        'energy_X': 0,   # 11
        'energy_Y': 1,   # 22
        'energy_Z': 2,   # 33
        'energy_YZ': 3,  # 23
        'energy_XZ': 4,  # 13
        'energy_XY': 5   # 12
    }
    
    comparison_results = {}
    matched_modes = []
    
    print(f"Analysis modes available: {list(mode_names_dict.values())}")
    print(f"Reference modes available: {reference_mode_names}")
    
    # Find matching modes by name
    for mode_num, mode_name in mode_names_dict.items():
        if mode_name in ref_mode_to_idx:
            matched_modes.append((mode_num, mode_name, ref_mode_to_idx[mode_name]))
    
    print(f"Matched modes: {[(name, ref_idx) for _, name, ref_idx in matched_modes]}")
    
    if not matched_modes:
        print("❌ ERROR: No matching mode names found between analysis and reference data!")
        return {}
    
    for mat_name in ['adhesive', 'biaxial', 'uniaxial']:
        if mat_name not in analysis_results or mat_name not in reference_data:
            print(f"\nSkipping {mat_name} - not found in both datasets")
            continue
            
        print(f"\n{mat_name.upper()} MATERIAL COMPARISON:")
        print("-" * 50)
        
        comparison_results[mat_name] = {}
        
        # Compare each directional component
        for csv_col, comp_idx in csv_to_comp.items():
            comp_name = f"{component_order[comp_idx]:.0f}"
            
            if csv_col not in analysis_results[mat_name]:
                continue
            
            # Extract matched values by mode name
            analysis_values = []
            reference_values = []
            mode_labels = []
            
            for mode_num, mode_name, ref_idx in matched_modes:
                # Find analysis result for this mode
                analysis_mode_idx = modes.index(mode_num) if mode_num in modes else None
                
                if analysis_mode_idx is not None and analysis_mode_idx < len(analysis_results[mat_name][csv_col]):
                    analysis_val = analysis_results[mat_name][csv_col][analysis_mode_idx]
                    reference_val = reference_data[mat_name][comp_idx, ref_idx]
                    
                    analysis_values.append(analysis_val)
                    reference_values.append(reference_val)
                    mode_labels.append(mode_name)
            
            if len(analysis_values) == 0:
                continue
            
            analysis_values = np.array(analysis_values)
            reference_values = np.array(reference_values)
            
            # Calculate comparison metrics (absolute differences only)
            abs_diff = np.abs(analysis_values - reference_values)
            
            max_abs_diff = np.max(abs_diff)
            mean_abs_diff = np.mean(abs_diff)
            rms_diff = np.sqrt(np.mean(abs_diff**2))
            
            comparison_results[mat_name][comp_name] = {
                'analysis': analysis_values,
                'reference': reference_values,
                'mode_names': mode_labels,
                'max_abs_diff': max_abs_diff,
                'mean_abs_diff': mean_abs_diff,
                'rms_diff': rms_diff
            }
            
            print(f"Component {comp_name} ({csv_col}):")
            print(f"  Max absolute difference: {max_abs_diff:.6f}")
            print(f"  Mean absolute difference: {mean_abs_diff:.6f}")
            print(f"  RMS difference: {rms_diff:.6f}")
            
            # Show mode comparisons by name
            print(f"  Mode comparisons:")
            for i, (analysis_val, ref_val, diff, mode_name) in enumerate(zip(analysis_values, reference_values, abs_diff, mode_labels)):
                print(f"    {mode_name}: Analysis={analysis_val:.6f}, Reference={ref_val:.6f}, Diff={diff:.6f}")
                if i >= 4:  # Limit to first 5 modes
                    break
    
    return comparison_results

def create_comparison_plots(comparison_results, output_dir):
    """Create interactive comparison plots for each material and component using Plotly."""
    
    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True)
    
    print(f"\nCreating interactive comparison plots in: {output_dir}")
    
    for mat_name, mat_data in comparison_results.items():
        comp_names = list(mat_data.keys())
        
        # Create subplots with 2 rows, 3 columns
        fig = sp.make_subplots(
            rows=2, cols=3,
            subplot_titles=[f'Component {comp_name}' for comp_name in comp_names[:6]],
            vertical_spacing=0.12,
            horizontal_spacing=0.08
        )
        
        for i, comp_name in enumerate(comp_names[:6]):  # Max 6 components
            row = (i // 3) + 1
            col = (i % 3) + 1
            
            comp_data = mat_data[comp_name]
            mode_names = comp_data['mode_names']
            
            # Analysis trace
            fig.add_trace(
                go.Scatter(
                    x=mode_names,
                    y=comp_data['analysis'],
                    mode='lines+markers',
                    name='Analysis',
                    line=dict(color='blue', width=2),
                    marker=dict(size=8, symbol='circle'),
                    showlegend=(i == 0),  # Only show legend on first subplot
                    hovertemplate='<b>Analysis</b><br>' +
                                'Mode: %{x}<br>' +
                                'Energy Fraction: %{y:.6f}<extra></extra>'
                ),
                row=row, col=col
            )
            
            # Reference trace
            fig.add_trace(
                go.Scatter(
                    x=mode_names,
                    y=comp_data['reference'],
                    mode='lines+markers',
                    name='Reference',
                    line=dict(color='red', width=2),
                    marker=dict(size=8, symbol='square'),
                    showlegend=(i == 0),  # Only show legend on first subplot
                    hovertemplate='<b>Reference</b><br>' +
                                'Mode: %{x}<br>' +
                                'Energy Fraction: %{y:.6f}<extra></extra>'
                ),
                row=row, col=col
            )
            
            # Update axis labels for each subplot
            fig.update_xaxes(title_text='Mode Name', row=row, col=col)
            fig.update_yaxes(title_text='Energy Fraction', row=row, col=col)
        
        # Update layout
        fig.update_layout(
            title={
                'text': f'{mat_name.upper()} Material - Strain Energy Component Comparison',
                'x': 0.5,
                'font': {'size': 20}
            },
            height=800,
            width=1400,
            font=dict(size=12),
            hovermode='closest'
        )
        
        # Add annotation with statistics
        max_diffs = [comp_data['max_abs_diff'] for comp_data in mat_data.values()]
        rms_diffs = [comp_data['rms_diff'] for comp_data in mat_data.values()]
        
        fig.add_annotation(
            text=f"Overall Max Diff: {max(max_diffs):.4f}<br>Overall RMS: {np.mean(rms_diffs):.4f}",
            xref="paper", yref="paper",
            x=0.99, y=0.99,
            showarrow=False,
            bgcolor="rgba(255, 255, 255, 0.8)",
            bordercolor="black",
            borderwidth=1
        )
        
        # Save interactive HTML plot
        plot_path = output_dir / f'{mat_name}_comparison.html'
        fig.write_html(plot_path)
        
        print(f"  Saved: {plot_path}")

def generate_summary_report(comparison_results, output_dir):
    """Generate an interactive HTML summary report with embedded plots."""
    
    output_dir = Path(output_dir)
    report_path = output_dir / 'benchmark_comparison_report.html'
    
    # Calculate overall statistics
    all_max_abs_diffs = []
    all_rms_diffs = []
    
    for mat_data in comparison_results.values():
        for comp_data in mat_data.values():
            all_max_abs_diffs.append(comp_data['max_abs_diff'])
            all_rms_diffs.append(comp_data['rms_diff'])
    
    overall_max_abs = np.max(all_max_abs_diffs) if all_max_abs_diffs else 0
    overall_mean_rms = np.mean(all_rms_diffs) if all_rms_diffs else 0
    
    # Determine assessment
    if overall_max_abs < 0.001:
        assessment = "✅ EXCELLENT: All differences < 0.001"
        status_color = "green"
    elif overall_max_abs < 0.01:
        assessment = "✅ GOOD: All differences < 0.01"
        status_color = "blue"
    elif overall_max_abs < 0.05:
        assessment = "⚠️ ACCEPTABLE: Some differences < 0.05"
        status_color = "orange"
    else:
        assessment = "❌ NEEDS INVESTIGATION: Large differences > 0.05"
        status_color = "red"
    
    # Create HTML report
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Strain Energy Benchmark Comparison Report</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            .header {{ background-color: #f0f0f0; padding: 20px; text-align: center; }}
            .summary {{ background-color: #f9f9f9; padding: 15px; margin: 20px 0; }}
            .material {{ border: 1px solid #ccc; margin: 15px 0; padding: 15px; }}
            .component {{ margin: 10px 0; padding: 10px; background-color: #f5f5f5; }}
            .status {{ color: {status_color}; font-weight: bold; font-size: 18px; }}
            .plot-link {{ display: inline-block; margin: 10px; padding: 10px 20px; background-color: #007bff; color: white; text-decoration: none; border-radius: 5px; }}
            .plot-link:hover {{ background-color: #0056b3; }}
            table {{ border-collapse: collapse; width: 100%; }}
            th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
            th {{ background-color: #f2f2f2; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>Strain Energy Benchmark Comparison Report</h1>
            <p>Generated on {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
        
        <div class="summary">
            <h2>Overall Assessment</h2>
            <p class="status">{assessment}</p>
            <p><strong>Maximum absolute difference across all components:</strong> {overall_max_abs:.6f}</p>
            <p><strong>Average RMS difference across all components:</strong> {overall_mean_rms:.6f}</p>
        </div>
        
        <div class="summary">
            <h2>Interactive Plots</h2>
            <p>Click on the links below to view interactive comparison plots:</p>
            <a href="adhesive_comparison.html" class="plot-link">Adhesive Material</a>
            <a href="biaxial_comparison.html" class="plot-link">Biaxial Material</a>
            <a href="uniaxial_comparison.html" class="plot-link">Uniaxial Material</a>
        </div>
        
        <h2>Detailed Results</h2>
    """
    
    # Add detailed results for each material
    for mat_name, mat_data in comparison_results.items():
        html_content += f"""
        <div class="material">
            <h3>{mat_name.upper()} Material</h3>
            <table>
                <tr>
                    <th>Component</th>
                    <th>Max Absolute Difference</th>
                    <th>Mean Absolute Difference</th>
                    <th>RMS Difference</th>
                    <th>Mode Comparisons</th>
                </tr>
        """
        
        for comp_name, comp_data in mat_data.items():
            # Create mode comparison string
            mode_comparisons = []
            for i, (analysis_val, ref_val, mode_name) in enumerate(zip(
                comp_data['analysis'], comp_data['reference'], comp_data['mode_names']
            )):
                diff = abs(analysis_val - ref_val)
                mode_comparisons.append(f"{mode_name}: {diff:.4f}")
                if i >= 2:  # Limit to first 3 modes for table
                    break
            
            mode_comp_str = "<br>".join(mode_comparisons)
            
            html_content += f"""
                <tr>
                    <td>Component {comp_name}</td>
                    <td>{comp_data['max_abs_diff']:.6f}</td>
                    <td>{comp_data['mean_abs_diff']:.6f}</td>
                    <td>{comp_data['rms_diff']:.6f}</td>
                    <td>{mode_comp_str}</td>
                </tr>
            """
        
        html_content += "</table></div>"
    
    html_content += """
        </body>
    </html>
    """
    
    # Write HTML report
    with open(report_path, 'w') as f:
        f.write(html_content)
    
    print(f"\nInteractive HTML report saved: {report_path}")

def main():
    parser = argparse.ArgumentParser(description='Compare strain energy analysis results against reference benchmark')
    parser.add_argument('--results-csv', required=True, help='Path to strain_energy_results.csv')
    parser.add_argument('--reference-yaml', required=True, help='Path to reference benchmark YAML')
    parser.add_argument('--output-dir', default='benchmark_comparison', help='Output directory for plots and reports')
    
    args = parser.parse_args()
    
    # Validate input files
    if not Path(args.results_csv).exists():
        print(f"Error: Results CSV not found: {args.results_csv}")
        sys.exit(1)
    
    if not Path(args.reference_yaml).exists():
        print(f"Error: Reference YAML not found: {args.reference_yaml}")
        sys.exit(1)
    
    print("STRAIN ENERGY BENCHMARK COMPARISON")
    print("="*50)
    
    # Load data
    reference_data, component_order, reference_mode_names = load_reference_data(args.reference_yaml)
    analysis_df = load_analysis_results(args.results_csv)
    
    # Calculate directional energy fractions from analysis results
    analysis_results, modes, mode_names_dict = calculate_directional_energy_fractions(analysis_df)
    
    # Compare results using mode name matching
    comparison_results = compare_results(analysis_results, reference_data, modes, mode_names_dict, reference_mode_names, component_order)
    
    # Create output directory
    output_dir = Path(args.output_dir)
    output_dir.mkdir(exist_ok=True)
    
    # Generate plots and reports
    create_comparison_plots(comparison_results, output_dir)
    generate_summary_report(comparison_results, output_dir)
    
    print(f"\n✅ Benchmark comparison complete!")
    print(f"📁 Results saved to: {output_dir}")

if __name__ == '__main__':
    main()