"""Independent decoded pixel check of the actual qualification orbit movie."""
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image


def main():
    root=Path("qualification")
    with np.load(root/"orbit/states.npz",allow_pickle=False) as data:
        r=data["position_m"]
        t=data["time_s"]
    # Independent row-vector camera formula, fixed default camera and 1080p layout.
    low=r.min(axis=(0,1))
    high=r.max(axis=(0,1))
    center=(low+high)/2
    radius=np.sqrt(np.sum((r-center)**2,axis=-1)).max()
    cy,sy=np.cos(.4),np.sin(.4)
    cp,sp=np.cos(.6),np.sin(.6)
    pw,ph=int(1920*.64),int(1080*.72)
    ox,oy=int(1920*.025),int(1080*.15)
    scale=.42*min(pw,ph)
    checks=[]
    for frame in (0,180,359):
        dest=root/f"decoded-{frame:03d}.png"
        subprocess.run(["ffmpeg","-v","error","-y","-i",str(root/"orbit.mp4"),
            "-vf",f"select=eq(n\\,{frame})","-frames:v","1",str(dest)],check=True,timeout=60)
        elapsed=t[0]+(t[-1]-t[0])*frame/359
        xyz=np.array([np.interp(elapsed,t,r[:,1,k]) for k in range(3)])
        x,y,z=(xyz-center)/radius
        xx=cy*x-sy*y
        yy=cp*(sy*x+cy*y)-sp*z
        u=int(round(ox+pw/2+scale*xx))
        v=int(round(oy+ph/2-scale*yy))
        with Image.open(dest) as im:
            rgb=np.asarray(im.convert("RGB"),dtype=float)
        patch=rgb[v-4:v+5,u-4:u+5]
        color=np.array([230.,159.,0.])
        error=float(np.median(np.linalg.norm(patch-color,axis=-1)))
        assert error<65,(frame,u,v,error)
        checks.append({"frame":frame,"elapsed_s":float(elapsed),"predicted_center_px":[u,v],
                       "median_marker_color_error":error,"threshold":65})
    (root/"decoded-frame-checks.json").write_text(json.dumps(checks,indent=2),encoding="utf-8")
    print(json.dumps(checks))


if __name__=="__main__":
    main()
