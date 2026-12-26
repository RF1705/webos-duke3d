/* Controller settings for webOS: Nintendo Switch Online SNES controller. */
#include <SDL.h>

void webos_controller_hints(void)
{
    SDL_SetHintWithPriority(SDL_HINT_LINUX_JOYSTICK_CLASSIC, "1", SDL_HINT_DEFAULT);
    SDL_SetHintWithPriority(SDL_HINT_WEBOS_HIDAPI_IGNORE_BLUETOOTH_DEVICES,
                            "0x057e/0x2017", SDL_HINT_DEFAULT);
}

void webos_controller_mappings(void)
{
    SDL_GameControllerAddMapping("050000007e0500001720000001000000,Nintendo Switch Online SNES Controller,a:b0,b:b1,back:b8,dpdown:h0.4,dpleft:h0.8,dpright:h0.2,dpup:h0.1,leftshoulder:b4,lefttrigger:b6,rightshoulder:b5,righttrigger:b7,start:b9,x:b3,y:b2,platform:webOS,");
    SDL_GameControllerAddMapping("00000000534e455320436f6e74726f00,Nintendo Switch Online SNES Controller,a:b0,b:b1,back:b8,dpdown:h0.4,dpleft:h0.8,dpright:h0.2,dpup:h0.1,leftshoulder:b4,lefttrigger:b6,rightshoulder:b5,righttrigger:b7,start:b9,x:b3,y:b2,platform:webOS,");
}
