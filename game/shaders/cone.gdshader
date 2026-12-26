shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;
#include "world.gdshaderinc"
uniform float gain=1.0; varying float v; varying vec3 wp; varying vec3 wn;
void vertex(){ v=UV.y; wp=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz; wn=normalize(mat3(MODEL_MATRIX)*NORMAL); }
void fragment(){ vec3 V=normalize(CAMERA_POSITION_WORLD-wp); float f=abs(dot(V,normalize(wn))); float a=pow(f,2.2)*exp(-v*2.0*4.0)*2.2+pow(f,2.0)*(1.0-smoothstep(0.0,0.9,v*2.0))*0.35; ALBEDO=vec3(1.0,0.72,0.40)*a*g_night*gain*(0.10+0.16*g_rain+0.05*g_wet); }
