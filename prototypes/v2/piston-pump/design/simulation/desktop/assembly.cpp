// Orthographic inspection of the five parametric solids in cad.py. Dimensions
// and cursor position are millimetres in that file's rear-plane coordinate system.
// This display has no influence on simulation, CAD export or solver meshes.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <numbers>

namespace {
constexpr double inf = 1.e100;
constexpr double eps = 1.e-10;
struct Vec {
    double x, y, z;
    Vec operator+(Vec b) const { return {x+b.x, y+b.y, z+b.z}; }
    Vec operator*(double k) const { return {x*k, y*k, z*k}; }
};
double square(double x) { return x*x; }
double sat(double x) { return std::clamp(x, 0., 1.); }

struct Range {
    double lo = inf, hi = -inf;
    void include(double a, double b) { lo = std::min(lo,a); hi = std::max(hi,b); }
    double centre() const { return (lo+hi)*.5; }
};

enum Material { Steel, Plate, Copper, Recess, Chrome };
enum Surface { Lip, End, Cut, Inside };
// Stable picker IDs. The two plates are distinct and all groove spans belong
// to the same plunger. Display finishes are independent of material records.
enum Component { Background=0, Barrel=1, Rear=2, Cap=3, Plunger=4, Rod=5 };
struct Solid {
    Material metal;
    double r, low, high;
    bool rear;

    Component component() const {
        if (metal==Steel) return Barrel;
        if (metal==Plate) return rear ? Rear : Cap;
        return metal==Chrome ? Rod : Plunger;
    }
};

struct Scene {
    Vec eye, right, up;
    double radial2, invRadial2, invZ;
    double bore, shaft, gland, port, offset, outerRadius, plungerBack, plungerFront;
    bool section, exploded;
    std::array<Solid,9> parts{};
    int count = 0;
    Range across, vertical;
    double pixel;

    Vec start(int w, int h) const {
        return right*(across.centre()-pixel*(w-1)*.5)
             + up*(vertical.centre()+pixel*(h-1)*.5);
    }

    void add(Material metal, double r, double low, double high, double excursion=0, bool rear=false) {
        parts[count++] = {metal,r,low,high,rear};
        // Frame the whole design stroke once, independent of the instantaneous z.
        auto include = [&](Range& ext, Vec axis) {
            const double centre = axis.z*(low+high)*.5;
            const double half = std::abs(axis.z)*((high-low)*.5+excursion)
                                + r*std::sqrt(square(axis.x)+square(axis.y));
            ext.include(centre-half,centre+half);
        };
        include(across,right);
        include(vertical,up);
    }

    Scene(int w, int h, const double* p, double z, double yaw, double pitch, double zoom, int mode) {
        const double a = yaw*std::numbers::pi/180., b = pitch*std::numbers::pi/180.;
        const double ca = std::cos(a), sa = std::sin(a), cb = std::cos(b), sb = std::sin(b);
        eye = {sb,cb*ca,cb*sa};
        right = {0,-sa,ca};
        up = {cb,-sb*ca,-sb*sa};
        radial2 = square(eye.x)+square(eye.y);
        invRadial2 = radial2 < eps*eps ? 0 : 1./radial2;
        invZ = std::abs(eye.z)<eps ? 0 : 1./eye.z;
        section = mode==1; exploded = mode==2;

        bore = p[0]/2;
        shaft=p[1]/2;
        const double length=p[2], thickness=p[3], stroke=p[4], plate=p[6];
        outerRadius = bore+p[5]; port = p[7]/2; offset = p[8]; gland = shaft+p[9];
        const double piston = bore-p[10], groove = piston-p[12];
        const double rodLength = (length+stroke-thickness)/2+plate+p[14];
        const double half = thickness/2, motion = stroke/2;
        const double step = exploded ? .7*outerRadius : 0;
        const double mid = exploded ? -1.8*step-motion-half : length/2;
        plungerBack = mid-half+z-length/2; plungerFront = plungerBack+thickness;
        const double rodBack = mid-half-step-rodLength;
        if (mode!=3) {
            add(Steel,outerRadius,0,length);
            add(Plate,outerRadius,length+1.8*step,length+1.8*step+plate);
            const double end = step ? rodBack-motion-step : 0.;
            add(Plate,outerRadius,end-plate,end,0,true);
        }
        add(Chrome,shaft,rodBack,rodBack+rodLength,motion);
        // Rectangular annular grooves give five contiguous axial spans.
        const double inner=(p[13]-p[11])/2, outer=(p[13]+p[11])/2;
        const double edge[] = {-half,-outer,-inner,inner,outer,half};
        for (int i=0; i<5; ++i)
            add(i%2 ? Recess : Copper,i%2 ? groove : piston,mid+edge[i],mid+edge[i+1],motion);
        for (int i=0; i<count; ++i) {
            if (parts[i].metal==Steel || parts[i].metal==Plate) continue;
            parts[i].low += z-length/2;
            parts[i].high += z-length/2;
        }
        pixel = std::max((across.hi-across.lo)/w,(vertical.hi-vertical.lo)/h)/(.90*zoom);
    }
};

struct Hit {
    double t = -inf;
    const Solid* part = nullptr;
    Surface face = Lip;
    double hole = 0, shift = 0;
};

// Lines run towards the eye. The highest surviving interval endpoint is visible.
// All holes pass through the entire axial span of their solid and are disjoint.
struct Ray {
    const Scene& s;
    Vec origin;
    double dot, cross, cut;
    Hit hit{};

