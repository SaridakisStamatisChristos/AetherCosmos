"""Headless publication graphics and bounded, verified MP4 production."""
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

import numpy as np

from .errors import MissingCapability,ValidationError
from .scene import Camera,PALETTE,fit_scene,project_points,scene_at,sky_rows,sky_point,reference_positions
from .bundle import sha


def codec_capability():
    ffmpeg,ffprobe=shutil.which("ffmpeg"),shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        return {"available":False,"ffmpeg":ffmpeg,"ffprobe":ffprobe,"encoder":None}
    try:
        p=subprocess.run([ffmpeg,"-hide_banner","-encoders"],capture_output=True,
                         text=True,timeout=10,check=True)
        available=any("libx264" in line.split() for line in p.stdout.splitlines())
    except (OSError,subprocess.SubprocessError):
        available=False
    return {"available":available,"ffmpeg":ffmpeg,"ffprobe":ffprobe,
            "encoder":"libx264" if available else None,"qualification":"requires actual encode/decode"}


def _graphics():
    try:
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from matplotlib import rc_context
        from PIL import Image,ImageDraw,ImageFont
    except ImportError as exc:
        raise MissingCapability("install the export extra") from exc
    return Figure,FigureCanvasAgg,rc_context,Image,ImageDraw,ImageFont


def _dimensions(width,height):
    if type(width) is not int or type(height) is not int or not (320<=width<=4096 and 240<=height<=2160):
        raise ValidationError("render","dimensions","width 320..4096, height 240..2160")


def _atomic_target(path):
    p=Path(path)
    if p.exists() or p.is_symlink():
        raise FileExistsError(p)
    p.parent.mkdir(parents=True,exist_ok=True)
    return p


def _footer(run):
    p=run.project.data
    source=run.metadata.get("provider",p.get("model",{}).get("kind","scientific model"))
    return f"{p['mode'].upper()} | {p['frame']['axes']} / {p['frame']['origin']} | {source} | {run.status} | {run.content_hash[:12]}"


def _plot_series(run):
    mode=run.project.data["mode"]
    if mode=="observation":
        return "Altitude (deg)",[(id,[r["time_s"] for r in run.diagnostics if r["body_id"]==id],
                 [math.degrees(r["altitude_rad"]) for r in run.diagnostics if r["body_id"]==id])
                 for id in run.body_ids]
    if mode=="dynamics" and run.diagnostics:
        rows=run.diagnostics
        keys=[k for k in rows[0] if k.endswith("_energy_scaled_error")]
        if keys:
            return "Tracer specific energy residual",[(k.removesuffix("_energy_scaled_error"),run.time_s,[r[k] for r in rows]) for k in keys]
        return "Massive-system energy residual", [("energy",run.time_s,[r["energy_scaled_error"] for r in rows])]
    if run.velocity_m_s is not None:
        return "Speed (m/s)",[(id,run.time_s,np.linalg.norm(run.velocity_m_s[:,j],axis=1))
                             for j,id in enumerate(run.body_ids)]
    return "Distance (m)",[(id,run.time_s,np.linalg.norm(run.position_m[:,j],axis=1))
                          for j,id in enumerate(run.body_ids)]


