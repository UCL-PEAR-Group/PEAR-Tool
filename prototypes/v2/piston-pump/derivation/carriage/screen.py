"""Linear-elastic comparative stiffness test. Units N, mm, MPa.
Python 3 + NumPy/SciPy, Gmsh 4.13 C ABI. CHOLMOD 5 optional for speed.
"""
from pathlib import Path
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve
import sys,time,json,ctypes as c,ctypes.util as lib
from tetra import mesh

if not __debug__:
    raise RuntimeError("Run with assertions enabled for the solver checks.")

def solve(A,rhs):
    if not lib.find_library("cholmod") or lib.find_library('cholmod')!='libcholmod.so.5':
        return spsolve(A,rhs)
    ch=c.CDLL(lib.find_library('cholmod'))
    sz,p,iv=c.c_size_t,c.c_void_p,c.c_int
    class Sparse(c.Structure):
        _fields_=[('rows',sz),('cols',sz),('nzmax',sz),('p',p),('i',p),('nz',p),('x',p),('z',p),('stype',iv),('itype',iv),('xtype',iv),('dtype',iv),('sorted',iv),('packed',iv)]
    class Dense(c.Structure):
        _fields_=[('rows',sz),('cols',sz),('nzmax',sz),('d',sz),('x',p),('z',p),('xtype',iv),('dtype',iv)]
    def fn(name,types,ret):
        f=getattr(ch,'cholmod_'+name)
        f.restype=ret
        f.argtypes=types
        return f
    common=c.create_string_buffer(65536)
    assert fn('start',[p],iv)(common)
    mat=sp.triu(A,format='csc')
    mat.sort_indices()
    assert mat.indices.dtype==np.int32 and mat.data.dtype==np.float64
    n=mat.shape[0]
    b=Sparse(n,n,mat.nnz,mat.indptr.ctypes.data,mat.indices.ctypes.data,None,mat.data.ctypes.data,None,1,0,1,0,1,1)
    src=np.asarray(rhs,order='F',dtype=np.float64).reshape(n,-1,order='F')
    src=np.asfortranarray(src)
    count=src.shape[1]
    d=Dense(n,count,n*count,n,src.ctypes.data,None,1,0)
    fact=p(fn('analyze',[p,p],p)(c.byref(b),common))
    assert fact and fn('factorize',[p,p,p],iv)(c.byref(b),fact,common)
    out=fn('solve',[iv,p,p,p],c.POINTER(Dense))(0,fact,c.byref(d),common)
    assert out
    u=np.ctypeslib.as_array(c.cast(out.contents.x,c.POINTER(c.c_double)),shape=(n*count,)).copy().reshape(rhs.shape,order='F')
    fn('free_factor',[p,p],iv)(c.byref(fact),common)
    fn('free_dense',[p,p],iv)(c.byref(out),common)
    fn('finish',[p],iv)(common)
    return u

def parse(path):
    lines=path.read_text().splitlines()
    i=lines.index('$Nodes')
    n=int(lines[i+1])
    nodes=np.array([r.split() for r in lines[i+2:i+2+n]],float)
    assert np.all(nodes[:,0]==np.arange(n)+1)
    elements=lines[lines.index('$Elements')+2:-1]
    tets=[]; tris=[]
    for line in elements:
        r=line.split()
        if r[1]=='4':tets.append(r[-4:])
        if r[1]=='2':tris.append(r[-3:])
    return nodes[:,1:],np.array(tets,dtype=np.int32)-1,np.array(tris,dtype=np.int32)-1

