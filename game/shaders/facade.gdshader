shader_type spatial;
render_mode diffuse_lambert, specular_schlick_ggx;
#include "world.gdshaderinc"
uniform sampler2DArray t_alb : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2DArray t_nrm : repeat_enable, filter_linear_mipmap_anisotropic;
varying vec3 wp; varying vec3 wn; varying flat vec2 ls;
void vertex(){ wp=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz; wn=normalize(mat3(MODEL_MATRIX)*NORMAL); ls=floor(UV2+0.5); }
float h21(vec2 p){ p=fract(p*vec2(0.1031,0.1137)); p+=dot(p,p.yx+33.33); return fract((p.x+p.y)*p.x*97.0); }
void fragment(){
	vec2 uv=vec2(UV.x,-UV.y); vec4 a=texture(t_alb,vec3(uv,ls.x)); vec4 n=texture(t_nrm,vec3(uv,ls.x)); vec3 N=normalize(wn); vec3 T=normalize(cross(vec3(0.0,1.0,0.0),N)); vec3 B=vec3(0.0,1.0,0.0);
	float glass=1.0-smoothstep(0.12,0.38,a.a); float wall=smoothstep(0.62,0.9,a.a); vec3 alb=a.rgb*mix(vec3(1.0),COLOR.rgb,wall);
	vec2 nm=n.xy*2.0-1.0; vec3 wN=normalize(T*nm.x+B*nm.y+N*sqrt(max(1.0-dot(nm,nm),0.04)));
	// weathering: rain streaks under ledges, damp and moss near the ground
	float st=texture(g_noise,vec2(dot(wp.xz,T.xz)*0.11,wp.y*0.018)).b; float mo=texture(g_noise,vec2(dot(wp.xz,T.xz),wp.y)*0.06).r; alb*=mix(1.0,0.72+0.5*st,wall*0.8); float damp=(1.0-smoothstep(0.0,2.2+2.5*mo,wp.y))*wall; alb=mix(alb,alb*vec3(0.50,0.52,0.44),damp*0.6);
	vec4 gi=world_gi(wp); gi.a=min(COLOR.a,mix(gi.a,1.0,0.35)); vec2 cell=floor(UV+vec2(0.0,0.001)); float r=h21(cell+ls.y*1.37); vec3 em=vec3(0.0); float rough=n.b; float spec=0.5; vec3 V=normalize(wp-CAMERA_POSITION_WORLD);
	bool shop=ls.x>7.5&&ls.x<10.5||ls.x>12.5&&ls.x<13.5; 
	if(glass>0.01){ // interior mapping: a small lit room behind each pane
		vec3 d=vec3(dot(V,T),V.y,-dot(V,N)); vec3 p=vec3(fract(UV.x),fract(UV.y),0.0); vec3 id=1.0/max(abs(d),vec3(0.001)); vec3 tm=vec3((d.x>0.0?1.0-p.x:p.x)*id.x,(d.y>0.0?1.0-p.y:p.y)*id.y,1.1*id.z); float t=min(tm.x,min(tm.y,tm.z)); vec3 q=p+d*t; vec3 room=mix(vec3(0.62,0.50,0.36),vec3(0.42,0.52,0.56),fract(r*17.0)); if(t==tm.y){ room*=d.y>0.0?1.25:0.5; } else if(t==tm.z){ room*=0.85; float fu=step(q.y,0.32+0.3*fract(r*31.0))*step(0.2+0.3*fract(r*7.0),q.x); room=mix(room,vec3(0.16,0.10,0.07),fu); } else { room*=0.7; }
		room*=1.0-0.55*q.z*0.6; float curtain=smoothstep(0.10,0.22,a.r); float lit=step(r,ls.x==2.0||ls.x==3.0?0.40:0.52)*smoothstep(0.15+0.5*fract(r*53.0),0.35+0.5*fract(r*53.0),g_night); vec3 lc=mix(vec3(1.0,0.72,0.42),vec3(0.82,0.92,1.0),step(0.78,fract(r*91.0))); float day=0.05*(1.0-g_night); em=glass*(mix(room,vec3(0.75,0.58,0.40),curtain*0.8)*lc*(lit*1.25+day)); rough=mix(rough,0.06,glass); spec=mix(0.5,0.9,glass); wN=normalize(mix(wN,N,glass)); alb=mix(alb,vec3(0.02,0.025,0.03),glass*0.85); }
	if(shop&&ls.x!=9.0){ // each shop sells something else: books, cloth, bottles, cartons or sweets
		float mx=max(a.r,max(a.g,a.b)); float mn=min(a.r,min(a.g,a.b)); float item=smoothstep(0.18,0.40,(mx-mn)/max(mx,0.02))*(1.0-wall)*(1.0-glass); float k=floor(fract(r*37.0)*5.0); vec2 u=vec2(fract(UV.x)*3.6,fract(UV.y)*3.2); vec3 g=a.rgb;
		if(k==1.0){ vec2 c=vec2(floor(u.x/0.55),floor(u.y/0.105)); float h=h21(c+r*9.0); float f=fract(u.y/0.105)-0.5; g=(0.45+0.45*cos(6.283*(h+vec3(0.0,0.33,0.67))))*vec3(1.0,0.85,0.8)*(1.0-2.6*f*f)*(0.85+0.15*sin(u.x*90.0*h)); }
		else if(k==2.0){ float w=0.085; float h=h21(vec2(floor(u.x/w),floor(u.y/0.44))+r*5.0); float f=fract(u.x/w)-0.5; float body=1.0-smoothstep(0.30,0.46,abs(f)); g=mix(mix(vec3(0.42,0.18,0.04),vec3(0.06,0.30,0.14),step(0.5,h)),vec3(0.75,0.70,0.60),step(0.8,h)); g=mix(vec3(0.03),g*(1.2-1.8*abs(f))+vec3(0.5)*smoothstep(0.06,0.0,abs(f+0.18)),body); g=mix(g,vec3(0.85,0.80,0.68)*body,step(0.35,fract(u.y/0.44))*step(fract(u.y/0.44),0.55)); }
		else if(k==3.0){ vec2 q=u/vec2(0.34,0.22); float h=h21(floor(q)+r*3.0); vec2 f=abs(fract(q)-0.5); g=mix(vec3(0.50,0.34,0.19),vec3(0.70,0.66,0.60),step(0.6,h))*(0.8+0.35*h); g=mix(g,vec3(0.62,0.12,0.08)*(0.6+h),step(f.x,0.22)*step(f.y,0.16)); g*=1.0-0.7*step(0.46,max(f.x,f.y)); }
		else if(k==4.0){ vec2 q=u/vec2(0.13,0.12); float h=h21(floor(q)+r*7.0); vec2 f=fract(q)-0.5; float b=1.0-smoothstep(0.30,0.46,length(f)); g=mix(vec3(0.10,0.06,0.04),mix(vec3(0.95,0.58,0.12),mix(vec3(0.92,0.86,0.72),vec3(0.55,0.70,0.25),step(0.7,h)),step(0.4,h))*(1.15-1.4*length(f-vec2(-0.1,0.1))),b); }
		a.rgb=mix(a.rgb,g,item); float sh=fract(fract(UV.y)*5.6+0.1); a.rgb*=(0.34+0.40*smoothstep(0.75,0.05,fract(UV.y)))*(0.55+0.45*smoothstep(1.0,0.55,sh)); alb=mix(a.rgb,alb,wall); }
	if(shop){ float o=step(r,0.88); vec3 sc=mix(vec3(dot(a.rgb,vec3(0.33))),a.rgb,0.62); em+=sc*sc*(1.0-wall)*(1.0-glass)*g_night*o*(ls.x==9.0?0.03:1.7)*vec3(1.0,0.80,0.55); alb=mix(sc*0.7,alb,wall); if(ls.x==13.0) em+=glass*vec3(1.0,0.8,0.55)*g_night*0.6; }
	if(glass>0.01){ // panes mirror the sky above and the dim street below, each hung at a slightly different angle
		vec3 gn=normalize(wN+T*(fract(r*13.0)-0.5)*0.07+B*(fract(r*29.0)-0.5)*0.07); vec3 R=reflect(V,gn); float fr=0.10+0.90*pow(1.0-clamp(dot(-V,gn),0.0,1.0),5.0); float cl=texture(g_noise,R.xz/(abs(R.y)+0.35)*0.10+wp.xz*0.0015).r; float sky=smoothstep(-0.02,0.30,R.y+(cl-0.5)*0.12); vec3 en=mix(gi.rgb*g_skycol.rgb*0.35,g_skycol.rgb*(0.80+0.55*cl)+g_fogcol.rgb*0.15,sky); float sun=pow(max(dot(R,g_sun),0.0),350.0); em+=glass*(en*fr*0.85+g_suncol.rgb*sun*5.0); }
	rough=mix(rough,rough*0.7,g_wet*0.6); alb*=1.0-0.18*g_wet*wall;
	ALBEDO=alb; ROUGHNESS=rough; SPECULAR=spec; METALLIC=glass*(ls.x==2.0||ls.x==13.0?0.55:0.2); NORMAL=normalize((VIEW_MATRIX*vec4(wN,0.0)).xyz); AO=n.a*mix(0.22,1.0,gi.a); AO_LIGHT_AFFECT=0.15; EMISSION=em+ambient_extra(alb,wp,wN,gi)*n.a; FOG=world_fog(wp,CAMERA_POSITION_WORLD);
}
