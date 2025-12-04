#!/usr/bin/env python3
"""
Convert LTL POMDPs to reachability POMDPs.

For LTL POMDPs with formulas like "F p0" (eventually p0), we convert them to 
reachability format by identifying states where the agent receives observations
that satisfy atom 0 (p0). These become the target states.

The key is that p0 holds when certain observations are made, and we identify
states that reliably produce these observations.
"""

import os
import sys
import glob
import re
from pathlib import Path


def parse_ltl_formula(content):
    """Extract LTL specifications from the content."""
    ltl_specs = []
    lines = content.split('\n')
    in_ltl_section = False
    
    for line in lines:
        if '# LTL Specifications:' in line:
            in_ltl_section = True
            continue
        if in_ltl_section:
            if line.strip().startswith('#   '):
                ltl_specs.append(line.strip()[1:].strip())
            elif line.strip() and not line.strip().startswith('#'):
                break
    
    return ltl_specs


def ltl_is_simple_reachability(ltl_specs):
    """
    Check if the LTL formula is a simple reachability objective (F p0).
    Returns True if the main objective is reaching p0.
    """
    for spec in ltl_specs:
        # Remove numbering like "1. "
        spec = re.sub(r'^\d+\.\s*', '', spec)
        # Check if it's a reachability formula
        if spec.strip() in ['F p0', 'F(p0)', 'F (p0)', 'Eventually p0']:
            return True
        # Also accept formulas where F p0 is the main part
        if 'F p0' in spec and not spec.startswith('G'):
            return True
    return False


def parse_ltl_pomdp(filename):
    """
    Parse an LTL POMDP file to extract atom definitions.
    
    Returns:
        dict with keys: content, atom_observations (dict mapping atom_id to observations)
    """
    with open(filename, 'r') as f:
        content = f.read()
    
    result = {
        'content': content,
        'atom_observations': {}
    }
    
    # Parse atom definitions
    # Format: atom <id>: <obs1> <obs2> ...
    atom_pattern = r'atom\s+(\d+)\s*:\s*([^\n]+)'
    for match in re.finditer(atom_pattern, content):
        atom_id = int(match.group(1))
        obs_list = match.group(2).strip().split()
        result['atom_observations'][atom_id] = obs_list
    
    return result


def get_observations_from_content(content):
    """Extract observation names from the POMDP content."""
    obs_match = re.search(r'observations:\s*([^\n]+)', content, re.IGNORECASE)
    if obs_match:
        obs_str = obs_match.group(1).strip()
        if obs_str.isdigit():
            # Numeric observations
            num_obs = int(obs_str)
            return [f'o{i}' for i in range(num_obs)]
        else:
            return obs_str.split()
    return []


def get_states_from_content(content):
    """Extract state names from the POMDP content."""
    states_match = re.search(r'states:\s*([^\n]+)', content, re.IGNORECASE)
    if states_match:
        states_str = states_match.group(1).strip()
        if states_str.isdigit():
            # Numeric states
            num_states = int(states_str)
            return [f's{i}' for i in range(num_states)]
        else:
            return states_str.split()
    return []


def find_target_states_from_observations(content, target_observations, all_observations, all_states):
    """
    Find states where target observations occur with high probability.
    
    Analyzes O: matrices to determine which states reliably produce target observations.
    """
    target_states = set()
    
    # Parse O: sections in matrix format
    # Format: O: action
    #         prob_matrix (one row per state, one column per observation)
    
    lines = content.split('\n')
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        
        # Look for O: action lines
        if line.startswith('O:'):
            action = line.split(':')[1].strip() if ':' in line else None
            i += 1
            
            # Read matrix rows (one per state)
            matrix_rows = []
            while i < len(lines):
                next_line = lines[i].strip()
                # Check if it's a probability row
                if next_line and (next_line[0].isdigit() or next_line[0] == '.'):
                    probs = [float(p) for p in next_line.split()]
                    matrix_rows.append(probs)
                    i += 1
                elif not next_line:
                    # Empty line, continue
                    i += 1
                else:
                    # Hit next section
                    break
            
            # Analyze matrix: for each state (row), check if it produces target observations
            if len(matrix_rows) == len(all_states) and len(matrix_rows[0]) == len(all_observations):
                for state_idx, probs in enumerate(matrix_rows):
                    # Check each target observation
                    for target_obs in target_observations:
                        if target_obs in all_observations:
                            obs_idx = all_observations.index(target_obs)
                            # If this state produces target observation with high probability
                            if probs[obs_idx] >= 0.9:
                                target_states.add(all_states[state_idx])
                                break  # Found target observation for this state
        else:
            i += 1
    
    return target_states


