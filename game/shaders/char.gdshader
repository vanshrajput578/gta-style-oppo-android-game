shader_type spatial;
#include "char.gdshaderinc"
uniform sampler2DArray t_detail : filter_linear_mipmap, repeat_enable; // rg normal, b albedo, a roughness; layers: skin denim canvas jersey wool leather poplin rubber
varying flat vec3 mat; // skin, eye, cloth
varying float drip;
void vertex(){ wp=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz; float id=COLOR.r; mat=vec3(step(id,0.1),step(0.15,id)*step(id,0.25),step(0.3,id)*step(id,0.5)); drip=VERTEX.y; }
void fragment(){
	vec3 a=texture(t_atlas,UV).rgb; vec4 n=texture(t_nrm,UV); vec4 d=texture(t_detail,vec3(UV2,floor(COLOR.a*8.0+0.5))); float skin=mat.x; float eye=mat.y; float cloth=mat.z; float solid=1.0-eye;
	// fabric colour: the atlas holds the cloth relative to its own mean, so any tint keeps its fading, seams and dirt
	vec3 tint=mix(c_bot,c_top,smoothstep(0.3,0.7,COLOR.g)); vec3 dyed=a*2.2*tint; float over=max(dyed.r,max(dyed.g,dyed.b)); dyed=mix(dyed,vec3(over),0.5*smoothstep(1.1,2.1,a.g*2.2)); a=mix(a,dyed,COLOR.b); a*=1.0+(d.b-0.5)*2.0*mix(1.0,0.55,skin)*solid;
	float wet=max(g_wet*0.6,g_rain)*smoothstep(-0.05,0.05,g_rain-0.02); float soak=wet*clamp(0.55+0.55*n.a,0.0,1.0); a*=mix(vec3(1.0),vec3(0.52,0.53,0.56),soak*(1.0-skin)*solid)*(1.0-0.07*soak*skin);
	NORMAL_MAP=vec3(clamp((n.rg*2.0-1.0)+(d.rg*2.0-1.0)*mix(0.55,0.30,skin)*solid*(1.0-0.5*wet),-1.0,1.0)*0.5+0.5,1.0); NORMAL_MAP_DEPTH=1.0;
	vec3 gn=normalize((INV_VIEW_MATRIX*vec4(NORMAL,0.0)).xyz); vec4 gi=world_gi(wp); gi.a=max(gi.a,0.35); float ao=n.a; float fr=pow(1.0-clamp(dot(NORMAL,VIEW),0.0,1.0),4.0);
	float r=n.b+(d.a-0.5)*2.0*solid; r=mix(r,mix(r*0.62,0.26,0.55),wet*mix(0.85,1.0,skin)*solid); ALBEDO=a; ROUGHNESS=clamp(r,0.05,1.0); SPECULAR=mix(mix(0.32,0.42,skin),0.55,eye);
	vec3 aoc=mix(vec3(ao),pow(vec3(ao),vec3(0.55,0.85,0.95)),skin); // light bleeds red into skin creases
	AO=ao*mix(0.62,1.0,gi.a); AO_LIGHT_AFFECT=0.0;
	EMISSION=(a*(vec3(0.20,0.21,0.26)*(0.65+0.35*gn.y)+vec3(0.55,0.42,0.28)*fr*0.6)*g_night+ambient_extra(a,wp,gn,gi)+a*g_skycol.rgb*fr*0.22*gi.a)*aoc+vec3(0.35,0.6,1.0)*hurt*(0.3+0.7*fr); FOG=world_fog(wp,CAMERA_POSITION_WORLD);
	LIGHT_VERTEX=VERTEX;
}
float D_ggx(float nh,float a){ float a2=a*a; float f=(nh*a2-nh)*nh+1.0; return a2/(PI_*f*f+1e-5); }
void light(){
	float nl=dot(NORMAL,LIGHT); float cl=clamp(nl,0.0,1.0); float skin=mat.x; vec3 lc=LIGHT_COLOR/PI_; vec3 at=vec3(ATTENUATION);
	// skin: wrapped falloff that reddens towards the shadow side, a soft red edge on cast shadows, thin parts glow
	vec3 w=vec3(0.20,0.11,0.07); vec3 sd=clamp((nl+w)/((1.0+w)*(1.0+w)),0.0,1.0); vec3 sa=mix(at,sqrt(at)*vec3(1.0,0.72,0.62)+at*vec3(0.0,0.28,0.38),0.25);
	vec3 dif=mix(vec3(clamp((nl+0.06)/1.12,0.0,1.0))*at,sd*sa,skin); float th=pow(clamp(dot(VIEW,-normalize(LIGHT+NORMAL*0.35)),0.0,1.0),3.0)*skin; dif+=vec3(0.30,0.07,0.03)*th*at;
	DIFFUSE_LIGHT+=dif*lc;
	vec3 h=normalize(LIGHT+VIEW); float nh=clamp(dot(NORMAL,h),0.0,1.0); float lh=clamp(dot(LIGHT,h),0.0,1.0); float nv=clamp(dot(NORMAL,VIEW),0.0,1.0); float al=ROUGHNESS*ROUGHNESS; float D=mix(D_ggx(nh,al),D_ggx(nh,al)*0.72+D_ggx(nh,al*0.42)*0.28,skin); float k=al*0.5; float V=0.25/((cl*(1.0-k)+k)*(nv*(1.0-k)+k)+1e-4); float F=0.035+0.965*pow(1.0-lh,5.0);
	float sheen=mat.z*0.10*pow(1.0-nv,3.0)*(0.4+0.6*cl); SPECULAR_LIGHT+=(min(D*V*F,24.0)*cl+0.0)*LIGHT_COLOR*at+sheen*ALBEDO*lc*at;
}
