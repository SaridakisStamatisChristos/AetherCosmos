import numpy as np
import pytest

from aethercosmos.scene import Camera,project_points,scene_at,reference_positions,sky_point
from aethercosmos.experiments import run_experiment


def test_basis_projection():
    points=np.eye(3)
    p,z,visible=project_points(points,Camera(yaw=0,pitch=0),np.zeros(3),1,100,100)
    np.testing.assert_allclose(p,[[92,50],[50,8],[50,50]],atol=1e-12)
    np.testing.assert_allclose(z,[0,0,1])
    assert visible.all()
    p,_,_=project_points([[1,0,0]],Camera(yaw=np.pi/2,pitch=0),np.zeros(3),1,100,100)
    np.testing.assert_allclose(p,[[50,8]],atol=1e-12)


def test_perspective_clip():
    p,_,visible=project_points([[0,0,4],[1,1,0]],Camera(yaw=0,pitch=0,projection="perspective"),
                               np.zeros(3),1,100,100)
    assert list(visible)==[False,True]
    assert np.isfinite(p).all()


def test_scene_3d():
    r=run_experiment("inclined-orbit",{"steps":32})
    assert r.status=="completed"
    assert np.max(np.abs(r.position_m[:,1,2]))>0
    s=scene_at(r,16,Camera(),640,480)
    assert s["pixels"].shape==(2,2)
    assert s["visible"].all()
    np.testing.assert_array_equal(reference_positions(r,"primary")[:,0],np.zeros((33,3)))


def test_horizon_cardinals():
    assert sky_point(0,0,100,100)==pytest.approx((50,8))
    assert sky_point(np.pi/2,0,100,100)==pytest.approx((92,50))
