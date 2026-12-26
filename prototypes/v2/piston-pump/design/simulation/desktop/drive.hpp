// Drive illustrations in the assembly.cpp frame, in mm. Design/GUI_REVIEW.md
// A/B and motion.cpp supply the lead and eccentric kinematics. Support spacing,
// bearings, motor, coupling, fasteners and finishes are display assumptions.
// These are external envelopes with cosmetic surface details, not CAD solids.
struct Drive {
    enum Form { Block, AlongZ, AlongY };
    enum Finish { Frame, Bright, Slide, Bronze, Motor, Thread, Coupler, Wheel, Pin, Socket };
    // Parallel lines exactly on a boundary belong to the whole slab.
    static Range slab(double p, double inv, double lo, double hi) {
        if (!inv) return lo<=p && p<=hi ? Range{-inf,inf} : Range{};
        const double a=(lo-p)*inv, b=(hi-p)*inv;
        return {std::min(a,b),std::max(a,b)};
    }
    struct Bounds {
        Vec lo{inf,inf,inf}, hi{-inf,-inf,-inf};
        void extend(Vec a, Vec b) {
            lo = {std::min(lo.x,a.x),std::min(lo.y,a.y),std::min(lo.z,a.z)};
            hi = {std::max(hi.x,b.x),std::max(hi.y,b.y),std::max(hi.z,b.z)};
        }
        bool crosses(Vec p, Vec inv, double t) const {
            const auto x=slab(p.x,inv.x,lo.x,hi.x), z=slab(p.z,inv.z,lo.z,hi.z);
            const double low=std::max(x.lo,z.lo), high=std::min(x.hi,z.hi);
            if (high<low || high<=t) return false;
            const auto y=slab(p.y,inv.y,lo.y,hi.y);
            return std::min(high,y.hi)>=std::max(low,y.lo) && y.hi>t;
        }
    };
    struct Piece {
        Vec centre, half;
        Form form;
        Finish finish;
    };
    // Cull spatial groups before testing individual pieces. Indices double
    // as stable contour tags, independent of piston position and camera pose.
    struct Group { Bounds box; int first, end; };
    std::array<Piece,87> parts{};
    std::array<Group,12> groups{};
    Bounds box;
    int count=0, groupCount=0;
    double phase=0, sn=0, cs=1;
    int fixed=0;
    Piece guideSweep{}, rodSweep{};

    void group() { groups[groupCount++] = {Bounds{},count,count}; }
    void add(Vec c, Vec h, Form form, Finish finish) {
        parts[count++]={c,h,form,finish};
        const Vec low=c+h*(-1.), high=c+h;
        auto& g=groups[groupCount-1];
        g.box.extend(low,high);
        g.end=count;
        box.extend(low,high);
    }
    void block(double x, double z, double hx, double hy, double hz, Finish f) {
        add({x,0,z},{hx,hy,hz},Block,f);
    }
    void shaft(double x, double z1, double z2, double r, Finish f) {
        add({x,0,(z1+z2)*.5},{r,r,(z2-z1)*.5},AlongZ,f);
    }
    void disc(double x, double z, double y1, double y2, double r, Finish f) {
        add({x,(y1+y2)*.5,z},{r,(y2-y1)*.5,r},AlongY,f);
    }

