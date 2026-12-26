shader_type spatial;
render_mode blend_premul_alpha, depth_draw_never, cull_back, specular_schlick_ggx;
#include "car.gdshaderinc"
// windows (1, tint in COLOR.g), clear lamp covers (19) and red lamp covers (20) over the modelled interior
void vertex(){ lp=VERTEX; code=floor(UV2.x+0.5); VERTEX=dent(VERTEX); wp=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz; }
void fragment(){
	vec3 N=normalize((INV_VIEW_MATRIX*vec4(NORMAL,0.0)).xyz); vec3 V=normalize(CAMERA_POSITION_WORLD-wp); float dist=length(CAMERA_POSITION_WORLD-wp); vec4 gi=world_gi(wp); gi.a=max(gi.a,0.3); float nv=clamp(dot(N,V),0.0,1.0); float al=0.10; vec3 a=vec3(0.0); vec3 em=vec3(0.0); float r=0.03;
	if(code<1.5){ al=COLOR.g; a=vec3(0.006,0.010,0.009); em=vec3(0.9,0.6,0.35)*lamps.x*0.008; }
	else if(code==20.0){ al=0.62; a=vec3(0.30,0.006,0.005); em=vec3(1.0,0.03,0.015)*(lamps.y*0.55+lamps.x*0.16); }
	else em=vec3(1.0,0.92,0.78)*lamps.x*0.10;
	float mud=texture(g_noise,vec2(lp.z*0.45,lp.y*0.9)+lp.x*0.1).r; float d=dirt*0.16*smoothstep(0.3,0.8,mud); 
	if(damage>0.45&&code<1.5){ vec4 q=texture(g_noise,lp.zy*1.1+lp.x*0.7); float ck=smoothstep(0.018,0.0,abs(q.r-0.5))+smoothstep(0.012,0.0,abs(q.b-0.5)); d+=ck*0.55*smoothstep(0.45,0.8,damage); }
	if(g_rain>0.02){ vec2 n; float dr=rain_drops(lp,N.y,n); N=normalize(N+vec3(n.x,0.0,n.y)*dr*1.2); em+=g_skycol.rgb*dr*0.05; }
	vec3 R=reflect(-V,N); float fr=0.05+0.95*pow(1.0-nv,5.0); vec3 e=car_env(R,wp,0.3+clamp(log2(dist*0.16),0.0,3.0),gi)*mix(0.6,1.0,gi.a);
	al=clamp(al+fr*0.75+d,0.0,1.0); NORMAL=normalize((VIEW_MATRIX*vec4(N,0.0)).xyz); ALBEDO=a+vec3(0.16,0.15,0.13)*d; ALPHA=al; ROUGHNESS=r; SPECULAR=0.5; METALLIC=0.0; RADIANCE=vec4(0.0,0.0,0.0,1.0); EMISSION=em+e*fr*1.15; FOG=world_fog(wp,CAMERA_POSITION_WORLD);
}
