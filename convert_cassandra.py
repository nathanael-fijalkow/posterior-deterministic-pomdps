#!/usr/bin/env python3
"""
Convert Cassandra POMDP files to reachability POMDPs.

For POMDPs with reward structures, we identify states where positive rewards
can be obtained and convert them to target states for reachability objectives.
"""

import os
import sys
import glob
import re
from pathlib import Path
from collections import defaultdict


def parse_cassandra_pomdp(filename):
    """
    Parse a Cassandra-format POMDP file to extract reward information.
    
    Returns:
        dict with keys: states, actions, observations, start, T, O, R (rewards)
        or None if parsing fails
    """
    with open(filename, 'r') as f:
        content = f.read()
    
    result = {
        'states': [],
        'actions': [],
        'observations': [],
        'start': None,
        'T': {},
        'O': {},
        'R': {},  # Reward structure
        'discount': None,
        'values': None
    }
    
    # Parse preamble
    states_match = re.search(r'states:\s*([^\n]+)', content, re.IGNORECASE)
    if states_match:
        states_str = states_match.group(1).strip()
        # Could be integer or list of names
        if states_str.isdigit():
            num_states = int(states_str)
            result['states'] = [f's{i}' for i in range(num_states)]
        else:
            result['states'] = states_str.split()
    
    actions_match = re.search(r'actions:\s*([^\n]+)', content, re.IGNORECASE)
    if actions_match:
        actions_str = actions_match.group(1).strip()
        if actions_str.isdigit():
            num_actions = int(actions_str)
            result['actions'] = [f'a{i}' for i in range(num_actions)]
        else:
            result['actions'] = actions_str.split()
    
    obs_match = re.search(r'observations:\s*([^\n]+)', content, re.IGNORECASE)
    if obs_match:
        obs_str = obs_match.group(1).strip()
        if obs_str.isdigit():
            num_obs = int(obs_str)
            result['observations'] = [f'o{i}' for i in range(num_obs)]
        else:
            result['observations'] = obs_str.split()
    
    # Parse discount and values
    discount_match = re.search(r'discount:\s*([0-9.]+)', content, re.IGNORECASE)
    if discount_match:
        result['discount'] = float(discount_match.group(1))
    
    values_match = re.search(r'values:\s*(\w+)', content, re.IGNORECASE)
    if values_match:
        result['values'] = values_match.group(1).strip()
    
    # Parse start distribution
    start_match = re.search(r'start:\s*\n((?:[0-9.]+\s*)+)', content, re.IGNORECASE)
    if start_match:
        probs = [float(p) for p in start_match.group(1).strip().split()]
        result['start'] = probs
    
    # Parse reward structure
    # R: <action> : <start-state> : <end-state> : <observation> <reward>
    # or R: <action> : <start-state> <reward>
    # or R: <action> <reward>
    reward_pattern = r'R:\s*(\S+)(?:\s*:\s*(\S+))?(?:\s*:\s*(\S+))?(?:\s*:\s*(\S+))?\s+([0-9.-]+)'
    for match in re.finditer(reward_pattern, content):
        action = match.group(1)
        start_state = match.group(2) if match.group(2) else '*'
        end_state = match.group(3) if match.group(3) else '*'
        obs = match.group(4) if match.group(4) else '*'
        reward = float(match.group(5))
        
        key = (action, start_state, end_state, obs)
        result['R'][key] = reward
    
    return result if result['states'] else None


