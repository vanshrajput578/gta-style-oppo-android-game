shader_type spatial;
render_mode cull_disabled;
#include "world.gdshaderinc"
uniform sampler2D t_sign : source_color, filter_linear_mipmap_anisotropic, repeat_disable; varying vec3 wp; varying vec3 wn; varying flat vec2 ls;
void vertex(){ wp=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz; wn=normalize(mat3(MODEL_MATRIX)*NORMAL); ls=UV2; }
void fragment(){ vec3 a=texture(t_sign,UV).rgb; float on=step(fract(ls.y*0.377),0.8); float fl=1.0; if(fract(ls.y*0.713)<0.07) fl=0.55+0.45*step(0.35,fract(sin(floor(TIME*11.0)+ls.y)*43.7)); vec4 gi=world_gi(wp); ALBEDO=a*0.85; ROUGHNESS=0.42; EMISSION=a*a*g_night*on*fl*2.6+ambient_extra(a,wp,wn,gi); AO=mix(0.4,1.0,gi.a); FOG=world_fog(wp,CAMERA_POSITION_WORLD); }
