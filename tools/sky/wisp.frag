#version 300 es
// thin tiling cirrus / haze wisps: rgb = tint, a = opacity
precision highp float; precision highp sampler3D; out vec4 o; uniform sampler3D N; uniform vec2 full,org; uniform float tileH; uniform vec4 J;
vec4 T(vec2 q,float a,float b,vec3 k){return textureLod(N,vec3(a*q.x-b*q.y,0.,b*q.x+a*q.y)+k,0.);}
void main(){vec2 q=(org+vec2(gl_FragCoord.x,tileH-gl_FragCoord.y)+J.xy)/full;
 vec2 w=vec2(T(q,1.,0.,vec3(.1,.2,.3)).r,T(q,0.,1.,vec3(.6,.7,.2)).r)-.5;
 vec2 p=q+w*.13; w=vec2(T(p,2.,1.,vec3(.3,.5,.3)).r,T(p,1.,2.,vec3(.8,.4,.2)).r)-.5; p+=w*.07;
 w=vec2(T(p,5.,2.,vec3(.3,.1,.3)).r,T(p,2.,5.,vec3(.2,.4,.2)).r)-.5; p+=w*.028;
 float m=T(p,1.,0.,vec3(.4,.35,.8)).r, d=T(p,1.,1.,vec3(.2,.9,.1)).r;
 float s=T(p,3.,1.,vec3(.5,.6,.7)).r, f=T(p,11.,4.,vec3(.5,.2,.7)).r, g=T(p,31.,12.,vec3(.1,.6,.2)).r;
 float v=smoothstep(.47,.86,m*.5+d*.25+s*.32+(f-.5)*.30+(g-.5)*.13-.02);
 float hi=smoothstep(.35,.7,s);
 o=vec4(mix(vec3(.86,.89,.97),vec3(1.,.93,.85),hi),v*.85);}