def identify_target_states(parsed):
    """
    Identify target states based on reward structure.
    
    A state is a target if it (or transitions from it) provide positive rewards.
    
    Returns:
        set of target state names
    """
    if not parsed['R']:
        return set()
    
    target_states = set()
    
    # Strategy: Find states where rewards can be obtained
    # Look for positive rewards in the reward structure
    for (action, start_state, end_state, obs), reward in parsed['R'].items():
        if reward > 0:
            # Positive reward can be obtained
            # The target could be the start state or end state
            if start_state != '*':
                # Check if it's a numeric state ID
                if start_state.isdigit():
                    state_name = f's{start_state}'
                else:
                    state_name = start_state
                if state_name in parsed['states']:
                    target_states.add(state_name)
            if end_state != '*':
                # Check if it's a numeric state ID
                if end_state.isdigit():
                    state_name = f's{end_state}'
                else:
                    state_name = end_state
                if state_name in parsed['states']:
                    target_states.add(state_name)
    
    return target_states


def convert_cassandra_to_reachability(input_file, output_file):
    """
    Convert a Cassandra POMDP file to our reachability format.
    
    Returns:
        True if conversion succeeded, False otherwise
    """
    print(f"\nProcessing {os.path.basename(input_file)}...")
    
    # Parse the file
    parsed = parse_cassandra_pomdp(input_file)
    if not parsed:
        print(f"  ✗ Failed to parse")
        return False
    
    print(f"  States: {len(parsed['states'])}, Actions: {len(parsed['actions'])}, Obs: {len(parsed['observations'])}")
    
    # Identify target states
    target_states = identify_target_states(parsed)
    
    if not target_states:
        print(f"  ⚠ No clear target states identified from rewards")
        return False
    
    print(f"  Target states identified: {sorted(target_states)}")
    
    # Read original file
    with open(input_file, 'r') as f:
        content = f.read()
    
    # Check if states were defined as integers
    states_match = re.search(r'states:\s*(\d+)', content, re.IGNORECASE)
    states_as_int = states_match is not None
    
    # Check if there's a start distribution (not commented out)
    has_start = False
    for line in content.split('\n'):
        stripped = line.strip()
        if stripped and not stripped.startswith('#'):
            # Check for any form of start: directive
            if stripped.startswith('start:') or stripped.startswith('start '):
                has_start = True
                break
    
    # Write converted file
    with open(output_file, 'w') as f:
        # Write header
        f.write(f"# Reachability POMDP converted from Cassandra format\n")
        f.write(f"# Original file: {os.path.basename(input_file)}\n")
        f.write(f"# Target states identified from reward structure\n\n")
        
        lines = content.split('\n')
        i = 0
        in_matrix = False
        matrix_lines = []
        target_written = False
        
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()
            
            # Skip discount and values lines
            if stripped.startswith('discount:') or stripped.startswith('values:'):
                i += 1
                continue
            
            # Skip reward lines
            if stripped.startswith('R:'):
                i += 1
                # Also skip the next line if it looks like a reward value
                if i < len(lines):
                    next_line = lines[i].strip()
                    # Check if it's a number (possibly negative)
                    if next_line and (next_line[0].isdigit() or next_line[0] in ['-', '.']):
                        # Skip this line too
                        i += 1
                continue
            
            # Replace states: N with states: s0 s1 ... sN-1
            if states_as_int and stripped.startswith('states:'):
                num_states = int(stripped.split(':')[1].strip())
                state_names = ' '.join([f's{j}' for j in range(num_states)])
                f.write(f"states: {state_names}\n")
                i += 1
                continue
            
            # Replace actions: N with actions: a0 a1 ... aN-1
            actions_match = re.match(r'actions:\s*(\d+)', stripped, re.IGNORECASE)
            if actions_match:
                num_actions = int(actions_match.group(1))
                action_names = ' '.join([f'a{j}' for j in range(num_actions)])
                f.write(f"actions: {action_names}\n")
                i += 1
                continue
            
            # Replace observations: N with observations: o0 o1 ... oN-1
            obs_match = re.match(r'observations:\s*(\d+)', stripped, re.IGNORECASE)
            if obs_match:
                num_obs = int(obs_match.group(1))
                obs_names = ' '.join([f'o{j}' for j in range(num_obs)])
                f.write(f"observations: {obs_names}\n")
                # Add target line after observations
                f.write(f"\ntarget: {' '.join(sorted(target_states))}\n")
                target_written = True
                # Add default start if missing
                if not has_start:
                    f.write(f"\nstart: uniform\n")
                i += 1
                continue
            
            # Add target line after observations (if not numeric observations)
            if stripped.startswith('observations:') and not obs_match:
                f.write(line + '\n')
                f.write(f"\ntarget: {' '.join(sorted(target_states))}\n")
                target_written = True
                # Add default start if missing
                if not has_start:
                    f.write(f"\nstart: uniform\n")
                i += 1
                continue
            
            # Handle T: and O: sections with multi-line matrices
            if stripped.startswith('T:') or stripped.startswith('O:'):
                # For O: lines with state references, convert numeric states to sN format
                if stripped.startswith('O:') and states_as_int:
                    # Parse the O: line format: O: action : state : obs prob
                    parts = stripped.split(':')
                    if len(parts) >= 4:
                        # Has state reference in the middle
                        state_ref = parts[2].strip()
                        if state_ref.isdigit():
                            # Convert numeric state to sN format
                            state_ref = f's{state_ref}'
                            # Reconstruct the line
                            line = f"O: {parts[1].strip()} : {state_ref} : {':'.join(parts[3:])}"
                            stripped = line.strip()
                
                # Write the header line
                f.write(line + '\n')
                i += 1
                # Collect matrix rows
                matrix_lines = []
                while i < len(lines):
                    next_line = lines[i].strip()
                    # Check if this is a probability row (starts with number or minus)
                    if next_line and (next_line[0].isdigit() or next_line[0] == '-' or next_line[0] == '.'):
                        matrix_lines.append(next_line)
                        i += 1
                    elif not next_line:
                        # Empty line, keep going
                        i += 1
                    else:
                        # Hit next section
                        break
                
                # Write all matrix rows on one line if there are multiple rows
                if len(matrix_lines) > 1:
                    all_probs = ' '.join(matrix_lines)
                    f.write(all_probs + '\n')
                elif len(matrix_lines) == 1:
                    f.write(matrix_lines[0] + '\n')
                
                # Add blank line after matrix
                f.write('\n')
                continue
            
            # Write other lines
            f.write(line + '\n')
            i += 1
    
    print(f"  ✓ Converted successfully")
    return True


