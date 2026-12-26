shader_type spatial;
render_mode cull_disabled, alpha_to_coverage;
#include "char.gdshaderinc"
// Hair cards. TANGENT runs root to tip, COLOR: g shade per card, b occlusion towards the root. COLOR.r=0.5 marks eyelashes.
varying vec3 tdir; varying float mask;
void vertex(){ wp=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz; tdir=(MODELVIEW_MATRIX*vec4(TANGENT,0.0)).xyz; }
void fragment(){
	vec4 t=texture(t_atlas,UV); vec4 nn=texture(t_nrm,UV); vec4 gi=world_gi(wp); gi.a=max(gi.a,0.35); float hair=step(0.75,COLOR.r);
	vec2 px=fwidth(UV)*vec2(textureSize(t_atlas,0)); float lod=clamp(0.5*log2(max(dot(px,px),1.0)),0.0,5.0); ALPHA=clamp(t.a*(1.0+lod*0.32),0.0,1.0); ALPHA_SCISSOR_THRESHOLD=0.42; ALPHA_ANTIALIASING_EDGE=0.35; ALPHA_TEXTURE_COORDINATE=UV*vec2(textureSize(t_atlas,0));
	vec3 a=t.rgb*3.2/(1.0+2.2*t.rgb)*mix(0.3,1.0,hair)*(COLOR.g/0.8)*mix(1.0,0.35+0.65*COLOR.b,hair); float wet=max(g_wet*0.6,g_rain)*step(0.02,g_rain); a*=1.0-0.35*wet; mask=clamp(0.25+dot(t.rgb,vec3(14.0)),0.0,1.4)*(0.3+0.7*COLOR.b); vec3 nv=NORMAL; NORMAL=normalize(nv+normalize(cross(tdir,nv)+1e-4)*(nn.r*2.0-1.0)*0.9);
	vec3 gn=normalize((INV_VIEW_MATRIX*vec4(nv,0.0)).xyz); float fr=pow(1.0-clamp(dot(nv,VIEW),0.0,1.0),3.0); ALBEDO=a; ROUGHNESS=mix(0.62,0.42,wet); SPECULAR=0.12; float ao=mix(1.0,COLOR.b,hair); AO=ao*mix(0.45,1.0,gi.a);
	EMISSION=(ambient_extra(a,wp,gn*vec3(0.5,0.7,0.5),gi)+a*vec3(0.20,0.21,0.26)*g_night+(a*1.1+0.004)*g_skycol.rgb*(0.55+0.55*fr*max(gn.y+0.35,0.0))*gi.a)*ao; FOG=world_fog(wp,CAMERA_POSITION_WORLD);
}
void light(){ // two shifted strand highlights over a soft wrapped diffuse
	vec3 T=normalize(tdir); float nl=dot(NORMAL,LIGHT); vec3 lc=LIGHT_COLOR*ATTENUATION/PI_; float tl=dot(T,LIGHT); DIFFUSE_LIGHT+=lc*clamp((nl+0.30)/1.55,0.0,1.0)*mix(0.7,1.0,sqrt(max(1.0-tl*tl,0.0)));
	vec3 h=normalize(LIGHT+VIEW); float sh=(ROUGHNESS-0.5)*0.0; vec3 t1=normalize(T+NORMAL*(0.06+sh)); vec3 t2=normalize(T-NORMAL*0.10); float a1=dot(t1,h); float a2=dot(t2,h); float s1=pow(max(1.0-a1*a1,0.0),90.0*0.5); float s2=pow(max(1.0-a2*a2,0.0),11.0); float vis=clamp(nl*2.0+0.35,0.0,1.0); SPECULAR_LIGHT+=LIGHT_COLOR*ATTENUATION*vis*mask*(s1*0.013+s2*ALBEDO*0.30);
}
