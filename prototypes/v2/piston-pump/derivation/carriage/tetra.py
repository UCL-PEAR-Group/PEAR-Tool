"""Use Gmsh 4.13 C API to mesh the STEP file. Writes ASCII MSH 2.2."""
import ctypes as c,ctypes.util as lib,sys
from pathlib import Path
def mesh(name,size):
    dll = lib.find_library("gmsh")
    if dll is None: raise RuntimeError("Install the Gmsh shared library first")
    g=c.CDLL(dll)
    i=c.c_int()
    def call(k,*args):
        getattr(g,"gmsh"+k)(*args,c.byref(i))
        if i.value:raise RuntimeError(k,i.value)
    call('Initialize',0,None,0,0)
    for k,v in [('General.Terminal',0),('General.NumThreads',1),('Mesh.MeshSizeMin',min(0.85,size)),
         ('Mesh.MeshSizeMax',size),('Mesh.MeshSizeFromPoints',0),('Mesh.MeshSizeFromCurvature',13),
         ('Mesh.MeshSizeExtendFromBoundary',0),('Mesh.MshFileVersion',2.2),('Mesh.Binary',0),
         ('Mesh.Algorithm3D',1),('Mesh.Optimize',1),('Mesh.MinimumCirclePoints',12)]:
        call("OptionSetNumber",k.encode(),c.c_double(v))
    call("Open",('parts/'+name+'.step').encode())
    call('ModelMeshGenerate',3)
    out=Path('parts')/(name+'_'+str(size)+'.msh')
    call("Write",str(out).encode())
    call('Finalize')
    return out

if __name__=='__main__':
    print(mesh(sys.argv[1],float(sys.argv[2])))

