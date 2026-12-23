import math
import ctypes
import numpy as np
import glfw
from OpenGL.GL import *
import two_textures
import circle

#Шейдеры
vert_tetra = """
#version 330 core
layout(location=0) in vec3 pos;
layout(location=1) in vec3 color;
uniform mat4 model;
uniform mat4 vp;
uniform vec3 offset;
out vec3 vColor;
void main() {
    vColor = color;
    vec4 world = model * vec4(pos, 1.0);
    world.xyz += offset;
    gl_Position = vp * world;
}
"""
frag_tetra = """
#version 330 core
in vec3 vColor;
out vec4 color;
void main() { color = vec4(vColor, 1.0); }
"""

vert_cube = """
#version 330 core
layout(location=0) in vec3 pos;
layout(location=1) in vec3 color;
layout(location=2) in vec2 uv;
uniform mat4 model;
uniform mat4 vp;
out vec3 vColor;
out vec2 vUV;
void main() {
    vColor = color;
    vUV = uv;
    gl_Position = vp * model * vec4(pos, 1.0);
}
"""
frag_cube = """
#version 330 core
in vec3 vColor;
in vec2 vUV;
uniform sampler2D tex;
uniform float mixValue;
out vec4 color;
void main() {
    vec3 t = texture(tex, vUV).rgb;
    color = vec4(mix(vColor, t, mixValue), 1.0);
}
"""

#Сборка шейдеров
def make_program(vert_src, frag_src):
    vs = glCreateShader(GL_VERTEX_SHADER)
    glShaderSource(vs, vert_src)
    glCompileShader(vs)
    if not glGetShaderiv(vs, GL_COMPILE_STATUS):
        print(glGetShaderInfoLog(vs).decode())

    fs = glCreateShader(GL_FRAGMENT_SHADER)
    glShaderSource(fs, frag_src)
    glCompileShader(fs)
    if not glGetShaderiv(fs, GL_COMPILE_STATUS):
        print(glGetShaderInfoLog(fs).decode())

    prog = glCreateProgram()
    glAttachShader(prog, vs)
    glAttachShader(prog, fs)
    glLinkProgram(prog)
    if not glGetProgramiv(prog, GL_LINK_STATUS):
        print(glGetProgramInfoLog(prog).decode())
    return prog

#Матрицы
def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1,0,0,0],[0,c,-s,0],[0,s,c,0],[0,0,0,1]], np.float32)

def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c,0,s,0],[0,1,0,0],[-s,0,c,0],[0,0,0,1]], np.float32)

def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c,-s,0,0],[s,c,0,0],[0,0,1,0],[0,0,0,1]], np.float32)

def move(x, y, z):
    m = np.eye(4, dtype=np.float32)
    m[0,3], m[1,3], m[2,3] = x, y, z
    return m

def perspective(fov, aspect):
    f = 1.0 / math.tan(math.radians(fov) / 2)
    near, far = 0.1, 100.0
    m = np.zeros((4,4), np.float32)
    m[0,0] = f / aspect
    m[1,1] = f
    m[2,2] = (far + near) / (near - far)
    m[2,3] = 2 * far * near / (near - far)
    m[3,2] = -1
    return m

def set_matrix(prog, name, m):
    loc = glGetUniformLocation(prog, name)
    glUniformMatrix4fv(loc, 1, GL_TRUE, m)

#Геометрия
def make_tetra():
    s = 0.6
    v = [(s,s,s),(s,-s,-s),(-s,s,-s),(-s,-s,s)]
    col = [(1,0,0),(0,1,0),(0,0,1),(1,1,0)]
    faces = [(0,1,2),(0,3,1),(0,2,3),(1,3,2)]
    data = []
    for f in faces:
        for i in f:
            data += [*v[i], *col[i]]
    return data

