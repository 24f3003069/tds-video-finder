"""MERIDIAN LOGISTICS — constraint model and optimality certificate.

Instance: FG-A581BA77D7
Install: python -m pip install z3-solver
Run: python formal_model.py
"""
import json
from collections import Counter
from z3 import Int, Or, If, Sum, Optimize, Solver, sat, unsat

INSTANCE = "FG-A581BA77D7"
MACHINES = ["M1", "M2", "M3", "M4", "M5", "M6"]
JOBS = [
    "J1", "J2", "J3", "J4", "J5", "J6", "J7", "J8", "J9",
    "J10", "J11", "J12", "J13", "J14", "J15", "J16", "J17", "J18",
]
# Entries correspond to M1 through M6, in order.
COST = {
    "J1":  [12, 10, 13, 8, 3, 11],
    "J2":  [10, 11, 8, 1, 13, 2],
    "J3":  [1, 8, 11, 7, 8, 12],
    "J4":  [8, 9, 1, 7, 11, 13],
    "J5":  [11, 7, 10, 8, 3, 12],
    "J6":  [12, 13, 12, 9, 2, 8],
    "J7":  [3, 10, 11, 12, 7, 12],
    "J8":  [9, 8, 3, 7, 11, 11],
    "J9":  [7, 9, 12, 12, 10, 1],
    "J10": [9, 3, 11, 11, 7, 8],
    "J11": [9, 13, 10, 7, 8, 1],
    "J12": [9, 8, 11, 1, 10, 12],
    "J13": [9, 8, 10, 1, 8, 12],
    "J14": [10, 11, 13, 1, 12, 8],
    "J15": [8, 2, 7, 12, 9, 11],
    "J16": [11, 12, 7, 1, 12, 11],
    "J17": [1, 9, 12, 11, 9, 13],
    "J18": [11, 3, 11, 9, 11, 12],
}
# Section B, with governing Section G resolving the stale export.
ELIGIBILITY = {
    "J1": ["M3", "M4", "M5"],
    "J2": ["M4", "M6"],
    "J3": ["M1", "M5"],
    "J4": ["M3", "M4"],
    "J5": ["M1", "M3", "M5", "M6"],
    "J6": ["M1", "M2", "M4", "M5"],
    "J7": ["M1", "M6"],
    "J8": ["M3", "M6"],
    "J9": ["M1", "M4", "M6"],
    "J10": ["M1", "M2", "M4"],
    "J11": ["M3", "M6"],
    "J12": ["M2", "M4", "M5"],
    "J13": ["M4", "M6"],
    "J14": ["M2", "M4"],  # Section G waives the provisional Section F ban.
    "J15": ["M1", "M2", "M3", "M5"],
    "J16": ["M1", "M2", "M4", "M6"],
    "J17": ["M1", "M2", "M4"],
    "J18": ["M2", "M6"],
}
SEPARATIONS = [("J15", "J6"), ("J12", "J9"), ("J3", "J4"),
               ("J11", "J4"), ("J11", "J7")]
PRECEDENCE = [("J16", "J11"), ("J4", "J2"), ("J4", "J16"), ("J4", "J9")]
CAPACITY = 4
EXACT_M1_COUNT = 3
TARGET = 33
MODEL_URL = "https://raw.githubusercontent.com/24f3003069/tds-video-finder/main/formal_model.py"

tier = {m: i + 1 for i, m in enumerate(MACHINES)}
# Each job has exactly one integer line variable, equal to an eligible tier.
x = {j: Int("line_" + j) for j in JOBS}
constraints = []

# B: admissible lines; this also enforces exactly one assignment for every job.
for j in JOBS:
    constraints.append(Or(*[x[j] == tier[m] for m in ELIGIBILITY[j]]))

# A: capacity; zero jobs is allowed except where E2 explicitly requires three.
for m in MACHINES:
    load = Sum([If(x[j] == tier[m], 1, 0) for j in JOBS])
    constraints.append(load <= CAPACITY)

# C: mutually separated jobs.
for a, b in SEPARATIONS:
    constraints.append(x[a] != x[b])

# D: a higher-priority line has a strictly smaller tier number.
for a, b in PRECEDENCE:
    constraints.append(x[a] < x[b])

# E is guidance only (no hard minimum number of used lines).
# E2 is mandatory and exact.
constraints.append(Sum([If(x[j] == tier["M1"], 1, 0) for j in JOBS]) == EXACT_M1_COUNT)
# F is waived by G, so there is no J14/M4 prohibition.

total = Sum([If(x[j] == tier[m], COST[j][tier[m]-1], 0)
             for j in JOBS for m in MACHINES])

def verify(assignment, objective):
    """Independent Python verification of the complete reconciled brief."""
    assert set(assignment) == set(JOBS)
    assert all(assignment[j] in ELIGIBILITY[j] for j in JOBS)
    counts = Counter(assignment.values())
    assert all(counts[m] <= CAPACITY for m in MACHINES)
    assert counts["M1"] == EXACT_M1_COUNT
    assert all(assignment[a] != assignment[b] for a, b in SEPARATIONS)
    assert all(tier[assignment[a]] < tier[assignment[b]] for a, b in PRECEDENCE)
    assert sum(COST[j][tier[assignment[j]]-1] for j in JOBS) == objective
    assert objective <= TARGET
    return counts

def main():
    optimizer = Optimize()
    optimizer.add(*constraints)
    optimizer.minimize(total)
    assert optimizer.check() == sat, "No feasible assignment"
    solution = optimizer.model()
    assignment = {j: MACHINES[solution.eval(x[j]).as_long()-1] for j in JOBS}
    objective = solution.eval(total).as_long()
    counts = verify(assignment, objective)

    # An independent satisfiability query proves that no strictly cheaper
    # feasible assignment exists under the same reconciled hard rules.
    proof = Solver()
    proof.add(*constraints)
    proof.add(total < objective)
    assert proof.check() == unsat, "A cheaper assignment exists"

    print("Instance:", INSTANCE)
    print("Line loads:", dict(counts))
    print("Proven minimum:", objective, "(cheaper assignment UNSAT)")
    certificate = {
        "assignment": assignment,
        "objective": objective,
        "model_url": MODEL_URL,
    }
    print(json.dumps(certificate, indent=2))
    return certificate

if __name__ == "__main__":
    main()
