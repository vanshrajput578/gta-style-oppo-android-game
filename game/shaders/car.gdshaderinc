// Shared by the painted body, the wheels and the glass of every vehicle.
#include "world.gdshaderinc"
// lamps: x headlights, y brake/tail, z indicator, w siren
instance uniform vec3 paint : source_color, instance_index(0) = vec3(0.6,0.1,0.06); instance uniform vec3 paint2 : source_color, instance_index(1) = vec3(0.9,0.9,0.9); instance uniform vec4 lamps : instance_index(2) = vec4(0.0); instance uniform float dirt : instance_index(3) = 0.2; instance uniform float damage : instance_index(4) = 0.0;
uniform sampler2D t_env : source_color, repeat_enable, filter_linear_mipmap;
varying vec3 wp; varying vec3 lp; varying flat float code;
// dents push panels, lamps and glass towards the middle of the car together, so nothing tears
vec3 dent(vec3 p){ if(damage<=0.0) return p; vec3 q=p*1.7; float k=smoothstep(0.35,0.75,sin(q.x*2.3+q.z*1.9)*0.5+0.5)*smoothstep(0.3,0.8,abs(p.z)*0.5)+0.5*smoothstep(0.55,0.9,sin(q.z*3.1+q.y*4.0+q.x)*0.5+0.5)*smoothstep(0.5,0.75,abs(p.x)); vec3 d=normalize(vec3(p.x*0.8,(p.y-0.45)*0.9,p.z*0.45)+vec3(0.0001)); return p-d*damage*0.12*k; }
// Panorama of our own streets: buildings and road take the live light, open sky takes the live sky colour, windows light up at night
vec3 car_env(vec3 R,vec3 p,float lod,vec4 gi){
	vec2 uv=vec2(atan(R.x,R.z)*0.1591549+0.5+dot(p.xz,vec2(0.0043,0.0037)),acos(clamp(R.y,-1.0,1.0))*0.3183099); vec4 e=textureLod(t_env,uv,lod);
	vec3 sky=(mix(g_fogcol.rgb,g_skycol.rgb,clamp(R.y*1.6,0.0,1.0))*(0.35+0.9*e.r)); float day=max(g_sun.y,0.0); vec3 lit=e.rgb*(g_skycol.rgb*0.55+g_suncol.rgb*0.42*smoothstep(0.0,0.3,day)); lit*=mix(vec3(1.0),0.55+gi.rgb*1.2,0.5);
	vec2 c=uv*vec2(230.0,150.0); vec2 h=fract(floor(c)*vec2(0.3183,0.3679)); float w=step(0.80,fract(17.0*h.x*h.y*(h.x+h.y)*9.7))*step(0.25,fract(c.x))*step(0.35,fract(c.y))*smoothstep(0.02,0.10,R.y)*(1.0-e.a); lit+=vec3(1.0,0.72,0.38)*w*g_night*0.55*clamp(1.0-lod*0.2,0.15,1.0);
	return mix(lit,sky,e.a)+world_lamps(p+R*5.0,vec3(0.0,1.0,0.0))*(0.55+0.5*clamp(-R.y,0.0,1.0));
}
float rain_drops(vec3 l,float up,out vec2 n){ vec4 dn=texture(g_noise,l.xz*1.9+l.y*vec2(0.7,2.3)+vec2(0.0,TIME*0.02*step(up,0.6))); n=dn.rb-0.5; return smoothstep(0.80,0.92,1.0-dn.g)*g_rain; }
