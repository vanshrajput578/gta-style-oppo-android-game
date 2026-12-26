shader_type spatial;
render_mode specular_schlick_ggx;
#include "car.gdshaderinc"
uniform sampler2D t_detail : repeat_enable, filter_linear_mipmap_anisotropic; uniform sampler2D t_ui : source_color, filter_linear_mipmap;
varying vec3 tdir; varying vec3 bdir;
void vertex(){
	code=floor(UV2.x+0.5); lp=VERTEX; tdir=vec3(0.0); bdir=vec3(0.0);
	if(code==16.0){ // calipers do not turn with the wheel
		vec3 a=normalize(MODEL_MATRIX[0].xyz); vec3 u=normalize(vec3(0.0,1.0,0.0)-a*a.y); vec3 f=cross(a,u); vec3 d=a*VERTEX.x+u*VERTEX.y+f*VERTEX.z; vec3 n=a*NORMAL.x+u*NORMAL.y+f*NORMAL.z; VERTEX=vec3(dot(d,MODEL_MATRIX[0].xyz),dot(d,MODEL_MATRIX[1].xyz),dot(d,MODEL_MATRIX[2].xyz)); NORMAL=vec3(dot(n,MODEL_MATRIX[0].xyz),dot(n,MODEL_MATRIX[1].xyz),dot(n,MODEL_MATRIX[2].xyz)); }
	else if(code==8.0){ vec3 r=normalize(vec3(0.0,VERTEX.yz)+vec3(0.0,0.0001,0.0)); tdir=mat3(MODEL_MATRIX)*cross(vec3(1.0,0.0,0.0),r); bdir=mat3(MODEL_MATRIX)*(COLOR.g>0.5?vec3(1.0,0.0,0.0):r); }
	else VERTEX=dent(VERTEX);
	wp=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;
}
float glyph(float g,vec2 u,float fw){ if(u.x<0.04||u.x>0.96||u.y<0.0||u.y>1.0) return 0.0; return textureLod(t_ui,vec2((mod(g,18.0)+u.x)*0.0546875,(floor(g/18.0)+u.y)*0.1875),clamp(log2(fw*180.0),0.0,3.0)).r; }
void fragment(){
	vec3 N=normalize((INV_VIEW_MATRIX*vec4(NORMAL,0.0)).xyz); vec3 V=normalize(CAMERA_POSITION_WORLD-wp); float dist=length(CAMERA_POSITION_WORLD-wp); float near=1.0-smoothstep(4.0,14.0,dist); vec4 gi=world_gi(wp); gi.a=max(gi.a,0.3); float ao=COLOR.r; float g=COLOR.g;
	vec3 a=vec3(0.02); float r=0.5; float m=0.0; float sp=0.5; vec3 em=vec3(0.0); float coat=0.0; float gloss=0.0; float lod=5.0; vec3 tintr=vec3(1.0); float cabin=0.0; bool grime=true;
	if(code<0.5||code==12.0){ // two-layer paint: flakes in the colour coat, clear lacquer on top
		vec3 c=code<0.5?paint:paint2; float nv=clamp(dot(N,V),0.0,1.0); vec4 fl=texture(g_noise,lp.zy*7.0+lp.x*5.0); float sparkle=(fl.a-0.5)*near; a=c*(0.62+0.50*nv+0.22*sparkle); m=0.18; r=0.36; coat=1.0; gloss=1.0; lod=0.6; vec2 op=texture(g_noise,lp.zy*2.6+lp.xx*1.9).rb-0.5; N=normalize(N+vec3(op.x,op.y,op.x)*0.010*near); }
	else if(code==1.0){ a=vec3(0.012,0.017,0.02); r=0.06; gloss=1.0; lod=1.0; }
	else if(code==2.0){ a=vec3(0.70,0.71,0.72); r=0.14; m=1.0; lod=1.2; }
	else if(code==3.0){ a=vec3(0.020+0.012*texture(g_noise,lp.zy*9.0+lp.x*7.0).a); r=0.58; a*=1.0-COLOR.b*0.75; ao*=1.0-COLOR.b*0.7; }
	else if(code==4.0){ a=vec3(0.62,0.65,0.68)*(g>0.9?1.0:0.55); r=0.08; m=0.3; gloss=1.0; lod=1.0; em=vec3(1.0,0.92,0.78)*lamps.x*(g>0.9?9.0:3.2); }
	else if(code==5.0){ a=vec3(0.55,0.02,0.015); r=0.2; gloss=0.6; em=vec3(1.0,0.045,0.02)*(0.05+lamps.y*4.2+lamps.x*1.0)*(g>0.3&&g<0.4?0.55:1.0); }
	else if(code==6.0){ a=vec3(0.75,0.30,0.04); r=0.25; gloss=0.6; em=vec3(1.0,0.42,0.04)*lamps.z*4.5; }
	else if(code==7.0){ vec2 u=vec2(lp.x+lp.z*0.4,lp.y+lp.z*0.5); vec4 t=textureLod(t_detail,vec2(u.x*3.0*0.5,0.755+0.225*fract(u.y*9.0)),near>0.5?0.5:3.0); a=vec3(0.062,0.060,0.062)*(0.6+0.7*t.b); r=0.85; cabin=1.0; }
	else if(code==8.0){ vec3 t=texture(t_detail,vec2(UV.x*(g>0.5?5.0:3.0),UV.y)).rgb; a=vec3(0.028,0.028,0.029)*(0.55+0.6*t.b); r=0.78; ao*=mix(0.35,1.0,t.b); vec2 q=(t.rg*2.0-1.0)*(0.3+0.7*near); N=normalize(N+normalize(tdir)*q.x*1.1+normalize(bdir)*q.y*1.1); float sc=smoothstep(0.35,0.7,texture(g_noise,vec2(UV.x*3.0,UV.y)).r); a=mix(a,vec3(0.10,0.085,0.065),g>0.5?0.22*sc+0.10:0.10*sc); }
	else if(code==9.0){ float fpl=length(fwidth(UV)); vec2 u=vec2(UV.x*11.4-0.7,UV.y*1.45-0.225); float k=floor(u.x); float s=fract(sin(dot(paint,vec3(12.9,78.2,37.7))+dirt*913.0)*437.5); float ch=k==0.0?29.0:(k==1.0?11.0:(k==4.0?10.0+floor(s*23.0):floor(fract(s*pow(7.3,k-1.0))*10.0))); float ink=k<0.0||k>9.0||k==5.0?0.0:glyph(ch,vec2(fract(u.x),u.y),fpl); a=mix(vec3(0.78,0.78,0.74),vec3(0.02),ink); if(g>1.5){ vec2 v=vec2(UV.x*4.8-0.4,UV.y*1.3-0.15); float j=floor(v.x); a=mix(vec3(0.75,0.72,0.55),vec3(0.02),j<0.0||j>3.0?0.0:glyph(j==0.0?27.0:(j==1.0?10.0:(j==2.0?31.0:1.0)),vec2(fract(v.x),v.y),fpl)); em=vec3(1.0,0.85,0.45)*lamps.x*0.9*(1.0-step(a.r,0.3)); } if(COLOR.b>0.5&&g<0.5){ vec2 v=vec2(UV.x*7.6-0.3,UV.y*1.2-0.1); float j=floor(v.x); float on=j<0.0||j>6.0||j==2.0?0.0:glyph(j==0.0?4.0:(j==1.0?2.0:(j==3.0?12.0:(j==4.0?1.0:(j==5.0?27.0:32.0)))),vec2(fract(v.x),v.y),fpl); a=vec3(0.008); em=vec3(1.0,0.50,0.08)*on*(0.75+g_night*0.6); } vec2 bd=abs(UV-0.5); a=mix(a,vec3(0.03),step(0.488,bd.x)+step(0.45,bd.y)*step(bd.y,0.475)); r=0.42; }
	else if(code<11.5&&code>9.5){ float red=code<10.5?1.0:0.0; float t=TIME*7.0; float on=step(0.5,fract(t*0.5+red*0.5))*step(0.3,fract(t*2.0)); a=red>0.5?vec3(0.5,0.02,0.02):vec3(0.02,0.05,0.55); r=0.12; gloss=0.8; float rib=0.7+0.3*sin(lp.x*160.0); em=(red>0.5?vec3(1.0,0.04,0.02):vec3(0.04,0.18,1.0))*(0.04+lamps.w*on*7.0)*rib; }
	else if(code==13.0){ float dk=smoothstep(0.3,0.7,g); a=mix(vec3(0.66,0.67,0.69),vec3(0.075,0.078,0.085),dk); m=mix(0.95,0.5,dk); r=mix(0.24,0.36,dk); gloss=0.35; lod=2.0; }
	else if(code==14.0){ a=vec3(0.016); r=0.95; sp=0.1; ao*=0.45; }
	else if(code==15.0){ a=paint2*(0.75+0.3*texture(g_noise,lp.xz*2.0).r); r=0.8; }
	else if(code==16.0){ a=vec3(0.30,0.31,0.32); r=0.5; m=0.6; lod=4.0; }
	else if(code==17.0){ a=vec3(0.006); r=0.10; gloss=1.0; lod=1.0; }
	else if(code==18.0){ // honeycomb grille: open cells fade into the dark behind
		vec2 u=UV*vec2(38.0,38.0)*vec2(1.0,1.1547); u.x+=0.5*mod(floor(u.y),2.0); vec2 q=abs(fract(u)-0.5); float e=max(q.x*1.0,q.y*0.9+q.x*0.25); float fw=clamp(fwidth(UV.x)*70.0,0.02,1.0); float wall=smoothstep(0.40-fw,0.40+fw,e); wall=mix(wall,0.35,smoothstep(0.4,1.0,fw)); a=mix(vec3(0.002),vec3(0.035),wall); r=mix(0.9,0.35,wall); sp=0.5*wall; gloss=0.25*wall; ao*=0.5+0.5*wall; }
	else if(code==21.0){ a=vec3(0.30,0.29,0.27)*(0.9+0.2*texture(g_noise,lp.zy*9.0).a); r=0.92; cabin=1.0; }
	else if(code==22.0){ a=vec3(0.032,0.032,0.034)*(0.85+0.3*texture(g_noise,lp.xz*9.0+lp.y*6.0).a); r=0.62-0.2*COLOR.b; cabin=1.0; }
	else if(code==23.0){ vec3 t=g>0.5?texture(t_ui,vec2(UV.x*0.46875,mix(0.392,0.888,UV.y))).rgb:texture(t_ui,vec2(mix(0.486,0.998,UV.x),mix(0.392,0.888,UV.y))).rgb; a=vec3(0.01); r=0.15; gloss=0.6; em=t*(0.30+0.55*lamps.x+0.10*g_night); cabin=1.0; }
	else if(code==24.0){ float q=length(lp.yz); float gr=texture(g_noise,vec2(q*9.0,0.37)).r; a=vec3(0.42,0.41,0.40)*(0.75+0.5*gr); m=1.0; r=0.30+0.15*gr; if(g>0.1){ a*=0.35; r=0.6; } lod=3.0; }
	else if(code==25.0){ a=g>0.5?vec3(0.10,0.008,0.006):vec3(0.055,0.057,0.062); r=0.22; m=0.55; gloss=0.35; lod=2.0; float rib=0.75+0.25*sin(dot(lp,vec3(260.0,90.0,120.0))); a*=rib; em=g>0.5?vec3(1.0,0.03,0.015)*(lamps.y*0.30+lamps.x*0.06):vec3(1.0,0.9,0.75)*lamps.x*0.18; }
	else if(code==26.0){ a=vec3(0.80,0.83,0.86); r=0.3; em=vec3(0.86,0.94,1.0)*(0.22+lamps.x*4.5); if(g>0.3){ a=vec3(0.80,0.74,0.50); em=vec3(1.0,0.80,0.35)*lamps.x*0.8; } }
	else if(code==27.0){ a=vec3(0.75); r=0.03; m=1.0; lod=0.0; }
	else if(code==28.0){ float dk=lp.y<COLOR.b-0.52?0.55:1.0; float ins=smoothstep(0.0,0.012,0.11-abs(lp.y-(COLOR.b-0.23))); a=mix(vec3(0.050),vec3(0.115,0.105,0.095),ins)*dk*(0.8+0.4*texture(g_noise,lp.zy*8.0).a); r=0.8; cabin=1.0; }
	else if(code==29.0){ a=vec3(0.36,0.37,0.38); r=0.38; m=0.7; lod=3.0; if(g>0.4) a*=0.5; }
	// road film low down, streaks behind the wheels, scratches with damage
	float mud=texture(g_noise,vec2(lp.z*0.45,lp.y*0.9)+lp.x*0.1).r; float d=dirt*smoothstep(0.70,0.15,lp.y)*smoothstep(0.35,0.7,mud+0.15)+dirt*0.10*mud+damage*0.35*smoothstep(0.55,0.75,texture(g_noise,lp.zy*1.3).r); d=clamp(d,0.0,0.8)*(1.0-cabin); if(code==4.0||code==5.0||code==6.0||code==26.0||code==23.0) d*=0.3;
	a=mix(a,vec3(0.12,0.09,0.06),d); r=mix(r,0.85,d); m*=1.0-d; coat*=1.0-clamp(d*1.2,0.0,1.0); gloss*=1.0-clamp(d*1.2,0.0,1.0);
	if(g_rain>0.02&&(code<1.5||code==12.0||code==17.0)){ vec2 n; float dr=rain_drops(lp,N.y,n); N=normalize(N+vec3(n.x,0.0,n.y)*dr*0.9); r=mix(r,0.05,dr); }
	float cav=mix(0.12,1.0,ao); float nv=clamp(dot(N,V),0.0,1.0); vec3 R=reflect(-V,N); lod+=clamp(log2(dist*0.16),0.0,3.0); vec3 envc=vec3(0.0); float occ=cav*mix(0.55,1.0,gi.a)*mix(1.0,smoothstep(-0.55,0.15,R.y),0.55);
	if(gloss>0.0||m>0.5) envc=car_env(R,wp,lod,gi)*occ;
	float fr=0.045+0.955*pow(1.0-nv,5.0); if(gloss>0.0) em+=envc*fr*gloss; if(coat>0.0&&near>0.0){ float fs=smoothstep(0.86,0.97,texture(g_noise,lp.zy*31.0+lp.x*17.0).a); em+=a*fs*near*0.35*coat*(g_skycol.rgb*0.4+g_suncol.rgb*0.3)*gi.a; }
	NORMAL=normalize((VIEW_MATRIX*vec4(N,0.0)).xyz); ALBEDO=a; ROUGHNESS=r; METALLIC=m; SPECULAR=sp*mix(1.0,0.35,coat); CLEARCOAT=coat; CLEARCOAT_ROUGHNESS=0.05; RADIANCE=vec4((m>0.5?envc:car_env(R,wp,5.0+r,gi)*occ),1.0);
	AO=mix(0.35,1.0,gi.a)*cav; AO_LIGHT_AFFECT=0.35; EMISSION=em+a*vec3(0.13,0.14,0.18)*g_night*cav+ambient_extra(a,wp,N,gi)*cav; FOG=world_fog(wp,CAMERA_POSITION_WORLD);
}
