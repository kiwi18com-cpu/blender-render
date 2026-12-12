# Noctorium - pôster do Void: o Void (preto, contornos pontilhados brancos) visto do alto até o horizonte;
# no céu, um vórtice cósmico com raios puxando os pedaços do multiverso (modelos do Hunyuan3D) pra serem reconstruídos.
import sys, os, math, json, time, urllib.request
AQUI_P = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(AQUI_P, "..", "..", "cenas")))
from comum import *
import numpy as np
from mathutils import Vector, Matrix

T0 = time.time()
def log(*a):
    print("[%6.1fs]" % (time.time() - T0), *a, flush=True)

# ------------------------------------------------------------------ Poly Haven
PH = "/tmp/ph"
def _api(nome):
    req = urllib.request.Request(f"https://api.polyhaven.com/files/{nome}", headers={"User-Agent": "render-bot"})
    return json.load(urllib.request.urlopen(req, timeout=60))
def _pega(url, dest):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if not os.path.exists(dest):
        for i in range(3):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "render-bot"})
                with urllib.request.urlopen(req, timeout=120) as r, open(dest, "wb") as f:
                    f.write(r.read())
                break
            except Exception as e:
                log("falhou", url, e); time.sleep(2)
    return dest
# ------------------------------------------------------------------ ruído (numpy)
def _hash(ix, iy):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = h ^ (h >> 16)
    return h / 4294967296.0
