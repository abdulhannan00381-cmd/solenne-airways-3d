#version 300 es
// Volumetric cumulus raymarcher. Units = metres. Axes: +x nose, +y up, +z right wing.
precision highp float; precision highp sampler3D;
out vec4 o;
uniform sampler3D N;       // r: perlin fbm, g/b/a: rounded inverted worley at 4 / 8 / 16 cells per tile
uniform int MODE;          // 0 top (ortho, periodic)  1 equirect
uniform vec2 full;         // full image size in px
uniform vec2 org;          // tile origin in px (top-left)
uniform float tileH;
uniform vec2 elev;         // equirect: top, bottom elevation (rad)
uniform vec4 J;            // subpixel jitter xy, march jitter seed z, w = spp index
uniform vec3 SUN;
uniform float CAM;         // equirect camera height
uniform float COV;         // coverage bias, metres
const float P=420.0, YMIN=-62.0, YMAX=72.0;
const float PI=3.14159265;

float h12(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
// integer lattice rotation keeps the 420 m period while hiding the grid
vec4 T(vec3 q,float a,float b,vec3 off){float s=sqrt(a*a+b*b);
  return textureLod(N,vec3(a*q.x-b*q.z,s*q.y,b*q.x+a*q.z)+off,0.);}

// implicit cloud: >0 inside, value is roughly metres to the surface
float gD=0.; // relief of the lump detail at the last full evaluation: <0 in creases, >0 on knobs
float shape(vec3 p,float fp,int oct){
  vec3 q=p/(MODE==1?P*1.75:P); // panorama: wider, flatter cloud heads
  float big=0.;
  if(MODE==1){ // break the 420 m repeat for the panorama
    vec4 m=textureLod(N,vec3(p.x,37.,p.z)/2900.,0.);
    big=(m.r-.5)*190.-30.;
    q.xz+=.15*vec2(sin(p.z/271.+1.3)+sin(p.x/433.),sin(p.x/317.+.4)+sin(p.z/389.+2.));
  }
  // slow swirl so that lumps are not all upright balls
  vec4 w0=T(q,2.,1.,vec3(.31,.77,.13));
  vec3 qw=q+vec3(w0.r-.5,0.,T(q,1.,2.,vec3(.6,.21,.4)).r-.5)*.036;
  float m=T(qw,1.,0.,vec3(.12,.40,.55)).r-.5;
  float m2=T(qw,1.,1.,vec3(.7,.15,.2)).r-.5;
  float s=COV+big+150.*m+100.*m2-(MODE==1?.95:.64)*p.y;
  float hi=max(0.,p.y-(MODE==1?8.:22.));s-=hi*hi*.026; // round the tops off below the slab ceiling
  if(s<-42.) return s+16.;
  vec4 a=T(qw,2.,1.,vec3(.05,.3,.9));
  float da=32.*(a.g-.68)+15.*(a.b-.68)+6.*(a.a-.68);s+=da;gD=.028*da;
  if(oct<2||s<-13.) return s;
  vec4 b=T(qw,9.,4.,vec3(.4,.1,.6));
  float f=clamp(1.6-fp*.35,0.,1.);
  // turbulence amount varies: crisp cauliflower in some places, smoother in others
  float cr=smoothstep(.36,.6,w0.r)*.5+.35;
  float db=f*cr*(11.5*(b.g-.68)+7.*(b.b-.68)*clamp(1.6-fp*.6,0.,1.)+3.3*(b.a-.68)*clamp(1.5-fp*1.,0.,1.));db+=f*9.*(b.r-.5);if(MODE==1)db=db*1.55+f*6.*(T(qw,23.,9.,vec3(.8,.3,.5)).g-.68)+f*7.*(T(qw,17.,6.,vec3(.1,.6,.2)).r-.5);s+=db;gD+=.07*db;
  if(oct<3||s<-2.||fp>1.2) return s;
  vec4 c=T(q,60.,23.,vec3(.2,.5,.3));
  float dc=(MODE==1?1.7:1.)*cr*clamp(1.4-fp,0.,1.)*(1.1*(c.g-.68)+.6*(c.b-.68)+2.6*(c.r-.5));s+=dc;gD+=.25*dc;
  return s;
}
float soft(vec3 p){ // edge softness: crisp towers, wispy lower skirts
  float n=T(p/P,1.,1.,vec3(.9,.6,.1)).r;
  return (MODE==1?.6:1.)*mix(.05,.26,smoothstep(.40,.56,n+p.y*.0022));
}
const float SIG=.34;
float dens(float s,float k){return SIG*clamp(s*k,0.,1.);}

float hg(float c,float g){float g2=g*g;return (1.-g2)/(4.*PI*pow(1.+g2-2.*g*c,1.5));}

vec3 bg(vec3 p){ // deep blue far below the clouds
  float n=T(p/P,1.,0.,vec3(.5,.9,.7)).r*.55+T(p/P,2.,1.,vec3(.5,.2,.1)).r*.45;
  return mix(vec3(.006,.026,.082),vec3(.024,.105,.27),smoothstep(.34,.66,n));
}
vec3 sky(vec3 d){
  float e=max(d.y,0.);
  float t=1.-exp(-e*4.2);
  vec3 c=mix(vec3(.60,.86,1.36),vec3(.085,.30,.82),t);
  c=mix(c,vec3(.04,.135,.47),smoothstep(.35,1.,e));
  c=mix(c,vec3(1.12,1.10,1.14),.85*exp(-e*17.));               // bright horizon haze
  float s=max(dot(d,SUN),0.);
  c+=vec3(1.,.72,.42)*(.40*pow(s,5.)+.5*pow(s,18.))*(.35+.65*exp(-e*1.5));    // warm glow, no disc
  return c;
}
void main(){
  vec2 px=org+vec2(gl_FragCoord.x,tileH-gl_FragCoord.y)+J.xy;
  float rnd=fract(h12(px*1.37+J.w*17.)+J.z);
  vec3 ro,rd;float pix;
  if(MODE==0){ // x right = nose, up = port (-z)
    ro=vec3(px.x/full.x*P,YMAX,px.y/full.y*P);rd=vec3(0,-1,0);pix=P/full.x;
  }else{
    float az=(px.x/full.x-.5)*2.*PI, el=mix(elev.x,elev.y,px.y/full.y);
    rd=vec3(cos(el)*cos(az),sin(el),cos(el)*sin(az));ro=vec3(210.,CAM,140.);pix=2.*PI/full.x;
  }
  float t0=0.,t1=(YMAX-YMIN);
  vec3 sk=vec3(0);
  if(MODE==1){
    if(rd.y>-.0025){o=vec4(sky(rd),1);return;}
    t0=max(0.,(YMAX-ro.y)/rd.y);t1=(YMIN-ro.y)/rd.y;
  }
  float mu=dot(rd,SUN);
  vec3 sunC=vec3(1.,.70,.42)*14.5, ambT=vec3(.20,.34,.62)*.70, ambB=vec3(.04,.09,.19)*.7;
  float ph0=.62*hg(mu,.55)+.38*hg(mu,-.18), ph1=.62*hg(mu,.27)+.38*hg(mu,-.09), ph2=1./(4.*PI);
  float T_=1.;vec3 L=vec3(0);
  float t=t0+rnd*(MODE==0?.6:max(.6,t0*pix));
  float hit=0.;float wsum=0.;float te=t;bool was=false;
  for(int i=0;i<340;i++){
    if(t>t1||T_<.012) break;
    vec3 p=ro+rd*t;
    float fp=MODE==0?0.:t*pix;
    float s=shape(p,fp,3);
    float mn=max(.26,fp*.9);
    if(s<=0.){ te=t;was=false;t+=clamp(-s*.42,mn*.6,MODE==0?6.:max(9.,t*.02)); continue; }
    if(!was){ // step landed inside: bisect back to the true surface (no contour rings)
      was=true;float lo=te,hi=t;
      if(hi-lo>mn*.3){for(int b=0;b<6;b++){float m=.5*(lo+hi);if(shape(ro+rd*m,fp,3)>0.)hi=m;else lo=m;}
        t=hi+mn*.5*rnd;p=ro+rd*t;s=max(shape(p,fp,3),.02);}
    }
    float rel=clamp(1.+gD*.45,.72,1.15);
    float k=soft(p);float rn=fract(rnd+float(i)*.61803);
    float d=dens(s,k);
    float dt=mn*(.7+.6*rn)*mix(1.9,1.,k);
    // sun optical depth
    float tau=0.,l=.45+fp*.5,x=0.;
    for(int j=0;j<10;j++){
      vec3 q=p+SUN*(x+l*fract(rn+float(j)*.7549));
      if(q.y>YMAX||tau>22.) break;
      tau+=dens(shape(q,max(fp,x*.06),x<9.?3:(x<26.?2:1)),k)*l;
      x+=l;l*=1.62;
    }
    // sky visibility straight up / tilted away from the sun
    float up=0.;l=1.3+fp;x=0.;
    vec3 ud=normalize(vec3(.25,1.,.3));
    for(int j=0;j<4;j++){up+=dens(shape(p+ud*(x+l*rn),2.,2),k)*l;x+=l;l*=2.1;}
    float powder=1.-.55*exp(-tau*1.6-s*.55);
    vec3 S=sunC*(ph0*exp(-tau)+.80*ph1*exp(-tau*.26)*powder+.42*ph2*exp(-tau*.09));
    float hy=clamp((p.y-YMIN)/(YMAX-YMIN),0.,1.);
    vec3 A=mix(ambB,ambT,.22+.78*exp(-up*.30))*mix(.35,1.1,hy);
    // warm light bounced between neighbouring lit towers
    A+=vec3(.26,.125,.06)*exp(-tau*.06)*hy*hy;
    float a=1.-exp(-d*dt);
    vec3 c=S*mix(1.,rel,.55)+A*rel;
    c=mix(c,vec3(.030,.105,.235),(MODE==0?.72:.80)*(MODE==0?smoothstep(.68,.10,hy):smoothstep(.55,.12,hy))); // blue air between tops and deep cloud
    L+=T_*a*c;hit+=T_*a*t;wsum+=T_*a;
    T_*=1.-a;
    t+=dt;
  }
  if(MODE==0) L+=T_*bg(ro);
  else{
    vec3 hz=sky(normalize(vec3(rd.x,.004,rd.z)));
    float dist=wsum>.001?hit/wsum:t1;
    float far=t1+90./max(-rd.y,.002);
    vec3 g=bg(ro+rd*min(t1,60000.));
    vec3 gap=mix(g,hz*vec3(.55,.75,1.),1.-exp(-far/5200.));
    float f=1.-exp(-pow(dist/3900.,1.25));
    vec3 blueair=mix(vec3(.16,.30,.52),hz,smoothstep(.0,.6,f));
    L=mix(L,blueair*(1.-T_),f)+T_*mix(gap,hz,smoothstep(.55,1.,f));
    L=mix(L,hz,smoothstep(-.035,-.003,rd.y)); // melts into the haze exactly at the horizon
  }
  o=vec4(L,1);
}
