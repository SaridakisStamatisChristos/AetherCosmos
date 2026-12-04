# Closure source-edit defect

Revision e3825a45fbd6810ccab7885f35862240d564327a, run 47360895695, jobs 145137789650 and 145137789962: import failed with SyntaxError models.py line 36. Cause: JavaScript replacement string interpreted dollar + single quote as a suffix substitution, duplicating the remaining file. Reconstruct from clean parent 0239ef6 and use literal callback substitution. Verify source uniqueness and rerun full matrix. No scientific result from failed lanes.