def vn(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    xi = np.floor(x); yi = np.floor(y); xf = x - xi; yf = y - yi
    u = xf * xf * (3 - 2 * xf); v = yf * yf * (3 - 2 * yf)
    xi = xi.astype(np.int64); yi = yi.astype(np.int64)
    a = _hash(xi, yi); b = _hash(xi + 1, yi); c = _hash(xi, yi + 1); d = _hash(xi + 1, yi + 1)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v
def fbm(x, y, o=5):
    s = 0.0; a = .5; f = 1.0
    for i in range(o):
        s = s + a * vn(np.asarray(x) * f + i * 17.3, np.asarray(y) * f + i * 9.1); f *= 2.03; a *= .5
    return s
def ridged(x, y, o=5):
    s = 0.0; a = .5; f = 1.0
    for i in range(o):
        s = s + a * (1 - np.abs(vn(np.asarray(x) * f + i * 5.7, np.asarray(y) * f + i * 3.3) * 2 - 1)); f *= 2.1; a *= .5
    return s
def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

from mathutils import Quaternion
RNG = np.random.default_rng(23)
def R():
    return float(RNG.random())

s = preparar(1, olhar="AgX - Medium High Contrast", desfoque_mov=0)
s.render.resolution_x, s.render.resolution_y = 1080, 1920
s.view_settings.exposure = 0.4
s.cycles.max_bounces = 6
s.cycles.transparent_max_bounces = 32

CAM = Vector((0, 0, 75)); PITCH = math.radians(-5.5)
cam = camera(loc=tuple(CAM), alvo=tuple(CAM + Vector((0, math.cos(PITCH), math.sin(PITCH)))))
cam.data.sensor_fit = "VERTICAL"; cam.data.lens_unit = "FOV"; cam.data.angle = math.radians(95); cam.data.clip_end = 20000
def dirv(az, el):
    az, el = math.radians(az), math.radians(el)
    return Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
RIFT = dirv(0, 18)
CORE = CAM + RIFT * 900

def colecao_nova(nome):
    c = D.collections.new(nome); s.collection.children.link(c); return c
C_VOID = colecao_nova("void"); C_CHAO = colecao_nova("chao"); C_CEU = colecao_nova("ceu")
def pôr(ob, col):
    for c in list(ob.users_collection): c.objects.unlink(ob)
    col.objects.link(ob); return ob

# ------------------------------------------------------------------ mundo: espaço roxo/rosa com o núcleo brilhando
w = s.world; nt = w.node_tree; nt.nodes.clear()
N = nt.nodes.new; Lk = nt.links.new
out = N("ShaderNodeOutputWorld"); lp = N("ShaderNodeLightPath"); tc = N("ShaderNodeTexCoord")
amb = N("ShaderNodeBackground"); amb.inputs[0].default_value = (0.16, 0.1, 0.3, 1); amb.inputs[1].default_value = 0.35
def rampa(inp, pts, interp="LINEAR"):
    r = N("ShaderNodeValToRGB"); r.color_ramp.interpolation = interp; els = r.color_ramp.elements
    els[0].position, els[0].color = pts[0][0], (*pts[0][1], 1); els[1].position, els[1].color = pts[-1][0], (*pts[-1][1], 1)
    for p, c in pts[1:-1]:
        e = els.new(p); e.color = (*c, 1)
    Lk(inp, r.inputs["Fac"]); return r
def soma(a, b, modo="ADD", fac=1.0):
    m = N("ShaderNodeMix"); m.data_type = "RGBA"; m.blend_type = modo; m.inputs[0].default_value = fac
    Lk(a, m.inputs[6]); Lk(b, m.inputs[7]); return m.outputs[2]
sep = N("ShaderNodeSeparateXYZ"); Lk(tc.outputs["Generated"], sep.inputs[0])
mz = N("ShaderNodeMapRange"); mz.inputs[1].default_value = -0.2; mz.inputs[2].default_value = 1.0; Lk(sep.outputs["Z"], mz.inputs[0])
ceu = rampa(mz.outputs[0], [(0, (0.03, 0.025, 0.06)), (0.167, (0.2, 0.08, 0.26)), (0.25, (0.13, 0.05, 0.25)), (0.5, (0.035, 0.018, 0.09)), (1, (0.006, 0.004, 0.018))], "EASE")
nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.6; nz.inputs["Detail"].default_value = 10; nz.inputs["Distortion"].default_value = 0.6
Lk(tc.outputs["Generated"], nz.inputs["Vector"])
neb = rampa(nz.outputs["Fac"], [(0.38, (0, 0, 0)), (0.55, (0.16, 0.03, 0.18)), (0.68, (0.05, 0.12, 0.3)), (0.8, (0.35, 0.1, 0.4))], "EASE")
vor = N("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 420; Lk(tc.outputs["Generated"], vor.inputs["Vector"])
st = rampa(vor.outputs["Distance"], [(0, (5, 5, 6)), (0.045, (0, 0, 0)), (1, (0, 0, 0))])
vor2 = N("ShaderNodeTexVoronoi"); vor2.inputs["Scale"].default_value = 150; Lk(tc.outputs["Generated"], vor2.inputs["Vector"])
st2 = rampa(vor2.outputs["Distance"], [(0, (9, 8, 10)), (0.02, (0, 0, 0)), (1, (0, 0, 0))])
dp = N("ShaderNodeVectorMath"); dp.operation = "DOT_PRODUCT"; Lk(tc.outputs["Generated"], dp.inputs[0]); dp.inputs[1].default_value = tuple(RIFT)
md = N("ShaderNodeMapRange"); md.inputs[1].default_value = 0.8; md.inputs[2].default_value = 1.0; Lk(dp.outputs["Value"], md.inputs[0])
p1 = N("ShaderNodeMath"); p1.operation = "POWER"; p1.inputs[1].default_value = 6; Lk(md.outputs[0], p1.inputs[0])
p2 = N("ShaderNodeMath"); p2.operation = "POWER"; p2.inputs[1].default_value = 80; Lk(md.outputs[0], p2.inputs[0])
g1 = N("ShaderNodeMix"); g1.data_type = "RGBA"; g1.blend_type = "MULTIPLY"; g1.inputs[0].default_value = 1; Lk(p1.outputs[0], g1.inputs[6]); g1.inputs[7].default_value = (1.2, 0.45, 1.5, 1)
g2 = N("ShaderNodeMix"); g2.data_type = "RGBA"; g2.blend_type = "MULTIPLY"; g2.inputs[0].default_value = 1; Lk(p2.outputs[0], g2.inputs[6]); g2.inputs[7].default_value = (14, 12, 18, 1)
alto = N("ShaderNodeMapRange"); alto.inputs[1].default_value = -0.02; alto.inputs[2].default_value = 0.06; Lk(sep.outputs["Z"], alto.inputs[0])
estrelas = soma(st.outputs["Color"], st2.outputs["Color"])
cor = soma(ceu.outputs["Color"], soma(neb.outputs["Color"], estrelas))
cor = soma(cor, g1.outputs[2]); cor = soma(cor, g2.outputs[2])
cam_bg = N("ShaderNodeBackground"); Lk(cor, cam_bg.inputs[0])
mx_ = N("ShaderNodeMixShader"); Lk(lp.outputs["Is Camera Ray"], mx_.inputs[0]); Lk(amb.outputs[0], mx_.inputs[1]); Lk(cam_bg.outputs[0], mx_.inputs[2])
Lk(mx_.outputs[0], out.inputs["Surface"])

# luz: o núcleo do vórtice ilumina tudo de frente (contraluz), preenchimento frio por trás da câmera
sl = D.lights.new("nucleo", "SUN"); sl.energy = 2.2; sl.color = (0.9, 0.72, 1.0); sl.angle = math.radians(3)
so = D.objects.new("nucleo", sl); ligar(so); so.rotation_mode = "QUATERNION"; so.rotation_quaternion = RIFT.to_track_quat("Z", "Y")
fl = D.lights.new("preench", "SUN"); fl.energy = 0.9; fl.color = (0.55, 0.65, 1.0); fl.angle = math.radians(10)
fo = D.objects.new("preench", fl); ligar(fo); fo.rotation_mode = "QUATERNION"; fo.rotation_quaternion = dirv(180, 40).to_track_quat("Z", "Y")

# ------------------------------------------------------------------ nós de material
def no_mat(nome):
    m = D.materials.new(nome); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    return m, t, t.nodes.new, t.links.new
def polar(t, n, l):
    """r e ângulo a partir das coordenadas do objeto (plano de -1..1)."""
    tc_ = n("ShaderNodeTexCoord"); sp = n("ShaderNodeSeparateXYZ"); l(tc_.outputs["Object"], sp.inputs[0])
    cx = n("ShaderNodeCombineXYZ"); l(sp.outputs[0], cx.inputs[0]); l(sp.outputs[1], cx.inputs[1])
    ln_ = n("ShaderNodeVectorMath"); ln_.operation = "LENGTH"; l(cx.outputs[0], ln_.inputs[0])
    at = n("ShaderNodeMath"); at.operation = "ARCTAN2"; l(sp.outputs[1], at.inputs[0]); l(sp.outputs[0], at.inputs[1])
    return ln_.outputs["Value"], at.outputs[0]
def mat_op(n, l, op, a, b=None):
    m_ = n("ShaderNodeMath"); m_.operation = op
    if isinstance(a, (int, float)): m_.inputs[0].default_value = a
    else: l(a, m_.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)): m_.inputs[1].default_value = b
        else: l(b, m_.inputs[1])
    return m_.outputs[0]
def suave(n, l, x, a, b):
    m_ = n("ShaderNodeMapRange"); m_.interpolation_type = "SMOOTHSTEP"; m_.inputs[1].default_value = a; m_.inputs[2].default_value = b
    l(x, m_.inputs[0]); return m_.outputs[0]

def mat_nuvem_vortice(nome, semente, giro_k=2.4, forte=2.2):
    m, t, n, l = no_mat(nome)
    r, a = polar(t, n, l)
    lnr = mat_op(n, l, "LOGARITHM", r, 2.718)
    u = mat_op(n, l, "ADD", a, mat_op(n, l, "MULTIPLY", lnr, giro_k))
    cx = n("ShaderNodeCombineXYZ"); l(mat_op(n, l, "SINE", u), cx.inputs[0]); l(mat_op(n, l, "COSINE", u), cx.inputs[1]); l(mat_op(n, l, "MULTIPLY", r, 3.0), cx.inputs[2])
    nz_ = n("ShaderNodeTexNoise"); nz_.inputs["Scale"].default_value = 1.6; nz_.inputs["Detail"].default_value = 12; nz_.inputs["Roughness"].default_value = 0.62
    nz_.noise_dimensions = "4D"; nz_.inputs[1].default_value = semente; l(cx.outputs[0], nz_.inputs["Vector"])
    anel = mat_op(n, l, "MULTIPLY", suave(n, l, r, .1, .34), mat_op(n, l, "SUBTRACT", 1.0, suave(n, l, r, .68, 1.0)))
    dens = mat_op(n, l, "MULTIPLY", suave(n, l, nz_.outputs["Fac"], .42, .66), anel)
    brilho = mat_op(n, l, "MULTIPLY", mat_op(n, l, "POWER", mat_op(n, l, "SUBTRACT", 1.0, r), 2.2), nz_.outputs["Fac"])
    rp = n("ShaderNodeValToRGB"); els = rp.color_ramp.elements
    els[0].position = 0.0; els[0].color = (0.02, 0.01, 0.05, 1); els[1].position = 0.55; els[1].color = (1.0, 0.5, 0.95, 1)
    e = els.new(0.22); e.color = (0.22, 0.05, 0.3, 1); e = els.new(0.36); e.color = (0.75, 0.15, 0.6, 1)
    l(brilho, rp.inputs["Fac"])
    em = n("ShaderNodeEmission"); l(rp.outputs["Color"], em.inputs["Color"]); em.inputs["Strength"].default_value = forte
    tr = n("ShaderNodeBsdfTransparent"); ms = n("ShaderNodeMixShader")
    l(dens, ms.inputs[0]); l(tr.outputs[0], ms.inputs[1]); l(em.outputs[0], ms.inputs[2])
    o = n("ShaderNodeOutputMaterial"); l(ms.outputs[0], o.inputs["Surface"])
    m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    return m
def mat_bracos(nome, cor, semente, k=5.0, forte=10):
    m, t, n, l = no_mat(nome)
    r, a = polar(t, n, l)
    nz_ = n("ShaderNodeTexNoise"); nz_.inputs["Scale"].default_value = 3; nz_.noise_dimensions = "4D"; nz_.inputs[1].default_value = semente
    tc_ = n("ShaderNodeTexCoord"); l(tc_.outputs["Object"], nz_.inputs["Vector"])
    u = mat_op(n, l, "ADD", mat_op(n, l, "MULTIPLY", a, 2.0), mat_op(n, l, "MULTIPLY", mat_op(n, l, "LOGARITHM", r, 2.718), k))
    u = mat_op(n, l, "ADD", u, mat_op(n, l, "MULTIPLY", nz_.outputs["Fac"], 2.5))
    lin = mat_op(n, l, "SUBTRACT", 1.0, suave(n, l, mat_op(n, l, "ABSOLUTE", mat_op(n, l, "SINE", u)), 0.0, 0.07))
    caida = mat_op(n, l, "MULTIPLY", mat_op(n, l, "SUBTRACT", 1.0, suave(n, l, r, .05, .95)), suave(n, l, r, .03, .12))
    f = mat_op(n, l, "MULTIPLY", mat_op(n, l, "MULTIPLY", lin, caida), forte)
    em = n("ShaderNodeEmission"); em.inputs["Color"].default_value = (*cor, 1); l(f, em.inputs["Strength"])
    tr = n("ShaderNodeBsdfTransparent"); ad = n("ShaderNodeAddShader"); l(tr.outputs[0], ad.inputs[0]); l(em.outputs[0], ad.inputs[1])
    o = n("ShaderNodeOutputMaterial"); l(ad.outputs[0], o.inputs["Surface"])
    return m
def mat_clarão(nome):
    m, t, n, l = no_mat(nome)
    r, a = polar(t, n, l)
    f = mat_op(n, l, "MULTIPLY", mat_op(n, l, "POWER", mat_op(n, l, "SUBTRACT", 1.0, mat_op(n, l, "MINIMUM", r, 1.0)), 12), 16)
    em = n("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.95, 0.85, 1.0, 1); l(f, em.inputs["Strength"])
    tr = n("ShaderNodeBsdfTransparent"); ad = n("ShaderNodeAddShader"); l(tr.outputs[0], ad.inputs[0]); l(em.outputs[0], ad.inputs[1])
    o = n("ShaderNodeOutputMaterial"); l(ad.outputs[0], o.inputs["Surface"])
    return m

def plano_ceu(nome, d, ang, mat_, giro=0.0, desvio=(0, 0)):
    dirc = dirv(desvio[0], 18 + desvio[1])
    me = D.meshes.new(nome); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(mat_)
    ob = D.objects.new(nome, me); pôr(ob, C_CEU)
    sz = d * math.tan(math.radians(ang)); ob.scale = (sz, sz, 1); ob.location = CAM + dirc * d
    ob.rotation_mode = "QUATERNION"; ob.rotation_quaternion = (-dirc).to_track_quat("Z", "Y") @ Quaternion((0, 0, 1), giro)
    ob.visible_diffuse = False; ob.visible_glossy = False; ob.visible_shadow = False; ob.visible_transmission = False
    return ob

plano_ceu("nuvem_fundo", 3000, 40, mat_nuvem_vortice("nuvem_a", 1.3, 2.2, 1.6), 0.3)
plano_ceu("nuvem_meio", 2600, 30, mat_nuvem_vortice("nuvem_b", 7.7, 2.9, 2.4), 2.1, (1.5, -.5))
plano_ceu("bracos_rosa", 2400, 26, mat_bracos("br_rosa", (1.0, 0.3, 0.85), 2.0, 5.0, 9), 0.0)
plano_ceu("bracos_ciano", 2300, 22, mat_bracos("br_ciano", (0.35, 0.8, 1.0), 5.0, 4.2, 7), 1.3)
plano_ceu("clarao", 2000, 9, mat_clarão("clarao"))
log("céu pronto")

# ------------------------------------------------------------------ chão do Void
def altura(x, y):
    h = 2.5 * fbm(x / 45, y / 45, 4) + 1.2 * fbm(x / 9, y / 9, 3)
    h = h + 70 * ss(500, 1900, y) * (ridged(x / 380 + 3, y / 380, 5) - .35)
    return h
NR, NC = 460, 320
t_ = np.linspace(0, 1, NR) ** 1.0
YS = 38 * (3200 / 38) ** t_
GY = np.repeat(YS[:, None], NC, 1)
GX = (np.linspace(-1, 1, NC)[None, :]) * (GY * 0.7 + 60)
GZ = altura(GX, GY)
vs = np.stack([GX, GY, GZ], -1).reshape(-1, 3)
ii, jj = np.meshgrid(np.arange(NR - 1), np.arange(NC - 1), indexing="ij")
a_ = (ii * NC + jj).ravel()
fs = np.stack([a_, a_ + 1, a_ + NC + 1, a_ + NC], -1)
me = D.meshes.new("chao"); me.vertices.add(len(vs)); me.vertices.foreach_set("co", vs.astype(np.float32).ravel())
me.loops.add(fs.size); me.loops.foreach_set("vertex_index", fs.astype(np.int32).ravel())
me.polygons.add(len(fs)); me.polygons.foreach_set("loop_start", (np.arange(len(fs)) * 4).astype(np.int32)); me.polygons.foreach_set("loop_total", np.full(len(fs), 4, np.int32))
me.update(); me.validate()
for p in me.polygons: p.use_smooth = True

def pontilhado(t, n, l, escala, mascara_esc, forte, limiar=(.45, .62), raio=.09):
    """pontos brancos/verde-água espalhados (estilo nanquim), em coordenadas do mundo."""
    ge = n("ShaderNodeNewGeometry")
    vo = n("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = escala; vo.inputs["Randomness"].default_value = 1.0; l(ge.outputs["Position"], vo.inputs["Vector"])
    pt = mat_op(n, l, "SUBTRACT", 1.0, suave(n, l, vo.outputs["Distance"], raio * .55, raio))
    mk = n("ShaderNodeTexNoise"); mk.inputs["Scale"].default_value = mascara_esc; mk.inputs["Detail"].default_value = 3; l(ge.outputs["Position"], mk.inputs["Vector"])
    msk = suave(n, l, mk.outputs["Fac"], *limiar)
    sc = n("ShaderNodeSeparateColor"); l(vo.outputs["Color"], sc.inputs[0])
    cor = n("ShaderNodeMix"); cor.data_type = "RGBA"; l(suave(n, l, sc.outputs[0], .86, .87), cor.inputs[0])
    cor.inputs[6].default_value = (0.85, 0.92, 1.0, 1); cor.inputs[7].default_value = (0.35, 1.0, 0.8, 1)
    f = mat_op(n, l, "MULTIPLY", mat_op(n, l, "MULTIPLY", pt, msk), forte)
    return cor.outputs[2], f
def neblina(t, n, l, sup, cor=(0.035, 0.02, 0.06), dist=1600.0):
    cd = n("ShaderNodeCameraData")
    f = mat_op(n, l, "SUBTRACT", 1.0, mat_op(n, l, "EXPONENT", mat_op(n, l, "DIVIDE", mat_op(n, l, "MULTIPLY", cd.outputs["View Distance"], -1.0), dist)))
    em = n("ShaderNodeEmission"); em.inputs["Color"].default_value = (*cor, 1); em.inputs["Strength"].default_value = 1.0
    ms = n("ShaderNodeMixShader"); l(f, ms.inputs[0]); l(sup, ms.inputs[1]); l(em.outputs[0], ms.inputs[2])
    return ms.outputs[0]
def mat_void(nome, base=(0.006, 0.006, 0.01), escala=0.8, mascara=0.05, forte=5.0, limiar=(.45, .62), raio=.09):
    m, t, n, l = no_mat(nome)
    b = n("ShaderNodeBsdfPrincipled"); b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Roughness"].default_value = 1.0
    b.inputs["Specular IOR Level"].default_value = 0.0
    c, f = pontilhado(t, n, l, escala, mascara, forte, limiar, raio)
    l(c, b.inputs["Emission Color"]); l(f, b.inputs["Emission Strength"])
    o = n("ShaderNodeOutputMaterial"); l(neblina(t, n, l, b.outputs[0]), o.inputs["Surface"])
    return m
me.materials.append(mat_void("chao_void", (0.004, 0.004, 0.006), 0.5, 0.03, 1.6, (.52, .68), .09))
pôr(D.objects.new("chao", me), C_CHAO)
log("chão pronto")

# ------------------------------------------------------------------ cidade-torre do Void (silhuetas pretas)
M_VOID = mat_void("torres", (0.004, 0.004, 0.007), 0.9, 0.06, 5.0, (.42, .6), .1)
def torre(bm, x, y, z0, H, r0, n_, ponta=True):
    z = z0; r = r0
    for i in range(n_):
        h = H / n_ * (.6 + R() * .8)
        tp = R()
        if tp < .38:
            bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=r, radius2=r * (.75 + R() * .3), depth=h,
                                  matrix=Matrix.Translation((x, y, z + h / 2)))
        elif tp < .62:
            sx_, sy_ = r * (1.4 + R() * .6), r * (1.4 + R() * .6)
            bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((x, y, z + h / 2)) @ Matrix.Diagonal((sx_, sy_, h, 1)))
        elif tp < .76:
            bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1,
                                      matrix=Matrix.Translation((x, y, z + h / 2)) @ Matrix.Diagonal((r * 1.1, r * 1.1, h / 2, 1)))
        elif tp < .9:
            bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=r * 1.6, radius2=r * 1.6, depth=h * .18,
                                  matrix=Matrix.Translation((x, y, z + h * .09)))
            h = h * .18
        else:
            bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=r * .55, radius2=r * 1.05, depth=h,
                                  matrix=Matrix.Translation((x, y, z + h / 2)))
        z += h; r *= .8 + R() * .17
        if R() < .25:
            for q in range(2 + int(R() * 3)):
                an = R() * 6.28; dd = r * (1.3 + R() * .8); hh = h * (.6 + R() * 1.4)
                bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=r * .28, radius2=r * .22, depth=hh,
                                      matrix=Matrix.Translation((x + math.cos(an) * dd, y + math.sin(an) * dd, z - h + hh / 2)))
                bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=r * .34, radius2=0, depth=hh * .5,
                                      matrix=Matrix.Translation((x + math.cos(an) * dd, y + math.sin(an) * dd, z - h + hh + hh * .25)))
    if ponta:
        hh = r * (3 + R() * 4)
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=r * .7, radius2=0, depth=hh,
                              matrix=Matrix.Translation((x, y, z + hh / 2)))
    return z
