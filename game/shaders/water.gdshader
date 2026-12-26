shader_type spatial;
render_mode blend_mix, depth_draw_always, cull_back, specular_schlick_ggx;
#include "world.gdshaderinc"
uniform sampler2D t_height : filter_linear, repeat_disable; uniform sampler2D t_refl : source_color, filter_linear, repeat_disable; uniform float calm=0.0; uniform float fixed_depth=0.0;
varying vec3 wp;
void vertex(){ vec3 p=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz; float k=(1.0-calm)*(0.6+0.9*g_wind); float w=sin(p.x*0.11+TIME*1.1)*0.10+sin(p.z*0.16-TIME*1.3+p.x*0.05)*0.09+sin((p.x+p.z)*0.33+TIME*2.1)*0.035; p.y+=w*k; wp=p; VERTEX=(inverse(MODEL_MATRIX)*vec4(p,1.0)).xyz; }
void fragment(){
	vec2 hu=(wp.xz-vec2(-1104.0,-1004.0))/vec2(2208.0,1768.0); float bed=texture(t_height,hu).r; float inside=step(0.0,hu.x)*step(hu.x,1.0)*step(0.0,hu.y)*step(hu.y,1.0); float dep=mix(9.0,wp.y-bed,inside); if(fixed_depth>0.0) dep=fixed_depth; dep=max(dep,0.0);
	float t=TIME; vec2 u=wp.xz; float amp=mix(1.0,0.25,calm)*(0.5+0.8*g_wind); vec2 e=vec2(0.35,0.0); 
	#define H(q) (texture(g_noise,(q)*0.021+vec2(t*0.010,t*0.006)).r*1.6+texture(g_noise,(q)*0.063-vec2(t*0.017,-t*0.011)).r*0.7+texture(g_noise,(q)*0.21+vec2(-t*0.03,t*0.041)).r*0.22)
	float h0=H(u); vec3 V=CAMERA_POSITION_WORLD-wp; float dist=length(V); V/=dist; float fl=1.0/(1.0+dist*0.012); vec3 N=normalize(vec3((h0-H(u+e.xy))*2.6*amp*fl,1.0,(h0-H(u+e.yx))*2.6*amp*fl));
	float fr=0.02+0.98*pow(1.0-clamp(dot(V,N),0.0,1.0),5.0); vec3 deep=mix(vec3(0.010,0.070,0.085),vec3(0.03,0.16,0.15),calm*0.6)*(0.25+g_skycol.rgb*1.3); vec3 shallow=vec3(0.10,0.36,0.33)*(0.12+g_skycol.rgb*0.9+g_suncol.rgb*0.25*max(g_sun.y,0.0)); vec3 body=mix(shallow,deep,1.0-exp(-dep*0.55));
	vec3 R=reflect(-V,N); vec3 sky=mix(g_fogcol.rgb,g_skycol.rgb,clamp(R.y*1.6,0.0,1.0)); if(g_refl_on>0.5){ vec2 su=SCREEN_UV; su.y=1.0-su.y; sky=texture(t_refl,clamp(su+vec2(N.x,N.z)*0.10,0.002,0.998)).rgb; }
	float foam=0.0; if(fixed_depth<=0.0){ float sh=inside*(1.0-smoothstep(0.0,1.35,dep)); float wv=sin(dep*5.5-t*1.4+texture(g_noise,u*0.03).r*6.0)*0.5+0.5; foam=sh*smoothstep(0.35,0.75,texture(g_noise,u*0.12+t*0.01).g*0.55+wv*0.5+sh*0.35)+smoothstep(1.62,1.95,h0)*0.35*g_wind; }
	vec3 c=mix(body,sky,fr); float sp=pow(max(dot(reflect(-g_sun,N),V),0.0),420.0)*6.0+pow(max(dot(reflect(-g_sun,N),V),0.0),60.0)*0.35; c+=g_suncol.rgb*sp*step(0.0,g_sun.y); c=mix(c,vec3(0.85,0.90,0.90)*(g_skycol.rgb*0.8+g_suncol.rgb*0.45*max(g_sun.y,0.0)+0.02),foam); c+=world_lamps(vec3(wp.x,2.0,wp.z),N)*0.25*fr;
	ALBEDO=vec3(0.0); SPECULAR=0.0; ROUGHNESS=1.0; EMISSION=c; ALPHA=clamp(max(1.0-exp(-dep*0.95),fr)+foam,0.0,1.0)*smoothstep(0.0,0.06,dep+0.01); FOG=world_fog(wp,CAMERA_POSITION_WORLD);
}