def export_figure(run,path,*,width=1920,height=1080,index=None,theme="light",
                  camera=None,reference="inertial"):
    _dimensions(width,height)
    target=_atomic_target(path)
    fmt=target.suffix.lower().lstrip(".")
    if fmt not in {"svg","png"} or theme not in {"light","dark"} or not len(run.time_s):
        raise ValidationError("figure","domain","SVG/PNG, nonempty result and valid theme required")
    i=len(run.time_s)-1 if index is None else index
    if type(i) is not int or not 0<=i<len(run.time_s):
        raise ValidationError("figure","index","invalid sample")
    Figure,Canvas,rc_context,Image,_,_=_graphics()
    bg="#f6f8fc" if theme=="light" else "#0c1729"
    fg="#142943" if theme=="light" else "#e5eef9"
    grid="#c3cfda" if theme=="light" else "#334964"
    with rc_context({"svg.fonttype":"none","font.family":"DejaVu Sans",
                      "axes.edgecolor":grid,"axes.labelcolor":fg,"text.color":fg,
                      "xtick.color":fg,"ytick.color":fg,"font.size":11}):
        fig=Figure(figsize=(width/100,height/100),dpi=100,facecolor=bg)
        Canvas(fig)
        fig.suptitle(run.project.data["title"],x=.04,y=.96,ha="left",fontsize=21,fontweight="bold")
        ax=fig.add_axes((.04,.13,.55,.72),facecolor=bg)
        ax.set_xlim(0,800)
        ax.set_ylim(600,0)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        if run.project.data["mode"]=="observation":
            from matplotlib.patches import Circle
            center=(400,300)
            for radius in (84,168,252):
                ax.add_patch(Circle(center,radius,fill=False,edgecolor=grid,linewidth=1))
            for label,x,y in (("N",400,37),("E",667,300),("S",400,570),("W",132,300)):
                ax.text(x,y,label,ha="center",va="center")
            for row in sky_rows(run,i):
                if row["altitude_rad"]<0:
                    continue
                q=sky_point(row["azimuth_rad"],row["altitude_rad"],800,600)
                if q is not None:
                    j=run.body_ids.index(row["body_id"])
                    ax.scatter(*q,s=58,color=PALETTE[j%len(PALETTE)],zorder=4)
                    ax.annotate(row["body_id"],q,xytext=(7,-9),textcoords="offset points")
            ax.set_title("Apparent local sky · zero pressure")
        else:
            scene=scene_at(run,i,camera or Camera(),800,600,reference=reference,trail_limit=20000)
            for j,id in enumerate(run.body_ids):
                x=scene["trails"][:,j].copy()
                x[~scene["trail_visible"][:,j]]=np.nan
                ax.plot(x[:,0],x[:,1],color=PALETTE[j%len(PALETTE)],linewidth=1.5)
            for j in scene["order"]:
                if scene["visible"][j]:
                    q=scene["pixels"][j]
                    ax.scatter(*q,s=55,color=PALETTE[j%len(PALETTE)],zorder=4)
                    ax.annotate(run.body_ids[j],q,xytext=(7,-8),textcoords="offset points")
            for k,label in enumerate("XYZ",1):
                if scene["axis_visible"][0] and scene["axis_visible"][k]:
                    q=scene["axis_px"][[0,k]]
                    ax.plot(q[:,0],q[:,1],color=grid,linewidth=1)
                    ax.text(*q[1],label)
            ax.set_title(f"3D {reference} view · enhanced markers · scale {scene['radius_m']:.3g} m")
        plot=fig.add_axes((.64,.18,.32,.61),facecolor=bg)
        ylabel,series=_plot_series(run)
        for j,(label,x,y) in enumerate(series):
            plot.plot(x,y,label=label,color=PALETTE[j%len(PALETTE)],linewidth=1.4)
        plot.axvline(run.time_s[i],color=fg,linestyle="--",linewidth=.9)
        plot.set_xlabel("Elapsed time (s)")
        plot.set_ylabel(ylabel)
        plot.grid(alpha=.22)
        if series:
            plot.legend(loc="best",fontsize=8,frameon=False)
        fig.text(.04,.875,f"Sample {i+1}/{len(run.time_s)}  |  t = {run.time_s[i]:,.5g} s",fontsize=12)
        fig.text(.04,.052,_footer(run),fontsize=9)
        fig.text(.04,.026,"Epoch: "+json.dumps(run.project.data["epoch"],ensure_ascii=False),fontsize=8)
        fd,tmp=tempfile.mkstemp(prefix=".cosmos-",suffix="."+fmt,dir=target.parent)
        os.close(fd)
        try:
            fig.savefig(tmp,format=fmt,dpi=100,facecolor=bg)
            if fmt=="png":
                with Image.open(tmp) as img:
                    img.load()
                    if img.size!=(width,height) or all(lo==hi for lo,hi in img.convert("RGB").getextrema()):
                        raise RuntimeError("invalid or blank PNG")
            else:
                import xml.etree.ElementTree as ET
                root=ET.parse(tmp).getroot()
                tags={e.tag.split("}")[-1] for e in root.iter()}
                if not {"svg","path","text"}<=tags:
                    raise RuntimeError("SVG missing actual vector paths/text")
            if target.exists():
                raise FileExistsError(target)
            os.replace(tmp,target)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
    return target