def objeto_bm(nome, bm, mat_, col):
    me_ = D.meshes.new(nome); bm.to_mesh(me_); bm.free(); me_.materials.append(mat_)
    ob = D.objects.new(nome, me_); pôr(ob, col); return ob

# torre central apontando pro vórtice
SPX, SPY = 0.0, 560.0
z0 = float(altura(np.array([SPX]), np.array([SPY]))[0]) - 1
bm = bmesh.new(); topo = torre(bm, SPX, SPY, z0, 240, 19, 30)
for q in range(22):
    an = R() * 6.28; dd = 22 + R() * 50
    x, y = SPX + math.cos(an) * dd, SPY + math.sin(an) * dd * .8
    torre(bm, x, y, z0, 40 + R() * 100, 4 + R() * 6, 6 + int(R() * 6))
for q in range(6):
    an = R() * 6.28; hz = z0 + 30 + R() * 70
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((SPX + math.cos(an) * 18, SPY + math.sin(an) * 14, hz)) @ Matrix.Rotation(an, 4, "Z") @ Matrix.Diagonal((34, 2.2, 1.6, 1)))
objeto_bm("torre_central", bm, M_VOID, C_VOID)
log("torre central topo", round(topo, 1))

# cidade em volta e torres espalhadas até o horizonte
bm = bmesh.new(); cont = 0
for q in range(260):
    if q < 210:
        x = SPX + RNG.normal() * 120; y = SPY + RNG.normal() * 150
    else:
        y = 70 + R() ** 1.4 * 1500; x = (R() - .5) * 2 * (y * .62 + 20)
    if y < 55 or abs(x) > y * .66 + 30: continue
    if math.hypot(x - SPX, (y - SPY) * .8) < 45: continue
    zz = float(altura(np.array([x]), np.array([y]))[0]) - .5
    escala_ = 1 + y / 900
    perto = math.exp(-((x - SPX) ** 2 + (y - SPY) ** 2) / (2 * 160 ** 2))
    torre(bm, x, y, zz, (6 + R() ** 2 * 30 + 50 * perto * R()) * escala_, (1.4 + R() * 3) * escala_, 3 + int(R() * 5), R() < .7)
    cont += 1
