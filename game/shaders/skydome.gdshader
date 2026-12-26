shader_type spatial;
render_mode unshaded, cull_front, depth_draw_never, shadows_disabled, fog_disabled;
uniform vec3 sun=vec3(0.3,0.5,0.4); uniform vec3 zen=vec3(0.2,0.4,0.8); uniform vec3 hor=vec3(0.7,0.8,0.9); uniform vec3 sunc=vec3(1.0,0.9,0.7); uniform vec3 cl_lit=vec3(1.0); uniform vec3 cl_dark=vec3(0.4,0.45,0.5); uniform float cover=0.5; uniform float night=0.0; uniform float flash=0.0; uniform float glow=0.0;
uniform sampler2D t_noise:repeat_enable,filter_linear_mipmap; varying vec3 dir;
void vertex(){ dir=VERTEX; VERTEX=(inverse(MODEL_MATRIX)*vec4(CAMERA_POSITION_WORLD+normalize(VERTEX)*2100.0,1.0)).xyz; }
float n3(vec2 u){ return textureLod(t_noise,u,0.0).r*0.58+textureLod(t_noise,u*2.7+0.31,0.0).r*0.25+textureLod(t_noise,u*7.1+0.7,0.0).r*0.11+textureLod(t_noise,u*19.0+0.2,0.0).r*0.06; }
void fragment(){
	vec3 d=normalize(dir); float y=max(d.y,0.0); vec3 c=mix(hor,zen,1.0-pow(1.0-y,2.6)); float s=max(dot(d,sun),0.0); c+=sunc*(pow(s,6.0)*0.16*(1.0-y)+pow(s,48.0)*0.35); c+=vec3(1.0,0.55,0.25)*glow*pow(1.0-y,7.0)*0.10;
	if(night>0.01){ vec2 g=d.xz/(abs(d.y)+0.35)*90.0; vec2 i=floor(g); float h=fract(sin(dot(i,vec2(12.9,78.2)))*43758.5); float tw=step(0.982,h)*smoothstep(0.30,0.0,length(fract(g)-0.5)); c+=vec3(0.8,0.88,1.0)*tw*night*smoothstep(0.05,0.4,d.y)*1.3; vec3 mo=normalize(vec3(-0.45,0.55,0.55)); float md=dot(d,mo); c+=vec3(0.85,0.9,1.0)*(smoothstep(0.99955,0.9997,md)*1.6+pow(max(md,0.0),220.0)*0.16)*night; }
	c+=sunc*smoothstep(0.99935,0.99965,dot(d,sun))*14.0;
	if(d.y>0.01){ vec2 u=d.xz/(d.y+0.14)*0.11+vec2(TIME*0.0011,TIME*0.0004); float n=n3(u); float a=smoothstep(0.66-cover*0.40,0.84-cover*0.28,n); if(a>0.003){ vec2 q=u+normalize(sun.xz+0.001)*0.012; float n2=n3(q); float sh=clamp(0.60+(n-n2)*5.0-(a*0.25),0.0,1.0); float sil=pow(s,10.0); vec3 k=mix(cl_dark,cl_lit,sh)+sunc*sil*(1.0-a*0.75)*0.9+vec3(1.0,0.55,0.25)*glow*0.03; c=mix(c,k*(1.0+flash*2.5),a*smoothstep(0.01,0.16,d.y)); } }
	if(d.y<0.0) c=mix(hor,hor*0.42,smoothstep(0.0,-0.25,d.y)); ALBEDO=c+vec3(0.5,0.55,0.7)*flash*0.35;
}
