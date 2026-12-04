# Stable closure lint failure

Observed on a93b3b3c345692a848e0ccdf0e11228ffe012b57 in runs 47369869282 and 47369869328. Ruff E741 ambiguous variable `l` in independent scalar diagnostic test. Earliest invalidated phase: test authoring. Rename to `k2` with identical oracle semantics; preserve lint settings and scientific assertions. Re-run all gates.