objeto_bm("cidade_void", bm, M_VOID, C_VOID)
# pilares e lápides pequenas perto
bm = bmesh.new()
for q in range(450):
    y = 45 + R() ** 1.8 * 700; x = (R() - .5) * 2 * (y * .62 + 25)
    zz = float(altura(np.array([x]), np.array([y]))[0]) - .3
    h = .8 + R() * 3.5; r = .3 + R() * .9
    if R() < .5:
        bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((x, y, zz + h / 2)) @ Matrix.Rotation(R() * 3, 4, "Z") @ Matrix.Diagonal((r * 2, r * .7, h, 1)))
    else:
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10, radius1=r, radius2=r * .7, depth=h, matrix=Matrix.Translation((x, y, zz + h / 2)))
        bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=r * .8, matrix=Matrix.Translation((x, y, zz + h)))
objeto_bm("pilares_void", bm, M_VOID, C_VOID)
log("cidade do void", cont, "torres")

# partículas brancas flutuando (fantasminhas)
M_PART = D.materials.new("particula"); M_PART.use_nodes = True
bp_ = M_PART.node_tree.nodes["Principled BSDF"]; bp_.inputs["Base Color"].default_value = (0, 0, 0, 1)
bp_.inputs["Emission Color"].default_value = (0.8, 0.95, 1.0, 1); bp_.inputs["Emission Strength"].default_value = 5
bm = bmesh.new()
for q in range(1400):
    y = 50 + R() ** 1.3 * 900; x = (R() - .5) * 2 * (y * .62 + 20)
    zz = float(altura(np.array([x]), np.array([y]))[0]) + 1 + R() ** 2 * 70
    if math.hypot(x - SPX, y - SPY) < 120: zz += R() * 80
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=(.05 + R() * .12) * (1 + y / 300), matrix=Matrix.Translation((x, y, zz)))
objeto_bm("particulas", bm, M_PART, C_CHAO)

