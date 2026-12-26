shader_type sky;
// Cheap sky used only for image based lighting; refreshed every few seconds.
uniform vec3 sun=vec3(0.3,0.5,0.4); uniform vec3 zen=vec3(0.2,0.4,0.8); uniform vec3 hor=vec3(0.7,0.8,0.9); uniform vec3 sunc=vec3(1.0,0.9,0.7); uniform vec3 cl_lit=vec3(1.0); uniform vec3 cl_dark=vec3(0.4,0.45,0.5); uniform float cover=0.5; uniform float glow=0.0;
void sky(){ vec3 d=EYEDIR; float y=max(d.y,0.0); vec3 c=mix(hor,zen,1.0-pow(1.0-y,2.6)); float s=max(dot(d,sun),0.0); c+=sunc*(pow(s,6.0)*0.16+pow(s,48.0)*0.35)+vec3(1.0,0.55,0.25)*glow*pow(1.0-y,5.0)*0.10; c=mix(c,mix(cl_dark,cl_lit,0.55),smoothstep(0.35,1.0,cover)*0.7*smoothstep(0.0,0.2,d.y)); if(d.y<0.0) c=mix(hor*0.55,hor*0.24+vec3(1.0,0.6,0.3)*glow*0.05,smoothstep(0.0,-0.3,d.y)); COLOR=c; }
