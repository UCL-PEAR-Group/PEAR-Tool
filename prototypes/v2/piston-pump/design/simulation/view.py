"""Study 30. Inspect exported CAD in a VTK OpenGL desktop window or test meshes headlessly."""
from pathlib import Path
import argparse
import os
import sys
import numpy as np
import vtk
from run import verify, require

COLOURS = {"barrel": (.65,.79,.86), "rear": (.07,.43,.46), "cap": (.07,.43,.46),
           "rod": (.54,.62,.68), "plunger": (.91,.57,.20)}


def scene(folder):
    meta = verify(folder)
    require("cad" in meta, "Generate this run with --features before opening the 3D view")
    cycle = np.genfromtxt(folder/"cycle.csv", names=True, delimiter=",")
    actors = {}
    for name, colour in COLOURS.items():
        src = vtk.vtkSTLReader()
        src.SetFileName(str(folder/"cad"/(name+".stl")))
        src.Update()
        edges = vtk.vtkFeatureEdges()
        edges.SetInputConnection(src.GetOutputPort())
        edges.FeatureEdgesOff()
        edges.ManifoldEdgesOff()
        edges.BoundaryEdgesOn()
        edges.NonManifoldEdgesOn()
        edges.Update()
        require(edges.GetOutput().GetNumberOfCells() == 0, f"Open or non-manifold {name}")
        props = vtk.vtkMassProperties()
        props.SetInputConnection(src.GetOutputPort())
        require(abs(props.GetVolume()/meta["cad"][name+"_volume_mm3"]-1) < .001,
                f"STL volume check failed for {name}")
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(src.GetOutputPort())
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        actor.GetProperty().SetColor(*colour)
        actor.GetProperty().SetSpecular(.18)
        actor.GetProperty().SetSpecularPower(20)
        actors[name] = actor
    actors["barrel"].GetProperty().SetOpacity(.2)

    def pose(i):
        mm = 1000*cycle["z_m"][i]
        for part in ("rod","plunger"):
            actors[part].SetPosition(0, 0, mm-meta["cad"]["bdc_mm"])
        return (f't = {cycle["time_s"][i]:.4f} s      z = {mm:.3f} mm'
                f'      Ideal outlet = {60000*cycle["Qout_m3_s"][i]:.2f} L/min')
    for idx, key in ((0,"bdc_mm"),(int(cycle["z_m"].argmax()),"tdc_mm")):
        pose(idx)
        b = actors["plunger"].GetBounds()
        require(abs((b[4]+b[5])/2-meta["cad"][key]) < 1e-4, "Motion and STL datums disagree")
    pose(0)
    return actors, pose, len(cycle)


def display(actors, pose, size):
    if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
        raise SystemExit("No X display. Use --check here or open on an Ubuntu desktop with X/XWayland.")
    renderer = vtk.vtkRenderer()
    renderer.SetBackground(.045,.104,.16)
    for part in actors.values():
        renderer.AddActor(part)
    overlay = vtk.vtkTextActor()
    overlay.SetPosition(24,22)
    overlay.GetTextProperty().SetFontSize(17)
    renderer.AddActor2D(overlay)
    cam = renderer.GetActiveCamera()
    cam.SetPosition(1.7,.9,1)
    cam.SetViewUp(0,1,0)
    renderer.ResetCamera()
    window = vtk.vtkRenderWindow()
    window.SetWindowName("PEAR / Study 30 / Geometric displacement")
    window.SetSize(1100,660)
    window.AddRenderer(renderer)
    interactor = vtk.vtkRenderWindowInteractor()
    interactor.SetRenderWindow(window)
    interactor.SetInteractorStyle(vtk.vtkInteractorStyleTrackballCamera())
    index = 0

    def redraw():
        overlay.SetInput(pose(index)+"\nLeft / Right   step    |    Home / End   cycle limits    |    B   barrel")
        window.Render()

    def update(obj, _):
        nonlocal index
        key = obj.GetKeySym()
        step = max(1,(size-1)//200)
        if key == "Left":
            index = max(0,index-step)
        elif key == "Right":
            index = min(size-1,index+step)
        elif key in ("Home","End"):
            index = 0 if key == "Home" else size-1
        elif key == "b":
            part = actors["barrel"]
            part.SetVisibility(not part.GetVisibility())
        else:
            return
        redraw()

    interactor.AddObserver("KeyPressEvent", update)
    redraw()
    interactor.Start()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("--check",action="store_true",help="Test meshes and poses without a graphics context")
    args = p.parse_args()
    data = scene(args.folder)
    if args.check:
        print("Five meshes, volumes and both plunger reversals checked. No display opened.")
    else:
        display(*data)
