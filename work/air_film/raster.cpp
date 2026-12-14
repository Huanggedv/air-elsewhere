#include <algorithm>
#include <array>
#include <cmath>
#include <cstdlib>
#include <cstdio>
#include <iostream>
#include <vector>

struct Vec { float x,y,z; };
Vec operator-(Vec a,Vec b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
Vec cross(Vec a,Vec b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
float dot(Vec a,Vec b){return a.x*b.x+a.y*b.y+a.z*b.z;}
struct Face { std::array<unsigned,3> i; std::array<unsigned char,3> rgb; };
struct Object { Vec color; std::vector<Vec> points; std::vector<Face> faces; };
template<class T> void read(FILE* f,T& value){if(std::fread(&value,sizeof(T),1,f)!=1) std::exit(2);}

int main(int argc,char** argv){
    if(argc<2) return 1;
    FILE* input=std::fopen(argv[1],"rb");
    if(!input) return 2;
    unsigned objects, duration;
    read(input,objects); read(input,duration);
    std::vector<Object> model(objects);
    for(auto& obj:model){
        unsigned nv,nf,category; read(input,nv);read(input,nf);read(input,category);read(input,obj.color);
        obj.points.resize(nv);obj.faces.resize(nf);
        for(auto& v:obj.points) read(input,v);
        for(auto& face:obj.faces){
            read(input,face.i);
            const auto a=obj.points[face.i[0]], b=obj.points[face.i[1]], c=obj.points[face.i[2]];
            const Vec n=cross(b-a,c-a);
            const float inv=1/std::max(1e-8f,std::sqrt(dot(n,n)));
            const float key=std::max(0.f, dot(n, {-.53f,-.55f,.65f})*inv);
            const float fill=std::max(0.f, dot(n, {.68f,.58f,.44f})*inv);
            const float lit=.28f+.69f*key+.39f*fill;
            for(int ch=0;ch<3;ch++){
                const float c=ch==0?obj.color.x:(ch==1?obj.color.y:obj.color.z);
                face.rgb[ch]=static_cast<unsigned char>(255*std::pow(std::clamp(c*lit,.003f,1.f),1/2.2f));
            }
        }
    }
    constexpr int w=1280,h=720;
    std::vector<unsigned char> background(w*h*3),buffer(w*h*3);
    std::vector<float> depth(w*h);
    for(int y=0;y<h;y++) for(int x=0;x<w;x++){
        const double r=std::hypot((x-845)/530.,(y-320)/380.);
        const float l=std::max(0.,1-r*.65);
        int k=3*(y*w+x);
        background[k]=13+13*l; background[k+1]=21+18*l; background[k+2]=30+21*l;
    }
    for(unsigned frame=1;frame<=duration;frame++){
        std::array<float,14> m; read(input,m);
        std::vector<Vec> locations(model.size());
        for(auto& p:locations) read(input,p);
        if(argc==3 && frame!=static_cast<unsigned>(std::atoi(argv[2]))) continue;
        buffer=background;
        std::fill(depth.begin(),depth.end(),-1000.f);
        const float s=w/m[12],cx=w*(.5f-m[13]),cy=.5f*h;
        for(unsigned i=0;i<model.size();i++){
            const auto& obj=model[i]; const Vec shift=locations[i];
            std::vector<Vec> proj; proj.reserve(obj.points.size());
            for(const auto& p:obj.points){
                const float x=p.x+shift.x, y=p.y+shift.y, z=p.z+shift.z;
                proj.push_back({ cx+s*(m[0]*x+m[1]*y+m[2]*z+m[3]),
                                 cy-s*(m[4]*x+m[5]*y+m[6]*z+m[7]),
                                 m[8]*x+m[9]*y+m[10]*z+m[11]});
            }
            for(const auto& face:obj.faces){
                const auto a=proj[face.i[0]], b=proj[face.i[1]], c=proj[face.i[2]];
                const Vec ab=b-a, ac=c-a;
                const float area=ab.x*ac.y-ab.y*ac.x;
                if(std::abs(area)<.0001f) continue;
                const int l=std::max(0,int(std::floor(std::min({a.x,b.x,c.x}))));
                const int r=std::min(w-1,int(std::ceil(std::max({a.x,b.x,c.x}))));
                const int t=std::max(0,int(std::floor(std::min({a.y,b.y,c.y}))));
                const int d=std::min(h-1,int(std::ceil(std::max({a.y,b.y,c.y}))));
                const float dx=1/area;
                for(int y=t;y<=d;y++){
                    const float dy=y+.5f-a.y;
                    float u=((l+.5f-a.x)*ac.y-dy*ac.x)*dx;
                    float v=(ab.x*dy-ab.y*(l+.5f-a.x))*dx;
                    for(int x=l;x<=r;x++,u+=ac.y*dx,v-=ab.y*dx){
                        if(u<-.00001f||v<-.00001f||u+v>1.00001f) continue;
                        const float z=a.z+ab.z*u+ac.z*v;
                        const int k=y*w+x;
                        if(z<=depth[k]) continue;
                        depth[k]=z;
                        auto color=face.rgb;
                        buffer[3*k]=color[0];buffer[3*k+1]=color[1];buffer[3*k+2]=color[2];
                    }
                }
            }
        }
        if(std::fwrite(buffer.data(),1,buffer.size(),stdout)!=buffer.size()) return 3;
    }
    std::fclose(input);
}
