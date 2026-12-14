#include <algorithm>
#include <array>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <thread>
#include <vector>

struct Vec {
    double x, y, z;
    Vec operator+(Vec other) const { return {x+other.x,y+other.y,z+other.z}; }
    Vec operator-(Vec other) const { return {x-other.x,y-other.y,z-other.z}; }
    Vec operator*(double scalar) const { return {x*scalar,y*scalar,z*scalar}; }
};
double dot(Vec a, Vec b) { return a.x*b.x+a.y*b.y+a.z*b.z; }
double clip(double value) { return std::clamp(value,0.0,1.0); }
double smooth(double low,double high,double value) {
    const double w=clip((value-low)/(high-low));
    return w*w*(3-2*w);
}
double gaussian(double value) { return std::exp(-.5*value*value); }

struct Camera {
    double x,y,scale;
    Vec target,right,down,forward;
    Vec project(Vec point) const {
        const Vec off=point-target;
        return {x+dot(off,right)*scale,y+dot(off,down)*scale,dot(off,forward)};
    }
};
struct Ray {
    Vec a,b;
    Vec screenA,screenB;
};
struct Cell {
    float density=0;
    float warmth=0;
};

const Vec low{10,12,49}, high{190,147,186};
const int nx=46, ny=35, nz=36;
const double step=4;
const std::size_t count=nx*ny*nz;
int index(int x,int y,int z) { return (z*ny+y)*nx+x; }

double distanceSquared(Vec p,Vec a,Vec b) {
    const Vec axis=b-a;
    const Vec displacement=p-a-axis*clip(dot(p-a,axis)/dot(axis,axis));
    return dot(displacement,displacement);
}

// Time-dependent chamber density. A rising wet-side plume spreads into the
// broad, denser lower layer. The waves advect the texture without moving geometry.
double chamberMist(Vec p,double elapsed) {
    const double onset=smooth(0,.84,elapsed);
    const double boundary=smooth(low.x,low.x+12,p.x)*(1-smooth(high.x-12,high.x,p.x))
        *smooth(low.y,low.y+10,p.y)*(1-smooth(high.y-10,high.y,p.y))
        *smooth(low.z,low.z+10,p.z)*(1-smooth(high.z-14,high.z,p.z));
    const double front=152-59*std::max(0.0,elapsed-.20);
    const double reach=smooth(-18,28,p.x-front);
    const double waves=.78+.15*std::sin(p.x*.056+p.y*.062+p.z*.24+elapsed*3.1)
        +.12*std::sin(p.x*.109-p.y*.074+p.z*.13+elapsed*4.5);
    const double puddle=.019*reach*gaussian((p.y-85)/52)
        *std::exp(-std::max(0.0,p.z-59)/31)*(1-smooth(124,169,p.z))*waves;
    const double side=.010*gaussian((p.x-142-3.8*std::sin(p.z*.071-elapsed*2.0))/19)
        *gaussian((p.y-94)/30)*gaussian((p.z-133)/33)
        *smooth(0,.7,elapsed)*(.69+.31*std::sin(p.z*.11-elapsed*3.1));
    const double lift=.0049*reach*gaussian((p.y-83)/38)
        *gaussian((p.z-(88+18*smooth(.6,2.8,elapsed)))/20)
        *smooth(.34,1.55,elapsed)*waves;
    return std::max(0.0,(puddle+side+lift)*onset*boundary);
}

Cell lookup(const std::vector<Cell>& grid,Vec world) {
    const Vec lookup=(world-low)*(1/step);
    if(lookup.x<0||lookup.y<0||lookup.z<0||lookup.x>=nx-1||lookup.y>=ny-1||lookup.z>=nz-1) return {};
    int a=int(lookup.x), b=int(lookup.y), c=int(lookup.z);
    double x=lookup.x-a,y=lookup.y-b,z=lookup.z-c;
    Cell result;
    for(int dz=0;dz<=1;dz++) for(int dy=0;dy<=1;dy++) for(int dx=0;dx<=1;dx++) {
        const auto &cell=grid[index(a+dx,b+dy,c+dz)];
        const double weight=(dx?x:1-x)*(dy?y:1-y)*(dz?z:1-z);
        result.density+=weight*cell.density;
        result.warmth+=weight*cell.warmth;
    }
    return result;
}

bool intersect(Vec rayOrigin,Vec rayDirection,double& start,double& end) {
    const std::array<double,3> origin{rayOrigin.x,rayOrigin.y,rayOrigin.z};
    const std::array<double,3> dir{rayDirection.x,rayDirection.y,rayDirection.z};
    const std::array<double,3> minimum{low.x,low.y,low.z}, maximum{high.x,high.y,high.z};
    start=-1000;
    end=1000;
    for(std::size_t i=0;i<3;i++) {
        const double a=(minimum[i]-origin[i])/dir[i], b=(maximum[i]-origin[i])/dir[i];
        start=std::max(start,std::min(a,b));
        end=std::min(end,std::max(a,b));
    }
    return end>start;
}

