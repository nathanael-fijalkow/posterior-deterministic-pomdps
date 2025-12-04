# Posterior-Deterministic POMDPs

This repository implements algorithms for **posterior-deterministic POMDPs** with **reachability objectives**. A POMDP is posterior-deterministic if, after each observation, the agent can determine with certainty which state it is in (i.e., the belief becomes deterministic).

## Overview

The codebase provides:
- **POMDP data structure** with reachability objectives (target state sets)
- **POMDP parser** for `.pomdp` files with target state specifications
- **Simulation tools** for testing POMDPs interactively
- **Example problems** converted from LTL-based POMDPs to reachability objectives

## Installation

We recommend using `uv` for virtual environment management:

```bash
# Create virtual environment
uv venv

# Activate it
source .venv/bin/activate

# Install dependencies
uv pip install -r requirements.txt
```

Alternatively, use standard Python tools:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## POMDP File Format

POMDPs are specified in `.pomdp` files with the following structure:

```
# Reachability POMDP example
states: s0 s1 s2 goal
actions: left right
observations: obs0 obs1 obs2 obs_goal

target: goal

start: 0.34 0.33 0.33 0.0

T:left
0.9 0.1 0.0 0.0
0.1 0.8 0.1 0.0
0.0 0.1 0.9 0.0
0.0 0.0 0.0 1.0

T:right
...

O:left
1.0 0.0 0.0 0.0
0.0 1.0 0.0 0.0
0.0 0.0 1.0 0.0
0.0 0.0 0.0 1.0

O:right
...
```

**Key components:**
- `states:` List of state names
- `actions:` List of action names  
- `observations:` List of observation names
- `target:` Target states for reachability objective (NEW)
- `start:` Initial probability distribution over states
- `T:<action>` Transition matrix for each action (state × state)
- `O:<action>` Observation matrix for each action (state × observation)

## Simulating POMDPs

Use the simulator to interactively explore a POMDP:

```bash
python -m pomdpy.sim examples/cassandra-reach/4x4.95-reach.pomdp
```

The simulator:
- Maintains a belief state (probability distribution over states)
- Shows the hidden true state (for testing purposes)
- Indicates when target states are reached
- Allows interactive action selection

Example session:
```
POMDP Type: POMDP
States: 4 - ['s0', 's1', 's2', 'goal']
Actions: 2 - ['left', 'right']
Target states (reachability objective): ['goal']

Hidden true state: s1
  Belief state:
    s0: 0.3400
    s1: 0.3300
    s2: 0.3300

Enter action ['left', 'right']: right

  Action taken: right
  Observation: obs_goal
  Hidden true state: goal
  True state is a TARGET state (reachability objective satisfied!)
```

## Converting LTL POMDPs to Reachability POMDPs

The repository includes conversion tools for transforming LTL-based POMDPs (with atomic propositions) into reachability POMDPs:

```bash
# Convert all Cassandra examples (from examples/cassandra/ to examples/cassandra-reach/)
python convert_cassandra.py

# Convert all LTL examples (from examples/pps/ to examples/pps-reach/)
python convert_ltl_to_reachability.py
```

The conversion identifies states satisfying goal propositions (typically `p0` in LTL formulas like `F p0`) and designates them as target states.

**Conversion results:**
- Cassandra POMDPs: 17/21 successfully converted (4 skipped)
- LTL POMDPs: 46/57 successfully converted (11 failed)

**Checking posterior-determinism:**
```bash
# Check all files in a directory
python check_posterior_deterministic.py examples/cassandra-reach
python check_posterior_deterministic.py examples/pps-reach
```

## Examples

The `examples/` directory contains:

- **`cassandra-reach/`**: Reachability POMDPs converted from Cassandra POMDP examples
  - 17 files, 8 are posterior-deterministic (47%)
  - See `cassandra-reach/RESULTS.txt` for detailed results
  
- **`pps-reach/`**: Reachability POMDPs converted from LTL-based POMDPs
  - 57 files, 16 are posterior-deterministic (28%)
  - See `pps-reach/RESULTS.txt` for detailed results
  
- **`cassandra/`**: Original Cassandra POMDP files (legacy)
- **`pps/`**: Original LTL-based POMDP files (legacy)

Example domains include:
- Grid navigation problems (not posterior-deterministic)
- Tiger door problems (not posterior-deterministic)
- Maze problems (posterior-deterministic)
- Space shuttle problems (mixed results)
- Network and paint problems (posterior-deterministic)