@dataclass(frozen=True)
class VideoConfig:
    fps: int=30
    width: int=1920
    height: int=1080
    seconds: float=12.
    reference: str="inertial"

    def validate(self):
        _dimensions(self.width,self.height)
        if self.width%2 or self.height%2 or type(self.fps) is not int or not 1<=self.fps<=60:
            raise ValidationError("video","format","even dimensions and integer FPS 1..60 required")
        if isinstance(self.seconds,bool) or not math.isfinite(self.seconds) or not 0<self.seconds<=60:
            raise ValidationError("video","duration","duration outside (0,60] seconds")
        frames=round(self.seconds*self.fps)
        if abs(frames-self.seconds*self.fps)>1e-8 or not 1<=frames<=1800:
            raise ValidationError("video","frames","duration must align to integer frame count")
        if frames*self.width*self.height*3>4_000_000_000:
            raise ValidationError("video","budget","frame workload exceeds limit")
        return frames


def frame_times(run,frames):
    if not len(run.time_s) or type(frames) is not int or frames<1:
        raise ValidationError("video","timeline","nonempty run and positive integer frame count")
    return np.linspace(run.time_s[0],run.time_s[-1],frames)


def _font(ImageFont,size):
    from matplotlib import get_data_path
    return ImageFont.truetype(str(Path(get_data_path())/"fonts/ttf/DejaVuSans.ttf"),size)


