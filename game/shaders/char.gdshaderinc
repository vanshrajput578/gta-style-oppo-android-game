#include "world.gdshaderinc"
uniform sampler2D t_atlas : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D t_nrm : hint_default_white, filter_linear_mipmap, repeat_disable; // rg normal, b roughness, a baked occlusion
instance uniform vec3 c_top : source_color = vec3(1.0); instance uniform vec3 c_bot : source_color = vec3(1.0); instance uniform float hurt = 0.0;
varying vec3 wp;
const float PI_=3.14159265;