int main(int argc,char** argv) {
    if(argc<3) return 2;
    std::ifstream config(argv[1]);
    std::filesystem::path output(argv[2]);
    std::filesystem::create_directories(output);
    Camera cam;
    double yaw,pitch;
    config>>cam.x>>cam.y>>cam.scale>>yaw>>pitch>>cam.target.x>>cam.target.y>>cam.target.z;
    yaw*=std::acos(-1.0)/180; pitch*=std::acos(-1.0)/180;
    cam.right={std::cos(yaw),std::sin(yaw),0};
    cam.down={std::sin(yaw)*std::sin(pitch),-std::cos(yaw)*std::sin(pitch),-std::cos(pitch)};
    cam.forward={std::sin(yaw)*std::cos(pitch),-std::cos(yaw)*std::cos(pitch),std::sin(pitch)};
    std::array<Ray,6> rays;
    for(auto &ray:rays) {
        config>>ray.a.x>>ray.a.y>>ray.a.z>>ray.b.x>>ray.b.y>>ray.b.z;
        ray.screenA=cam.project(ray.a);
        ray.screenB=cam.project(ray.b);
    }
    if(!config) return 3;
    int xMin=1920,yMin=1080,xMax=0,yMax=0;
    for(double x:{low.x,high.x}) for(double y:{low.y,high.y}) for(double z:{low.z,high.z}) {
        const Vec p=cam.project({x,y,z});
        xMin=std::min(xMin,int(std::floor(p.x))-3); yMin=std::min(yMin,int(std::floor(p.y))-3);
        xMax=std::max(xMax,int(std::ceil(p.x))+3); yMax=std::max(yMax,int(std::ceil(p.y))+3);
    }
    const int w=xMax-xMin,h=yMax-yMin;
    const int rw=(w+1)/2,rh=(h+1)/2;
    std::ofstream metadata(output/"crop.json");
    metadata<<"{\"x\":"<<xMin<<",\"y\":"<<yMin<<",\"width\":"<<w<<",\"height\":"<<h
        <<",\"pixelsWide\":"<<rw<<",\"pixelsHigh\":"<<rh<<"}";
    std::vector<float> illumination(count);
    std::vector<Cell> grid(count);
    for(int z=0;z<nz;z++) for(int y=0;y<ny;y++) for(int x=0;x<nx;x++) {
        const Vec p=low+Vec{double(x),double(y),double(z)}*step;
        double proximity=100000;
        for(const auto& ray:rays) proximity=std::min(proximity,distanceSquared(p,ray.a,ray.b));
        illumination[index(x,y,z)]=std::exp(-proximity/48);
    }

    const int first=argc>3?std::stoi(argv[3]):460;
    const int last=argc>4?std::stoi(argv[4]):575;
    std::vector<unsigned char> rgba(rw*rh*4);
    const auto byte=[](double value){return static_cast<unsigned char>(std::lround(clip(value)*255));};
    for(int frame=first;frame<=last;frame++) {
        const double t=frame/24.0-19.18;
        if(t<=0) continue;
        for(int z=0;z<nz;z++) for(int y=0;y<ny;y++) for(int x=0;x<nx;x++) {
            const Vec p=low+Vec{double(x),double(y),double(z)}*step;
            const int idx=index(x,y,z);
            const float density=chamberMist(p,t);
            grid[idx]={density,density*illumination[idx]};
        }
        auto rows=[&](int rowStart,int rowEnd){
            for(int row=rowStart;row<rowEnd;row++) for(int col=0;col<rw;col++) {
                const double x=xMin+(col+.5)*w/rw,y=yMin+(row+.5)*h/rh;
                const Vec origin=cam.target+cam.right*((x-cam.x)/cam.scale)+cam.down*((y-cam.y)/cam.scale);
                double start,end,normal=0,warm=0;
                if(intersect(origin,cam.forward,start,end)) for(double d=start+2;d<end;d+=4) {
                    const Cell voxel=lookup(grid,origin+cam.forward*d);
                    normal+=voxel.density*4;
                    warm+=voxel.warmth*4;
                }
                double core=0;
                for(const auto& ray:rays) {
                    const double vx=ray.screenB.x-ray.screenA.x, vy=ray.screenB.y-ray.screenA.y;
                    const double a=clip(((x-ray.screenA.x)*vx+(y-ray.screenA.y)*vy)/(vx*vx+vy*vy));
                    const double dx=x-ray.screenA.x-a*vx,dy=y-ray.screenA.y-a*vy;
                    const double ds=dx*dx+dy*dy;
                    if(ds>110) continue;
                    const double local=lookup(grid,ray.a+(ray.b-ray.a)*a).density;
                    core=std::max(core,smooth(.001,.0076,local)*std::exp(-ds/9.5));
                }
                const double fog=1-std::exp(-normal*.92);
                const double bloom=.72*(1-std::exp(-warm*5.1));
                const double thread=.84*core;
                const Vec mistColor{142,165,183}, halo{220,107,124}, rayColor{182,35,67};
                const Vec blended=mistColor*(fog*(1-bloom)*(1-thread))+halo*(bloom*(1-thread))+rayColor*thread;
                const double a=1-(1-fog)*(1-bloom)*(1-thread);
                const int i=(row*rw+col)*4;
                rgba[i]=a>.0001?byte(blended.x/(255*a)):0;
                rgba[i+1]=a>.0001?byte(blended.y/(255*a)):0;
                rgba[i+2]=a>.0001?byte(blended.z/(255*a)):0;
                rgba[i+3]=byte(a);
            }
        };
        std::vector<std::thread> threads;
        constexpr int workers=6;
        for(int i=0;i<workers;i++) threads.emplace_back(rows,rh*i/workers,rh*(i+1)/workers);
        for(auto &thread:threads) thread.join();
        std::ofstream destination(output/("volume-"+std::to_string(frame)+".rgba"),std::ios::binary);
        destination.write(reinterpret_cast<const char*>(rgba.data()),rgba.size());
        if(!destination) return 4;
    }
}