def _draw_frames(run,stage,cfg,frames,cancel_token,on_progress):
    _,_,_,Image,Draw,Font=_graphics()
    w,h=cfg.width,cfg.height
    font=_font(Font,max(14,w//75))
    large=_font(Font,max(20,w//43))
    small=_font(Font,max(12,w//110))
    camera=Camera()
    r=reference_positions(run,cfg.reference) if run.project.data["mode"]!="observation" else None
    pw,ph=int(w*.64),int(h*.72)
    ox,oy=int(w*.025),int(h*.15)
    panel=(int(w*.70),int(h*.22),int(w*.96),int(h*.76))
    series_label,series=_plot_series(run)
    base=Image.new("RGB",(w,h),"#0b1628")
    d=Draw.Draw(base)
    d.text((ox,int(h*.035)),run.project.data["title"][:90],font=large,fill="#eaf2fe")
    d.text((ox,int(h*.105)),"Scientific trajectory · CPU rendering · enhanced markers",font=font,fill="#9db5d2")
    d.rounded_rectangle((ox,oy,ox+pw,oy+ph),radius=10,fill="#101f34",outline="#2c425e",width=2)
    d.rounded_rectangle((int(w*.68),oy,int(w*.975),oy+ph),radius=10,fill="#101f34",outline="#2c425e",width=2)
    d.text((panel[0],int(h*.17)),series_label,font=font,fill="#e4eefb")
    d.text((ox,int(h*.92)),_footer(run)[:140],font=small,fill="#a9bdd7")
    d.text((ox,int(h*.95)),"Epoch: "+json.dumps(run.project.data["epoch"])[:120],font=small,fill="#a9bdd7")
    if r is not None:
        center,radius=fit_scene(r)
        # Entire trace is a static reference path; marker motion uses actual interpolated state.
        stride=max(1,math.ceil(r.shape[0]*r.shape[1]/12000))
        indices=np.unique(np.r_[np.arange(0,len(r),stride),len(r)-1])
        xy,_,valid=project_points(r[indices],camera,center,radius,pw,ph)
        for j in range(len(run.body_ids)):
            for k in range(1,len(indices)):
                if valid[k-1,j] and valid[k,j]:
                    a,b=xy[k-1,j]+[ox,oy],xy[k,j]+[ox,oy]
                    d.line([tuple(a),tuple(b)],fill=PALETTE[j%len(PALETTE)],width=2)
        d.text((ox+12,oy+10),f"{cfg.reference} view | 3D scale {radius:.3g} m",font=small,fill="#b5c7dc")
    else:
        radius=.42*min(pw,ph)
        cx,cy=ox+pw/2,oy+ph/2
        for frac in (1/3,2/3,1):
            rr=radius*frac
            d.ellipse((cx-rr,cy-rr,cx+rr,cy+rr),outline="#334964",width=2)
        for label,x,y in (("N",cx,cy-radius-20),("E",cx+radius+7,cy),("S",cx,cy+radius+6),("W",cx-radius-20,cy)):
            d.text((x,y),label,font=small,fill="#e4eefb")
        d.text((ox+12,oy+10),"Apparent sky | zero refraction",font=small,fill="#b5c7dc")
    x0,y0,x1,y1=panel
    d.line([(x0,y0),(x0,y1),(x1,y1)],fill="#68839e",width=2)
    t0,t1=map(float,(run.time_s[0],run.time_s[-1]))
    span=max(t1-t0,1e-30)
    all_y=[float(v) for _,_,ys in series for v in ys if math.isfinite(float(v))]
    ymin,ymax=(min(all_y),max(all_y)) if all_y else (0.,1.)
    yrange=max(ymax-ymin,abs(ymax)*1e-12,1e-30)
    for j,(label,ts,ys) in enumerate(series):
        points=[(x0+(float(t)-t0)/span*(x1-x0),y1-(float(y)-ymin)/yrange*(y1-y0))
                for t,y in zip(ts,ys)]
        if len(points)>1:
            d.line(points,fill=PALETTE[j%len(PALETTE)],width=2)
        d.text((x0,y1+12+j*int(max(13,h*.021))),str(label),font=small,fill=PALETTE[j%len(PALETTE)])
    d.text((x0,y0-20),f"{ymax:.3g}",font=small,fill="#a9bdd7")
    d.text((x0,y1+2),f"{ymin:.3g}",font=small,fill="#a9bdd7")
    epoch_frames=frame_times(run,frames)
    for k,t in enumerate(epoch_frames):
        if cancel_token is not None and cancel_token.cancelled:
            raise InterruptedError("video cancelled")
        image=base.copy()
        p=Draw.Draw(image)
        idx=int(np.searchsorted(run.time_s,t,side="left"))
        if r is not None:
            if idx==0 or run.time_s[idx]==t:
                pos=r[idx]
                interpolated=False
            else:
                weight=(t-run.time_s[idx-1])/(run.time_s[idx]-run.time_s[idx-1])
                pos=(1-weight)*r[idx-1]+weight*r[idx]
                interpolated=True
            xy,z,valid=project_points(pos,camera,center,radius,pw,ph)
            for j in sorted(range(len(run.body_ids)),key=lambda j:(z[j],run.body_ids[j])):
                if valid[j]:
                    x,y=xy[j]+[ox,oy]
                    size=max(5,w//180)
                    p.ellipse((x-size,y-size,x+size,y+size),fill=PALETTE[j%len(PALETTE)])
                    p.text((x+size+4,y-size-6),run.body_ids[j],font=small,fill="#eef4ff")
        else:
            # Angular wrap makes linear azimuth interpolation inappropriate; nearest actual sample.
            if idx and abs(t-run.time_s[idx-1])<abs(t-run.time_s[idx]):
                idx-=1
            interpolated=False
            for row in sky_rows(run,idx):
                if row["altitude_rad"]<0:
                    continue
                q=sky_point(row["azimuth_rad"],row["altitude_rad"],pw,ph)
                if q is not None:
                    x,y=q[0]+ox,q[1]+oy
                    j=run.body_ids.index(row["body_id"])
                    size=max(5,w//180)
                    p.ellipse((x-size,y-size,x+size,y+size),fill=PALETTE[j%len(PALETTE)])
                    p.text((x+size+4,y-size-6),row["body_id"],font=small,fill="#eef4ff")
            t=float(run.time_s[idx])
        px=x0+(float(t)-t0)/span*(x1-x0)
        p.line([(px,y0),(px,y1)],fill="#e5edf8",width=2)
        p.text((ox,int(h*.885)),f"t = {t:,.4g} s  |  Frame {k+1}/{frames}  |  "+("linear display interpolation" if interpolated else "actual sample"),font=font,fill="#e4eefb")
        image.save(stage/f"{k:06d}.png",compress_level=2)
        if on_progress is not None:
            on_progress((k+1)/frames*.85)


def _encode(cmd,cancel_token,timeout):
    with tempfile.TemporaryFile() as err:
        proc=subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=err)
        start=time.monotonic()
        try:
            while proc.poll() is None:
                if cancel_token is not None and cancel_token.cancelled:
                    raise InterruptedError("video cancelled")
                if time.monotonic()-start>timeout:
                    raise TimeoutError("FFmpeg timeout")
                time.sleep(.05)
            if proc.returncode:
                err.seek(0)
                raise RuntimeError("FFmpeg failed: "+err.read(8192).decode(errors="replace"))
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


def probe_video(path,cfg,frames):
    probe=shutil.which("ffprobe")
    if not probe:
        raise MissingCapability("FFprobe required")
    args=[probe,"-v","error","-select_streams","v:0","-count_frames","-show_streams",
          "-show_format","-of","json",str(path)]
    out=subprocess.run(args,capture_output=True,text=True,timeout=60,check=True)
    raw=json.loads(out.stdout)
    stream=raw["streams"][0]
    if int(stream["nb_read_frames"])!=frames or int(stream["width"])!=cfg.width or int(stream["height"])!=cfg.height:
        raise RuntimeError("decoded stream shape/frame count mismatch")
    duration=float(raw["format"]["duration"])
    if abs(duration-frames/cfg.fps)>1/cfg.fps+1e-6:
        raise RuntimeError("encoded duration mismatch")
    ts=subprocess.run([probe,"-v","error","-select_streams","v:0","-show_frames",
        "-show_entries","frame=best_effort_timestamp_time","-of","json",str(path)],
        capture_output=True,text=True,timeout=60,check=True)
    pts=[float(x["best_effort_timestamp_time"]) for x in json.loads(ts.stdout)["frames"]]
    if len(pts)!=frames or any(abs(t-i/cfg.fps)>1/cfg.fps+1e-6 for i,t in enumerate(pts)):
        raise RuntimeError("video timestamp mismatch")
    return {"frames":frames,"duration_s":duration,"width":cfg.width,"height":cfg.height,
            "fps":cfg.fps,"codec":stream["codec_name"],"sha256":sha(path)}


def render_video(run,path,config=VideoConfig(),*,cancel_token=None,on_progress=None):
    target=_atomic_target(path)
    frames=config.validate()
    if target.suffix.lower()!=".mp4" or not len(run.time_s):
        raise ValidationError("video","format","nonempty run and MP4 destination required")
    codec=codec_capability()
    if not codec["available"]:
        raise MissingCapability("FFmpeg libx264 and FFprobe required")
    with tempfile.TemporaryDirectory(prefix=".cosmos-video-",dir=target.parent) as tmp:
        stage=Path(tmp)
        _draw_frames(run,stage,config,frames,cancel_token,on_progress)
        movie=stage/"movie.mp4"
        cmd=[codec["ffmpeg"],"-v","error","-nostdin","-y","-framerate",str(config.fps),
             "-i",str(stage/"%06d.png"),"-c:v","libx264","-pix_fmt","yuv420p",
             "-threads","2","-map_metadata","-1",str(movie)]
        _encode(cmd,cancel_token,180)
        evidence=probe_video(movie,config,frames)
        if cancel_token is not None and cancel_token.cancelled:
            raise InterruptedError("video cancelled")
        if target.exists():
            raise FileExistsError(target)
        os.replace(movie,target)
    if on_progress is not None:
        on_progress(1.)
    return evidence
