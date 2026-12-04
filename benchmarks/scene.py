"""Compare identical scene work with and without immutable geometry caching."""
import json
import statistics
import time

import numpy as np

from aethercosmos import simulate
from aethercosmos.scene import Camera,prepare_scene,scene_at
from benchmarks.run import workload


def main():
    raw=workload(16,42)
    raw["solver"]["steps_per_sample"]=8
    run=simulate(raw)
    assert run.status=="completed"
    geom=prepare_scene(run,"barycenter")
    camera=Camera()
    indices=[len(run.time_s)-1-i%3 for i in range(60)]
    def measure(cache):
        times=[]
        for i in indices:
            start=time.perf_counter()
            result=scene_at(run,i,camera,1280,720,reference="barycenter",geometry=cache)
            times.append((time.perf_counter()-start)*1000)
            assert result["pixels"].shape==(16,2)
        return times
    for i in indices[:3]:
        a=scene_at(run,i,camera,1280,720,reference="barycenter")
        b=scene_at(run,i,camera,1280,720,reference="barycenter",geometry=geom)
        for k in ("pixels","depth","visible","trails","trail_visible","axis_px","axis_visible"):
            np.testing.assert_array_equal(a[k],b[k])
    measure(None)
    measure(geom)
    cold,warm=[],[]
    for _ in range(5):
        cold.extend(measure(None))
        warm.extend(measure(geom))
    print(json.dumps({"workload":{"bodies":16,"samples":len(run.time_s),"trail_limit":2000,
                      "width":1280,"height":720,"reference":"barycenter","frames_per_repeat":60,
                      "repetitions":5,"all_vectors":True},
                      "uncached_ms":cold,"cached_ms":warm,
                      "median_uncached_ms":statistics.median(cold),
                      "median_cached_ms":statistics.median(warm),
                      "note":"Scene computation only, not UI FPS; same scientific output"},indent=2))


if __name__=="__main__":
    main()