def convert_ltl_to_reachability(input_file, output_file):
    """
    Convert an LTL POMDP file to reachability format.
    
    Returns:
        True if conversion succeeded, False otherwise
    """
    basename = os.path.basename(input_file)
    print(f"\nProcessing {basename}...")
    
    # Parse the file
    parsed = parse_ltl_pomdp(input_file)
    if not parsed['atom_observations']:
        print(f"  ⚠ No atom definitions found")
        return False
    
    # Parse LTL formula
    ltl_specs = parse_ltl_formula(parsed['content'])
    if not ltl_specs:
        print(f"  ⚠ No LTL specifications found")
        return False
    
    print(f"  LTL: {ltl_specs}")
    
    # Check if it's a simple reachability formula
    if not ltl_is_simple_reachability(ltl_specs):
        print(f"  ⚠ Not a simple reachability formula (F p0)")
        return False
    
    # Get atom 0 (p0) observations - these define the target
    if 0 not in parsed['atom_observations']:
        print(f"  ⚠ No atom 0 (p0) found")
        return False
    
    target_observations = parsed['atom_observations'][0]
    print(f"  Target observations (p0): {target_observations}")
    
    # Get all observations and states
    all_observations = get_observations_from_content(parsed['content'])
    all_states = get_states_from_content(parsed['content'])
    
    print(f"  States: {len(all_states)}, Observations: {len(all_observations)}")
    
    # Identify target states - states that ONLY produce p0 observations
    # (or produce p0 observations with very high probability)
    target_states = find_target_states_from_observations(
        parsed['content'], target_observations, all_observations, all_states
    )
    
    if not target_states:
        print(f"  ⚠ Could not identify target states")
        return False
    
    print(f"  Target states identified: {len(target_states)} states")
    if len(target_states) <= 10:
        print(f"    {sorted(target_states)}")
    
    # Check if "start" is in target_states - if so, we need to handle it specially
    # because "start" is a keyword in the POMDP format
    has_start_state = 'start' in all_states
    if has_start_state and 'start' in target_states:
        # Remove 'start' from target states to avoid keyword conflict
        target_states = [s for s in target_states if s != 'start']
        print(f"  ⚠ Removed 'start' from target states (keyword conflict)")
    
    # Write converted file
    lines = parsed['content'].split('\n')
    output_lines = []
    
    # Build output in memory first
    output_lines.append(f"# Reachability POMDP converted from LTL format")
    output_lines.append(f"# Original file: {basename}")
    output_lines.append(f"# LTL formula: {' AND '.join(ltl_specs)}")
    output_lines.append(f"# Target states: states producing p0 observations")
    output_lines.append("")
    
    # Check if "start" is a state name (will cause parsing issues)
    has_start_state = 'start' in all_states
    
    # Process each line
    i = 0
    target_written = False
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
            
        # Skip LTL specification comments
        if '# LTL Specifications:' in line or (stripped.startswith('#   ') and any(x in stripped for x in ['F p0', 'G !p', 'G (p'])):
            i += 1
            continue
        
        # Skip atom definitions
        if stripped.startswith('atom '):
            i += 1
            continue
        
        # Add target line after observations
        if stripped.startswith('observations:') and not target_written:
            output_lines.append(line)
            output_lines.append("")
            output_lines.append(f"target: {' '.join(sorted(target_states))}")
            target_written = True
            i += 1
            continue
        
        # Handle start directives
        if stripped.startswith('start '):
            if has_start_state and 'start' in stripped:
                # Convert "start include: start" to proper format
                # Find the state named "start" and create a distribution
                start_idx = all_states.index('start')
                probs = ['0.0'] * len(all_states)
                probs[start_idx] = '1.0'
                output_lines.append("start:")
                output_lines.append(' '.join(probs))
            else:
                # Keep the original start directive
                output_lines.append(line)
            i += 1
            continue
        
        # Skip comments about atomic propositions
        if '# Atomic propositions' in line or '# p0:' in line or '# p1:' in line:
            i += 1
            continue
        
        # Write other lines
        output_lines.append(line)
        i += 1
    
    # Post-process: remove blank lines from preamble
    final_lines = []
    in_preamble = True
    
    for line in output_lines:
        # Check if we've reached the data sections (T:, O:, R:)
        if line.strip().startswith(('T:', 'O:', 'R:')):
            in_preamble = False
        
        # In preamble, skip blank lines; outside preamble, keep everything
        if in_preamble and line.strip() == '':
            continue
        final_lines.append(line)
    
    # Write to file
    with open(output_file, 'w') as f:
        f.write('\n'.join(final_lines) + '\n')
    
    print(f"  ✓ Converted successfully")
    return True


def main():
    pps_dir = 'examples/pps'
    output_dir = 'examples/pps-reach'
    
    # Create output directory
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    # Find all ltl-*.pomdp files
    pattern = os.path.join(pps_dir, 'ltl-*.pomdp')
    files = sorted(glob.glob(pattern))
    
    if not files:
        print(f"No ltl-*.pomdp files found in {pps_dir}")
        return
    
    print(f"Found {len(files)} LTL POMDP files")
    print(f"Converting to reachability format in {output_dir}/\n")
    
    converted = 0
    skipped = 0
    
    for input_file in files:
        basename = os.path.basename(input_file)
        # Convert ltl-*.pomdp to reach-*.pomdp
        output_name = basename.replace('ltl-', 'reach-')
        output_file = os.path.join(output_dir, output_name)
        
        try:
            success = convert_ltl_to_reachability(input_file, output_file)
            if success:
                converted += 1
            else:
                skipped += 1
        except Exception as e:
            print(f"  ✗ Error: {e}")
            import traceback
            traceback.print_exc()
            skipped += 1
    
    print("\n" + "="*60)
    print(f"Conversion Summary:")
    print(f"  Converted: {converted}")
    print(f"  Skipped: {skipped}")
    print(f"  Total: {len(files)}")
    print(f"\nOutput directory: {output_dir}")


if __name__ == '__main__':
    main()
