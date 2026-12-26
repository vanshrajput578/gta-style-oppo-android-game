shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
uniform vec3 cam; uniform float amount=1.0; uniform vec4 tint : source_color; varying float al;
void vertex(){ vec4 r=INSTANCE_CUSTOM; float sp=13.0+5.0*r.w; vec3 box=vec3(26.0,16.0,26.0); vec3 vel=vec3(1.6,-sp,0.7); vec3 p=r.xyz*box+vel*TIME; vec3 q=mod(p-cam+box*0.5,box)-box*0.5; vec3 dir=normalize(vel); vec3 side=normalize(cross(dir,normalize(q+vec3(0.0,0.0,0.001)))); float d=length(q); float w=1.0+d*0.07; vec3 o=q+side*VERTEX.x*w+dir*VERTEX.y; al=step(r.w,0.25+0.75*amount)*smoothstep(0.7,2.2,d)*(1.0-smoothstep(9.0,13.0,d)); VERTEX=(inverse(MODEL_MATRIX)*vec4(cam+o,1.0)).xyz; }
void fragment(){ float e=1.0-abs(UV.y*2.0-1.0); ALBEDO=tint.rgb; ALPHA=al*e*0.42; }
