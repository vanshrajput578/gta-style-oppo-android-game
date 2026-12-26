shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;
uniform vec4 col : source_color = vec4(1.0,0.7,0.2,1.0);
void fragment(){ float v=1.0-UV.y*2.0; v=clamp(1.0-UV.y*2.0,0.0,1.0); float band=smoothstep(0.93,1.0,1.0-v)*0.0; float a=pow(1.0-v,3.0)*0.55+smoothstep(0.045,0.0,abs(v-0.02))*1.2+smoothstep(0.02,0.0,abs(fract(v*3.0-TIME*0.35)-0.5))*0.16*(1.0-v); float near=smoothstep(2.0,7.0,length(VERTEX)); ALBEDO=col.rgb*(a+band)*mix(0.10,0.8,near); }
