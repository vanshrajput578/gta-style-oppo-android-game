// Shared lighting for every surface in the city.
global uniform float g_wet; global uniform float g_rain; global uniform float g_night; global uniform float g_wind; global uniform float g_refl_on; global uniform float g_flash; global uniform float g_sea;
global uniform vec3 g_sun; global uniform vec4 g_suncol : source_color; global uniform vec4 g_skycol : source_color; global uniform vec4 g_fogcol : source_color; global uniform vec4 g_fogsun : source_color; global uniform vec4 g_fog; global uniform vec4 g_rect; global uniform vec3 g_player;
global uniform sampler2D g_noise : repeat_enable, filter_linear_mipmap;
global uniform sampler2D g_gi : filter_linear, repeat_disable;
global uniform sampler2D g_lamps : source_color, filter_linear, repeat_disable;
// Baked global illumination: rgb = bounce colour of the surroundings, a = visible sky (ambient occlusion)
vec4 world_gi(vec3 p){ vec2 u=(p.xz-g_rect.xy)/g_rect.zw; vec4 g=texture(g_gi,u); vec2 e=smoothstep(vec2(0.0),vec2(0.02),u)*smoothstep(vec2(0.0),vec2(0.02),1.0-u); float k=e.x*e.y*(1.0-smoothstep(1.0,14.0,p.y)); g.a=mix(1.0,g.a,k); return g; }
vec3 world_lamps(vec3 p,vec3 n){ vec2 u=(p.xz-g_rect.xy)/g_rect.zw; float k=step(0.0,u.x)*step(0.0,u.y)*step(u.x,1.0)*step(u.y,1.0); return texture(g_lamps,u).rgb*k*g_night*exp(-max(p.y-3.0,0.0)*0.28)*(0.62+0.38*n.y); }
// Analytic height fog with forward scattering towards the sun
vec4 world_fog(vec3 p,vec3 cam){ vec3 d=p-cam; float l=length(d); vec3 v=d/max(l,0.001); float b=g_fog.z; float t=d.y*b; float hf=g_fog.y*exp(-max(cam.y,-2.0)*b)*(abs(t)>0.001?(1.0-exp(-t))/t:1.0); float od=l*(g_fog.x+hf); float a=1.0-exp(-od); float s=pow(max(dot(v,g_sun),0.0),7.0); return vec4(mix(g_fogcol.rgb,g_fogsun.rgb,s*0.85),min(a,g_fog.w)); }
vec3 ambient_extra(vec3 alb,vec3 p,vec3 n,vec4 gi){ vec3 sunb=g_suncol.rgb*max(g_sun.y,0.0)*0.20; vec3 b=gi.rgb*(sunb+g_skycol.rgb*0.10)*(0.75-0.45*n.y)*(0.35+0.65*gi.a); return alb*(b+world_lamps(p,n)*2.6+vec3(0.55,0.6,0.75)*g_flash*max(n.y,0.2)); }
float caustic(vec2 p,float t){ float a=texture(g_noise,p*0.11+vec2(t*0.021,t*0.013)).g; float b=texture(g_noise,p*0.13-vec2(t*0.017,-t*0.019)).g; return pow(1.0-abs(a-b),14.0); }
