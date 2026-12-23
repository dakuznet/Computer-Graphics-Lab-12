import math
import numpy as np
from OpenGL.GL import *

scale = np.array([1.0, 1.0, 1.0], np.float32)

vert_circle = """
#version 330 core
layout(location=0) in vec3 pos;
layout(location=1) in vec3 color;
uniform mat4 model;
uniform mat4 vp;
uniform vec3 scale;
out vec3 vColor;
void main() {
    vColor = color;
    vec4 world = model * vec4(pos, 1.0);
    world.xyz *= scale;
    gl_Position = vp * world;
}
"""
frag_circle = """
#version 330 core
in vec3 vColor;
out vec4 color;
void main() { color = vec4(vColor, 1.0); }
"""

def hsv_to_rgb(h, s, v):
    h = h % 360.0
    c = v * s
    x = c * (1.0 - abs((h / 60.0) % 2.0 - 1.0))
    m = v - c
    if h < 60.0:
        r, g, b = c, x, 0.0
    elif h < 120.0:
        r, g, b = x, c, 0.0
    elif h < 180.0:
        r, g, b = 0.0, c, x
    elif h < 240.0:
        r, g, b = 0.0, x, c
    elif h < 300.0:
        r, g, b = x, 0.0, c
    else:
        r, g, b = c, 0.0, x
    return r + m, g + m, b + m

def make_circle(segments=90, radius=0.85):
    data = []
    center = (0.0, 0.0, 0.0)
    white = (1.0, 1.0, 1.0)
    rim = []
    for i in range(segments):
        angle = 2.0 * math.pi * i / segments
        x = radius * math.cos(angle)
        y = radius * math.sin(angle)
        hue = 360.0 * i / segments
        rim.append(((x, y, 0.0), hsv_to_rgb(hue, 1.0, 1.0)))
    for i in range(segments):
        p0, c0 = rim[i]
        p1, c1 = rim[(i + 1) % segments]
        data += [*center, *white, *p0, *c0, *p1, *c1]
    return data

def change_scale(axis, delta):
    scale[axis] = min(3.0, max(0.1, round(float(scale[axis] + delta), 1)))

def reset_scale():
    scale[:] = 1.0

def draw_circle(prog, vao, count):
    glUniform3fv(glGetUniformLocation(prog, "scale"), 1, scale)
    glBindVertexArray(vao)
    glDrawArrays(GL_TRIANGLES, 0, count)