    void build(int kind, double rodMid, double designStroke, double stroke,
               double radiusRod, double angleRad, double displacement) {
        count=groupCount=fixed=0;
        box=Bounds{};
        if (kind!=1 && kind!=2) return;
        phase=angleRad;
        sn=std::sin(phase);
        cs=std::cos(phase);
        const bool screw=kind==1;
        const double travel=.5*designStroke, rim=std::max(27.,travel+15.);
        // Limit the illustrative extension diameter for large user rods.
        // The actual input rod and its adapter retain the specified radius.
        const double link=std::min(radiusRod,4.);
        const double screwX=18.;
        const double top=screw ? screwX+18 : std::max(rim+5.,radiusRod+12.);
        const double bottom=screw ? -std::max(23.,radiusRod+12.) : -top;
        const double right=rodMid-travel-12;
        const double mid=right-(screw ? travel+37 : rim+14);
        const double left=2*mid-right;
        const double slide=mid+displacement;
        const double rodEnd=rodMid+displacement;
        // Swept bounds cover the carriage, pin, bushings and rod joint.
        guideSweep={{(top+bottom)*.5,0,mid},{(top-bottom)*.5+6.4,11,travel+17},Block,Slide};
        rodSweep={{0,0,(rodMid+mid)*.5},{radiusRod+3,radiusRod+3,(rodMid-mid)*.5+travel},AlongZ,Bright};

        // Fixed end standards, output bush and two steel linear guides.
        for (double z : {left,right}) {
            group();
            block((top+bottom)*.5,z,(top-bottom)*.5+7,9,3.5,Frame);
            for (double x : {top,bottom}) {
                shaft(x,z-4.4,z+4.4,6,Bright);
                disc(x,z,9,10.1,2.4,Socket);
            }
            if (screw) shaft(screwX,z-5,z+5,8,Bright);
            if (z==right) shaft(0,z-5,z+5,link+2.5,Bronze);
        }
        for (double x : {top,bottom}) {
            group();
            shaft(x,left-5,right+5,4,Bright);
        }

        if (screw) {
            // Offset screw leaves an unobstructed coaxial rod extension.
            // Direct drive, 12 mm per revolution. Stock length is not travel.
            group();
            shaft(screwX,left-67,left-63,18,Bright);
            shaft(screwX,left-63,left-31,19,Motor);
            shaft(screwX,left-31,left-26,20,Frame);
            shaft(screwX,left-26,left-24,13,Bright);
            group();
            shaft(screwX,left-24,left-5,4.5,Bright);
            shaft(screwX,left-22,left-7,10,Coupler);
            for (double x : {screwX-15,screwX+15})
                shaft(x,left-26,left-3.5,2,Frame);
            group();
            shaft(screwX,left+5,right-5,6,Thread);
            shaft(screwX,right+5,right+7,5,Frame);
        } else {
            // Motor behind the wheel. Its shaft terminates on the rear face
            // to leave the pin free to approach the axis at small strokes.
            group();
            disc(0,mid,-64,-60,17,Bright);
            disc(0,mid,-60,-29,19,Motor);
            disc(0,mid,-29,-24,20,Frame);
            disc(0,mid,-20,-18,9,Bright);
            // Rear cross-member and returns connect the motor to the frame.
            group();
            add({0,-22,mid},{8,2,right-mid+3.5},Block,Frame);
            for (double z : {left,right}) {
                add({0,-14.5,z},{8,5.5,3.5},Block,Frame);
                for (double x : {-4.,4.}) disc(x,z,-25,-24,2,Socket);
            }
            group();
            disc(0,mid,-18,-9,rim,Bright);
            disc(0,mid,-9,-7,rim-1.6,Wheel);
        }
        fixed=count;
        // Moving output extension and split collar. The joint never enters
        // the fixed output bush, including at the limits of design travel.
        group();
        shaft(0,slide+(screw ? 12 : 10),rodEnd-5,link,Bright);
        shaft(0,rodEnd-5,rodEnd,radiusRod+2.3,Frame);
        disc(0,rodEnd-2.5,radiusRod+1.8,radiusRod+2.8,1.55,Socket);

        if (screw) {
            group();
            block((top+bottom)*.5,slide,(top-bottom)*.5+6,10,12,Slide);
            shaft(screwX,slide-16,slide+15,9,Bronze);
            shaft(screwX,slide-15,slide-12,11.5,Bronze);
            shaft(0,slide+12,slide+16,link+3,Bright);
            for (double x : {top,bottom,screwX,0.})
                for (double dz : {-7.,7.}) disc(x,slide+dz,10,11,2,Socket);
        } else {
            // Scotch yoke, open transverse slot. Pin centre measured from
            // BDC is (r sin theta, -r cos theta) in the XZ plane, r = S/2.
            // The slider receives its axial coordinate from the run itself.
            group();
            const double pinX=.5*stroke*sn, pinZ=mid-.5*stroke*cs;
            disc(pinX,pinZ,-7,6,5,Pin);
            disc(pinX,pinZ,6,7.2,3.45,Bright);
            disc(pinX,pinZ,7.2,8.2,2.2,Socket);
            for (double dz : {-7.5,7.5})
                block(0,slide+dz,top-6,4.8,2.5,Slide);
            shaft(0,slide+10,slide+15,link+2,Bright);
        }

        for (double x : {top,bottom}) {
            group();
            if (!screw) {
                block(x,slide,6,7,10,Slide);
                for (double dz : {-6.,6.}) disc(x,slide+dz,7,8,2,Socket);
            }
            const double width=screw ? 12 : 10;
            for (double sign : {-1.,1.}) {
                const double z=slide+sign*(width+2.5);
                shaft(x,z-2.5,z+2.5,6,Bronze);
                shaft(x,z-1.5,z+1.5,6.4,Bronze);
            }
        }
    }

