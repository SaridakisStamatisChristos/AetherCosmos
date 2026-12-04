import numpy as np
import pytest

from aethercosmos.experiments import run_experiment
from aethercosmos.errors import ValidationError
from aethercosmos.scene import prepare_scene,scene_at,Camera,project_points


@pytest.mark.parametrize("reference",["inertial","barycenter","primary"])
@pytest.mark.parametrize("projection",["orthographic","perspective"])
def test_cached_geometry_preserves_scientific_scene(reference,projection):
    run=run_experiment("binary-star",{"steps":32})
    geom=prepare_scene(run,reference)
    camera=Camera(projection=projection)
    for i in (0,16,32):
        a=scene_at(run,i,camera,1280,720,reference=reference)
        b=scene_at(run,i,camera,1280,720,reference=reference,geometry=geom)
        for k in ("pixels","depth","visible","trails","trail_visible","axis_px","axis_visible"):
            np.testing.assert_array_equal(a[k],b[k])
        assert a["order"]==b["order"]
        for k in a["vectors"]:
            np.testing.assert_array_equal(a["vectors"][k][0],b["vectors"][k][0])
        c=scene_at(run,i,camera,1280,720,reference=reference,geometry=geom,
                   show_velocity=False,show_acceleration=False,show_trails=False)
        np.testing.assert_array_equal(c["pixels"],a["pixels"])
        assert not c["vectors"] and c["trails"].shape[0]==0
    assert not geom.positions.flags.writeable
    other=run_experiment("binary-star",{"steps":32})
    with pytest.raises(ValidationError):
        scene_at(other,0,camera,1280,720,reference=reference,geometry=geom)


def test_camera_orthographic_turn_and_near_plane():
    px,_,valid=project_points(np.eye(3),Camera(yaw=np.pi/2,pitch=0),np.zeros(3),1.,1000,1000)
    np.testing.assert_allclose(px,[[500,80],[80,500],[500,500]],atol=1,rtol=0)
    assert valid.all()
    px,_,valid=project_points([[0,0,3.],[0,0,2.]],Camera(yaw=0,pitch=0,projection="perspective"),
                              np.zeros(3),1.,1000,1000)
    assert not valid[0] and valid[1] and np.isfinite(px).all()


def test_trail_budget_fills_without_losing_endpoints():
    run=run_experiment("binary-star",{"steps":512})
    s=scene_at(run,512,Camera(),640,480,trail_limit=100)
    assert s["trail_vertices"]==100
    assert s["trail_sample_indices"][0]==0 and s["trail_sample_indices"][-1]==512
    assert np.all(np.diff(s["trail_sample_indices"])>0)
    np.testing.assert_array_equal(s["trails"][-1],s["pixels"])