def main():
    cassandra_dir = 'examples/cassandra'
    output_dir = 'examples/cassandra-reach'
    
    # Create output directory
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    # Find all POMDP files
    pattern = os.path.join(cassandra_dir, '*.POMDP')
    files = sorted(glob.glob(pattern))
    
    if not files:
        # Try lowercase
        pattern = os.path.join(cassandra_dir, '*.pomdp')
        files = sorted(glob.glob(pattern))
    
    if not files:
        print(f"No POMDP files found in {cassandra_dir}")
        return
    
    print(f"Found {len(files)} Cassandra POMDP files")
    print(f"Converting to reachability format in {output_dir}/\n")
    
    converted = 0
    skipped = 0
    failed = 0
    
    for input_file in files:
        basename = os.path.basename(input_file)
        # Convert .POMDP to .pomdp
        output_name = basename.replace('.POMDP', '.pomdp').replace('.pomdp', '-reach.pomdp')
        output_file = os.path.join(output_dir, output_name)
        
        try:
            success = convert_cassandra_to_reachability(input_file, output_file)
            if success:
                converted += 1
            else:
                skipped += 1
        except Exception as e:
            print(f"  ✗ Error: {e}")
            failed += 1
    
    print("\n" + "="*60)
    print(f"Conversion Summary:")
    print(f"  Converted: {converted}")
    print(f"  Skipped: {skipped}")
    print(f"  Failed: {failed}")
    print(f"  Total: {len(files)}")
    print(f"\nOutput directory: {output_dir}")


if __name__ == '__main__':
    main()
