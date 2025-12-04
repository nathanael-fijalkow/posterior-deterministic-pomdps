#!/usr/bin/env python3
"""
Check which POMDPs are posterior-deterministic.

Usage:
    python check_posterior_deterministic.py [directory]
    
If no directory is specified, checks examples/pps/ by default.
Use 'cassandra' to check examples/cassandra-reach/ directory.
"""

import sys
import os
import glob
import importlib.util
import signal

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pomdpy.parsers import pomdp as pomdp_parser

# Import the function directly from the file
spec = importlib.util.spec_from_file_location('pd', 'pomdpy/posterior-deterministic.py')
pd_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pd_module)

is_posterior_deterministic = pd_module.is_posterior_deterministic


class TimeoutError(Exception):
    pass


def timeout_handler(signum, frame):
    raise TimeoutError("Computation timed out")


def main():
    # Determine which directory to check
    if len(sys.argv) > 1:
        arg = sys.argv[1]
        if arg == 'cassandra':
            examples_dir = 'examples/cassandra-reach'
            pattern = os.path.join(examples_dir, '*.pomdp')
            description = "Cassandra-converted POMDP"
        else:
            examples_dir = arg
            pattern = os.path.join(examples_dir, '*.pomdp')
            description = "POMDP"
    else:
        examples_dir = 'examples/pps'
        pattern = os.path.join(examples_dir, 'reach-*.pomdp')
        description = "reachability POMDP"
    
    files = sorted(glob.glob(pattern))
    
    if not files:
        print(f"No POMDP files found in {examples_dir}")
        return
    
    print(f"Checking {len(files)} {description} files for posterior-determinism")
    print(f"Directory: {examples_dir}\n")
    
    pd_count = 0
    non_pd_count = 0
    error_count = 0
    timeout_count = 0
    
    pd_files = []
    non_pd_files = []
    
    for input_file in files:
        basename = os.path.basename(input_file)
        
        try:
            # Set up timeout
            signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(30)  # 30 second timeout
            
            with open(input_file, 'r') as f:
                p = pomdp_parser.parse(f.read())
            
            is_pd = is_posterior_deterministic(p, verbose=False)
            
            # Cancel timeout
            signal.alarm(0)
            
            if is_pd:
                print(f"✓ {basename}")
                pd_count += 1
                pd_files.append(basename)
            else:
                print(f"✗ {basename}")
                non_pd_count += 1
                non_pd_files.append(basename)
        
        except TimeoutError:
            signal.alarm(0)  # Cancel timeout
            print(f"TIMEOUT {basename}")
            timeout_count += 1
        except Exception as e:
            signal.alarm(0)  # Cancel timeout
            print(f"ERROR {basename}: {e}")
            error_count += 1
    
    print("\n" + "="*60)
    print(f"Summary:")
    print(f"  Posterior-deterministic: {pd_count}")
    print(f"  NOT posterior-deterministic: {non_pd_count}")
    print(f"  Timeouts: {timeout_count}")
    print(f"  Errors: {error_count}")
    print(f"  Total: {len(files)}")
    
    if pd_files:
        print(f"\n✓ Posterior-deterministic files ({pd_count}):")
        for f in pd_files[:10]:  # Show first 10
            print(f"    {f}")
        if len(pd_files) > 10:
            print(f"    ... and {len(pd_files) - 10} more")
    
    if non_pd_files:
        print(f"\n✗ NOT posterior-deterministic files ({non_pd_count}):")
        for f in non_pd_files[:10]:  # Show first 10
            print(f"    {f}")
        if len(non_pd_files) > 10:
            print(f"    ... and {len(non_pd_files) - 10} more")


if __name__ == '__main__':
    main()
