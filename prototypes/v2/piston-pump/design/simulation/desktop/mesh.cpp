// Headless STEP preview. Orthographic Z-buffer in the same right/up/eye frame
// as SolidView. Triangle coordinates, pick points and overlays are in world mm.
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <numbers>
#include <vector>

namespace {
using Byte = unsigned char;
struct Vec {
    double x, y, z;
    Vec operator+(Vec b) const { return {x+b.x,y+b.y,z+b.z}; }
    Vec operator-(Vec b) const { return {x-b.x,y-b.y,z-b.z}; }
    Vec operator*(double k) const { return {x*k,y*k,z*k}; }
};
Vec read3(const double* a) { return {a[0],a[1],a[2]}; }
double dot(Vec a, Vec b) { return a.x*b.x+a.y*b.y+a.z*b.z; }
Vec cross(Vec a, Vec b) { return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x}; }
Vec unit(Vec v) { return v*(1./std::sqrt(std::max(1e-24,dot(v,v)))); }
constexpr Vec axes[]={{1,0,0},{0,1,0},{0,0,1}};
constexpr double empty=-1e100;
Byte byte(double x) { return static_cast<Byte>(std::clamp(x+.5,0.,255.)); }

struct Range {
    double low=-empty, high=empty;
    void add(double v, double r=0) {
        low=std::min(low,v-r);
        high=std::max(high,v+r);
    }
    double mid() const { return (low+high)/2; }
};

struct Stroke {
    int rgb[3];
    double thickness, visible, hidden;
};
constexpr Stroke amber={{255,191,87},1.25,.95,.24}, turquoise={{22,255,212},1.85,1.,.43},
                 violet={{197,152,255},1.85,1.,.5}, coral={{255,130,109},1.6,1.,.4};

struct Box {
    Vec centre;
    double size[3];
    const Stroke& stroke;
    double extent(Vec d) const {
        return .5*(std::abs(d.x)*size[0]+std::abs(d.y)*size[1]+std::abs(d.z)*size[2]);
    }
};

struct Cylinder {
    Vec centre;
    int axis;
    double diameter, length;
    const Stroke& stroke;
    double extent(Vec d) const {
        const double axial=std::abs(dot(axes[axis],d));
        return .5*(length*axial+diameter*std::sqrt(std::max(0.,1.-axial*axial)));
    }
};

// Use the very same envelopes for fit and display. The teal feature marker
// annotates an existing surface and never expands the fit.
template<class Visit>
void envelopes(const double* s, const double* tool, Visit visit) {
    if (s[0]==1) visit(Box{read3(s+1),{s[4],s[5],s[6]},amber});
    if (s[0]==2) visit(Cylinder{read3(s+1),static_cast<int>(s[4]),s[5],s[6],amber});
    if (!tool || !tool[0]) return;
    // A zero-filled tail means the optional fixture is absent.
    if (tool[12]<tool[15]) {
        const Vec lo=read3(tool+12), hi=read3(tool+15), span=hi-lo;
        visit(Box{lo+span*.5,{span.x,span.y,span.z},coral});
    }
    // Tip at full depth. The signed axis points out of the bore.
    const Vec tip=read3(tool+1);
    const int i=static_cast<int>(tool[4]);
    const Vec outward=axes[i]*tool[5];
    auto section=[&](double start, double length, double diameter) {
        if (length>0) visit(Cylinder{tip+outward*(start+length/2),i,diameter,length,violet});
    };
    section(0,tool[7],tool[6]);                     // flutes
    section(tool[7],tool[9]-tool[7],tool[8]);      // exposed shank
    section(tool[9],tool[11],tool[10]);            // holder
}

