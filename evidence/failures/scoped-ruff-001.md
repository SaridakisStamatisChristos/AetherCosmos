# Scoped core CI failure

Revision 3d221691831b1ef6f85f6bbf3fdd72cf1883df98, workflow run 47354065385, job 145113785291. Package installation succeeded. Ruff reported 20 E702/F401 findings. Pytest and CLI smoke were skipped by CI; no scientific pass claimed. Root cause: source formatting and unused imports. Repair: split statements and remove unused imports; keep Ruff rules unchanged. Re-run scoped CI on repaired head.