# ------------------------------------------------------------------ pedaços do multiverso (Hunyuan3D) sendo puxados pro vórtice
URL = "https://github.com/kiwi18com-cpu/blender-render/releases/download/modelos/"
def importar(nome):
    p = _pega(URL + nome, "/tmp/hy/" + nome)
    antes = set(D.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    novos = [o for o in D.objects if o not in antes]
    malhas = [o for o in novos if o.type == "MESH"]
    for o in malhas: o.data.transform(o.matrix_world)
    for o in novos:
        if o.type != "MESH": D.objects.remove(o)
    for o in malhas:
        o.parent = None; o.matrix_world = Matrix.Identity(4)
    if len(malhas) > 1:
        with bpy.context.temp_override(active_object=malhas[0], selected_editable_objects=malhas, object=malhas[0]):
            bpy.ops.object.join()
    ob = malhas[0]
    co = np.zeros(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    c = (co.min(0) + co.max(0)) / 2; k = 1.0 / float((co.max(0) - co.min(0)).max())
    ob.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation(Vector(-c)))
    for m_ in ob.data.materials:
        if m_ and m_.use_nodes:
            bb = m_.node_tree.nodes.get("Principled BSDF")
            if bb and not bb.inputs["Metallic"].is_linked: bb.inputs["Metallic"].default_value = 0.0
    pôr(ob, C_CEU); log("modelo", nome, len(ob.data.polygons)); return ob

# (az, el, distância, tamanho)
LUGARES = [(-13, 27, 330, 30), (12, 31, 380, 34), (-15, 12, 300, 22), (15, 14, 320, 24), (3, 36, 470, 28)]
PECAS = []
for i, (az, el, d, tam) in enumerate(LUGARES):
    ob = importar("pedaco_%d.glb" % (i + 1))
    ob.location = CAM + dirv(az, el) * d; ob.scale = (tam,) * 3
    ob.rotation_euler = ((R() - .5) * 1.4, (R() - .5) * 1.4, R() * 6.28)
    PECAS.append((ob, tam))
# cópias pequenas lá longe (outros pedaços de mundo chegando)
for q in range(14):
    src, _ = PECAS[q % 5]
    c_ = D.objects.new("pedaco_longe_%d" % q, src.data); pôr(c_, C_CEU)
    az = (R() - .5) * 46; el = 6 + R() * 30
    if abs(az) < 6 and el < 24: az += 12 * (1 if az >= 0 else -1)
    d = 550 + R() * 800; c_.location = CAM + dirv(az, el) * d; c_.scale = (d * (.018 + R() * .025),) * 3
    c_.rotation_euler = (R() * 6.28, R() * 6.28, R() * 6.28)
    PECAS.append((c_, c_.scale[0]))

# pedras soltas
M_PEDRA = D.materials.new("pedra"); M_PEDRA.use_nodes = True
bpd = M_PEDRA.node_tree.nodes["Principled BSDF"]; bpd.inputs["Base Color"].default_value = (0.09, 0.07, 0.08, 1); bpd.inputs["Roughness"].default_value = .9
bm = bmesh.new()
for q in range(200):
    az = (R() - .5) * 56; el = 6 + R() * 34; d = 200 + R() ** .8 * 900
    p = CAM + dirv(az, el) * d
    r = d * (.0015 + R() ** 3 * .008)
    novos = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)["verts"]
    ph = R() * 10
    for v in novos:
        k = 1 + .3 * math.sin(v.co.x * 3.1 + ph) * math.cos(v.co.y * 2.7 + ph * 1.3) + .15 * math.sin(v.co.z * 5 + ph * 2)
        v.co = Vector((v.co.x * k * r * (1 + R() * .02), v.co.y * k * r * .8, v.co.z * k * r * .7))
    rot = Matrix.Rotation(R() * 6.28, 4, "X") @ Matrix.Rotation(R() * 6.28, 4, "Z")
    bmesh.ops.transform(bm, matrix=Matrix.Translation(p) @ rot, verts=novos)
