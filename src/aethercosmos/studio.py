"""Native offline Qt workstation. GUI imports are isolated to this module."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
from importlib.resources import files
import math
from pathlib import Path
import threading

import numpy as np
from PySide6.QtCore import Qt,QTimer,QPointF,QLineF
from PySide6.QtGui import QAction,QColor,QPainter,QPen,QFont,QTextCursor,QFontDatabase,QRawFont
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QDockWidget,QTreeWidget,
    QTreeWidgetItem,QPlainTextEdit,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QSlider,
    QSpinBox,QDoubleSpinBox,QComboBox,QFileDialog,QMessageBox,QCheckBox,QFormLayout,
    QLineEdit,QTabWidget,QInputDialog)
import pyqtgraph as pg

from .bundle import save_bundle
from .elements import orbital_elements
from .errors import MissingCapability
from .experiments import build_experiment,experiment_info,list_experiments,sweep
from .models import strict_loads,validate_project
from .result import CancelToken
from .scene import Camera,PALETTE,scene_at,sky_point,prepare_scene
from .sdk import simulate
from .storage import load_project,save_project


def initialize_studio_font():
    """Use the installed Matplotlib font locally, including Qt offscreen on Windows.

    No font files are copied, downloaded or redistributed by AetherCosmos.
    """
    app=QApplication.instance()
    if app is None:
        raise MissingCapability("studio requires a QApplication")
    family=app.property("aethercosmos_font_family")
    if not family:
        resource=files("matplotlib").joinpath("mpl-data","fonts","ttf","DejaVuSans.ttf")
        font_id=QFontDatabase.addApplicationFont(str(resource))
        families=QFontDatabase.applicationFontFamilies(font_id) if font_id>=0 else []
        if not families:
            raise MissingCapability("cannot register installed studio font")
        family=families[0]
        app.setFont(QFont(family,9))
        app.setProperty("aethercosmos_font_family",family)
    font=QFont(family,9)
    raw=QRawFont.fromFont(font)
    text="AetherCosmos 0123456789 Ω · °"
    if not raw.isValid() or not all(raw.supportsCharacter(ord(c)) for c in text):
        raise MissingCapability("studio font cannot render required scientific labels")
    return font


class Viewport(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(420,260)
        self.setAccessibleName("Celestial 3D viewport")
        self.run=None
        self.index=0
        self.camera=Camera()
        self.reference="inertial"
        self.trails=True
        self.show_velocity=False
        self.show_acceleration=False
        self.physical=False
        self.show_below=False
        self.light=False
        self.sky=False
        self.mode=None
        self.site={}
        self.sky_by_time={}
        self.last=None
        self.selection=None
        self.scene=None
        self.geometry=None
        self.on_select=None

    def set_run(self,run):
        self.run=run
        self.geometry=None
        self.scene=None
        self.index=0
        self.selection=None
        raw=run.project.data if run is not None else {}
        self.mode=raw.get("mode")
        self.site=raw.get("observer",{})
        self.sky=self.mode=="observation"
        self.sky_by_time={}
        if self.sky:
            for row in run.diagnostics:
                self.sky_by_time.setdefault(row["time_s"],[]).append(row)
        self.update()

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        dark=not self.light
        ink=QColor("#dce8f8" if dark else "#183047")
        grid=QColor("#304052" if dark else "#c5cfda")
        p.fillRect(self.rect(),QColor("#0c1729" if dark else "#f7f9fc"))
        font=QFont(QApplication.font())
        font.setPointSize(10)
        p.setFont(font)
        if self.run is None or not len(self.run.time_s):
            p.setPen(ink)
            p.drawText(20,35,"Open or run a scientific experiment")
            return
        w,h=self.width(),self.height()
        run=self.run
        t=float(run.time_s[self.index])
        mode=self.mode
        if self.sky:
            p.setPen(QPen(grid,1))
            radius=.42*min(w,h)
            c=QPointF(w/2,h/2)
            for fraction in (1/3,2/3,1):
                p.drawEllipse(c,radius*fraction,radius*fraction)
            for label,x,y in (("N",w/2,h/2-radius-9),("E",w/2+radius+7,h/2),
                              ("S",w/2,h/2+radius+16),("W",w/2-radius-20,h/2)):
                p.setPen(ink)
                p.drawText(QPointF(x,y),label)
            for row in self.sky_by_time.get(t,()):
                if row["altitude_rad"]<0 and not self.show_below:
                    continue
                xy=sky_point(row["azimuth_rad"],row["altitude_rad"],w,h)
                if xy is None:
                    continue
                j=run.body_ids.index(row["body_id"])
                color=QColor(PALETTE[j%len(PALETTE)])
                p.setBrush(color)
                p.setPen(color)
                p.drawEllipse(QPointF(*xy),5,5)
                p.setPen(ink)
                p.drawText(QPointF(xy[0]+8,xy[1]-8),row["body_id"])
            p.setPen(ink)
            p.drawText(12,21,"Apparent local sky · azimuth east of north · zero refraction")
            site=self.site
            p.drawText(12,39,f"Site {site['lat_deg']:.3f}°, {site['lon_deg']:.3f}° · {site.get('height_m',0):.0f} m")
        else:
            if self.geometry is None or self.geometry.run is not run or self.geometry.reference!=self.reference:
                self.geometry=prepare_scene(run,self.reference)
            scene=scene_at(run,self.index,self.camera,w,h,reference=self.reference,geometry=self.geometry,
                           show_velocity=self.show_velocity,show_acceleration=self.show_acceleration,
                           show_trails=self.trails)
            self.scene=scene
            for j in range(len(run.body_ids)):
                color=QColor(PALETTE[j%len(PALETTE)])
                trail=scene["trails"][:,j]
                valid=scene["trail_visible"][:,j]
                if self.trails:
                    p.setPen(QPen(color,1.35))
                    lines=[QLineF(QPointF(*trail[k-1]),QPointF(*trail[k]))
                           for k in range(1,len(trail)) if valid[k-1] and valid[k]]
                    if lines:
                        p.drawLines(lines)
            for k,label in enumerate(("X","Y","Z"),1):
                if scene["axis_visible"][0] and scene["axis_visible"][k]:
                    p.setPen(QPen(grid,1.5))
                    p.drawLine(QPointF(*scene["axis_px"][0]),QPointF(*scene["axis_px"][k]))
                    p.setPen(ink)
                    p.drawText(QPointF(*scene["axis_px"][k]),label)
            for label,enabled,color in (("velocity",self.show_velocity,"#56b4e9"),
                                        ("acceleration",self.show_acceleration,"#e69f00")):
                if enabled and label in scene["vectors"]:
                    tips,valid,vmax=scene["vectors"][label]
                    p.setPen(QPen(QColor(color),1.5))
                    for j in range(len(run.body_ids)):
                        if scene["visible"][j] and valid[j]:
                            a,b=scene["pixels"][j],tips[j]
                            p.drawLine(QPointF(*a),QPointF(*b))
                            d=b-a
                            n=float(np.linalg.norm(d))
                            if n>1:
                                q=d/n
                                for sign in (-1,1):
                                    tip=b-7*q+sign*3*np.array([-q[1],q[0]])
                                    p.drawLine(QPointF(*b),QPointF(*tip))
                    p.drawText(12,57 if label=="velocity" else 73,
                               f"{label} vector scale {vmax:.3g} "+("m/s" if label=="velocity" else "m/s²"))
            for j in scene["order"]:
                if not scene["visible"][j]:
                    continue
                x,y=scene["pixels"][j]
                color=QColor(PALETTE[j%len(PALETTE)])
                marker=6. if self.selection!=j else 9.
                if self.physical and mode=="dynamics":
                    marker=run.project.bodies[j].radius_m/scene["radius_m"]*.42*min(w,h)*self.camera.zoom
                    marker=max(0.,min(marker,2*max(w,h)))
                p.setPen(QPen(color,1))
                p.setBrush(color)
                p.drawEllipse(QPointF(x,y),marker,marker)
                p.setPen(ink)
                p.drawText(QPointF(x+marker+5,y-5),run.body_ids[j])
            p.setPen(ink)
            p.drawText(12,21,f"{mode.upper()} · {self.reference} · {self.camera.projection}")
            p.drawText(12,39,f"Scene scale {scene['radius_m']:.3g} m · "+("physical radii" if self.physical and mode=="dynamics" else "enhanced markers"))
        p.setPen(ink)
        p.drawText(12,h-12,f"t = {t:,.3f} s · {self.index+1}/{len(run.time_s)} · {run.status}")

    def mousePressEvent(self,event):
        self.last=event.position()
        if event.button()==Qt.MouseButton.LeftButton and self.scene is not None and not self.sky:
            q=np.array([event.position().x(),event.position().y()])
            dist=np.linalg.norm(self.scene["pixels"]-q,axis=1)
            dist=np.where(self.scene["visible"],dist,np.inf)
            j=int(np.argmin(dist))
            if dist[j]<18:
                self.selection=j
                if self.on_select:
                    self.on_select(j)
                self.update()

    def mouseMoveEvent(self,event):
        if self.last is None or self.sky:
            return
        d=event.position()-self.last
        self.last=event.position()
        if event.buttons() & Qt.MouseButton.RightButton or event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            self.camera=replace(self.camera,pan_x=self.camera.pan_x+d.x(),pan_y=self.camera.pan_y+d.y())
        elif event.buttons() & Qt.MouseButton.LeftButton:
            self.camera=replace(self.camera,yaw=self.camera.yaw+d.x()*.008,
                                pitch=self.camera.pitch+d.y()*.008)
        self.update()

    def mouseReleaseEvent(self,event):
        self.last=None

    def wheelEvent(self,event):
        self.camera=replace(self.camera,zoom=float(np.clip(self.camera.zoom*math.exp(event.angleDelta().y()/600),.01,100)))
        self.update()


class Studio(QMainWindow):
    def __init__(self,project=None):
        font=initialize_studio_font()
        super().__init__()
        self.setFont(font)
        self.setWindowTitle("AetherCosmos · scientific workstation")
        self.resize(1380,850)
        self.setMinimumSize(1080,620)
        self.path=None
        self.revision=0
        self.saved_text=""
        self.active=None
        self.inspection_cache=None
        self.previous=None
        self.history=[]
        self.future=None
        self.pending=None
        self.token=None
        self.worker_revision=None
        self.job_kind='simulation'
        self.sweep_rows=[]
        self.sweep_project_id=None
        self.progress_lock=threading.Lock()
        self.progress_value=0.
        self.closing=False
        self.executor=ThreadPoolExecutor(max_workers=1,thread_name_prefix="cosmos-simulation")
        self.viewport=Viewport()
        self.viewport.on_select=self.select_result_body
        self.tree=QTreeWidget()
        self.tree.setHeaderLabels(["Project / experiments / runs"])
        self.tree.itemActivated.connect(self.tree_activate)
        self.editor=QPlainTextEdit()
        self.editor.setAccessibleName("Project JSON editor")
        self.editor.textChanged.connect(self.edited)
        self.editor.setTabChangesFocus(False)
        self.validation=QLabel("Validated project")
        self.validation.setWordWrap(True)
        self.inspector=QPlainTextEdit()
        self.inspector.setReadOnly(True)
        self.inspector.setAccessibleName("Numerical inspector")
        self.form_body=QComboBox()
        self.form_body.currentIndexChanged.connect(self.populate_body)
        self.form_fields={}
        form=QFormLayout()
        form.addRow("Body",self.form_body)
        for label,key in (("Mass (kg)","mass_kg"),("Radius (m)","radius_m"),
                          ("Position x,y,z (m)","position_m"),("Velocity x,y,z (m/s)","velocity_m_s")):
            box=QLineEdit()
            box.setAccessibleName(label)
            self.form_fields[key]=box
            form.addRow(label,box)
        apply=QPushButton("Apply body edit")
        apply.clicked.connect(self.apply_body)
        form.addRow(apply)
        self.param_form=QFormLayout()
        self.param_fields={}
        apply_parameters=QPushButton("Apply experiment parameters")
        apply_parameters.clicked.connect(self.apply_parameters)
        self.param_form.addRow(apply_parameters)
        form_widget=QWidget()
        form_widget.setLayout(form)
        param_widget=QWidget()
        param_widget.setLayout(self.param_form)
        editors=QTabWidget()
        editors.addTab(form_widget,"Body")
        editors.addTab(param_widget,"Experiment")
        editors.addTab(self.editor,"JSON")
        left=QWidget()
        ll=QVBoxLayout(left)
        ll.addWidget(self.tree,2)
        ll.addWidget(editors,3)
        ll.addWidget(self.validation)
        project_dock=self.dock("Project",left,Qt.DockWidgetArea.LeftDockWidgetArea)
        inspector_dock=self.dock("Inspector",self.inspector,Qt.DockWidgetArea.RightDockWidgetArea)

        center=QWidget()
        layout=QVBoxLayout(center)
        layout.addWidget(self.viewport,1)
        controls=QHBoxLayout()
        self.run_button=QPushButton("Run")
        self.run_button.clicked.connect(self.request_run)
        controls.addWidget(self.run_button)
        self.cancel_button=QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.cancel)
        controls.addWidget(self.cancel_button)
        self.play_button=QPushButton("Play")
        self.play_button.clicked.connect(self.toggle_play)
        controls.addWidget(self.play_button)
        self.reset_camera=QPushButton("Fit / reset camera")
        self.reset_camera.clicked.connect(self.fit)
        controls.addWidget(self.reset_camera)
        self.projection=QComboBox()
        self.projection.addItems(["orthographic","perspective"])
        self.projection.currentTextChanged.connect(self.set_projection)
        controls.addWidget(self.projection)
        self.reference=QComboBox()
        self.reference.addItem("inertial")
        self.reference.currentTextChanged.connect(self.set_reference)
        controls.addWidget(self.reference)
        layout.addLayout(controls)
        view_options=QHBoxLayout()
        for label,attr in (("Trails","trails"),("Velocity","show_velocity"),
                           ("Acceleration","show_acceleration"),("Physical radii","physical"),
                           ("Below horizon","show_below"),("Light theme","light")):
            check=QCheckBox(label)
            check.setChecked(getattr(self.viewport,attr))
            check.toggled.connect(lambda value,a=attr:self.set_view_option(a,value))
            view_options.addWidget(check)
        layout.addLayout(view_options)
        timeline=QHBoxLayout()
        self.slider=QSlider(Qt.Orientation.Horizontal)
        self.slider.setAccessibleName("Time sample")
        self.slider.setRange(0,0)
        self.slider.valueChanged.connect(self.seek)
        self.sample=QSpinBox()
        self.sample.setAccessibleName("Sample index")
        self.sample.setRange(0,0)
        self.sample.valueChanged.connect(self.slider.setValue)
        self.speed=QDoubleSpinBox()
        self.speed.setRange(.1,10)
        self.speed.setValue(1)
        self.speed.setSuffix(" ×")
        self.speed.setAccessibleName("Playback speed")
        timeline.addWidget(QLabel("Timeline"))
        timeline.addWidget(self.slider,1)
        timeline.addWidget(self.sample)
        timeline.addWidget(self.speed)
        layout.addLayout(timeline)
        self.setCentralWidget(center)

        pg.setConfigOption("foreground","#cbd9ee")
        self.plot=pg.PlotWidget(background="#101d30")
        self.plot.setLabel("bottom","Elapsed time",units="s")
        self.plot.showGrid(x=True,y=True,alpha=.2)
        self.plot_kind=QComboBox()
        self.plot_kind.addItems(["Speed","Distance","Position X","Energy","Energy error","Angular momentum","Angular momentum error","Momentum error","COM residual","Orbital eccentricity","Apoapsis","Altitude","Azimuth","Azimuth unwrapped","Right ascension","Right ascension unwrapped","Declination","Comparison error","Sweep error"])
        self.plot_kind.currentTextChanged.connect(self.refresh_plot)
        plot_panel=QWidget()
        pl=QVBoxLayout(plot_panel)
        pl.addWidget(self.plot_kind)
        pl.addWidget(self.plot)
        plots_dock=self.dock("Scientific plots",plot_panel,Qt.DockWidgetArea.BottomDockWidgetArea)
        self.cursor=pg.InfiniteLine(angle=90,movable=False,pen=pg.mkPen("#ffffff",width=1))
        self.poll_timer=QTimer(self)
        self.poll_timer.setInterval(40)
        self.poll_timer.timeout.connect(self.poll)
        self.poll_timer.start()
        self.play_timer=QTimer(self)
        self.play_timer.setInterval(33)
        self.play_timer.timeout.connect(self.advance)
        self.play_fraction=0.
        self.actions()
        self.setStyleSheet("QMainWindow,QWidget{background:#152238;color:#e3edf8;} QPlainTextEdit,QLineEdit,QComboBox,QTreeWidget,QSpinBox,QDoubleSpinBox{background:#0e1929;color:#edf4fc;border:1px solid #3b5068;} QPushButton{background:#263e58;padding:6px;border:1px solid #57728d;} QPushButton:disabled{color:#738399;} QDockWidget::title{background:#253a52;padding:6px;}")
        self.set_project(project or build_experiment("circular-orbit"))
        self.resizeDocks([project_dock,inspector_dock],[260,250],Qt.Orientation.Horizontal)
        self.resizeDocks([plots_dock],[240],Qt.Orientation.Vertical)

    def dock(self,name,widget,area):
        dock=QDockWidget(name,self)
        dock.setWidget(widget)
        dock.setObjectName(name)
        self.addDockWidget(area,dock)
        return dock

    def actions(self):
        menu=self.menuBar().addMenu("File")
        for title,shortcut,callback in (("New circular project","Ctrl+N",self.new_project),
              ("Open…","Ctrl+O",self.open_project),("Save","Ctrl+S",self.save),
              ("Save as…","Ctrl+Shift+S",lambda:self.save(True)),("Save run bundle…","",self.save_run),("Export figure…","",self.save_figure),
              ("Export MP4…","",self.save_video),("Open run bundle…","",self.open_run),
              ("Parameter sweep…","",self.request_sweep),("Save sweep…","",self.save_sweep),
              ("Reset experiment parameters","",self.reset_experiment)):
            action=QAction(title,self)
            if shortcut:
                action.setShortcut(shortcut)
            action.triggered.connect(lambda checked=False,cb=callback:cb())
            menu.addAction(action)
        edit=self.menuBar().addMenu("Edit")
        for title,shortcut,callback in (("Undo","Ctrl+Z",self.editor.undo),("Redo","Ctrl+Y",self.editor.redo)):
            action=QAction(title,self)
            action.setShortcut(shortcut)
            action.triggered.connect(callback)
            edit.addAction(action)

    def set_project(self,project):
        self.editor.setPlainText(json.dumps(project.data,indent=2,ensure_ascii=False))
        self.saved_text=self.editor.toPlainText()
        self.form_body.blockSignals(True)
        self.form_body.clear()
        self.form_body.addItems([b.id for b in project.bodies])
        self.form_body.blockSignals(False)
        self.populate_body()
        self.load_params(project)
        self.rebuild_tree(project)
        self.update_title()

    def current_project(self):
        return validate_project(strict_loads(self.editor.toPlainText()))

    def edited(self):
        self.revision+=1
        self.sweep_rows=[]
        self.sweep_project_id=None
        self.play_timer.stop()
        self.play_button.setText("Play")
        if self.active is not None:
            self.previous=self.active
            self.viewport.set_run(None)
            self.active=None
            self.inspection_cache=None
            self.refresh_plot()
        try:
            self.current_project()
            self.validation.setText("Valid · run to refresh stale results")
            self.run_button.setEnabled(True)
        except (ValueError,TypeError) as exc:
            self.validation.setText(str(exc))
            self.run_button.setEnabled(False)
        self.update_title()

    def update_title(self):
        dirty=self.editor.toPlainText()!=self.saved_text
        self.setWindowTitle("AetherCosmos · "+(str(self.path.name) if self.path else "Untitled")+(" *" if dirty else ""))

    def rebuild_tree(self,p):
        self.tree.clear()
        bodies=QTreeWidgetItem(self.tree,["Bodies"])
        for b in p.bodies:
            item=QTreeWidgetItem(bodies,[b.id])
            item.setData(0,Qt.ItemDataRole.UserRole,("body",b.id))
        presets=QTreeWidgetItem(self.tree,["Experiments"])
        for id in list_experiments():
            item=QTreeWidgetItem(presets,[id])
            item.setData(0,Qt.ItemDataRole.UserRole,("preset",id))
        hist=QTreeWidgetItem(self.tree,["Run history"])
        for i,r in enumerate(self.history):
            item=QTreeWidgetItem(hist,[f"{r.project.data['project_id']} · {r.status}"])
            item.setData(0,Qt.ItemDataRole.UserRole,("run",i))
        bodies.setExpanded(True)
        presets.setExpanded(True)
        hist.setExpanded(True)

    def tree_activate(self,item,column):
        data=item.data(0,Qt.ItemDataRole.UserRole)
        if not data:
            return
        kind,value=data
        if kind=="body":
            self.form_body.setCurrentText(value)
        elif kind=="preset" and self.confirm_discard():
            self.path=None
            self.set_project(build_experiment(value))
            self.statusBar().showMessage(experiment_info(value)["relationship"])
        elif kind=="run":
            r=self.history[value]
            try:
                same=r.project.physics_hash==self.current_project().physics_hash
            except ValueError:
                same=False
            if same:
                self.show_run(r)
            else:
                self.inspector.setPlainText("Historical result belongs to a different project revision.\n"+json.dumps(r.metadata,indent=2))

    def confirm_discard(self):
        if self.editor.toPlainText()==self.saved_text:
            return True
        return QMessageBox.question(self,"Unsaved project","Discard unsaved edits?",
             QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes

    def new_project(self):
        if self.confirm_discard():
            self.path=None
            self.set_project(build_experiment("circular-orbit"))

    def open_project(self):
        if not self.confirm_discard():
            return
        filename,_=QFileDialog.getOpenFileName(self,"Open project","","JSON (*.json)")
        if not filename:
            return
        try:
            p=load_project(filename)
            self.path=Path(filename)
            self.set_project(p)
        except (ValueError,OSError) as exc:
            QMessageBox.warning(self,"Open failed",str(exc))

    def save(self,force=False):
        try:
            p=self.current_project()
            path=self.path
            if path is None or force:
                filename,_=QFileDialog.getSaveFileName(self,"Save project","","JSON (*.json)")
                if not filename:
                    return
                path=Path(filename)
            save_project(p,path)
            self.path=path
            self.saved_text=self.editor.toPlainText()
            self.update_title()
        except (ValueError,OSError) as exc:
            QMessageBox.warning(self,"Save failed",str(exc))

    def replace_json(self,raw):
        cursor=self.editor.textCursor()
        cursor.beginEditBlock()
        cursor.select(QTextCursor.SelectionType.Document)
        cursor.insertText(json.dumps(raw,indent=2,ensure_ascii=False))
        cursor.endEditBlock()

    def populate_body(self,*args):
        try:
            p=self.current_project()
            b=next(b for b in p.bodies if b.id==self.form_body.currentText())
            for key,box in self.form_fields.items():
                box.setText(json.dumps(getattr(b,key)))
        except (ValueError,StopIteration):
            for box in self.form_fields.values():
                box.clear()

    def apply_body(self):
        try:
            raw=self.current_project().data
            b=next(b for b in raw["bodies"] if b["id"]==self.form_body.currentText())
            for key,box in self.form_fields.items():
                b[key]=strict_loads(box.text())
            b.pop("mu_m3_s2",None)
            validate_project(raw)
            self.replace_json(raw)
        except (ValueError,StopIteration,KeyError) as exc:
            QMessageBox.warning(self,"Invalid body",str(exc))

    def load_params(self,p):
        for label,box in self.param_fields.values():
            self.param_form.removeRow(box)
        self.param_fields={}
        id=p.data.get("provenance",{}).get("experiment")
        if id not in list_experiments():
            return
        params=p.data["provenance"]["parameters"]
        for key,val in params.items():
            label=QLabel(key)
            box=QLineEdit(json.dumps(val))
            box.setAccessibleName(key)
            self.param_form.insertRow(self.param_form.rowCount()-1,label,box)
            self.param_fields[key]=(label,box)

    def apply_parameters(self):
        try:
            p=self.current_project()
            id=p.data["provenance"]["experiment"]
            values={k:strict_loads(box.text()) for k,(_,box) in self.param_fields.items()}
            project=build_experiment(id,values)
            self.replace_json(project.data)
            self.form_body.blockSignals(True)
            self.form_body.clear()
            self.form_body.addItems([b.id for b in project.bodies])
            self.form_body.blockSignals(False)
            self.populate_body()
        except (ValueError,KeyError) as exc:
            QMessageBox.warning(self,"Invalid parameters",str(exc))

    def request_run(self):
        try:
            p=self.current_project()
        except ValueError as exc:
            self.validation.setText(str(exc))
            return
        if self.future is not None:
            self.pending=(p,self.revision)
            self.token.cancel()
            self.statusBar().showMessage("Cancelling previous revision; new run queued")
        else:
            self.start(p,self.revision)

    def start(self,p,revision):
        self.token=CancelToken()
        self.worker_revision=revision
        self.job_kind="simulation"
        self.progress_value=0.
        token=self.token
        def progress(value):
            with self.progress_lock:
                self.progress_value=value
        self.future=self.executor.submit(simulate,p,progress,token)
        self.statusBar().showMessage("Computing scientific run…")

    def cancel(self):
        self.pending=None
        if self.token is not None:
            self.token.cancel()

    def poll(self):
        if self.future is None:
            return
        if not self.future.done():
            with self.progress_lock:
                value=self.progress_value
            self.statusBar().showMessage(f"Computing · {value:.0%}")
            return
        f=self.future
        self.future=None
        try:
            result=f.result()
            if self.job_kind=="simulation":
                self.history.append(result)
                self.history=self.history[-20:]
                if not self.closing and self.worker_revision==self.revision:
                    self.show_run(result)
                else:
                    self.statusBar().showMessage("Historical result retained; stale revision not displayed")
            elif self.job_kind=="bundle":
                self.statusBar().showMessage(f"Verified bundle saved: {result}")
            elif self.job_kind=="video":
                self.statusBar().showMessage(f"Video saved: {result['frames']} verified frames")
            elif self.worker_revision==self.revision:
                self.sweep_rows=result
                self.sweep_project_id=self.current_project().data["provenance"]["experiment"]
                self.plot_kind.setCurrentText("Sweep error")
                self.refresh_plot()
                self.inspector.setPlainText(json.dumps(result,indent=2))
                self.statusBar().showMessage(f"Sweep completed: {len(result)} rows")
        except Exception as exc:
            self.statusBar().showMessage(f"Run failed: {exc}")
            self.inspector.setPlainText(str(exc))
        if self.closing:
            self.close()
            return
        try:
            self.rebuild_tree(self.current_project())
        except ValueError:
            pass
        if self.pending is not None:
            p,rev=self.pending
            self.pending=None
            if rev==self.revision:
                self.start(p,rev)

    def show_run(self,r):
        if self.active is not None and self.active is not r:
            self.previous=self.active
        previous_mode=self.active.project.data["mode"] if self.active is not None else None
        self.active=r
        raw=r.project.data
        self.inspection_cache=(raw,r.metadata,r.warnings,r.events,r.diagnostics)
        mode=raw["mode"]
        if previous_mode!=mode or self.plot_kind.currentText()=="Sweep error":
            self.plot_kind.blockSignals(True)
            self.plot_kind.setCurrentText("Altitude" if mode=="observation" else "Position X" if mode=="ephemeris" else "Speed")
            self.plot_kind.blockSignals(False)
        from .experiment_metrics import measured_summary
        self.measured=measured_summary(r)
        self.viewport.set_run(r)
        self.viewport.reference="inertial"
        self.reference.blockSignals(True)
        self.reference.clear()
        self.reference.addItem("inertial")
        if r.project.data["mode"]=="dynamics" and any(b.mass_kg>0 for b in r.project.bodies):
            self.reference.addItem("barycenter")
        self.reference.addItems(r.body_ids)
        self.reference.blockSignals(False)
        self.slider.setRange(0,max(0,len(r.time_s)-1))
        self.sample.setRange(0,max(0,len(r.time_s)-1))
        self.slider.setValue(0)
        self.refresh_plot()
        self.seek(0)
        self.statusBar().showMessage(r.status+" · "+r.metadata.get("termination_reason","astronomy model"))

    def select_result_body(self,j):
        if self.active is not None:
            self.form_body.setCurrentText(self.active.body_ids[j])
            self.seek(self.slider.value())

    def seek(self,i):
        self.sample.blockSignals(True)
        self.sample.setValue(i)
        self.sample.blockSignals(False)
        if self.active is None or not len(self.active.time_s):
            return
        self.viewport.index=i
        self.viewport.update()
        r=self.active
        self.cursor.setPos(float(r.time_s[i]))
        raw,metadata,warnings,events,diagnostics=self.inspection_cache
        info={"mode":raw["mode"],"status":r.status,"time_s":float(r.time_s[i]),
              "frame":raw["frame"],"epoch":raw["epoch"],
              "metadata":metadata,"warnings":warnings,"events":events,
              "experiment":raw.get("provenance",{}),"measured":self.measured}
        j=self.viewport.selection if self.viewport.selection is not None else 0
        j=min(j,len(r.body_ids)-1)
        info["body"]=r.body_ids[j]
        info["position_m"]=r.position_m[i,j].tolist()
        if r.velocity_m_s is not None:
            info["velocity_m_s"]=r.velocity_m_s[i,j].tolist()
        if raw["mode"]=="dynamics" and len(r.body_ids)>1 and r.velocity_m_s is not None:
            k=0 if j!=0 else 1
            mu=r.project.gravity*(r.project.bodies[j].mass_kg+r.project.bodies[k].mass_kg)
            if mu>0:
                try:
                    info["osculating_relative_elements"]=orbital_elements(r.position_m[i,j]-r.position_m[i,k],
                       r.velocity_m_s[i,j]-r.velocity_m_s[i,k],mu)
                except ValueError as exc:
                    info["elements_unavailable"]=str(exc)
            if i<len(diagnostics):
                info["diagnostics"]=diagnostics[i]
        elif raw["mode"]=="observation":
            info["sky"]=self.viewport.sky_by_time.get(float(r.time_s[i]),[])
        self.inspector.setPlainText(json.dumps(info,indent=2,ensure_ascii=False))

    def refresh_plot(self,*args):
        self.plot.clear()
        self.plot.addItem(self.cursor)
        r=self.active
        kind=self.plot_kind.currentText()
        if kind=="Sweep error":
            self.plot.setLabel("bottom","Sweep row")
            self.plot.setLabel("left","Scaled energy error")
            self.plot.plot(np.arange(len(self.sweep_rows)),[x.get("max_energy_scaled_error",np.nan) for x in self.sweep_rows],symbol="o")
            return
        self.plot.setLabel("bottom","Elapsed time",units="s")
        if r is None or not len(r.time_s):
            return
        t=r.time_s
        curves=[]
        units=""
        if kind=="Speed" and r.velocity_m_s is not None:
            curves=[(id,t,np.linalg.norm(r.velocity_m_s[:,j],axis=1)) for j,id in enumerate(r.body_ids)]
            units="m/s"
        elif kind=="Distance":
            curves=[(id,t,np.linalg.norm(r.position_m[:,j]-r.position_m[:,0],axis=1)) for j,id in enumerate(r.body_ids[1:],1)]
            units="m"
        elif kind=="Position X":
            curves=[(id,t,r.position_m[:,j,0]) for j,id in enumerate(r.body_ids)]
            units="m"
        elif kind in {"Energy","Energy error","COM residual","Angular momentum","Angular momentum error","Momentum error"} and r.project.data["mode"]=="dynamics" and r.diagnostics:
            key={"Energy":"energy_J","Energy error":"energy_scaled_error","COM residual":"com_residual_m","Angular momentum error":"angular_momentum_scaled_error","Momentum error":"momentum_scaled_error"}.get(kind)
            if key is not None:
                rows=r.diagnostics
                keys=[key]+([k for k in rows[0] if k.endswith("_energy_scaled_error")] if kind=="Energy error" else [])
                curves=[(k,t,[d.get(k,np.nan) for d in rows]) for k in keys]
                units={"Energy":"J","COM residual":"m"}.get(kind,"")
            else:
                curves=[("norm",t,[math.sqrt(sum(d[f"angular_momentum_{k}"]**2 for k in "xyz")) for d in r.diagnostics])]
                units="kg m²/s"
        elif kind in {"Orbital eccentricity","Apoapsis"} and r.project.data["mode"]=="dynamics" and len(r.body_ids)>1:
            for j,id in enumerate(r.body_ids[1:],1):
                mu=r.project.gravity*(r.project.bodies[0].mass_kg+r.project.bodies[j].mass_kg)
                if mu>0:
                    key="eccentricity" if kind=="Orbital eccentricity" else "Q_m"
                    vals=[orbital_elements(a[j]-a[0],b[j]-b[0],mu)[key]
                          for a,b in zip(r.position_m,r.velocity_m_s)]
                    vals=[np.nan if x is None else x for x in vals]
                    units="m" if kind=="Apoapsis" else ""
                    curves.append((id,t,vals))
        elif kind in {"Altitude","Declination","Azimuth","Azimuth unwrapped","Right ascension","Right ascension unwrapped"} and r.project.data["mode"]=="observation":
            key={"Altitude":"altitude_rad","Declination":"dec_rad","Azimuth":"azimuth_rad","Right ascension":"ra_rad"}[kind.removesuffix(" unwrapped")]
            for id in r.body_ids:
                rows=[x for x in r.diagnostics if x["body_id"]==id]
                values=np.array([np.nan if x[key] is None else math.degrees(x[key]) for x in rows])
                if kind in {"Azimuth","Right ascension"}:
                    values[1:][np.abs(np.diff(values))>180]=np.nan
                elif kind.endswith(" unwrapped"):
                    valid=np.flatnonzero(np.isfinite(values))
                    for segment in np.split(valid,np.where(np.diff(valid)>1)[0]+1):
                        if len(segment):
                            values[segment]=np.degrees(np.unwrap(np.radians(values[segment])))
                curves.append((id,[x["time_s"] for x in rows],values))
            units="deg"
        elif kind=="Comparison error" and self.previous is not None and self.previous.body_ids==r.body_ids and np.array_equal(self.previous.time_s,t) and self.previous.project.frame==r.project.frame:
            if self.previous.project.data["mode"]==r.project.data["mode"]=="dynamics":
                curves=[(id,t,np.linalg.norm(r.position_m[:,j]-self.previous.position_m[:,j],axis=1)) for j,id in enumerate(r.body_ids)]
                units="m"
        self.plot.setLabel("left",kind,units=units)
        if self.plot.plotItem.legend is not None:
            self.plot.plotItem.legend.clear()
        else:
            self.plot.addLegend()
        for j,(label,x,y) in enumerate(curves):
            self.plot.plot(x,y,pen=pg.mkPen(PALETTE[j%len(PALETTE)],width=1.5),name=label)
        if not curves or not any(np.isfinite(y).any() for _,_,y in curves):
            self.plot.setTitle("Undefined or unavailable for this model / comparison grid")
        else:
            self.plot.setTitle("")
        for event in r.events:
            t=event.get("time_s",event.get("time_lower_s"))
            if t is not None:
                self.plot.addItem(pg.InfiniteLine(pos=t,angle=90,pen=pg.mkPen("#e69f00")))

    def toggle_play(self):
        if self.play_timer.isActive():
            self.play_timer.stop()
            self.play_button.setText("Play")
        elif self.active is not None and len(self.active.time_s)>1:
            if self.slider.value()==self.slider.maximum():
                self.slider.setValue(0)
            self.play_fraction=0.
            self.play_timer.start()
            self.play_button.setText("Pause playback")

    def advance(self):
        self.play_fraction+=self.speed.value()
        steps=int(self.play_fraction)
        self.play_fraction-=steps
        self.slider.setValue(min(self.slider.maximum(),self.slider.value()+steps))
        if self.slider.value()==self.slider.maximum():
            self.play_timer.stop()
            self.play_button.setText("Play")

    def fit(self):
        self.viewport.camera=Camera(projection=self.projection.currentText())
        self.viewport.update()

    def set_projection(self,value):
        self.viewport.camera=replace(self.viewport.camera,projection=value)
        self.viewport.update()

    def set_reference(self,value):
        if value:
            self.viewport.reference=value
            self.viewport.update()

    def set_view_option(self,attr,value):
        setattr(self.viewport,attr,value)
        if attr=="light":
            self.plot.setBackground("#f6f8fc" if value else "#101d30")
            color="#193653" if value else "#cbd9ee"
            for axis in ("left","bottom"):
                self.plot.getAxis(axis).setPen(pg.mkPen(color))
                self.plot.getAxis(axis).setTextPen(pg.mkPen(color))
        self.viewport.update()

    def save_run(self):
        if self.active is None or self.future is not None:
            return
        filename,_=QFileDialog.getSaveFileName(self,"New run directory","","Run directory (*)")
        if filename:
            self.job_kind="bundle"
            self.token=CancelToken()
            self.worker_revision=self.revision
            self.progress_value=0.
            self.future=self.executor.submit(save_bundle,self.active,filename,cancel_token=self.token)

    def reset_experiment(self):
        try:
            id=self.current_project().data["provenance"]["experiment"]
            if self.confirm_discard():
                self.path=None
                self.set_project(build_experiment(id))
        except (ValueError,KeyError) as exc:
            self.statusBar().showMessage(str(exc))

    def open_run(self):
        from .bundle import load_bundle
        directory=QFileDialog.getExistingDirectory(self,"Open verified run")
        if directory and self.confirm_discard():
            try:
                r=load_bundle(directory)
                self.path=None
                self.set_project(r.project)
                self.show_run(r)
            except (ValueError,OSError) as exc:
                QMessageBox.warning(self,"Invalid run",str(exc))

    def save_figure(self):
        if self.active is None or not len(self.active.time_s):
            return
        from .render import export_figure
        filename,_=QFileDialog.getSaveFileName(self,"Export figure","figure.svg","SVG (*.svg);;PNG (*.png)")
        if filename:
            try:
                export_figure(self.active,filename,index=self.slider.value(),camera=self.viewport.camera,
                              reference=self.viewport.reference,theme="light" if self.viewport.light else "dark")
            except (OSError,ValueError,RuntimeError) as exc:
                QMessageBox.warning(self,"Export failed",str(exc))

    def save_video(self):
        if self.active is None or not len(self.active.time_s) or self.future is not None:
            return
        from .render import render_video,VideoConfig
        filename,_=QFileDialog.getSaveFileName(self,"Export MP4","orbit.mp4","MP4 (*.mp4)")
        if filename:
            self.job_kind="video"
            self.token=CancelToken()
            self.worker_revision=self.revision
            self.progress_value=0.
            def progress(value):
                with self.progress_lock:
                    self.progress_value=value
            self.future=self.executor.submit(render_video,self.active,filename,
                VideoConfig(reference=self.viewport.reference),cancel_token=self.token,on_progress=progress)

    def request_sweep(self):
        if self.future is not None:
            return
        try:
            id=self.current_project().data["provenance"]["experiment"]
            text,ok=QInputDialog.getText(self,"Parameter sweep","JSON object of parameter arrays")
            if ok:
                grid=strict_loads(text)
                self.job_kind="sweep"
                self.token=CancelToken()
                self.worker_revision=self.revision
                self.progress_value=0.
                self.future=self.executor.submit(sweep,id,grid,cancel_token=self.token)
        except (ValueError,KeyError) as exc:
            QMessageBox.warning(self,"Sweep failed",str(exc))

    def save_sweep(self):
        if not self.sweep_rows:
            return
        from .interchange import grid_envelope
        from .models import canonical
        from .storage import atomic_write
        filename,_=QFileDialog.getSaveFileName(self,"Save sweep","sweep.json","JSON (*.json)")
        if filename:
            try:
                id=self.sweep_project_id
                if Path(filename).exists():
                    raise FileExistsError(filename)
                atomic_write(filename,canonical(grid_envelope(self.sweep_rows,id,0))+b"\n")
            except (ValueError,OSError,KeyError) as exc:
                QMessageBox.warning(self,"Sweep export failed",str(exc))

    def closeEvent(self,event):
        if not self.closing and not self.confirm_discard():
            event.ignore()
            return
        if self.future is not None:
            self.closing=True
            self.cancel()
            event.ignore()
            return
        self.poll_timer.stop()
        self.play_timer.stop()
        self.executor.shutdown(wait=False,cancel_futures=True)
        event.accept()


def launch(path=None):
    app=QApplication.instance() or QApplication([])
    window=Studio(load_project(path) if path else None)
    if path:
        window.path=Path(path)
        window.update_title()
    window.show()
    return app.exec()