struct Camera {
    Vec right,up,eye,target;
    double cx,cy,span,pixels;
    Vec rotate(Vec v) const { return {dot(v,right),dot(v,up),dot(v,eye)}; }
    Vec world(Vec v) const { return right*v.x+up*v.y+eye*v.z; }
    Vec screen(Vec p) const {
        const Vec a=rotate(p-target)*pixels;
        return {a.x+cx,cy-a.y,a.z};
    }
    Camera(int w, int h, double zoom, const double* view, const double* mesh, int count,
           const double* stock, const double* tool) {
        right=unit(read3(view));
        eye=unit(cross(right,read3(view+3)));
        up=cross(eye,right);
        cx=(w-1)*.5;
        cy=(h-1)*.5;
        target=read3(view+6);
        span=view[9];
        if (!span) {
            // Fit around a local origin to retain precision far from the datum.
            const Vec origin=read3(mesh);
            Range x,y,z;
            for (int i=0; i<3*count; ++i) {
                const Vec point=rotate(read3(mesh+6*i)-origin);
                x.add(point.x); y.add(point.y); z.add(point.z);
            }
            envelopes(stock,tool,[&](const auto& shape) {
                const Vec c=rotate(shape.centre-origin);
                x.add(c.x,shape.extent(right)); y.add(c.y,shape.extent(up)); z.add(c.z,shape.extent(eye));
            });
            target=origin+world({x.mid(),y.mid(),z.mid()});
            span=std::max((x.high-x.low)*h/w,y.high-y.low)/.84;
        }
        pixels=h*zoom/span;
    }
};

// Fixed studio lighting on brushed alloy. The display finish is independent
// of the selected engineering material. The Z-buffer also retains silhouette depth.
void shade(Byte* p, Vec normal) {
    Vec n=unit(normal);
    if (n.z<0) n=n*(-1.);
    const double light=.51+.28*n.z+.24*n.y-.12*n.x;
    auto band=[&](double t) { return 1./(1.+t*t); };
    const double gloss=66*band(8*(n.y-.46)+n.x)+40*band(13*(n.y+.66));
    const double highlight=gloss+28*(1-n.z)-34*band(10*(n.y+.22));
    p[0]=byte(157*light+highlight);
    p[1]=byte(208*light+highlight);
    p[2]=byte(229*light+highlight);
    p[3]=255;
}

struct Frame {
    int width,height;
    Byte* rgba;
    int px,py;
    const Camera& camera;
    std::vector<double> depth;

    // A point probe runs the same rasterizer restricted to one pixel.
    void triangle(const double* p) {
        const Vec a=camera.screen(read3(p));
        const Vec b=camera.screen(read3(p+6));
        const Vec c=camera.screen(read3(p+12));
        const Vec ab=b-a, ac=c-a;
        const double area=ab.x*ac.y-ab.y*ac.x;
        if (std::abs(area)<1e-13) return;
        const double lo=std::max(std::min({a.y,b.y,c.y}),rgba ? 0. : double(py));
        const double hi=std::min(std::max({a.y,b.y,c.y}),rgba ? height-1. : double(py));
        if (lo>hi) return;
        const double ux=ac.y/area, uy=-ac.x/area, vx=-ab.y/area, vy=ab.x/area;
        const Vec na=camera.rotate(read3(p+3));
        const Vec nb=camera.rotate(read3(p+9))-na, nc=camera.rotate(read3(p+15))-na;
        for (int y=static_cast<int>(std::ceil(lo)); y<=hi; ++y) {
            // Clip each scanline to the three barycentric half-spaces. This
            // also handles narrow cap triangles and arbitrary viewport zoom.
            double left=rgba ? 0. : double(px), right=rgba ? width-1. : double(px);
            const double u0=uy*(y-a.y), v0=vy*(y-a.y);
            auto clip=[&](double f,double df) {
                constexpr double eps=1e-10;
                if (df>0) left=std::max(left,a.x-(f+eps)/df);
                else if (df<0) right=std::min(right,a.x-(f+eps)/df);
                else if (f < -eps) right=-1;
            };
            clip(u0,ux); clip(v0,vx); clip(1-u0-v0,-ux-vx);
            if (left>right) continue;
            for (int x=static_cast<int>(std::ceil(left)); x<=right; ++x) {
                const double u=u0+ux*(x-a.x), v=v0+vx*(x-a.x);
                const double z=a.z+ab.z*u+ac.z*v;
                const int i=rgba ? y*width+x : 0;
                if (z<=depth[i]) continue;
                depth[i]=z;
                if (rgba) shade(rgba+4*i,na+nb*u+nc*v);
            }
        }
    }