objeto_bm("pedras", bm, M_PEDRA, C_CEU)

# raios de energia do núcleo até os pedaços
M_RAIO = D.materials.new("raio"); M_RAIO.use_nodes = True
br_ = M_RAIO.node_tree.nodes["Principled BSDF"]; br_.inputs["Base Color"].default_value = (0, 0, 0, 1)
br_.inputs["Emission Color"].default_value = (1.0, 0.32, 0.88, 1); br_.inputs["Emission Strength"].default_value = 9
M_RAIO2 = M_RAIO.copy(); M_RAIO2.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (0.9, 0.85, 1.0, 1)
def raio(a, b, grossura, mat_, amp=.05, n_=60):
    cu = D.curves.new("raio", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = grossura; cu.bevel_resolution = 2
    sp = cu.splines.new("POLY"); sp.points.add(n_ - 1)
    d = b - a; L = d.length; t1 = d.normalized()
    up = Vector((0, 0, 1)); p1 = t1.cross(up).normalized(); p2 = t1.cross(p1).normalized()
    o1 = o2 = 0.0
    for i in range(n_):
        t = i / (n_ - 1)
        o1 += (R() - .5) * amp * L * .35; o2 += (R() - .5) * amp * L * .35
        k = math.sin(math.pi * t)
        p = a + d * t + (p1 * o1 + p2 * o2) * k
        sp.points[i].co = (*p, 1)
    cu.materials.append(mat_)
    ob = D.objects.new("raio", cu); pôr(ob, C_CEU); ob.visible_shadow = False
    return ob
for ob, tam in PECAS[:5]:
    alvo = ob.location
    raio(CORE, alvo, .45, M_RAIO, .05)
    raio(CORE, alvo + Vector(((R() - .5) * tam, (R() - .5) * tam, (R() - .5) * tam * .5)), .35, M_RAIO2, .08, 45)
for q in range(5):
    a_, b_ = PECAS[q][0].location, PECAS[(q + 2) % 5][0].location
    raio(a_, b_, .4, M_RAIO, .06, 50)
for ob, tam in PECAS[5:]:
    raio(CORE, ob.location, .6, M_RAIO, .05, 40)
# raio da torre central até o núcleo
raio(Vector((SPX, SPY, topo + 6)), CORE, .5, M_RAIO2, .02, 70)
M_ANEL, tn, nn, ln_ = no_mat("anel")
ge_ = nn("ShaderNodeNewGeometry"); vo_ = nn("ShaderNodeTexVoronoi"); vo_.inputs["Scale"].default_value = 0.35; vo_.inputs["Randomness"].default_value = 1
ln_(ge_.outputs["Position"], vo_.inputs["Vector"])
pt_ = mat_op(nn, ln_, "SUBTRACT", 1.0, suave(nn, ln_, vo_.outputs["Distance"], .12, .28))
em_ = nn("ShaderNodeEmission"); em_.inputs["Color"].default_value = (0.85, 0.9, 1.0, 1); ln_(mat_op(nn, ln_, "MULTIPLY", pt_, 7.0), em_.inputs["Strength"])
tr_ = nn("ShaderNodeBsdfTransparent"); ad_ = nn("ShaderNodeAddShader"); ln_(tr_.outputs[0], ad_.inputs[0]); ln_(em_.outputs[0], ad_.inputs[1])
ln_(ad_.outputs[0], nn("ShaderNodeOutputMaterial").inputs["Surface"])
bm = bmesh.new()
RA = 900 * math.tan(math.radians(17))
for q in range(6):
    rr = RA * (1 + q * .012); esp = 5 + q
    bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=False, segments=160, radius1=rr, radius2=rr + esp, depth=esp * .4, matrix=Matrix.Translation((0, 0, q * .8)))
