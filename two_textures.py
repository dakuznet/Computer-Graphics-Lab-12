import numpy as np
from OpenGL.GL import *

mix_value = 0.5

vert_two = """
#version 330 core
layout(location=0) in vec3 pos;
layout(location=2) in vec2 uv;
uniform mat4 model;
uniform mat4 vp;
out vec2 vUV;
void main() {
    vUV = uv;
    gl_Position = vp * model * vec4(pos, 1.0);
}
"""
frag_two = """
#version 330 core
in vec2 vUV;
uniform sampler2D tex1;
uniform sampler2D tex2;
uniform float mixValue;
out vec4 color;
void main() {
    vec3 a = texture(tex1, vUV).rgb;
    vec3 b = texture(tex2, vUV).rgb;
    color = vec4(mix(a, b, mixValue), 1.0);
}
"""

def bricks_image():
    img = np.zeros((128, 128, 3), np.uint8)
    img[:] = (205, 200, 190)                    
    for y in range(128):
        for x in range(128):
            row = y // 16
            shift = 16 if row % 2 == 1 else 0     
            if y % 16 >= 2 and (x + shift) % 32 >= 2:
                img[y, x] = (175, 65, 45)
    return img

def circles_image():
    img = np.zeros((128, 128, 3), np.uint8)
    for y in range(128):
        for x in range(128):
            dist = ((x - 63.5)**2 + (y - 63.5)**2) ** 0.5
            if int(dist) // 10 % 2 == 0:
                img[y, x] = (30, 90, 200)
            else:
                img[y, x] = (150, 230, 255)
    return img

def load_texture(img):
    h, w = img.shape[:2]
    tex = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tex)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, w, h, 0, GL_RGB, GL_UNSIGNED_BYTE, img)
    return tex

def make_two_textures():
    return load_texture(bricks_image()), load_texture(circles_image())

def change_mix(delta):
    global mix_value
    mix_value = min(1.0, max(0.0, mix_value + delta))

def draw_two_textures(prog, vao, count, tex1, tex2):
    glUniform1f(glGetUniformLocation(prog, "mixValue"), mix_value)

    glActiveTexture(GL_TEXTURE0)
    glBindTexture(GL_TEXTURE_2D, tex1)
    glUniform1i(glGetUniformLocation(prog, "tex1"), 0)

    glActiveTexture(GL_TEXTURE1)
    glBindTexture(GL_TEXTURE_2D, tex2)
    glUniform1i(glGetUniformLocation(prog, "tex2"), 1)

    glBindVertexArray(vao)
    glDrawArrays(GL_TRIANGLES, 0, count)