    Range cylinder(double radius, double dx=0) const {
        const double d = cross-dx*s.eye.y;
        const double disc = s.radial2*square(radius)-square(d);
        if (s.invRadial2==0)
            return square(origin.x-dx)+square(origin.y)<=square(radius) ? Range{-inf,inf}:Range{};
        if (disc<0) return {};
        const double t = dx*s.eye.x-dot, dt = std::sqrt(disc);
        return {(t-dt)*s.invRadial2,(t+dt)*s.invRadial2};
    }

    Ray(const Scene& scene, Vec p): s(scene), origin(p) {
        dot = p.x*s.eye.x+p.y*s.eye.y;
        cross = p.x*s.eye.y-p.y*s.eye.x;
        cut = std::abs(s.eye.y)<eps ? (p.y<=0 ? inf : -inf) : -p.y/s.eye.y;
        const auto outside = cylinder(s.outerRadius);
        if (outside.hi<outside.lo) return;
        Range last{};
        double radius = 0;
        for (int i=0; i<s.count; ++i) {
            const auto& part = s.parts[i];
            double near = outside.hi, far = outside.lo;
            Surface face = Lip;
            if (s.invZ==0) {
                if (p.z < part.low || p.z > part.high) continue;
            } else {
                const double n = ((s.invZ>0 ? part.high : part.low)-p.z)*s.invZ;
                const double f = ((s.invZ>0 ? part.low : part.high)-p.z)*s.invZ;
                if (n<=hit.t || n<far || f>near) continue;
                if (n<near) { near=n; face=End; }
                far = std::max(far,f);
            }
            if (part.metal==Steel || part.metal==Plate) {
                if (s.section) {
                    // Remove the +Y half of the housing, including both plates.
                    if (s.eye.y < -eps) far=std::max(far,cut);
                    else if (cut<near) { near=cut; face=Cut; }
                }
            } else {
                if (radius!=part.r) { radius=part.r; last=cylinder(radius); }
                if (last.hi<near) { near=last.hi; face=Lip; }
                far = std::max(far,last.lo);
            }
            if (near<far || near<=hit.t) continue;
            Hit next{near,&part,face};
            if (face!=Lip && (part.metal==Steel || part.metal==Plate)) {
                const double x = p.x+s.eye.x*near, y=p.y+s.eye.y*near;
                double dx=0, hole=0;
                if (part.metal==Steel) hole=s.bore;
                else if (std::abs(x)>s.offset-s.port) {
                    hole=s.port; dx=std::copysign(s.offset,x);
                } else if (part.rear) hole=s.gland;
                if (square(x-dx)+square(y)<square(hole)) {
                    next.t = cylinder(hole,dx).lo;
                    if (next.t<far || next.t<=hit.t) continue;
                    next.face=Inside; next.hole=hole; next.shift=dx;
                }
            }
            hit=next;
        }
    }
};

// Display colours do not specify engineering materials. A studio light rig
// fixed to the camera gives a stable highlight at every pose.
// Bands, contact shadows and the edge glints are shading only, never extra parts.
Vec shade(const Ray& ray, int selected) {
    const Scene& s=ray.s;
    const auto& hit=ray.hit;
    const auto& part=*hit.part;
    const Vec p=ray.origin+s.eye*hit.t;
    const double r=part.r;
    const bool inner=hit.face==Inside;
    const bool plate=part.metal==Plate;
    const bool gold=part.metal==Copper || part.metal==Recess;
    const bool rod=part.metal==Chrome;
    const bool active=selected && part.component()==selected;
    const Vec metal = active ? Vec{255,209,77} : gold ? Vec{237,130,36} : plate ? Vec{31,137,148}
                           : rod ? Vec{184,211,226} : Vec{159,192,210};
    const Vec white{255,248,239};
    const double edge = std::max(.005*s.outerRadius,.85*s.pixel);
    double lighting = 1, sheen = 0;
    if (hit.face==End || hit.face==Cut) {
        const double rho = std::sqrt(square(p.x)+square(p.y));
        double outside = r-rho;
        if (plate) {
            outside=std::min(outside,std::sqrt(square(std::abs(p.x)-s.offset)+square(p.y))-s.port);
            if (part.rear) outside=std::min(outside,rho-s.gland);
        } else if (part.metal==Steel) outside=std::min(outside,rho-s.bore);
        if (hit.face==Cut) {
            const double land=std::min(outside,std::min(p.z-part.low,part.high-p.z));
            const double hatch = ((p.z+p.x)*.18/s.pixel);
            const double stripe = std::max(0.,1-6*std::abs(hatch-std::floor(hatch)-.5));
            const Vec tint = active ? Vec{255,225,135} : plate ? Vec{120,208,203} : Vec{197,218,227};
            return tint*(.92+.06*p.x/r-.23*stripe)+white*(.32*sat(1-land/edge));
        }
        const double u=p.x/r, v=p.y/r;
        lighting=.76+.24*u-.12*v;
        const double lathe=square(.42*u+.91*v)/(.006+square(u)+square(v));
        sheen=.034+.115*square(lathe)+.03*square(rho/r);
        lighting-=.36*sat(1-outside/(edge*2.8));
        sheen+=.66*sat(1-outside/(edge*1.2));
        if (gold && !s.exploded && s.eye.z<0)
            lighting-=.42*square(sat(1-(rho-s.shaft)/(r*.18)));
        if (gold && s.section) {
            lighting-=.27*square(sat(1-(r-rho)/(r*.24)))*sat(-4*v);
            lighting-=.24*sat(-1.25*v);
        }
        if (plate && s.section) lighting-=.14*sat(1+4*v);
    } else {
        const double k = inner ? -1/hit.hole : 1/r;
        const double nx=(p.x-hit.shift)*k, ny=p.y*k;
        const double sky = nx*s.up.x+ny*s.up.y;
        const double view = sat(nx*s.eye.x+ny*s.eye.y);
        const double end = std::min(p.z-part.low,part.high-p.z);
        const double elevation = sky/std::sqrt(std::max(eps,s.radial2));
        auto band = [elevation](double centre,double width) {
            const double u=(elevation-centre)/width;
            return 1./square(1+u*u);
        };
        lighting=.73+.31*elevation+.17*view-.22*band(-.27,.23);
        sheen=.34*band(.53,.26)+.23*band(.59,.065)+.25*band(-.73,.19)+.10*band(.92,.12);
        sheen+=.14*square(1-view);
        if (rod) sheen+=.32*band(.35,.26)+.24*band(-.6,.2);
        lighting-=.36*sat(1-end/(edge*2.3));
        sheen+=.40*sat(1-end/edge);
        if (inner) {
            const double clearance = std::min(end,std::min(std::abs(p.z-s.plungerBack),std::abs(p.z-s.plungerFront)));
            const double cavity = s.section ? sat(1+p.y/hit.hole) : 0;
            lighting*=.42+.16*cavity-.23*square(sat(1-clearance/(hit.hole*.22)));
            sheen*=.32;
        }
        if (part.metal==Recess) { lighting*=.49; sheen*=.48; }
    }
    if (active) lighting=.19+.93*lighting;
    return metal*lighting+white*sheen;
}

void render(const Scene& s, unsigned char* out, int w, int h, int selected) {
    const Vec start = s.start(w,h);
    const Vec dx = s.right*s.pixel, dy = s.up*(-s.pixel);
    const auto rowBytes = static_cast<std::ptrdiff_t>(w)*4;
    auto channel=[](double v){ return static_cast<unsigned char>(std::clamp(v+.5,0.,255.)); };
    auto rgb=[&](unsigned char* colour, Vec c) {
        colour[0]=channel(c.x); colour[1]=channel(c.y); colour[2]=channel(c.z);
    };
    // Temporarily use the alpha byte for the visible solid + face ID. Flag
    // discontinuities on both sides so only silhouettes and seams cost extra rays.
    constexpr unsigned char edge=128;
    for (int j=0; j<h; ++j) {
        const Vec row = start+dy*j;
        unsigned char* pixel = out+rowBytes*j;
        for (int i=0; i<w; ++i, pixel+=4) {
            const Ray ray(s,row+dx*i);
            unsigned char tag=0;
            if (ray.hit.part) {
                rgb(pixel,shade(ray,selected));
                tag=static_cast<unsigned char>(1+4*(ray.hit.part-s.parts.data())+ray.hit.face);
            } else {
                pixel[0]=pixel[1]=pixel[2]=0;
            }
            pixel[3]=tag;
            if (i && (pixel[-1] & ~edge)!=tag) {
                pixel[-1]|=edge; pixel[3]|=edge;
            }
            if (j && (pixel[3-rowBytes] & ~edge)!=tag) {
                pixel[3-rowBytes]|=edge; pixel[3]|=edge;
            }
        }
    }
    // Rotated four-sample pattern. Average covered samples in straight-alpha RGB.
    const Vec a=dx*.375+dy*.125, b=dy*.375+dx*(-.125);
    const Vec taps[]={a,b,a*(-1),b*(-1)};
    for (int j=0; j<h; ++j) {
        const Vec row = start+dy*j;
        unsigned char* pixel = out+rowBytes*j;
        for (int i=0; i<w; ++i, pixel+=4) {
            if (!(pixel[3] & edge)) {
                pixel[3]=pixel[3] ? 255 : 0;
                continue;
            }
            const Vec here=row+dx*i;
            Vec sum{};
            int hits=0;
            for (const auto delta : taps) {
                const Ray ray(s,here+delta);
                if (ray.hit.part) { sum=sum+shade(ray,selected); ++hits; }
            }
            rgb(pixel,hits ? sum*(1./hits) : Vec{});
            pixel[3]=static_cast<unsigned char>((255*hits+2)/4);
        }
    }
}

bool valid(int width, int height, const double* p, double z, double yaw, double pitch,
           double zoom, int mode) {
    if (!p || width<=0 || height<=0 || mode<0 || mode>3
        || !std::isfinite(z) || !std::isfinite(yaw) || !std::isfinite(pitch)
        || !(zoom>0) || !std::isfinite(zoom)) return false;
    for (int i=0; i<15; ++i) if (!std::isfinite(p[i]) || !(p[i]>0)) return false;
    return true;
}
} // namespace

