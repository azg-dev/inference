#include <algorithm>
#include <array>
#include <cmath>
#include <iostream>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif
struct Sphere { double x,y,r; std::array<double,3> color; };
int main(){
#ifdef _WIN32
    _setmode(_fileno(stdout), _O_BINARY);
#endif
    int camera=0; if (std::cin >> camera) { if (camera < -16 || camera > 16) return 2; }
    std::array<Sphere,3> s={{{75,90,29,{245,88,68}},{160,95,33,{71,224,139}},{238,102,22,{76,116,247}}}};
    for(auto &a:s) a.x-=camera;
    std::cout<<"P6\n320 180\n255\n";
    for(int y=0;y<180;++y)for(int x=0;x<320;++x){
        std::array<double,3> c{10.+.12*y,15.+.14*y,35.+.20*y};
        int block=x/24;
        if (y>=101+(block*17+9)%22 && y<130) c={23.,28.,51.};
        if (y>=130){
            const double seam = y==130 || ((x-160)*(1+(y-130)*.018)+1280)>0 && ((static_cast<int>((x-160)*(1+(y-130)*.018)+1280)%47)<1);
            c={51.+.15*(y-130)-7.*seam,61.+.16*(y-130)-7.*seam,79.+.22*(y-130)-7.*seam};
            for(const auto&a:s){double dx=(x-a.x-5)/(a.r*.75),dy=(y-134)/4.;double shade=.52*std::exp(-dx*dx-dy*dy);for(double &v:c)v*=1.-shade;}
        }
        for(const auto&a:s){
            double pedestal_y = a.y + a.r - 1;
            if(y>=pedestal_y && y<134 && std::abs(x-a.x)<a.r*.28){
                double side=x<a.x?7:0;
                c={64.+side,68.+side,80.+side};
            }
            double dx=(x-a.x)/a.r,dy=(y-a.y)/a.r,q=dx*dx+dy*dy;
            if(q<=1){double z=std::sqrt(1-q);double light=.22+.78*std::max(0.,-.53*dx-.48*dy+.70*z);
                double highlight=.16*std::pow(std::max(0.,-.28*dx-.25*dy+.93*z),25);
                for(int i=0;i<3;++i)c[i]=a.color[i]*light+230*highlight;
            }
        }
        for(double v:c)std::cout.put(static_cast<char>(std::clamp<int>(int(v+.5),0,255)));
    }
}
