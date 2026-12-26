shader_type spatial;
render_mode diffuse_lambert, specular_schlick_ggx;
#include "world.gdshaderinc"
uniform sampler2DArray t_alb : source_color, repeat_enable, filter_linear_mipmap_anisotropic; uniform sampler2DArray t_nrm : repeat_enable, filter_linear_mipmap_anisotropic;
varying vec3 wp; varying vec3 wn;
void vertex(){ wp=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz; wn=normalize(NORMAL); }
void fragment(){
	vec3 N=normalize(wn); vec4 w=COLOR; float m=texture(g_noise,wp.xz*0.017).r; float m2=texture(g_noise,wp.xz*0.11).r; w+=vec4(0.0,0.0,0.0,1.0)*smoothstep(0.62,0.8,m)*0.5; w*=0.6+0.8*vec4(m2,1.0-m2,m2,0.5); w=pow(w,vec4(2.2)); w/=dot(w,vec4(1.0));
	vec2 u=wp.xz; vec2 ur=N.y<0.8?vec2(dot(wp.xz,normalize(vec2(-N.z,N.x)+0.001)),wp.y*1.15):wp.xz; vec3 a=vec3(0.0); vec4 n=vec4(0.0);
	if(w.r>0.04){ a+=texture(t_alb,vec3(u/2.4,8.0)).rgb*w.r; n+=texture(t_nrm,vec3(u/2.4,8.0))*w.r; } if(w.g>0.04){ a+=texture(t_alb,vec3(u/8.0,7.0)).rgb*w.g; n+=texture(t_nrm,vec3(u/8.0,7.0))*w.g; } if(w.b>0.04){ a+=texture(t_alb,vec3(ur/5.0,9.0)).rgb*w.b; n+=texture(t_nrm,vec3(ur/5.0,9.0))*w.b; } if(w.a>0.04){ a+=texture(t_alb,vec3(u/2.6,10.0)).rgb*w.a; n+=texture(t_nrm,vec3(u/2.6,10.0))*w.a; }
	a*=0.72+0.55*m; float rough=n.b; float damp=smoothstep(g_sea+1.5,g_sea+0.2,wp.y+0.5*m2); a*=1.0-0.45*damp; rough=mix(rough,0.35,max(damp,g_wet*0.35)); a*=1.0-0.25*g_wet; vec2 nm=n.xy*2.0-1.0; vec3 wN=normalize(N+vec3(nm.x,0.0,-nm.y)*0.9);
	vec4 gi=world_gi(wp); if(wp.y<g_sea){ a+=a*caustic(wp.xz,TIME)*g_suncol.rgb*2.4*max(g_sun.y,0.0); }
	ALBEDO=a; ROUGHNESS=rough; SPECULAR=0.35; NORMAL=normalize((VIEW_MATRIX*vec4(wN,0.0)).xyz); AO=n.a*gi.a; AO_LIGHT_AFFECT=0.1; EMISSION=ambient_extra(a,wp,wN,vec4(0.30,0.32,0.22,gi.a))*n.a; FOG=world_fog(wp,CAMERA_POSITION_WORLD);
}