#ifdef _WIN32
#define PEAR_EXPORT __declspec(dllexport)
#else
#define PEAR_EXPORT
#endif

// RGBA8888, tightly packed rows. p = bore, rod, length, plunger, design stroke,
// wall, plate, port diameter, port offset, shaft clearance, plunger clearance,
// groove width/depth/pitch and overhang. Angles in degrees. Zero faces +Y.
extern "C" PEAR_EXPORT int pear_render_selection(unsigned char* rgba, int width, int height,
                                                const double* p, double z, double yaw, double pitch,
                                                double zoom, int mode, int selected) {
    if (!rgba || selected<Background || selected>Rod ||
        !valid(width,height,p,z,yaw,pitch,zoom,mode)) return 1;
    Scene s(width,height,p,z,yaw,pitch,zoom,mode);
    if (!std::isfinite(s.pixel) || s.pixel<=0) return 1;
    render(s,rgba,width,height,selected);
    return 0;
}

extern "C" PEAR_EXPORT int pear_render(unsigned char* rgba, int width, int height,
                                      const double* p, double z, double yaw, double pitch,
                                      double zoom, int mode) {
    return pear_render_selection(rgba,width,height,p,z,yaw,pitch,zoom,mode,Background);
}

// One centre ray of the displayed pixel, with the same occlusion, section
// plane, pose and through-holes as the image. No image cache or colour test.
extern "C" PEAR_EXPORT int pear_pick(int width, int height, const double* p, double z,
                                    double yaw, double pitch, double zoom, int mode, int x, int y) {
    if (!valid(width,height,p,z,yaw,pitch,zoom,mode)) return -1;
    if (x<0 || x>=width || y<0 || y>=height) return Background;
    const Scene s(width,height,p,z,yaw,pitch,zoom,mode);
    if (!std::isfinite(s.pixel) || s.pixel<=0) return -1;
    const Vec point = s.start(width,height)+s.up*(-s.pixel)*y+s.right*s.pixel*x;
    const Ray ray(s,point);
    return ray.hit.part ? ray.hit.part->component() : Background;
}
