shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap, specular_schlick_ggx, depth_prepass_alpha;
#include "world.gdshaderinc"
uniform sampler2D t_leaf : source_color, filter_linear_mipmap, repeat_disable; varying vec3 wp; varying vec3 wn;
void vertex(){
	vec3 o=MODEL_MATRIX[3].xyz; wp=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz; float w=UV2.y; float g=texture(g_noise,o.xz*0.004+vec2(TIME*0.035,TIME*0.02)*(0.5+g_wind)).r; // gusts roll across the city
	float a=(0.05+0.42*g*g_wind)*w; wp.x+=(sin(TIME*1.3+o.x*0.3)*0.5+g-0.2)*a; wp.z+=cos(TIME*1.1+o.z*0.3)*a*0.5; wp+=sin(TIME*vec3(5.1,6.3,4.7)*(0.7+0.5*g_wind)+wp*2.1)*0.022*(0.4+g_wind)*w;
	VERTEX=(inverse(MODEL_MATRIX)*vec4(wp,1.0)).xyz; wn=normalize(mat3(MODEL_MATRIX)*NORMAL);
}
void fragment(){
	vec4 t=texture(t_leaf,UV); float lod=length(fwidth(UV*1024.0)); ALPHA=clamp((t.a-0.42)*(1.0+lod*0.0)*2.2+0.5,0.0,1.0); ALPHA_SCISSOR_THRESHOLD=0.5; vec3 a=t.rgb*COLOR.rgb*(0.85+0.4*fract(sin(dot(floor(MODEL_MATRIX[3].xz),vec2(3.1,7.7)))*9.7)); vec4 gi=world_gi(wp); float ao=COLOR.a; vec3 N=normalize(wn);
	ALBEDO=a*(1.0-0.2*g_wet); ROUGHNESS=mix(0.62,0.32,g_wet); SPECULAR=0.3; NORMAL=normalize((VIEW_MATRIX*vec4(N,0.0)).xyz); BACKLIGHT=a*vec3(0.75,0.9,0.35)*0.75*ao; AO=ao*mix(0.5,1.0,gi.a); AO_LIGHT_AFFECT=0.35; EMISSION=ambient_extra(a,wp,vec3(0.0,0.2,0.0),gi)*ao; FOG=world_fog(wp,CAMERA_POSITION_WORLD);
}
