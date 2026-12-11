"""Measure BFV noise budgets in ten complementary PIR cases.

Run after setup: source ./env.sh && .venv/bin/python validation/noise_budget_cases.py
The output is a new validation measurement, separate from historical benchmarks.
"""
from __future__ import annotations

import argparse
import json
import sys
from importlib.metadata import version
from pathlib import Path

import numpy as np

from pmr.he.bfv import BFVClientCrypto, BFVServerCrypto
from pmr.he.params import BFVParams
from pmr.he.seal_io import load_ciphertext, save_bytes

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "results" / "validation" / "noise_budget_cases.json"
SEED_BASE = 20261211
TRIALS = 5
RECORDS = 10
SLOTS = 4096


def measure() -> dict:
    rows = []
    for trial in range(TRIALS):
        rng = np.random.default_rng(SEED_BASE + trial)
        values = [rng.integers(1, 65537, SLOTS, dtype=np.uint64) for _ in range(RECORDS)]
        client = BFVClientCrypto(BFVParams())
        server = BFVServerCrypto(BFVParams(), mod_switch=False)
        blocks = [server.encode_record_block(value) for value in values]
        index = (trial * 2) % RECORDS

        for mode in ("selector", "expanded"):
            if mode == "selector":
                query = client.selector_query(index, RECORDS)
                galois_keys = None
            else:
                query = [client.expanded_query(index, RECORDS)]
                galois_keys = server.load_galois_keys(client.galois_keys(RECORDS))

            fresh = [client.noise_budget(ciphertext) for ciphertext in query]
            prepared = server.prepare_query(mode, query, RECORDS, galois_keys)
            response = server.answer_block(prepared, blocks)
            evaluated = client.noise_budget(response)
            ciphertext = load_ciphertext(client.bundle.context, response)
            server._evaluator.mod_switch_to_inplace(ciphertext, client.bundle.last_parms_id)
            switched_response = save_bytes(ciphertext)
            switched = client.noise_budget(switched_response)
            exact = (np.array_equal(client.decrypt_slots(response), values[index])
                     and np.array_equal(client.decrypt_slots(switched_response), values[index]))
            if not exact:
                raise AssertionError(f"incorrect recovery in trial {trial}, mode {mode}")
            rows.append({"trial": trial, "mode": mode, "records": RECORDS,
                         "fresh_min": min(fresh), "fresh_max": max(fresh),
                         "evaluated": evaluated, "switched": switched, "exact": exact})

    return {
        "method": "BFV invariant noise budget before evaluation, after evaluation, and after one modulus switch; exact recovery checked in both response states",
        "seed_base": SEED_BASE,
        "trials": TRIALS,
        "records": RECORDS,
        "slots_per_record": SLOTS,
        "value_range_inclusive": [1, 65536],
        "selection_rule": "(trial * 2) % records",
        "environment": {"python": sys.version.split()[0], "numpy": np.__version__,
                        "tenseal": version("tenseal")},
        "rows": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="JSON output path")
    args = parser.parse_args()
    result = measure()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(result['rows'])} verified cases to {args.out}")


if __name__ == "__main__":
    main()