    void outline() const {
        for (int y=1; y<height-1; ++y) {
            for (int x=1; x<width-1; ++x) {
                const int i=y*width+x;
                if (depth[i]==empty) continue;
                // Edge contrast only at abrupt depth discontinuities, avoiding
                // the diagonals of the tessellation on smooth machined faces.
                const double gap=std::max({depth[i-1],depth[i+1],depth[i-width],depth[i+width]})-depth[i];
                const double k=1-.34*std::clamp((gap-3)/10.,0.,1.);
                for (int c=0; c<3; ++c) rgba[4*i+c]=byte(k*rgba[4*i+c]);
            }
        }
    }

    // Wireframes fade behind the part. They never write depth or affect picking.
    void line(Vec a, Vec b, const Stroke& ink) const {
        a=camera.screen(a); b=camera.screen(b);
        const bool vertical=std::abs(b.y-a.y)>std::abs(b.x-a.x);
        if (vertical) { std::swap(a.x,a.y); std::swap(b.x,b.y); }
        if (b.x<a.x) std::swap(a,b);
        const Vec delta=b-a;
        if (delta.x<1e-8) return;
        const int major=vertical ? height : width, minor=vertical ? width : height;
        if (b.x<0 || a.x>major-1) return;
        const double slope=delta.y/delta.x, scale=1./std::sqrt(1+slope*slope);
        for (int x=static_cast<int>(std::max(0.,std::ceil(a.x))); x<=std::min(major-1.,b.x); ++x) {
            const Vec at=a+delta*((x-a.x)/delta.x);
            if (at.y< -2 || at.y>minor+2) continue;
            const int centre=static_cast<int>(std::round(at.y));
            for (int y=std::max(0,centre-2); y<=std::min(minor-1,centre+2); ++y) {
                const int i=vertical ? x*width+y : y*width+x;
                const bool visible=at.z>=depth[i]-.5;
                const double opacity=(visible ? ink.visible : ink.hidden)
                    *std::clamp(ink.thickness-std::abs(y-at.y)*scale,0.,1.);
                if (!opacity) continue;
                Byte* pixel=rgba+4*i;
                const double weight=(1-opacity)*pixel[3]/255.;
                const double alpha=opacity+weight;
                for (int channel=0; channel<3; ++channel)
                    pixel[channel]=byte((opacity*ink.rgb[channel]+weight*pixel[channel])/alpha);
                pixel[3]=byte(alpha*255);
            }
        }
    }

    void rims(Vec c, int i, double length, double low, double high, const Stroke& ink,
              bool sides=true) const {
        const Vec d=axes[i]*(length/2);
        const Vec a=axes[(i+1)%3], b=axes[(i+2)%3];
        // Keep the projected chord error small even when zooming into a port.
        const double pixels=.5*std::max(low,high)*camera.pixels;
        const int segments=static_cast<int>(std::clamp(8*std::sqrt(pixels),48.,1024.));
        // Link equal rims along the cylinder silhouette.
        // This distinguishes a hidden exit ring from another candidate hole.
        if (sides && low==high) {
            const Vec normal=cross(camera.eye,axes[i]);
            if (dot(normal,normal)>1.e-12) for (double r : {low/2,-low/2}) {
                const Vec offset=c+unit(normal)*r;
                line(offset-d,offset+d,ink);
            }
        }
        Vec prev=a;
        for (int j=1; j<=segments; ++j) {
            const double theta=2*std::numbers::pi*j/segments;
            const Vec next=a*std::cos(theta)+b*std::sin(theta);
            line(c-d+prev*(low/2),c-d+next*(low/2),ink);
            line(c+d+prev*(high/2),c+d+next*(high/2),ink);
            prev=next;
        }
    }

