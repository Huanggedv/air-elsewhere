#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <vector>

struct Point { float x, y, z; };

int main() {
    unsigned width, height, count;
    if (std::fread(&width, 4, 1, stdin) != 1 ||
        std::fread(&height, 4, 1, stdin) != 1 ||
        std::fread(&count, 4, 1, stdin) != 1) return 1;
    std::vector<float> depth(width * height, -1e6);
    for (unsigned i = 0; i < count; i++) {
        Point a, b, c;
        if (std::fread(&a, sizeof(Point), 1, stdin) != 1 ||
            std::fread(&b, sizeof(Point), 1, stdin) != 1 ||
            std::fread(&c, sizeof(Point), 1, stdin) != 1) return 2;
        const float dx1=b.x-a.x, dx2=c.x-a.x, dy1=b.y-a.y, dy2=c.y-a.y;
        const float area=dx1*dy2-dx2*dy1;
        if (std::abs(area)<.0001) continue;
        const int x0=std::max(0,int(std::floor(std::min({a.x,b.x,c.x}))));
        const int x1=std::min(int(width-1),int(std::ceil(std::max({a.x,b.x,c.x}))));
        const int y0=std::max(0,int(std::floor(std::min({a.y,b.y,c.y}))));
        const int y1=std::min(int(height-1),int(std::ceil(std::max({a.y,b.y,c.y}))));
        const float du=dy2/area,dv=-dy1/area;
        for (int y=y0; y<=y1; y++){
            const float py=y+.5f-a.y, px=x0+.5f-a.x;
            float u=(px*dy2-py*dx2)/area, v=(dx1*py-dy1*px)/area;
            for(int x=x0; x<=x1; x++,u+=du,v+=dv){
                if(u<-.00001f||v<-.00001f||u+v>1.00001f) continue;
                const float z=a.z+(b.z-a.z)*u+(c.z-a.z)*v;
                float& val=depth[y*width+x];
                val=std::max(z,val);
            }
        }
    }
    return std::fwrite(depth.data(),sizeof(float),depth.size(),stdout)==depth.size()?0:3;
}