def make_cube():
    s = 0.7
    faces = [
        ((-s,-s,s),(s,-s,s),(s,s,s),(-s,s,s),(0.9,0.2,0.2)),
        ((s,-s,-s),(-s,-s,-s),(-s,s,-s),(s,s,-s),(0.2,0.8,0.3)),
        ((-s,s,s),(s,s,s),(s,s,-s),(-s,s,-s),(0.2,0.4,0.9)),
        ((-s,-s,-s),(s,-s,-s),(s,-s,s),(-s,-s,s),(0.9,0.8,0.2)),
        ((s,-s,s),(s,-s,-s),(s,s,-s),(s,s,s),(0.8,0.3,0.8)),
        ((-s,-s,-s),(-s,-s,s),(-s,s,s),(-s,s,-s),(0.3,0.8,0.8)),
    ]
    uv = [(0,0),(1,0),(1,1),(0,1)]
    data = []
    for a,b,c,d,col in faces:
        corners = (a,b,c,d)
        for k in (0,1,2,0,2,3):
            data += [*corners[k], *col, *uv[k]]
    return data

def make_texture():
    n, px = 8, 16
    img = np.zeros((n*px, n*px, 3), np.uint8)
    for i in range(n):
        for j in range(n):
            if (i+j) % 2 == 0:
                img[i*px:(i+1)*px, j*px:(j+1)*px] = (255,170,60)
            else:
                img[i*px:(i+1)*px, j*px:(j+1)*px] = (250,250,250)
    tex = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tex)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, n*px, n*px, 0, GL_RGB, GL_UNSIGNED_BYTE, img)
    return tex

#VBO+VAO
def make_buffer(data, attrs):
    stride = sum(a[1] for a in attrs)
    arr = np.array(data, np.float32)
    vao = glGenVertexArrays(1)
    vbo = glGenBuffers(1)
    glBindVertexArray(vao)
    glBindBuffer(GL_ARRAY_BUFFER, vbo)
    glBufferData(GL_ARRAY_BUFFER, arr.nbytes, arr, GL_STATIC_DRAW)
    for loc, size, off in attrs:
        glVertexAttribPointer(loc, size, GL_FLOAT, GL_FALSE, stride*4, ctypes.c_void_p(off*4))
        glEnableVertexAttribArray(loc)
    glBindVertexArray(0)
    return vao, len(data) // stride

scene = 1
offset = np.zeros(3, np.float32)
mix_value = 0.5

def on_key(win, key, scancode, action, mods):
    global scene, mix_value
    if action != glfw.PRESS and action != glfw.REPEAT:
        return
    if key == glfw.KEY_1:
        scene = 1
    elif key == glfw.KEY_2:
        scene = 2
    elif key == glfw.KEY_3:
        scene = 3
    elif key == glfw.KEY_4:
        scene = 4
    elif scene == 1:
        if key == glfw.KEY_LEFT:  offset[0] -= 0.1
        if key == glfw.KEY_RIGHT: offset[0] += 0.1
        if key == glfw.KEY_DOWN:  offset[1] -= 0.1
        if key == glfw.KEY_UP:    offset[1] += 0.1
        if key == glfw.KEY_W:     offset[2] += 0.1
        if key == glfw.KEY_S:     offset[2] -= 0.1
        if key == glfw.KEY_R:     offset[:] = 0
    elif scene == 2:
        if key == glfw.KEY_MINUS: mix_value = max(0.0, mix_value - 0.05)
        if key == glfw.KEY_EQUAL: mix_value = min(1.0, mix_value + 0.05)
    elif scene == 3:
        if key == glfw.KEY_MINUS: two_textures.change_mix(-0.05)
        if key == glfw.KEY_EQUAL: two_textures.change_mix(0.05)
    elif scene == 4:
        if key == glfw.KEY_LEFT:  circle.change_scale(0, -0.1)
        if key == glfw.KEY_RIGHT: circle.change_scale(0,  0.1)
        if key == glfw.KEY_DOWN:  circle.change_scale(1, -0.1)
        if key == glfw.KEY_UP:    circle.change_scale(1,  0.1)
        if key == glfw.KEY_Q:     circle.change_scale(2, -0.1)
        if key == glfw.KEY_E:     circle.change_scale(2,  0.1)
        if key == glfw.KEY_R:     circle.reset_scale()