    void include(Range& range, Vec axis) const {
        if (!count) return;
        // Fit once over design travel. Camera and scale stay fixed as the
        // moving pieces follow the commanded stroke within the envelope.
        auto project=[&](const Piece& part) {
            const Vec c=part.centre, h=part.half;
            const double d=c.x*axis.x+c.y*axis.y+c.z*axis.z;
            double r;
            if (part.form==Block)
                r=h.x*std::abs(axis.x)+h.y*std::abs(axis.y)+h.z*std::abs(axis.z);
            else if (part.form==AlongZ)
                r=h.z*std::abs(axis.z)+h.x*std::sqrt(square(axis.x)+square(axis.y));
            else
                r=h.y*std::abs(axis.y)+h.x*std::sqrt(square(axis.x)+square(axis.z));
            range.include(d-r,d+r);
        };
        for (int i=0; i<fixed; ++i) project(parts[i]);
        project(guideSweep);
        project(rodSweep);
    }

    // Slab and circular intersections in coordinates local to each piece.
    static double intersect(const Piece& piece, Vec p, Vec eye, Vec inv, double t) {
        const Vec h=piece.half;
        if (piece.form==Block) {
            const auto x=slab(p.x,inv.x,-h.x,h.x), z=slab(p.z,inv.z,-h.z,h.z);
            const auto y=slab(p.y,inv.y,-h.y,h.y);
            const double near=std::min({x.hi,y.hi,z.hi});
            return near>=std::max({x.lo,y.lo,z.lo}) ? near : -inf;
        }
        const bool alongZ=piece.form==AlongZ;
        const Range axis=alongZ ? slab(p.z,inv.z,-h.z,h.z) : slab(p.y,inv.y,-h.y,h.y);
        if (axis.hi<=t) return -inf;
        const double b=alongZ ? p.y : p.z, db=alongZ ? eye.y : eye.z;
        const double a=square(eye.x)+square(db);
        if (a<eps*eps)
            return square(p.x)+square(b)<=square(h.x) ? axis.hi : -inf;
        const double d=a*square(h.x)-square(p.x*db-b*eye.x);
        if (d<0) return -inf;
        const double centre=-p.x*eye.x-b*db, delta=std::sqrt(d);
        const double near=std::min(axis.hi,(centre+delta)/a);
        return near>=std::max(axis.lo,(centre-delta)/a) ? near : -inf;
    }

