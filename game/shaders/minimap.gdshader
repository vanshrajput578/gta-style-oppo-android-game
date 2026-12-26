shader_type canvas_item;
uniform sampler2D map : filter_linear_mipmap, repeat_disable; uniform vec2 at=vec2(0.5); uniform float rot=0.0; uniform float span=120.0;
void fragment(){ vec2 d=(UV-0.5)*2.0; float r=length(d); vec2 w=vec2(-d.x*cos(rot)-d.y*sin(rot), d.x*sin(rot)-d.y*cos(rot))*span; vec2 uv=at+w/vec2(2200.0,1760.0); vec3 c=texture(map,uv).rgb*0.95; if(uv.x<0.0||uv.y<0.0||uv.x>1.0||uv.y>1.0) c=vec3(0.043,0.10,0.145); c*=1.0-0.28*smoothstep(0.7,1.0,r); COLOR=vec4(c,(1.0-smoothstep(0.985,1.0,r))*0.94); }
