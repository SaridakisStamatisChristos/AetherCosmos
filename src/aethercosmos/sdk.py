from .bundle import save_bundle
from .integrators import simulate_dynamics
from .models import validate_project


def simulate(project,on_progress=None,cancel_token=None):
    p=validate_project(project)
    if p.data["mode"]=="dynamics":
        return simulate_dynamics(p,on_progress,cancel_token)
    from .errors import MissingCapability
    raise MissingCapability("astronomy adapter not yet implemented on this candidate")


def export_run(run,destination,formats=("csv","npz")):
    if not set(formats)<={"csv","npz","json"}:
        from .errors import MissingCapability
        raise MissingCapability("rendering campaign not implemented on this candidate")
    return save_bundle(run,destination)
