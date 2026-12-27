#version 300 es
// one slice of the tiling 3D noise volume
precision highp float; out vec4 o; uniform float Z; uniform float R;
uvec3 pcg(uvec3 v){v=v*1664525u+1013904223u;v.x+=v.y*v.z;v.y+=v.z*v.x;v.z+=v.x*v.y;v^=v>>16u;v.x+=v.y*v.z;v.y+=v.z*v.x;v.z+=v.x*v.y;return v;}
vec3 H(vec3 c,float n,uint s){c=mod(c,n);return vec3(pcg(uvec3(c)+uvec3(s*71u,s*13u,s*37u)))/4294967295.;}
float wor(vec3 p,float n,uint s){p*=n;vec3 i=floor(p),f=p-i;float d=9.;
 for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)for(int z=-1;z<=1;z++){vec3 g=vec3(x,y,z);vec3 r=g+H(i+g,n,s)-f;d=min(d,dot(r,r));}
 return clamp(1.-d,0.,1.);}
float gr(vec3 i,vec3 g,vec3 f,float n,uint s){return dot(normalize(H(i+g,n,s)*2.-1.),f-g);}
float per(vec3 p,float n,uint s){p*=n;vec3 i=floor(p),f=p-i,u=f*f*f*(f*(f*6.-15.)+10.);
 vec2 e=vec2(0,1);
 return mix(mix(mix(gr(i,e.xxx,f,n,s),gr(i,e.yxx,f,n,s),u.x),mix(gr(i,e.xyx,f,n,s),gr(i,e.yyx,f,n,s),u.x),u.y),
            mix(mix(gr(i,e.xxy,f,n,s),gr(i,e.yxy,f,n,s),u.x),mix(gr(i,e.xyy,f,n,s),gr(i,e.yyy,f,n,s),u.x),u.y),u.z);}
void main(){vec3 p=vec3(gl_FragCoord.xy/R,Z);
 float f=per(p,4.,1u)+.5*per(p,8.,2u)+.25*per(p,16.,3u)+.12*per(p,32.,4u);
 o=vec4(f*.62+.5,wor(p,4.,5u),wor(p,8.,6u),wor(p,16.,7u));}
