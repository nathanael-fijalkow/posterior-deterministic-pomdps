from pomdpy.pomdp import POMDP
from collections import defaultdict


def is_posterior_deterministic(pomdp, verbose=False):
    """
    Check if a POMDP is posterior-deterministic.
    
    A POMDP is posterior-deterministic if, given a state s and a pair (action, observation),
    there is at most one state that can be reached. In other words, for each state s,
    action a, and observation o, the set of possible next states has cardinality at most 1.
    
    Formally: For all s, a, o: |{s' : P(s'|s,a) > 0 and P(o|s',a) > 0}| <= 1
    
    Args:
        pomdp: A POMDP object
        verbose: If True, print details about violations
        
    Returns:
        bool: True if the POMDP is posterior-deterministic, False otherwise
    """
    
    for state_id in range(len(pomdp.states)):            
        for action_id in range(len(pomdp.actions)):
            # Skip if no transitions for this state-action pair
            if state_id not in pomdp.transitions or action_id not in pomdp.transitions[state_id]:
                continue
            
            # Group next states by observation
            obs_next_states = defaultdict(set)
            
            for (next_state_id, obs_id), prob in pomdp.transitions[state_id][action_id].items():
                if prob > 0:
                    obs_next_states[obs_id].add(next_state_id)
            
            # Check that each observation leads to at most one state
            for obs_id, next_states in obs_next_states.items():
                if len(next_states) > 1:
                    if verbose:
                        state_name = pomdp.states[state_id]
                        action_name = pomdp.actions[action_id]
                        obs_name = pomdp.obs[obs_id]
                        next_state_names = [pomdp.states[s] for s in next_states]
                        print(f"Violation found:")
                        print(f"  From state '{state_name}' with action '{action_name}' and observation '{obs_name}'")
                        print(f"  Can reach multiple states: {next_state_names}")
                    return False
    
    return True


if __name__ == "__main__":
    import argparse
    import sys
    from pathlib import Path
    
    # Add parent directory to path to allow running as script
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from pomdpy.parsers import pomdp as pomdp_parser
    
    parser = argparse.ArgumentParser(
        description="Check if a POMDP is posterior-deterministic.",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        "--file",
        type=str,
        required=True,
        help="Path to the POMDP file"
    )
    
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Show detailed information about violations"
    )
    
    args = parser.parse_args()
    
    # Load POMDP
    input_path = Path(args.file)
    if not input_path.exists():
        print(f"Error: File '{args.file}' not found")
        sys.exit(1)
    
    print(f"Loading POMDP from {args.file}...")
    with open(input_path, 'r') as f:
        pomdp = pomdp_parser.parse(f.read())
    
    print(f"Loaded: {type(pomdp).__name__}")
    print(f"  States: {len(pomdp.states)}")
    print(f"  Actions: {len(pomdp.actions)}")
    print(f"  Observations: {len(pomdp.obs)}")
    if pomdp.target:
        target_names = [pomdp.states[s] for s in pomdp.target]
        print(f"  Target states: {target_names}")
    
    print("\nChecking if POMDP is posterior-deterministic...")
    is_pd = is_posterior_deterministic(pomdp, verbose=args.verbose)
    
    if is_pd:
        print("✓ Result: POMDP is posterior-deterministic")
        sys.exit(0)
    else:
        print("✗ Result: POMDP is NOT posterior-deterministic")
        sys.exit(1)
