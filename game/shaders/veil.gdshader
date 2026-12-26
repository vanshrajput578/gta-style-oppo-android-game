shader_type canvas_item;
uniform float tall=0.0; uniform float full=0.0;
void fragment(){ float g=mix(1.0-smoothstep(0.0,0.72,UV.x),smoothstep(0.15,0.75,UV.y),tall); COLOR=vec4(0.025,0.045,0.062,max(g*0.86,full*0.92)); }
