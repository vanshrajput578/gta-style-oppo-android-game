shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, cull_disabled;
#include "world.gdshaderinc"
void vertex(){ VERTEX.y+=0.03; }
void fragment(){ vec2 u=vec2(UV.x*2.0-1.0,UV.y); float z=u.y*17.0; float w=0.55+z*0.17; float x=u.x*4.5; float a=exp(-pow((x-0.55)/w,2.0)*1.4)+exp(-pow((x+0.55)/w,2.0)*1.4); a*=smoothstep(0.0,1.6,z)*exp(-z*0.16)*(1.0-smoothstep(13.0,17.0,z)); ALBEDO=vec3(1.0,0.88,0.66)*min(a,0.9)*0.15*(0.45+0.55*g_night)*(1.0+0.25*g_wet); }
