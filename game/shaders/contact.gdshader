shader_type spatial;
render_mode unshaded, fog_disabled, blend_mix, depth_draw_never, cull_back, shadows_disabled;
// Soft occlusion where something rests on the ground.
uniform float strength=0.62; uniform float edge=0.5;
void fragment(){ vec2 q=abs(UV*2.0-1.0); vec2 d=max(q-(1.0-edge),vec2(0.0))/edge; float a=1.0-smoothstep(0.0,1.0,length(d)); a*=1.0-smoothstep(35.0,60.0,length(VERTEX)); ALBEDO=vec3(0.004,0.005,0.007); ALPHA=strength*a; }
