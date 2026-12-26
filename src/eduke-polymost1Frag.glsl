R"(
#version 100
precision highp int;
precision highp float;

#extension GL_ARB_shader_texture_lod : enable

//webOS: same inputs and result as upstream polymost1Frag.glsl, but optional
//features are skipped with branches on uniforms instead of being computed and
//mixed away for every pixel. Colours use mediump; coordinates stay highp.

//include an additional space here so that we can programmatically search for and disable this preprocessor definition easily
 #define POLYMOST1_EXTENDED

//s_texture points to an indexed color texture
uniform sampler2D s_texture;
//s_palswap is the palette swap texture where u is the color index and v is the shade
uniform sampler2D s_palswap;
//s_palette is the base palette texture where u is the color index
uniform sampler2D s_palette;

#ifdef POLYMOST1_EXTENDED
uniform sampler2D s_detail;
uniform sampler2D s_glow;
#endif

//u_texturePosSize is the texture position & size packaged into a single vec4 as {pos.x, pos.y, size.x, size.y}
uniform vec4 u_texturePosSize;
uniform vec2 u_halfTexelSize;
uniform vec2 u_palswapPos;
uniform vec2 u_palswapSize;

uniform vec2 u_clamp;

uniform float u_shade;
uniform vec2 u_numShades;
uniform float u_visFactor;
uniform float u_fogEnabled;

uniform float u_useColorOnly;
uniform float u_usePalette;
uniform vec4 u_npotEmulation;
uniform float u_shadeInterpolate;

#ifdef POLYMOST1_EXTENDED
uniform float u_useDetailMapping;
uniform float u_useGlowMapping;
#endif

varying vec4 v_color;
varying float v_distance;

const float c_basepalScale = 255.0/256.0;
const float c_basepalOffset = 0.5/256.0;

uniform vec4 u_colorCorrection;

//The fast variant covers plain indexed world surfaces, i.e. nearly every
//pixel. Fixing these switches lets the compiler drop all the other paths.
#ifdef WEBOS_FAST
#define COLOR_ONLY 0.0
#define USE_PALETTE 1.0
#define NPOT_EMULATION 0.0
#define SHADE_INTERPOLATE 0.0
#else
#define COLOR_ONLY u_useColorOnly
#define USE_PALETTE u_usePalette
#define NPOT_EMULATION u_npotEmulation.z
#define SHADE_INTERPOLATE u_shadeInterpolate
#endif

void main()
{
    mediump vec4 color = vec4(1.0);
    mediump float fullbright = 0.0;

    if (COLOR_ONLY < 0.5)
    {
        vec2 newCoord = gl_TexCoord[0].xy;

        if (NPOT_EMULATION > 0.5)
        {
            vec2 coord = USE_PALETTE > 0.5 ? newCoord.yx : newCoord;
            float wrappedY = mod(coord.y, u_npotEmulation.y);
            coord = vec2(floor(wrappedY)*u_npotEmulation.x+coord.x, floor(coord.y*u_npotEmulation.w)+wrappedY);
            newCoord = USE_PALETTE > 0.5 ? coord.yx : coord;
        }

        if (USE_PALETTE > 0.5)
        {
            //indexed textures are GL_NEAREST without mipmaps, so no derivatives are needed at the wrap seam
            vec2 texCoord = mix(fract(newCoord), clamp(newCoord, 0.0, 1.0), u_clamp);
            texCoord = clamp(u_texturePosSize.zw*texCoord, u_halfTexelSize, u_texturePosSize.zw-u_halfTexelSize);
            float index = texture2D(s_texture, u_texturePosSize.xy+texCoord).a;

            float shade = clamp(u_shade+clamp(u_visFactor*v_distance-0.5*SHADE_INTERPOLATE, 0.0, u_numShades.x), 0.0, u_numShades.x-1.0);
            float shadeRow = floor(shade);
            vec2 palswapBase = u_palswapPos + vec2(0.2/2048.0, 0.2/2048.0);

            float colorIndex = texture2D(s_palswap, vec2(index, shadeRow*u_numShades.y)*u_palswapSize+palswapBase).a * c_basepalScale + c_basepalOffset;
            color = texture2D(s_palette, vec2(colorIndex, 0.0));
            fullbright = color.a;

            if (SHADE_INTERPOLATE > 0.5)
            {
                float colorIndexNext = texture2D(s_palswap, vec2(index, (shadeRow+1.0)*u_numShades.y)*u_palswapSize+palswapBase).a * c_basepalScale + c_basepalOffset;
                color.rgb = mix(color.rgb, texture2D(s_palette, vec2(colorIndexNext, 0.0)).rgb, shade-shadeRow);
            }

            color.a = 1.0-floor(index);
        }
        else
        {
#ifdef GL_ARB_shader_texture_lod
            vec2 texCoord = mix(fract(newCoord.xy), clamp(newCoord.xy, 0.0, 1.0), u_clamp);
            texCoord = clamp(u_texturePosSize.zw*texCoord, u_halfTexelSize, u_texturePosSize.zw-u_halfTexelSize);
            color = texture2DGradARB(s_texture, u_texturePosSize.xy+texCoord, dFdx(gl_TexCoord[0].xy), dFdy(gl_TexCoord[0].xy));
#else
            vec2 transitionBlend = fwidth(floor(newCoord.xy));
            transitionBlend = fwidth(transitionBlend)+transitionBlend;
            vec2 texCoord = mix(mix(fract(newCoord.xy), abs(1.0-mod(newCoord.xy+1.0, 2.0)), transitionBlend), clamp(newCoord.xy, 0.0, 1.0), u_clamp);
            texCoord = clamp(u_texturePosSize.zw*texCoord, u_halfTexelSize, u_texturePosSize.zw-u_halfTexelSize);
            color = texture2D(s_texture, u_texturePosSize.xy+texCoord);
#endif
        }

#ifdef POLYMOST1_EXTENDED
        if (u_useDetailMapping > 0.5)
        {
            mediump vec4 detailColor = texture2D(s_detail, gl_TexCoord[3].xy);
            color.rgb *= mix(vec3(1.0), 2.0*detailColor.rgb, detailColor.a);
        }
#endif
    }

    color.rgb *= mix(v_color.rgb, vec3(1.0), fullbright);

    if (u_fogEnabled > 0.5)
    {
        float fogFactor = clamp((gl_Fog.end-gl_FogFragCoord)*gl_Fog.scale, fullbright, 1.0);
        color.rgb = mix(gl_Fog.color.rgb, color.rgb, fogFactor);
    }

#ifdef POLYMOST1_EXTENDED
    if (u_useGlowMapping > 0.5 && COLOR_ONLY < 0.5)
    {
        mediump vec4 glowColor = texture2D(s_glow, gl_TexCoord[4].xy);
        color.rgb = mix(color.rgb, glowColor.rgb, glowColor.a);
    }
#endif

    color.a *= v_color.a;

#ifndef WEBOS_FAST
    //gamma/contrast/saturation menu settings; neutral by default
    if (u_colorCorrection.x != 1.0 || u_colorCorrection.y != 1.0 || u_colorCorrection.z != 1.0)
    {
        vec3 c = color.rgb*u_colorCorrection.z + dot(color.rgb, vec3(0.2126, 0.7152, 0.0722))*(1.0-u_colorCorrection.z);
        c = c*u_colorCorrection.y + 0.5*(1.0-u_colorCorrection.y)*color.a;
        color.rgb = c + (u_colorCorrection.x-1.0)*color.a;
    }
#endif

    gl_FragData[0] = color;
}
)"
