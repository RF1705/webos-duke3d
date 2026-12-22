#!/usr/bin/env python3
"""Preserve SDL's current EGL context when GL4ES probes GPU capabilities."""
from pathlib import Path
import sys

p = Path(sys.argv[1]) / "src/glx/hardext.c"
text = p.read_text()
for old, new in [
  [
    "    LOAD_EGL(eglTerminate);\n\n    EGLDisplay eglDisplay;\n    EGLSurface eglSurface;\n    EGLContext eglContext;",
    "    LOAD_EGL(eglTerminate);\n    LOAD_EGL(eglGetCurrentDisplay);\n    LOAD_EGL(eglGetCurrentContext);\n\n    EGLDisplay eglDisplay = egl_eglGetCurrentDisplay ? egl_eglGetCurrentDisplay() : EGL_NO_DISPLAY;\n    EGLContext eglContext = egl_eglGetCurrentContext ? egl_eglGetCurrentContext() : EGL_NO_CONTEXT;\n    EGLSurface eglSurface = EGL_NO_SURFACE;\n    const int external_context = eglDisplay != EGL_NO_DISPLAY && eglContext != EGL_NO_CONTEXT;"
  ],
  [
    "    // Create a PBuffer first...\n",
    "    // SDL already owns a current EGL context on webOS. Never replace or\n    // terminate that display/context just to probe hardware capabilities.\n    if(external_context) {\n        SHUT_LOGD(\"webOS: probing current SDL EGL context\\n\");\n    } else {\n    // Create a PBuffer first...\n"
  ],
  [
    "    egl_eglMakeCurrent(eglDisplay, eglSurface, eglSurface, eglContext);\n#endif\n    tested = 1;",
    "    egl_eglMakeCurrent(eglDisplay, eglSurface, eglSurface, eglContext);\n    }\n#endif\n    tested = 1;"
  ],
  [
    "    // End, cleanup\n    egl_eglMakeCurrent(eglDisplay, 0, 0, EGL_NO_CONTEXT);\n    egl_eglDestroySurface(eglDisplay, eglSurface);\n    egl_eglDestroyContext(eglDisplay, eglContext);\n\n    egl_eglTerminate(eglDisplay);",
    "    // Only release objects created by this probe, never SDL's context.\n    if(!external_context) {\n        egl_eglMakeCurrent(eglDisplay, 0, 0, EGL_NO_CONTEXT);\n        egl_eglDestroySurface(eglDisplay, eglSurface);\n        egl_eglDestroyContext(eglDisplay, eglContext);\n        egl_eglTerminate(eglDisplay);\n    }"
  ]
]:
    if text.count(old) != 1:
        raise SystemExit("GL4ES patch anchor mismatch: " + old[:100])
    text = text.replace(old, new, 1)
p.write_text(text)