an_ = objeto_bm("anel", bm, M_ANEL, C_CEU)
an_.location = CORE; an_.rotation_mode = "QUATERNION"
an_.rotation_quaternion = (-RIFT).to_track_quat("Z", "Y") @ Quaternion((1, 0, 0), math.radians(62))
an_.visible_diffuse = False; an_.visible_glossy = False; an_.visible_shadow = False
log("céu montado")

# ------------------------------------------------------------------ contorno pontilhado (Freestyle) só nas silhuetas do Void, numa camada separada
vlA = s.view_layers[0]; vlA.name = "cena"; vlA.use_freestyle = False
vlB = s.view_layers.new("linhas")
vlB.samples = 1
for lc in vlB.layer_collection.children:
    if lc.name == "ceu": lc.exclude = True
s.render.use_freestyle = True; s.render.line_thickness_mode = "ABSOLUTE"; s.render.line_thickness = 1.0
vlB.use_freestyle = True
fsets = vlB.freestyle_settings; fsets.as_render_pass = True; fsets.crease_angle = math.radians(140)
for ls_ in list(fsets.linesets): fsets.linesets.remove(ls_)
lst = fsets.linesets.new("void")
lst.select_by_collection = True; lst.collection = C_VOID
lst.select_silhouette = True; lst.select_border = True; lst.select_crease = True; lst.select_external_contour = True
sty = lst.linestyle
sty.color = (0.88, 0.94, 1.0); sty.thickness = 1.6; sty.alpha = 1.0
sty.use_dashed_line = True; sty.dash1 = 2; sty.gap1 = 3
am = sty.alpha_modifiers.new("dist", "DISTANCE_FROM_CAMERA"); am.range_min = 80; am.range_max = 1700; am.invert = True
tm = sty.thickness_modifiers.new("dist", "DISTANCE_FROM_CAMERA"); tm.range_min = 80; tm.range_max = 1400; tm.invert = True; tm.value_min = 0.6; tm.value_max = 1.4