def stiffness(x,t,E=70000.,nu=.33):
    # Constant-strain tetrahedra. Each 3x3 block is assembled directly.
    mu=E/(2*(1+nu)); la=E*nu/((1+nu)*(1-2*nu))
    e=x[t[:,1:]]-x[t[:,0,None]]
    vol=np.abs(np.linalg.det(e))/6
    assert vol.min()>1e-12
    g=np.linalg.inv(e).transpose(0,2,1)
    g=np.concatenate((-g.sum(axis=1,keepdims=True),g),axis=1)
    dof=(t[:,:,None]*3+np.arange(3,dtype=np.int32)).reshape(-1,12)
    K=sp.csr_matrix((3*len(x),)*2)
    for j in range(0,len(t),16000):
        sl=slice(j,j+16000)
        h=g[sl]
        hh=np.einsum('tik,tjl->tikjl',h,h)
        k=la*hh+mu*hh.transpose(0,1,4,3,2)
        k+=mu*np.einsum('tij,kl->tikjl',h@h.transpose(0,2,1),np.eye(3))
        k=k.reshape(-1,12,12)*vol[sl,None,None]
        f=dof[sl]
        K+=sp.coo_matrix((k.ravel(),(np.repeat(f,12,axis=1).ravel(),np.tile(f,(1,12)).ravel())),shape=K.shape).tocsr()
    # Uniform strain patch, rigid translation and rotation.
    v=x.copy()
    v[:,1:]*=-nu
    v=v.ravel()
    assert abs((v@(K@v))/(E*vol.sum())-1)<1e-8
    for q in (np.ones_like(x), np.cross(x,[1.,2.,3.])):
        assert np.linalg.norm(K@q.ravel()) < 1.e-3
    return K,vol.sum()

def compare(name,h):
    start=time.time()
    path=Path('parts')/(name+'_'+str(h)+'.msh')
    if not path.exists(): path=mesh(name,h)
    x,t,tri=parse(path)
    K,vol=stiffness(x,t)
    X,Y,Z=x.T
    def on(r):return np.abs(r)<1e-5
    # Symmetric load shared by the two pin ears over the loaded half of each bore.
    pin=on(np.hypot(Y-12,Z-65)-1.2)
    faces=tri[pin[tri].all(axis=1)]
    pin_faces=faces
    loads=[]
    for sign in (-1,1):
        faces=pin_faces[sign*(Y[pin_faces].mean(axis=1)-12)>0]
        pts=x[faces]
        areas=np.linalg.norm(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]),axis=1)/2
        w=np.bincount(faces.ravel(),np.repeat(areas/3,3),minlength=len(x))
        assert w.sum()>35
        C=np.column_stack([np.ones(len(x)),X,Z-65])
        w*=C@np.linalg.solve(C.T@(w[:,None]*C),[1.,0.,0.])
        assert w.min()>=-1e-9
        F=np.zeros((len(x),3));F[:,1]=sign*100*w
        loads.append(F)
    F=np.stack(loads,axis=2)
    # Rigid shafts with 6 mm bearing bands at each face, radial restraint
    # only. Nut seat restrains axial displacement only.
    rad=on(np.hypot(np.abs(X)-32,Z)-6)&((Y<=6.00001)|(Y>=17.99999))
    seat=on(Y-5)&(np.hypot(X,Z)<=18.20001)&(np.hypot(X,Z)>=9.09999)
    assert min(rad.sum(),seat.sum())>30
    fixed=np.column_stack([rad,seat,rad]).ravel()
    free=~fixed
    u=np.zeros((len(x)*3,2))
    u[free]=solve(K[free][:,free].tocsr(),F.reshape(-1,2)[free])
    dy=[]
    for i in (0,1):
        force=F[:,:,i]
        d=(K@u[:,i]-force.ravel())
        assert np.linalg.norm(d[free])<1e-6
        reaction=d.reshape(-1,3)
        assert np.linalg.norm(np.sum(reaction+force,axis=0))<1e-6
        assert np.linalg.norm(np.sum(np.cross(x,reaction+force),axis=0))<1e-4
        dy.append(float(force.ravel()@u[:,i]/100))
        assert dy[-1]>0
        assert abs(force.ravel()@u[:,i]/(u[:,i]@(K@u[:,i]))-1)<1e-7
    exact=json.loads(Path('parts',name+'.json').read_text())['volume_mm3']
    result=dict(model=name,target_mm=h,nodes=len(x),elements=len(t),volume_mm3=exact,mesh_volume=vol,dy_um=[1000*z for z in dy])
    Path(str(path)+'.json').write_text(json.dumps(result))
    print(result,'seconds',round(time.time()-start,2),flush=True)
if __name__=='__main__':
    for name in sys.argv[2:]:compare(name,float(sys.argv[1]))