    void draw(const Box& box) const {
        for (int i=0; i<3; ++i) {
            const int j=(i+1)%3, k=(i+2)%3;
            const Vec d=axes[i]*(box.size[i]/2);
            for (double u : {-.5,.5}) for (double v : {-.5,.5}) {
                const Vec edge=box.centre+axes[j]*(box.size[j]*u)+axes[k]*(box.size[k]*v);
                line(edge-d,edge+d,box.stroke);
            }
        }
    }

    void draw(const Cylinder& part) const {
        rims(part.centre,part.axis,part.length,part.diameter,part.diameter,part.stroke);
    }
};
} // namespace

#ifdef _WIN32
#define PEAR_EXPORT __declspec(dllexport)
#else
#define PEAR_EXPORT
#endif

// mesh.py validates counts, finite doubles and camera axes. No Qt/OpenGL context.
static int render(const double* mesh, int count, int w, int h, double zoom,
                  const double* view, const double* stock, Byte* rgba, int px, int py,
                  double* out, double inside, const double* marker, const double* tool) {
    if (!mesh || !view || !stock || count<=0 || w<=0 || h<=0 || (!rgba && !out)) return -1;
    const Camera camera(w,h,zoom,view,mesh,count,stock,tool);
    if (!std::isfinite(camera.pixels) || camera.pixels<=0 || camera.pixels>1e18) return -1;
    try {
        Frame frame{w,h,rgba,px,py,camera,std::vector<double>(rgba ? w*h : 1,empty)};
        if (rgba) std::fill_n(rgba,4*w*h,0);
        for (int i=0; i<count; ++i) frame.triangle(mesh+18*i);
        if (rgba) {
            frame.outline();
            if (stock[0]==2 && inside>0)
                frame.rims(read3(stock+1),static_cast<int>(stock[4]),stock[6],inside,inside,amber,false);
            envelopes(stock,tool,[&](const auto& shape) { frame.draw(shape); });
            if (marker && marker[0]==1)
                frame.rims(read3(marker+1),static_cast<int>(marker[4]),marker[6],marker[5],marker[7],turquoise);
            return 0;
        }
        out[0]=camera.target.x; out[1]=camera.target.y; out[2]=camera.target.z; out[3]=camera.span;
        if (frame.depth[0]==empty) return 0;
        const Vec offset={px-camera.cx,camera.cy-py,frame.depth[0]};
        const Vec point=camera.target+camera.world(offset)*(1./camera.pixels);
        out[4]=point.x; out[5]=point.y; out[6]=point.z;
        return 1;
    } catch (const std::bad_alloc&) {
        return -1;
    }
}

// Keep the original seven-double ABI safe for older desktop clients.
extern "C" PEAR_EXPORT int pear_mesh(const double* mesh, int count, int w, int h, double zoom,
                                    const double* view, const double* stock, Byte* rgba,
                                    int px, int py, double* out) {
    return render(mesh,count,w,h,zoom,view,stock,rgba,px,py,out,0,nullptr,nullptr);
}

// The extended client supplies eight stock doubles followed by eight marker doubles.
extern "C" PEAR_EXPORT int pear_mesh_overlay(const double* mesh, int count, int w, int h, double zoom,
                                            const double* view, const double* stock, Byte* rgba,
                                            int px, int py, double* out) {
    if (!stock) return -1;
    return render(mesh,count,w,h,zoom,view,stock,rgba,px,py,out,stock[7],stock+8,nullptr);
}

// Read the extra 18 tool and fixture doubles only through this entry point.
extern "C" PEAR_EXPORT int pear_mesh_access(const double* mesh, int count, int w, int h, double zoom,
                                           const double* view, const double* stock, Byte* rgba,
                                           int px, int py, double* out) {
    if (!stock) return -1;
    return render(mesh,count,w,h,zoom,view,stock,rgba,px,py,out,stock[7],stock+8,stock+16);
}
