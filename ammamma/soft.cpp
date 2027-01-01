// Soft living pictures: the camera glides, near things move more than far ones, people breathe and sway a little, leaves stir.
// stdin: the picture (rgb24), then a map of the same size: R = nearness, G = figure, B = leaves (ammamma/soft.py makes it).
// Every shift is a smooth field, so nothing is cut out and nothing can tear. Usage: soft FRAMES SHOT EFFECT SEED [CLOSER]
#include<bits/stdc++.h>
using namespace std;
using B=unsigned char;
#ifndef WIDTH
#define WIDTH 1080
#define HEIGHT 1920
#endif
const int W=WIDTH,H=HEIGHT;
B bg[H][W][3],mp[H][W][3],f[H][W][3];
const double TAU=6.283185307;
double wrap(double v,double m){v=fmod(v,m);return v<0?v+m:v;}
double ease(double t){return .5-.5*cos(M_PI*clamp(t,0.,1.));}
void glow(double x,double y,double r,double power,double g=.72,double b=.3){
 if(power<.002)return;
 for(int j=max(0,int(y-2*r));j<=min(H-1,int(y+2*r));j++)
 for(int i=max(0,int(x-2*r));i<=min(W-1,int(x+2*r));i++){
  double a=power*exp(-1.6*((i-x)*(i-x)+(j-y)*(j-y))/(r*r));
  auto p=f[j][i];p[0]+=min(255.-p[0],a*255);p[1]+=min(255.-p[1],a*255*g);p[2]+=min(255.-p[2],a*255*b);}
}
int main(int argc,char**argv){
 if(argc<5)return 1;
 int count=stoi(argv[1]),shot=stoi(argv[2]);string effect=argv[3];double closer=argc>5?atof(argv[5]):0;
 if(fread(bg,1,sizeof bg,stdin)!=sizeof bg||fread(mp,1,sizeof mp,stdin)!=sizeof mp)return 2;
 // the figure: where it stands (feet stay on the ground) and where its middle is
 vector<double> row(H);double all=0,mx=0;
 for(int j=0;j<H;j++)for(int i=0;i<W;i++){double v=mp[j][i][1]/255.;row[j]+=v;all+=v;mx+=v*i;}
 double foot=H,top=0,sum=0;for(int j=0;j<H;j++){double s=sum;sum+=row[j];if(s<.03*all&&sum>=.03*all)top=j;if(s<.97*all&&sum>=.97*all)foot=j;}
 double tall=max(200.,foot-top),fx=all>W*H*.01?mx/all:W*.5;
 mt19937 gen(stoi(argv[4])+shot);auto rnd=[&](){return gen()/4294967296.;};
 double ph=rnd()*TAU,dir=shot%2?1:-1;
 struct P{double x,y,a,d,s,r;};vector<P> ps;
 bool rain=effect=="rain",swarm=effect=="swarm",mist=effect=="mist";
 for(int i=0;i<(rain?420:swarm?60:mist?18:26);i++)ps.push_back({rnd()*(W+320)-160,rnd()*(H+260)-130,rnd()*TAU,.6+rnd()*2.6,.5+rnd(),rnd()});
 for(int n=0;n<count;n++){
  double t=n/30.,u=ease(n/double(max(1,count-1)));
  double in=shot%3==1?1-u:u;                                   // most shots come nearer, every third one draws back
  double pan=dir*(u-.5)*W*.05,rise=(shot%3==2?-1:1)*(u-.5)*H*.008;
  double br=sin(TAU*t/3.8+ph),sw=TAU*t/6.4+ph;
  double cx=W*.5+(fx-W*.5)*.45,cy=H*.46;
  #pragma omp parallel for num_threads(3)
  for(int j=0;j<H;j++)for(int i=0;i<W;i++){
   // one step back to the picture for the map, then the real shift
   double z0=1.055+closer+.055*in,mxx=cx+(i-cx)/z0,myy=cy+(j-cy)/z0;
   const B*m=mp[clamp(int(myy),0,H-1)][clamp(int(mxx),0,W-1)];
   double d=m[0]/255.,g=m[1]/255.,l=m[2]/255.;
   double z=z0+.045*in*(d-.35);
   double x=cx+(i-cx)/z-pan*(d-.35),y=cy+(j-cy)/z-rise*(d-.35);
   double up=clamp((foot-y)/tall,0.,1.);
   if(g>0){x+=g*up*(W*.0052*sin(sw+y*.0016)-(x-fx)*.0035*br);y+=g*up*H*.0021*br;}
   if(l>0){x+=l*(W*.0026*sin(TAU*t/2.9+x*.011+y*.006)+W*.0016*sin(TAU*t/1.7+y*.017));y+=l*H*.0011*sin(TAU*t/2.3+x*.014);}
   x=clamp(x,0.,W-1.001);y=clamp(y,0.,H-1.001);
   int ix=x,iy=y;double a=x-ix,b=y-iy;const B*q=bg[iy][ix],*w=bg[iy+1][ix];
   for(int k=0;k<3;k++)f[j][i][k]=(1-b)*((1-a)*q[k]+a*q[k+3])+b*((1-a)*w[k]+a*w[k+3])+.5;
  }
  for(auto&p:ps){
   if(rain){double x=wrap(p.x+600-90*t/p.d,W+320)-160,y=wrap(p.y+1200*t/p.d,H+260)-130;for(int j=0;j<30/p.d;j+=2)glow(x-j*.08,y+j,2.6/p.d,.13,1.1,1.4);continue;}
   double x=p.x+(16*t+46*sin(t*.5+p.a))/p.d,y=wrap(p.y+130-(34*p.s*t)/p.d,H+260)-130,a=pow(.5+.5*sin(p.a+t*(.7+p.r)),2);
   if(mist){glow(x,y,95/p.d,.035*a,.97,1.1);continue;}
   glow(x,y,26/p.d,(swarm?.16:.1)*a);glow(x,y,4.6/p.d,(swarm?.8:.5)*a,.92,.6);
  }
  if(effect=="glow")glow(W*.5,H*.45,W*.36,.05*(1+.5*sin(TAU*t/5)));
  if(fwrite(f,1,sizeof f,stdout)!=sizeof f)return 3;
 }
}