    Vec shade(const Piece& piece, Vec p, Vec eye, double pixel) const {
        const Vec h=piece.half;
        constexpr Vec white{255,248,239}, alloy{185,210,224}, brass{240,166,69};
        constexpr Vec orange{255,129,30}, navy{48,78,105}, teal{27,150,153};
        const Finish f=piece.finish;
        Vec metal=f==Slide ? teal : f==Frame || f==Coupler ? navy :
                  f==Bronze ? brass : f==Pin ? orange : f==Motor ? Vec{48,66,85} :
                  f==Wheel ? Vec{35,95,120} : alloy;
        double edge, light, shine;
        const double bevel=std::max(.28,pixel*.88);
        if (piece.form==Block) {
            const double x=h.x-std::abs(p.x), y=h.y-std::abs(p.y), z=h.z-std::abs(p.z);
            if (x<=y && x<=z) {
                edge=std::min(y,z);
                light=p.x>0 ? 1.14 : .56;
            } else if (y<=z) {
                edge=std::min(x,z);
                light=.94+.17*p.x/h.x-.07*p.z/h.z;
            } else {
                edge=std::min(x,y);
                light=.71+.14*p.x/h.x-.08*p.y/h.y;
            }
            shine=.045;
        } else {
            const bool alongZ=piece.form==AlongZ;
            const double x=p.x, y=alongZ ? p.y : p.z, z=alongZ ? p.z : p.y;
            const double radius=h.x, half=alongZ ? h.z : h.y;
            const double rho=std::sqrt(square(x)+square(y));
            const double end=half-std::abs(z);
            if (end<radius-rho) {
                edge=radius-rho;
                const double lathe=square(.48*x+.88*y)/(.05+square(rho));
                light=.78+.22*x/radius-.095*y/radius;
                shine=.04+.14*square(lathe);
                if (f==Socket && rho<.56*radius) { metal={19,36,47}; shine=0; }
                if (f==Wheel) {
                    // Machined rim, rotating radial adjustment track and
                    // opposite witness remain visible behind the open slot.
                    const double u=x*sn-y*cs, v=x*cs+y*sn;
                    // A copper index segment on the outer ring remains
                    // visible at dead centre even behind the linkage.
                    if (edge<3.8 && u>0 && std::abs(v)<3.6) {
                        metal=orange;
                        light=1;
                    } else if (edge<1.3) metal=alloy;
                    else if (edge<2.1) light*=.48;
                    else if (std::abs(v)<2.8 && u>0 && edge>4) {
                        metal=std::abs(v)<1.55 ? Vec{19,44,60} : alloy;
                        shine*=.35;
                    } else if (std::abs(edge-6)<2 &&
                               std::abs(std::abs(v)-.8660254*(radius-6))<2) {
                        // Four recessed heads rotate with the disc.
                        const double r2=square(std::abs(u)-.5*(radius-6))+
                                        square(std::abs(v)-.8660254*(radius-6));
                        if (r2<3.6) metal=r2<1.25 ? Vec{19,36,47} : alloy;
                    } else if (std::abs(v)<1.05 && u<0) {
                        metal=orange;
                        light=1;
                    }
                }
            } else {
                edge=end;
                const double ex=eye.x, ey=alongZ ? eye.y : eye.z;
                const double sky=(x*ey-y*ex)/(radius*std::sqrt(std::max(eps,square(ex)+square(ey))));
                const double view=sat((x*ex+y*ey)/radius);
                auto band=[sky](double c, double w){ return 1./square(1.+square((sky-c)/w)); };
                light=.72+.31*sky+.17*view-.21*band(-.27,.23);
                shine=.42*band(.53,.26)+.25*band(.59,.065)+.29*band(-.73,.19)+.14*square(1-view);
                if (f==Thread) {
                    // TR12×12–2P. Six starts at 2 mm pitch, positive rotation
                    // advances each crest by 12 mm/rev. Cosmetic thread relief
                    // on the nominal OD, filtered near the pixel pitch.
                    const double turns=z/2.+6*(std::atan2(y,x)-phase)/(2*std::numbers::pi);
                    const double flank=turns-std::floor(turns);
                    const double mix=sat(1.4-pixel);
                    light*=.72+mix*(.29-.63*sat((std::abs(flank-.5)-.18)*8));
                    shine=shine*.56+.43*mix*sat(1-std::abs(flank-.7)*8);
                } else if (f==Motor) {
                    const double a=std::atan2(y,x)*14/std::numbers::pi;
                    const double groove=std::abs(a-std::floor(a)-.5);
                    if (end<1.2) metal=navy;
                    else if (end>3 && groove<.12) light*=.44;
                    else if (end>3 && groove<.18) light*=1.35;
                    shine*=.38;
                } else if (f==Coupler) {
                    const double mark=x*cs+y*sn;
                    if (mark>.91*radius) metal=brass;
                    else if (end<3.6) metal=alloy;
                    else if (std::abs(z)<1.65) metal=orange;
                }
            }
        }
        light-=.34*sat(1-edge/(2.6*bevel));
        shine+=.52*sat(1-edge/bevel);
        const Vec rgb=metal*light+white*shine;
        return {std::clamp(rgb.x,0.,255.),std::clamp(rgb.y,0.,255.),std::clamp(rgb.z,0.,255.)};
    }

    bool trace(Vec origin, Vec eye, double pixel, double& t, Vec& colour, int& tag) const {
        if (!count) return false;
        auto reciprocal=[](double a){ return std::abs(a)<eps ? 0. : 1./a; };
        const Vec inv{reciprocal(eye.x),reciprocal(eye.y),reciprocal(eye.z)};
        if (!box.crosses(origin,inv,t)) return false;
        int index=-1;
        for (int j=0; j<groupCount; ++j) {
            const auto& g=groups[j];
            if (!g.box.crosses(origin,inv,t)) continue;
            for (int i=g.first; i<g.end; ++i) {
                const auto& piece=parts[i];
                const double d=intersect(piece,origin+piece.centre*(-1.),eye,inv,t);
                if (d>t) { t=d; index=i; }
            }
        }
        if (index<0) return false;
        const auto& hit=parts[index];
        colour=shade(hit,origin+eye*t+hit.centre*(-1.),eye,pixel);
        tag=40+index;
        return true;
    }
};