def main():
    glfw.init()
    glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
    glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
    glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
    win = glfw.create_window(960, 600, "Lab 12", None, None)
    glfw.make_context_current(win)
    glEnable(GL_DEPTH_TEST)
    glClearColor(0.06, 0.06, 0.09, 1.0)
    glfw.set_key_callback(win, on_key)

    prog_t = make_program(vert_tetra, frag_tetra)
    prog_c = make_program(vert_cube, frag_cube)
    prog_two = make_program(two_textures.vert_two, two_textures.frag_two)
    prog_circle = make_program(circle.vert_circle, circle.frag_circle)

    vao_t, count_t = make_buffer(make_tetra(), [(0,3,0),(1,3,3)])
    vao_c, count_c = make_buffer(make_cube(),  [(0,3,0),(1,3,3),(2,2,6)])
    vao_circle, count_circle = make_buffer(circle.make_circle(), [(0,3,0),(1,3,3)])
    tex = make_texture()
    tex1, tex2 = two_textures.make_two_textures()

    view = move(0, 0, -3.2)

    while not glfw.window_should_close(win):
        glfw.poll_events()
        w, h = glfw.get_framebuffer_size(win)
        glViewport(0, 0, w, h)
        vp = perspective(50, w / max(h, 1)) @ view
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        if scene == 1:
            model = rot_y(math.radians(22)) @ rot_x(math.radians(12)) @ rot_z(math.radians(-37)) @ rot_x(math.radians(-90))
            glUseProgram(prog_t)
            set_matrix(prog_t, "model", model)
            set_matrix(prog_t, "vp", vp)
            glUniform3fv(glGetUniformLocation(prog_t, "offset"), 1, offset)
            glBindVertexArray(vao_t)
            glDrawArrays(GL_TRIANGLES, 0, count_t)
            glfw.set_window_title(win, f"Lab 12 [1] tetra offset={offset}")
        elif scene == 2:
            model = rot_x(math.radians(20)) @ rot_y(math.radians(-30))
            glUseProgram(prog_c)
            set_matrix(prog_c, "model", model)
            set_matrix(prog_c, "vp", vp)
            glUniform1f(glGetUniformLocation(prog_c, "mixValue"), mix_value)
            glActiveTexture(GL_TEXTURE0)
            glBindTexture(GL_TEXTURE_2D, tex)
            glUniform1i(glGetUniformLocation(prog_c, "tex"), 0)
            glBindVertexArray(vao_c)
            glDrawArrays(GL_TRIANGLES, 0, count_c)
            glfw.set_window_title(win, f"Lab 12 [2] cube mix={mix_value:.2f}")
        elif scene == 3:
            model = rot_x(math.radians(20)) @ rot_y(math.radians(-30))
            glUseProgram(prog_two)
            set_matrix(prog_two, "model", model)
            set_matrix(prog_two, "vp", vp)
            two_textures.draw_two_textures(prog_two, vao_c, count_c, tex1, tex2)
            glfw.set_window_title(win, f"Lab 12 [3] two textures mix={two_textures.mix_value:.2f}")
        elif scene == 4:
            model = rot_x(math.radians(55)) @ rot_y(math.radians(-35))
            glUseProgram(prog_circle)
            set_matrix(prog_circle, "model", model)
            set_matrix(prog_circle, "vp", vp)
            circle.draw_circle(prog_circle, vao_circle, count_circle)
            glfw.set_window_title(win, f"Lab 12 [4] circle scale={circle.scale}")

        glfw.swap_buffers(win)

    glfw.terminate()

main()