# ------------------------------------------------------------------ compositor
s.use_nodes = True
ct = s.node_tree; ct.nodes.clear()
rl = ct.nodes.new("CompositorNodeRLayers"); rl.layer = "cena"
rl2 = ct.nodes.new("CompositorNodeRLayers"); rl2.layer = "linhas"
comp = ct.nodes.new("CompositorNodeComposite")
ao = ct.nodes.new("CompositorNodeAlphaOver"); ao.use_premultiply = False
ct.links.new(rl.outputs["Image"], ao.inputs[1]); ct.links.new(rl2.outputs["Freestyle"], ao.inputs[2])
gs = ct.nodes.new("CompositorNodeGlare"); gs.glare_type = "STREAKS"; gs.quality = "HIGH"; gs.threshold = 12; gs.streaks = 6; gs.angle_offset = math.radians(10); gs.fade = .92; gs.mix = -.4
ct.links.new(ao.outputs["Image"], gs.inputs["Image"])
gl = ct.nodes.new("CompositorNodeGlare"); gl.glare_type = "FOG_GLOW"; gl.quality = "HIGH"; gl.threshold = 1.4; gl.size = 9; gl.mix = -0.45
ct.links.new(gs.outputs["Image"], gl.inputs["Image"])
ld = ct.nodes.new("CompositorNodeLensdist"); ld.use_fit = True; ld.inputs["Dispersion"].default_value = 0.01
ct.links.new(gl.outputs["Image"], ld.inputs["Image"])
cb = ct.nodes.new("CompositorNodeColorBalance"); cb.correction_method = "LIFT_GAMMA_GAIN"
cb.lift = (0.98, 0.97, 1.05); cb.gamma = (1.0, 0.99, 1.03); cb.gain = (1.04, 1.0, 1.02)
ct.links.new(ld.outputs["Image"], cb.inputs["Image"]); ct.links.new(cb.outputs["Image"], comp.inputs["Image"])

log("cena pronta; renderizando")
renderizar()
