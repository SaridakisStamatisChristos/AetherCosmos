# Scoped desktop dependency failure

Revision 2d1420db56be5160a54ee42ad9d489f29291fb65, workflow 47355313273, job 145118138367: Python package installation and Ruff passed. Qt test collection failed with ImportError: libEGL.so.1 missing. Root cause: Linux runner system dependency missing, not a GPU requirement. Add Ubuntu EGL/GL/XCB libraries to scoped lane; retain real Qt test. No GUI pass claimed at failed revision.
