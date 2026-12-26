shader_type spatial;
render_mode diffuse_lambert, specular_schlick_ggx;
#include "world.gdshaderinc"
uniform sampler2DArray t_alb : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2DArray t_nrm : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D t_refl : source_color, filter_linear, repeat_disable;
uniform bool ground=false; uniform bool dynamic_ao=false; uniform float fade_to=0.0;
const float TILE[16]=float[16](4.0,3.0,2.0,1.4,3.0,2.0,1.8,8.0,2.0,4.0,2.1,2.0,2.5,3.0,2.0,1.0);
varying vec3 wp; varying vec3 wn; varying flat float layer;
void vertex(){ wp=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz; wn=normalize(mat3(MODEL_MATRIX)*NORMAL); layer=floor(UV2.x+0.5); }
void fragment(){
	vec3 N=normalize(wn); vec3 alb; vec3 nm=vec3(0.0,0.0,1.0); float rough=0.6; float ao=1.0; float metal=0.0; vec3 em=vec3(0.0); float vao=COLOR.a;
	vec4 gi=world_gi(wp); if(!ground&&!dynamic_ao){ gi.a=vao; }
	if(layer>15.5){ alb=COLOR.rgb; if(layer<16.5){ em=alb*mix(0.35,3.2,g_night); rough=0.4; } else { rough=0.07; metal=0.35; alb*=0.35; em=vec3(1.0,0.72,0.42)*g_night*0.25; } }
	else { int li=int(layer); vec2 uv=UV/TILE[li]; vec4 a=texture(t_alb,vec3(uv,layer)); vec4 n=texture(t_nrm,vec3(uv,layer)); nm.xy=(n.xy*2.0-1.0); nm.z=sqrt(max(1.0-dot(nm.xy,nm.xy),0.05)); rough=n.b; ao=n.a; alb=a.rgb*COLOR.rgb; metal=(layer>5.5&&layer<6.5||layer>13.5&&layer<14.5)?0.35*(1.0-smoothstep(0.55,0.75,rough)):0.0;
		if(layer<0.5){ // asphalt: fine grain up close, then wear, repair patches, oil and cracks at larger scales
			vec2 u2=mat2(vec2(0.8,0.6),vec2(-0.6,0.8))*uv*0.77+0.37; float sw=smoothstep(0.42,0.58,texture(g_noise,wp.xz*0.017+0.4).r); vec4 f=texture(t_alb,vec3(u2,0.0)); vec4 fn=texture(t_nrm,vec3(u2,0.0)); alb=mix(a.rgb,f.rgb,sw)*COLOR.rgb; vec2 q=fn.xy*2.0-1.0; q=vec2(0.8*q.x-0.6*q.y,0.6*q.x+0.8*q.y); nm.xy=mix(nm.xy,q,sw)*0.9; rough=mix(rough,fn.b,sw); ao=mix(ao,fn.a,sw); nm.z=sqrt(max(1.0-dot(nm.xy,nm.xy),0.05));
			vec4 b1=texture(g_noise,wp.xz*0.031); vec4 b2=texture(g_noise,wp.xz*0.11+0.21); float patch_=smoothstep(0.60,0.615,b1.g*0.7+b2.r*0.3); alb*=mix(1.0,0.80,patch_); alb*=0.90+0.24*b2.g; alb*=1.0-0.35*smoothstep(0.66,0.80,b2.b*0.6+b1.b*0.4);
			float ck=abs(b2.r-b1.b); alb*=1.0-0.42*(1.0-smoothstep(0.0,0.012,ck))*step(0.52,b1.r)*(1.0-patch_); rough=mix(rough,0.72,0.5)-0.10*patch_; }
		float m=texture(g_noise,wp.xz*0.013+wp.y*0.021).r; alb*=0.80+0.42*m; if(layer>0.5&&layer<1.5){ alb=mix(alb,COLOR.rgb*0.34,smoothstep(0.75,0.45,ao)*0.75); ao=mix(ao,1.0,0.6); } }
	vec3 T=abs(N.y)>0.75?vec3(1.0,0.0,0.0):normalize(cross(vec3(0.0,1.0,0.0),N)); vec3 B=normalize(cross(N,T)); T=cross(B,N); vec3 wN=normalize(T*nm.x+B*nm.y*(abs(N.y)>0.75?1.0:1.0)+N*nm.z);
	vec3 refl=vec3(0.0);
	if(ground){ // rain: darker, smoother, puddles with planar reflections
		float pn=texture(g_noise,wp.xz*0.021).r*0.65+texture(g_noise,wp.xz*0.083+0.3).r*0.35; float open=smoothstep(0.25,0.7,gi.a); float road=layer<0.5?1.0:(layer<1.5||layer>12.5&&layer<13.5?0.72:(layer>3.5&&layer<4.5?0.7:0.25)); float gw=max(g_wet,g_night*0.56); float w=gw*road*(0.55+0.45*open); float pud=smoothstep(0.62-0.07*gw,0.70-0.07*gw,pn+(ao-0.8)*-0.12)*w;
		alb*=1.0-0.42*w; rough=mix(rough,0.32,w*0.75); rough=mix(rough,0.035,pud); vec3 rip=vec3(0.0); if(g_rain>0.02){ vec2 q=wp.xz*2.2; float tt=TIME*1.4; vec2 c=floor(q); float h=texture(g_noise,(c+0.5)/256.0+floor(tt+c.x*0.37+c.y*0.71)*0.013).a; float ph=fract(tt+c.x*0.37+c.y*0.71); vec2 f=fract(q)-0.5-(vec2(h,fract(h*7.0))-0.5)*0.5; float r=length(f); float ring=sin((r-ph*0.45)*45.0)*smoothstep(0.09,0.0,abs(r-ph*0.45))*(1.0-ph)*step(h,g_rain); rip.xz=f/max(r,0.01)*ring*0.35; }
		wN=normalize(mix(wN,vec3(0.0,1.0,0.0),pud*0.96)+rip*(pud+w*0.25)); alb*=1.0-0.45*pud;
		if(g_refl_on>0.5&&w>0.02&&wp.y<0.4&&wp.y>-0.5){ vec2 su=SCREEN_UV; su.y=1.0-su.y; vec3 V=normalize(CAMERA_POSITION_WORLD-wp); float fr=0.03+0.97*pow(1.0-max(dot(V,wN),0.0),5.0); vec2 o=vec2(wN.x*0.035,abs(wN.z)*0.05+wN.x*0.03)*mix(0.55,1.0,pud); float bl=mix(3.0,0.0,pud); refl=(texture(t_refl,su+o).rgb*0.5+texture(t_refl,su+o+vec2(0.0,0.012*bl)).rgb*0.3+texture(t_refl,su+o+vec2(0.0,0.03*bl)).rgb*0.2)*fr*mix(0.35*w,1.0,pud)*(1.0+0.9*g_night); SPECULAR=mix(0.5,0.12,max(pud,w*0.6)); }
	} else if(wN.y>0.5){ rough=mix(rough,0.25,g_wet*0.6); alb*=1.0-0.25*g_wet; }
	if(wp.y<g_sea+0.1){ alb+=alb*caustic(wp.xz,TIME)*g_suncol.rgb*2.0*max(g_sun.y,0.0); }
	if(layer<0.5) alb*=vec3(1.62,1.54,1.48);
	SPECULAR=layer<0.5?mix(0.18,0.5,max(g_wet,g_night*0.56)):0.5; ALBEDO=alb; ROUGHNESS=rough; METALLIC=metal; NORMAL=normalize((VIEW_MATRIX*vec4(wN,0.0)).xyz); AO=ao*mix(0.18,1.0,gi.a); AO_LIGHT_AFFECT=0.12; EMISSION=em+alb*vec3(0.10,0.11,0.13)*g_night+ambient_extra(alb,wp,wN,gi)*ao+refl; FOG=world_fog(wp,CAMERA_POSITION_WORLD);
}
