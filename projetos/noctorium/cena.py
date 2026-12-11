# Noctorium: a logo do Roblox (quadrado inclinado com furo) feita de vários mapas encaixados,
# vista de cima, flutuando no espaço. Texturas e árvores reais do Poly Haven (CC0); construções em "parts" estilo Roblox.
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
_TEX = {}
def tex_img(nome, res="1k"):
    """Imagem difusa de uma textura do Poly Haven (ou None)."""
    if nome in _TEX:
        return _TEX[nome]
    img = None
    try:
        f = _api(nome)
        d = f["Diffuse"][res]
        fmt = "jpg" if "jpg" in d else list(d)[0]
        p = _pega(d[fmt]["url"], f"{PH}/{nome}/{os.path.basename(d[fmt]['url'])}")
        img = D.images.load(p, check_existing=True)
    except Exception as e:
        log("textura falhou", nome, e)
    _TEX[nome] = img
    return img

def modelo(nome, altura, res="1k"):
    """Importa um modelo do Poly Haven, junta numa malha só, base no chão e altura dada. Fica fora da cena (só pra instanciar)."""
    try:
        f = _api(nome)["gltf"]
        g = f.get(res, f.get("2k"))["gltf"]
        pasta = f"{PH}/{nome}"
        principal = _pega(g["url"], os.path.join(pasta, os.path.basename(g["url"])))
        for rel, info in g.get("include", {}).items():
            _pega(info["url"], os.path.join(pasta, rel))
        antes = set(D.objects)
        bpy.ops.import_scene.gltf(filepath=principal)
        novos = [o for o in D.objects if o not in antes]
        malhas = [o for o in novos if o.type == "MESH"]
        for o in malhas:
            o.data = o.data.copy() if o.data.users > 1 else o.data
            o.data.transform(o.matrix_world)
            o.parent = None
            o.matrix_world = Matrix.Identity(4)
        for o in novos:
            if o.type != "MESH":
                D.objects.remove(o, do_unlink=True)
        bpy.ops.object.select_all(action="DESELECT")
        for o in malhas:
            o.select_set(True)
        bpy.context.view_layer.objects.active = malhas[0]
        if len(malhas) > 1:
            bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        LIM = 250000
        nv = len(ob.data.vertices)
        if nv > LIM:
            md = ob.modifiers.new("dec", "DECIMATE"); md.ratio = LIM / nv; md.use_collapse_triangulate = True
            dg = bpy.context.evaluated_depsgraph_get()
            novo = D.meshes.new_from_object(ob.evaluated_get(dg))
            ob.modifiers.clear(); velho = ob.data; ob.data = novo; D.meshes.remove(velho)
            log("reduzido", nome, nv, "->", len(ob.data.vertices))
        co = np.zeros(len(ob.data.vertices) * 3, dtype=np.float32); ob.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        vs = None
        mn = Vector(co.min(0).tolist()); mx = Vector(co.max(0).tolist())
        k = altura / max(mx.z - mn.z, 1e-6)
        ob.data.transform(Matrix.Translation((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)))
        ob.data.transform(Matrix.Scale(k, 4))
        ob.name = nome
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        log("modelo", nome, len(ob.data.vertices), "vertices")
        return ob
    except Exception as e:
        log("modelo falhou", nome, e)
        return None

def colecao(nome, objs):
    c = D.collections.new(nome)
    for o in objs:
        if o is not None and o.name not in c.objects:
            c.objects.link(o)
    return c if len(c.objects) else None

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

RNG = np.random.default_rng(137)
def R():
    return float(RNG.random())

# ------------------------------------------------------------------ cena
s = preparar(1, olhar="AgX - Medium High Contrast", desfoque_mov=0)
s.render.resolution_x, s.render.resolution_y = 1080, 1920
s.cycles.volume_bounces = 1
s.cycles.volume_step_rate = 2.0
s.cycles.transparent_max_bounces = 24
s.cycles.max_bounces = 8
s.view_settings.exposure = 0.8

# mundo: espaço (estrelas e poeira só pra câmera; luz ambiente azulada fraca)
w = s.world; nt = w.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputWorld")
lp = nt.nodes.new("ShaderNodeLightPath")
amb = nt.nodes.new("ShaderNodeBackground"); amb.inputs[0].default_value = (0.22, 0.3, 0.55, 1); amb.inputs[1].default_value = 0.6
tc = nt.nodes.new("ShaderNodeTexCoord")
vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 380; vor.feature = "F1"
vor2 = nt.nodes.new("ShaderNodeTexVoronoi"); vor2.inputs["Scale"].default_value = 140; vor2.feature = "F1"
nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"]); nt.links.new(tc.outputs["Generated"], vor2.inputs["Vector"])
def rampa(inp, pts, interp="LINEAR"):
    r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.interpolation = interp
    els = r.color_ramp.elements
    els[0].position, els[0].color = pts[0][0], (*pts[0][1], 1)
    els[1].position, els[1].color = pts[-1][0], (*pts[-1][1], 1)
    for p, c in pts[1:-1]:
        e = els.new(p); e.color = (*c, 1)
    nt.links.new(inp, r.inputs["Fac"]); return r
st1 = rampa(vor.outputs["Distance"], [(0, (6, 6, 7)), (0.05, (0, 0, 0)), (1, (0, 0, 0))])
st2 = rampa(vor2.outputs["Distance"], [(0, (9, 8, 7)), (0.02, (0, 0, 0)), (1, (0, 0, 0))])
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.2; nz.inputs["Detail"].default_value = 8
nt.links.new(tc.outputs["Generated"], nz.inputs["Vector"])
neb = rampa(nz.outputs["Fac"], [(0.4, (0.0, 0.0, 0.002)), (0.65, (0.012, 0.007, 0.028)), (0.9, (0.03, 0.035, 0.08))], "EASE")
mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1
vor3 = nt.nodes.new("ShaderNodeTexVoronoi"); vor3.inputs["Scale"].default_value = 45; nt.links.new(tc.outputs["Generated"], vor3.inputs["Vector"])
pick = rampa(vor3.outputs["Color"], [(0, (0.3, 0.3, 0.3)), (1, (1, 1, 1))])
nt.links.new(st2.outputs["Color"], mul.inputs[6]); nt.links.new(pick.outputs["Color"], mul.inputs[7])
s1 = nt.nodes.new("ShaderNodeMix"); s1.data_type = "RGBA"; s1.blend_type = "ADD"; s1.inputs[0].default_value = 1
nt.links.new(st1.outputs["Color"], s1.inputs[6]); nt.links.new(mul.outputs[2], s1.inputs[7])
s2 = nt.nodes.new("ShaderNodeMix"); s2.data_type = "RGBA"; s2.blend_type = "ADD"; s2.inputs[0].default_value = 1
nt.links.new(s1.outputs[2], s2.inputs[6]); nt.links.new(neb.outputs["Color"], s2.inputs[7])
cam_bg = nt.nodes.new("ShaderNodeBackground"); nt.links.new(s2.outputs[2], cam_bg.inputs[0])
mx_ = nt.nodes.new("ShaderNodeMixShader")
nt.links.new(lp.outputs["Is Camera Ray"], mx_.inputs[0]); nt.links.new(amb.outputs[0], mx_.inputs[1]); nt.links.new(cam_bg.outputs[0], mx_.inputs[2])
nt.links.new(mx_.outputs[0], out.inputs["Surface"])

# luz de cinema: sol dourado baixo (chave), contorno azul do lado oposto, toque rosa vindo do espaço
sl = D.lights.new("sol", "SUN"); sl.energy = 7.0; sl.angle = math.radians(1.2); sl.color = (1.0, 0.74, 0.48)
so = D.objects.new("sol", sl); ligar(so); so.rotation_euler = (math.radians(64), 0, math.radians(-128))
fl = D.lights.new("contorno", "SUN"); fl.energy = 1.6; fl.color = (0.38, 0.6, 1.0); fl.angle = math.radians(6)
fo = D.objects.new("contorno", fl); ligar(fo); fo.rotation_euler = (math.radians(70), 0, math.radians(55))
kl = D.lights.new("espaco_rosa", "SUN"); kl.energy = 0.6; kl.color = (0.95, 0.45, 1.0); kl.angle = math.radians(15)
ko = D.objects.new("espaco_rosa", kl); ligar(ko); ko.rotation_euler = (math.radians(55), 0, math.radians(150))

# câmera de cima, descendo
cam = camera(loc=(0, -6.5, 27), alvo=(0, 0.6, 0))
cam.data.sensor_fit = "VERTICAL"; cam.data.lens_unit = "FOV"; cam.data.angle = math.radians(40)

# ------------------------------------------------------------------ materiais
_PL = {}
def plast(cor, rug=0.42, emis=0.0):
    k = (tuple(round(c, 3) for c in cor), rug, emis)
    if k not in _PL:
        _PL[k] = mat("pl_%d" % len(_PL), cor=cor, rug=rug, coat=0.12, emis=cor if emis else None, forca=emis)
    return _PL[k]

def _tex_layer(nt, coord, nome, escala, giro):
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (escala, escala, escala)
    mp.inputs["Rotation"].default_value = (0, 0, giro)
    nt.links.new(coord, mp.inputs["Vector"])
    it = nt.nodes.new("ShaderNodeTexImage"); it.image = tex_img(nome); it.projection = "BOX"; it.projection_blend = 0.25
    nt.links.new(mp.outputs["Vector"], it.inputs["Vector"])
    return it.outputs["Color"]

def mix_rgb(nt, fac, a, b, modo="MIX"):
    m = nt.nodes.new("ShaderNodeMix"); m.data_type = "RGBA"; m.blend_type = modo
    if isinstance(fac, (int, float)): m.inputs[0].default_value = fac
    else: nt.links.new(fac, m.inputs[0])
    if isinstance(a, tuple): m.inputs[6].default_value = (*a, 1)
    else: nt.links.new(a, m.inputs[6])
    if isinstance(b, tuple): m.inputs[7].default_value = (*b, 1)
    else: nt.links.new(b, m.inputs[7])
    return m.outputs[2]

def mat_terreno(nome, A, B=None, C=None, tintA=(1, 1, 1), tintB=(1, 1, 1), tintC=(1, 1, 1), escala=3.0,
                rugA=0.9, rugB=0.9, rugC=0.9, emisC=None, usa_cor=False, fundo_agua=(0.05, 0.22, 0.32), bump=0.35):
    """Até 3 texturas reais misturadas pelo atributo 'mask' (R = camada B, G = camada C, B = profundidade d'água)."""
    m = D.materials.new(nome); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); co = tc.outputs["Object"]
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "mask"
    sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(at.outputs["Color"], sp.inputs[0])
    g = R() * 6
    cA = mix_rgb(nt, 1, _tex_layer(nt, co, A, escala, g), tintA, "MULTIPLY")
    col = cA
    rug = nt.nodes.new("ShaderNodeMix"); rug.data_type = "FLOAT"; rug.inputs[2].default_value = rugA; rug.inputs[3].default_value = rugB
    nt.links.new(sp.outputs[0], rug.inputs[0])
    rg = rug.outputs[0]
    if B:
        cB = mix_rgb(nt, 1, _tex_layer(nt, co, B, escala * 1.1, g + 1), tintB, "MULTIPLY")
        col = mix_rgb(nt, sp.outputs[0], col, cB)
    if C:
        cC = mix_rgb(nt, 1, _tex_layer(nt, co, C, escala * .9, g + 2), tintC, "MULTIPLY")
        col = mix_rgb(nt, sp.outputs[1], col, cC)
        r2 = nt.nodes.new("ShaderNodeMix"); r2.data_type = "FLOAT"; r2.inputs[3].default_value = rugC
        nt.links.new(sp.outputs[1], r2.inputs[0]); nt.links.new(rg, r2.inputs[2]); rg = r2.outputs[0]
    if usa_cor:
        ca = nt.nodes.new("ShaderNodeAttribute"); ca.attribute_name = "cor"
        col = mix_rgb(nt, 1, col, ca.outputs["Color"], "MULTIPLY")
        col = mix_rgb(nt, 1, col, (2.2, 2.2, 2.2), "MULTIPLY")
    # fundo debaixo d'água: escurece e azula
    agua = mix_rgb(nt, 1, col, fundo_agua, "MULTIPLY")
    col = mix_rgb(nt, sp.outputs[2], col, agua)
    nt.links.new(col, b.inputs["Base Color"]); nt.links.new(rg, b.inputs["Roughness"])
    bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(cA, bw.inputs[0])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.01
    nt.links.new(bw.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    if emisC:
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60; nz.inputs["Detail"].default_value = 6
        nt.links.new(co, nz.inputs["Vector"])
        rp = nt.nodes.new("ShaderNodeValToRGB")
        rp.color_ramp.elements[0].position = .35; rp.color_ramp.elements[0].color = (*[c * .15 for c in emisC], 1)
        rp.color_ramp.elements[1].position = .7; rp.color_ramp.elements[1].color = (*emisC, 1)
        nt.links.new(nz.outputs["Fac"], rp.inputs["Fac"])
        nt.links.new(rp.outputs["Color"], b.inputs["Emission Color"])
        mulf = nt.nodes.new("ShaderNodeMath"); mulf.operation = "MULTIPLY"; mulf.inputs[1].default_value = 14
        nt.links.new(sp.outputs[1], mulf.inputs[0]); nt.links.new(mulf.outputs[0], b.inputs["Emission Strength"])
    return m

def mat_parede(nome, tint=(1, 1, 1)):
    m = D.materials.new(nome); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); co = tc.outputs["Object"]
    terra = mix_rgb(nt, 1, _tex_layer(nt, co, "dirt", 6, 0), (0.75, 0.62, 0.5), "MULTIPLY")
    rocha = mix_rgb(nt, 1, _tex_layer(nt, co, "cliff_side", 3, 0), tint, "MULTIPLY")
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "prof"
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.05; mr.inputs[2].default_value = 0.25
    nt.links.new(at.outputs["Fac"], mr.inputs[0])
    col = mix_rgb(nt, mr.outputs[0], terra, rocha)
    esc = nt.nodes.new("ShaderNodeMapRange"); esc.inputs[3].default_value = 1; esc.inputs[4].default_value = 0.35
    nt.links.new(at.outputs["Fac"], esc.inputs[0])
    col2 = nt.nodes.new("ShaderNodeMix"); col2.data_type = "RGBA"; col2.blend_type = "MULTIPLY"
    nt.links.new(esc.outputs[0], col2.inputs[0]); nt.links.new(col, col2.inputs[6]); col2.inputs[7].default_value = (0, 0, 0, 1)
    nt.links.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.95
    bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(rocha, bw.inputs[0])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.02
    nt.links.new(bw.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m

def mat_agua():
    m = D.materials.new("agua"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.05, 0.42, 0.55, 1)
    b.inputs["Roughness"].default_value = 0.04
    b.inputs["Transmission Weight"].default_value = 0.85
    b.inputs["IOR"].default_value = 1.33
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 40; nz.inputs["Detail"].default_value = 6
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12; bp.inputs["Distance"].default_value = 0.005
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m

def mat_baseplate():
    """Baseplate clássico do Roblox: cinza com pinos."""
    m = D.materials.new("baseplate"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.2, 0.21, 0.23, 1); b.inputs["Roughness"].default_value = 0.5
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (90, 90, 90)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = "2D"; vo.inputs["Randomness"].default_value = 0
    nt.links.new(mp.outputs["Vector"], vo.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeMapRange"); rp.inputs[1].default_value = 0.22; rp.inputs[2].default_value = 0.3; rp.inputs[3].default_value = 1; rp.inputs[4].default_value = 0
    nt.links.new(vo.outputs["Distance"], rp.inputs[0])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.004
    nt.links.new(rp.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m

def mat_nuvem(densidade=6.0, cor=(1, 1, 1)):
    m = D.materials.new("nuvem"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    v = nt.nodes.new("ShaderNodeVolumePrincipled"); v.inputs["Color"].default_value = (*cor, 1); v.inputs["Anisotropy"].default_value = 0.35
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.6; nz.inputs["Detail"].default_value = 10; nz.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    gr = nt.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "QUADRATIC_SPHERE"
    nt.links.new(tc.outputs["Object"], gr.inputs["Vector"])
    mm = nt.nodes.new("ShaderNodeMath"); mm.operation = "MULTIPLY"
    nt.links.new(nz.outputs["Fac"], mm.inputs[0]); nt.links.new(gr.outputs["Fac"], mm.inputs[1])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.16; mr.inputs[2].default_value = 0.42; mr.inputs[4].default_value = densidade
    nt.links.new(mm.outputs[0], mr.inputs[0]); nt.links.new(mr.outputs[0], v.inputs["Density"])
    nt.links.new(v.outputs[0], o.inputs["Volume"])
    return m

def mat_lava_luz(cor=(1, 0.35, 0.05), forca=10):
    return luz_pura("lava_%d" % len(D.materials), cor, forca)

# ------------------------------------------------------------------ peças (parts) estilo Roblox
def part(x, y, z, dx, dy, dz, m, giro=0.0, pai=None, raio=0.003):
    ob = caixa("p", dx, dy, dz, raio=min(raio, dx * .3, dy * .3, dz * .3), seg=2, mat=m, loc=(x, y, z + dz / 2), rot=(0, 0, giro), pai=pai)
    return ob
def cil(x, y, z, r, h, m, pai=None, seg=16, r2=None):
    me = D.meshes.new("c"); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = D.objects.new("c", me); ligar(ob); me.materials.append(m)
    ob.location = (x, y, z + h / 2)
    if pai: ob.parent = pai
    return ob
def cone(x, y, z, r, h, m, pai=None, seg=16):
    return cil(x, y, z, r, h, m, pai, seg, r2=0.0)

# ------------------------------------------------------------------ forma da logo e placas
HS, HH, STEP = 4.0, 1.0, 0.02
EXT = HS + 0.6
n = int(math.ceil(EXT * 2 / STEP)); X0 = -EXT
ci = (np.arange(n) + .5) * STEP + X0
CX, CY = np.meshgrid(ci, ci, indexing="ij")   # CX[i,j] = x da célula i, CY = y da célula j

def dentro(x, y):
    m = np.maximum(np.abs(x), np.abs(y))
    return (m + (fbm(x * 1.6 + 11, y * 1.6 + 5, 4) - .5) * .2 < HS) & (m + (fbm(x * 2.4 + 3, y * 2.4, 4) - .5) * .12 > HH)

MAPAS = ["floresta", "neve", "deserto", "praia", "cidade", "terror", "obby", "castelo", "lava", "outono", "campo", "void",
         "praia", "floresta", "neve", "cidade"]
seeds = []
for a in range(4):
    for b_ in range(4):
        seeds.append(dict(x=-HS + (a + .5) * 2 + (R() - .5) * 1.2, y=-HS + (b_ + .5) * 2 + (R() - .5) * 1.2, big=True))
ordem = list(MAPAS); RNG.shuffle(ordem)
for k, sd in enumerate(seeds):
    sd["b"] = ordem[k]; sd["base"] = (R() - .5) * .2
def pai_de(x, y):
    return min((sd for sd in seeds if sd["big"]), key=lambda sd: (sd["x"] - x) ** 2 + (sd["y"] - y) ** 2)
for k in range(34):
    furo = k >= 26
    lim = HH + .08 + R() * .3 if furo else HS - .45 + R() * .5
    t = R() * 8; side = int(t // 2); u = (t % 2 - 1) * lim
    x, y = [(u, -lim), (lim, u), (-u, lim), (-lim, -u)][side]
    p = pai_de(x, y)
    seeds.append(dict(x=x, y=y, big=False, b=p["b"], base=p["base"] + (R() - .5) * .08, furo=furo))

SX = np.array([sd["x"] for sd in seeds]); SY = np.array([sd["y"] for sd in seeds])
PESO = np.array([1.0 if sd["big"] else 2.6 for sd in seeds])
WX = CX + (fbm(CX * .6 + 3, CY * .6, 3) - .5) * .95
WY = CY + (fbm(CX * .6, CY * .6 + 8, 3) - .5) * .95
dist = np.sqrt((WX[..., None] - SX) ** 2 + (WY[..., None] - SY) ** 2) * PESO
ord2 = np.argpartition(dist, 1, axis=-1)
REG = ord2[..., 0]
d1 = np.take_along_axis(dist, ord2[..., :1], -1)[..., 0]; d2 = np.take_along_axis(dist, ord2[..., 1:2], -1)[..., 0]
fenda = np.where(PESO[REG] == 1.0, .02, .03) + .012 * vn(CX * 4, CY * 4)
OK = dentro(CX, CY) & ((d2 - d1) >= fenda)
REG = np.where(OK, REG, -1)
del dist
log("placas prontas", int(OK.sum()), "células")

def na_placa(r, x, y):
    i = int((x - X0) / STEP); j = int((y - X0) / STEP)
    return 0 <= i < n and 0 <= j < n and REG[i, j] == r

# ------------------------------------------------------------------ relevo
def altura(b, x, y, sd):
    x = np.asarray(x, float); y = np.asarray(y, float)
    if b == "floresta":
        rio = np.abs(fbm(x * .7 + 1, y * .7) - .5)
        return .06 + .2 * fbm(x * .9 + 3, y * .9) - np.where(rio < .03, (.03 - rio) * 3, 0)
    if b == "outono": return .05 + .18 * fbm(x * 1.1 + 7, y * 1.1)
    if b == "campo": return .04 + .04 * fbm(x * .6, y * .6)
    if b == "castelo":
        d = np.hypot(x - sd["x"], y - sd["y"]); return .05 + .08 * fbm(x, y) + np.maximum(0, .3 - d * .4)
    if b == "neve":
        wx = x + (fbm(x * .4, y * .4) - .5) * 1.2; wy = y + (fbm(x * .4 + 5, y * .4) - .5) * 1.2
        return .06 + 2.3 * ridged(wx * .55 + 3, wy * .55 + 7, 6) ** 3.0
    if b == "deserto":
        mesa = fbm(x * .8 + 4, y * .8, 4)
        dunas = .06 * (.5 + .5 * np.sin(x * 7 + y * 2.5 + fbm(x * .7, y * .7) * 8)) * (.4 + fbm(x * 1.3, y * 1.3))
        return .03 + dunas + np.where(mesa > .6, .34 + (mesa - .6) * .4, ss(.56, .6, mesa) * .34)
    if b == "praia": return (fbm(x * 1.05 + 9, y * 1.05 + 4) - .55) * .6
    if b in ("cidade", "obby"): return .03 + 0 * x
    if b == "terror": return .03 + .1 * fbm(x * 1.5, y * 1.5)
    if b == "lava":
        d = np.hypot(x - sd["x"], y - sd["y"])
        h = .04 + .12 * fbm(x * 1.2, y * 1.2) + np.maximum(0, 1 - d * 1.05) * 1.0
        return h - np.where(d < .22, (.22 - d) * 2.0, 0)
    if b == "void": return .02 + .05 * fbm(x * 2, y * 2)
    return .03 + 0 * x

def mascara(b, x, y, h, nz, sd):
    """mask: R = camada B, G = camada C, B = profundidade d'água. cor: tinta extra (campo)."""
    z0 = np.zeros_like(x); one = np.ones_like(x)
    R_ = z0.copy(); G_ = z0.copy(); B_ = z0.copy(); cor = np.stack([one, one, one], -1) * .45
    ingreme = ss(.8, .6, nz)
    if b == "floresta":
        R_ = ss(.45, .6, fbm(x * 2.2 + 40, y * 2.2, 3)) * (1 - ingreme)
        rio = np.abs(fbm(x * .7 + 1, y * .7) - .5); G_ = ss(.03, .018, rio); B_ = ss(.045, .02, h) * .8
    elif b == "outono":
        R_ = ss(.55, .65, fbm(x * 2 + 9, y * 2, 3)); G_ = ingreme
    elif b == "campo":
        wx = x + (fbm(x * 2, y * 2) - .5) * .25; wy = y + (fbm(x * 2 + 4, y * 2) - .5) * .25
        idp = _hash(np.floor(wx * 2.6).astype(np.int64), np.floor(wy * 3.4).astype(np.int64))
        pal = np.array([[.85, .7, .28], [.45, .62, .25], [.55, .4, .26], [.6, .75, .32], [.78, .63, .3], [.35, .52, .2]])
        cor = pal[(idp * 6).astype(int) % 6]
        borda = np.minimum((wx * 2.6) % 1, (wy * 3.4) % 1) < .05
        cor[borda] = [.3, .4, .2]
        cor = cor * (.9 + .1 * np.sin(np.where(idp > .5, wx, wy) * 140))[..., None]
    elif b == "castelo":
        ped = plast((.66, .63, .58), .85); ped2 = plast((.5, .48, .45), .85)
        tet = plast((.16, .24, .62), .45); tet2 = plast((.68, .15, .12), .45)
        x, y = cx0, cy0; z = chao(x, y)
        lado = .9
        P(x, y, z, lado * .96, lado * .96, .012, plast((.55, .5, .42), .9))   # pátio
        for s_ in (-1, 1):
            P(x + s_ * lado / 2, y, z, .05, lado, .1, ped); P(x, y + s_ * lado / 2, z, lado, .05, .1, ped)
            for k in range(9):
                t = -lado / 2 + (k + .5) * lado / 9
                P(x + s_ * (lado / 2), y + t, z + .1, .055, .03, .018, ped2); P(x + t, y + s_ * (lado / 2), z + .1, .03, .055, .018, ped2)
        for sx in (-1, 1):
            for sy in (-1, 1):
                C(x + sx * lado / 2, y + sy * lado / 2, z, .075, .19, ped); K(x + sx * lado / 2, y + sy * lado / 2, z + .19, .095, .14, tet)
        P(x, y - lado / 2, z, .14, .08, .15, ped2)                              # portão
        P(x, y + .05, z, .32, .3, .26, ped)                                      # torre de menagem
        for sx in (-1, 1):
            for sy in (-1, 1):
                C(x + sx * .16, y + .05 + sy * .15, z, .05, .36, ped); K(x + sx * .16, y + .05 + sy * .15, z + .36, .065, .13, tet2)
        C(x, y + .05, z + .26, .07, .22, ped); K(x, y + .05, z + .48, .09, .18, tet)
        bra = plast((.92, .88, .78), .8); mar = plast((.42, .25, .14), .8); tel = plast((.62, .25, .16), .7)
        for k in range(40):
            a_ = R() * 6.28; rr = .62 + R() * .55
            hx, hy = x + math.cos(a_) * rr, y + math.sin(a_) * rr
            if not ok(hx, hy, .05): continue
            zz = chao(hx, hy)
            P(hx, hy, zz, .075, .055, .045, bra if R() < .7 else mar, a_)
            P(hx, hy, zz + .045, .082, .062, .022, tel if R() < .6 else mar, a_)

    elif b == "deserto":
        R_ = (h > .3).astype(float) * (1 - ingreme); G_ = ingreme * (h > .12)
    elif b == "praia":
        R_ = ss(.02, .05, h); G_ = ss(-.01, -.04, h); B_ = np.clip(-h * 6, 0, .9)
    elif b == "terror":
        R_ = ss(.55, .62, fbm(x * 2 + 5, y * 2)); G_ = ss(.5, .7, fbm(x * 4, y * 4, 3)) * .6
    elif b == "lava":
        d = np.hypot(x - sd["x"], y - sd["y"])
        rio = np.abs(fbm(x * 1.5 + 2, y * 1.5) - .5) < .02
        G_ = np.clip((d < .22) + rio, 0, 1).astype(float); R_ = ss(.4, .6, fbm(x * 3, y * 3, 3))
    elif b == "void":
        G_ = (np.abs(fbm(x * 2.5 + 7, y * 2.5) - .5) < .008).astype(float)
    elif b == "cidade":
        R_ = z0
    return np.stack([R_, G_, B_], -1), cor

TEX = {
    "floresta": dict(A="forest_ground_04", B="aerial_grass_rock", C="river_small_rocks", tintA=(0.8, 0.9, 0.7)),
    "outono": dict(A="forest_leaves_02", B="aerial_grass_rock", C="aerial_rocks_02", tintB=(1.1, 0.95, 0.6)),
    "campo": dict(A="grass_ground", usa_cor=True),
    "castelo": dict(A="aerial_grass_rock", B="grass_path_2", C="aerial_rocks_02"),
    "neve": dict(A="aerial_rocks_02", B="snow_field_aerial", C="aerial_grass_rock", tintC=(0.6, 0.75, 0.55), rugB=0.45, escala=2.0),
    "deserto": dict(A="aerial_sand", B="cracked_red_ground", C="aerial_rocks_04", tintC=(1.15, 0.55, 0.35), tintB=(1.0, 0.7, 0.55)),
    "praia": dict(A="coast_sand_01", B="aerial_grass_rock", C="coral_ground_02"),
    "terror": dict(A="forest_floor", B="aerial_mud_1", C="brown_mud_leaves_01", tintA=(0.35, 0.38, 0.33), tintB=(0.3, 0.3, 0.3), tintC=(0.4, 0.38, 0.35)),
    "lava": dict(A="aerial_rocks_04", B="burned_ground_01", C="aerial_rocks_04", tintA=(0.22, 0.2, 0.2), tintB=(0.45, 0.4, 0.38), emisC=(1.0, 0.33, 0.04)),
    "cidade": dict(A="aerial_asphalt_01", tintA=(0.85, 0.85, 0.85), escala=2.0),
    "void": dict(A="aerial_rocks_04", tintA=(0.06, 0.06, 0.08), C="aerial_rocks_04", tintC=(0.1, 0.1, 0.12), rugA=0.25, emisC=(0.8, 0.7, 1.0)),
}
MATS = {}
def mat_do(b):
    if b not in MATS:
        MATS[b] = mat_baseplate() if b == "obby" else mat_terreno("t_" + b, **TEX[b])
    return MATS[b]
PAREDE = mat_parede("parede")
AGUA = mat_agua()
LADO_TINT = {"deserto": (1.1, 0.65, 0.45), "void": (0.15, 0.15, 0.18), "lava": (0.35, 0.3, 0.3), "obby": (0.5, 0.5, 0.55)}

# ------------------------------------------------------------------ árvores (modelos reais, instanciados)
log("baixando modelos")
M_FIR = modelo("fir_tree_01", .17); M_PINE = modelo("pine_sapling_medium", .15)
M_TREE = modelo("tree_small_02", .12); M_SHR = modelo("shrub_02", .04); M_SHR2 = modelo("shrub_01", .035)
M_PALM = modelo("island_tree_01", .13); M_PALM2 = modelo("island_tree_02", .11)
M_DEAD = modelo("dead_tree_trunk", .08); M_QUIV = modelo("quiver_tree_01", .07)
M_LAMP = modelo("street_lamp_01", .045)

def outonal(ob, nome):
    """Cópia da árvore com folhas em tons de outono."""
    if ob is None: return None
    o2 = ob.copy(); o2.data = ob.data.copy(); o2.name = nome
    for i, ms in enumerate(o2.data.materials):
        if ms is None: continue
        m2 = ms.copy(); o2.data.materials[i] = m2
        if not m2.use_nodes: continue
        b = next((nd for nd in m2.node_tree.nodes if nd.type == "BSDF_PRINCIPLED"), None)
        if b is None or not b.inputs["Base Color"].links: continue
        src = b.inputs["Base Color"].links[0].from_socket
        hs = m2.node_tree.nodes.new("ShaderNodeHueSaturation")
        hs.inputs["Hue"].default_value = 0.4; hs.inputs["Saturation"].default_value = 1.5; hs.inputs["Value"].default_value = 1.15
        m2.node_tree.links.new(src, hs.inputs["Color"]); m2.node_tree.links.new(hs.outputs[0], b.inputs["Base Color"])
    return o2
M_AUT = outonal(M_TREE, "arvore_outono"); M_AUT2 = outonal(M_SHR, "arbusto_outono")
def escura(ob, nome):
    o2 = outonal(ob, nome)
    if o2 is None: return None
    for ms in o2.data.materials:
        if ms is None or not ms.use_nodes: continue
        for nd in ms.node_tree.nodes:
            if nd.type == "HUE_SAT":
                nd.inputs["Hue"].default_value = 0.5; nd.inputs["Saturation"].default_value = 0.35; nd.inputs["Value"].default_value = 0.35
    return o2
M_FIR_E = escura(M_FIR, "pinho_escuro"); M_PINE_E = escura(M_PINE, "pinho_escuro2")

C_CONIF = colecao("conif", [M_FIR, M_PINE]); C_FOLHA = colecao("folha", [M_TREE, M_SHR, M_TREE, M_SHR2])
C_OUT = colecao("outono", [M_AUT, M_AUT2, M_AUT]); C_PALM = colecao("palma", [M_PALM, M_PALM2])
C_MORTA = colecao("morta", [M_FIR_E, M_PINE_E]); C_CACTO = colecao("cacto", [M_QUIV])
C_POSTE = colecao("poste", [M_LAMP])

_GN = {}
def gn_instancias(col):
    if col.name in _GN: return _GN[col.name]
    ng = D.node_groups.new("inst_" + col.name, "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N_ = ng.nodes; L_ = ng.links
    gi = N_.new("NodeGroupInput"); go = N_.new("NodeGroupOutput")
    ci_ = N_.new("GeometryNodeCollectionInfo"); ci_.transform_space = "ORIGINAL"
    ci_.inputs["Collection"].default_value = col; ci_.inputs["Separate Children"].default_value = True; ci_.inputs["Reset Children"].default_value = True
    io = N_.new("GeometryNodeInstanceOnPoints"); io.inputs["Pick Instance"].default_value = True
    a_idx = N_.new("GeometryNodeInputNamedAttribute"); a_idx.data_type = "INT"; a_idx.inputs["Name"].default_value = "idx"
    a_rz = N_.new("GeometryNodeInputNamedAttribute"); a_rz.data_type = "FLOAT"; a_rz.inputs["Name"].default_value = "rz"
    a_sc = N_.new("GeometryNodeInputNamedAttribute"); a_sc.data_type = "FLOAT"; a_sc.inputs["Name"].default_value = "sc"
    cx = N_.new("ShaderNodeCombineXYZ")
    L_.new(a_rz.outputs["Attribute"], cx.inputs["Z"])
    L_.new(gi.outputs[0], io.inputs["Points"]); L_.new(ci_.outputs[0], io.inputs["Instance"])
    L_.new(a_idx.outputs["Attribute"], io.inputs["Instance Index"]); L_.new(cx.outputs[0], io.inputs["Rotation"])
    L_.new(a_sc.outputs["Attribute"], io.inputs["Scale"])
    L_.new(io.outputs[0], go.inputs[0])
    _GN[col.name] = ng; return ng

def espalhar(nome, col, pts, pai):
    """pts: lista de (x, y, z, escala) em coordenadas locais do pai."""
    if col is None or not pts: return
    me = D.meshes.new(nome); me.from_pydata([(p[0], p[1], p[2]) for p in pts], [], [])
    ai = me.attributes.new("idx", "INT", "POINT"); ai.data.foreach_set("value", [int(R() * 97) for _ in pts])
    ar = me.attributes.new("rz", "FLOAT", "POINT"); ar.data.foreach_set("value", [R() * 6.283 for _ in pts])
    asc = me.attributes.new("sc", "FLOAT", "POINT"); asc.data.foreach_set("value", [p[3] for p in pts])
    ob = D.objects.new(nome, me); ligar(ob); ob.parent = pai
    md = ob.modifiers.new("inst", "NODES"); md.node_group = gn_instancias(col)
    log("espalhou", nome, len(pts))


def mat_predios():
    """Prédios: cor por atributo, janelas (vidro + algumas acesas) desenhadas pelo shader nas fachadas."""
    if "predios" in D.materials: return D.materials["predios"]
    m = D.materials.new("predios"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    ac = nt.nodes.new("ShaderNodeAttribute"); ac.attribute_name = "cor"
    aj = nt.nodes.new("ShaderNodeAttribute"); aj.attribute_name = "jan"
    tc = nt.nodes.new("ShaderNodeTexCoord"); sx = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sx.inputs[0])
    ge = nt.nodes.new("ShaderNodeNewGeometry"); sn = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(ge.outputs["Normal"], sn.inputs[0])
    def M(op, a, b_=None, v=None):
        n_ = nt.nodes.new("ShaderNodeMath"); n_.operation = op
        if isinstance(a, float): n_.inputs[0].default_value = a
        else: nt.links.new(a, n_.inputs[0])
        if b_ is not None:
            if isinstance(b_, float): n_.inputs[1].default_value = b_
            else: nt.links.new(b_, n_.inputs[1])
        return n_.outputs[0]
    andar = M("LESS_THAN", M("FRACT", M("MULTIPLY", sx.outputs["Z"], 95.0)), 0.55)
    xy = M("ADD", sx.outputs["X"], sx.outputs["Y"])
    coluna = M("LESS_THAN", M("FRACT", M("MULTIPLY", xy, 120.0)), 0.62)
    lado = M("LESS_THAN", M("ABSOLUTE", sn.outputs["Z"]), 0.5)
    janela = M("MULTIPLY", M("MULTIPLY", andar, coluna), M("MULTIPLY", lado, aj.outputs["Fac"]))
    cel = nt.nodes.new("ShaderNodeVectorMath"); cel.operation = "MULTIPLY"; cel.inputs[1].default_value = (120, 120, 95)
    nt.links.new(tc.outputs["Object"], cel.inputs[0])
    fl = nt.nodes.new("ShaderNodeVectorMath"); fl.operation = "FLOOR"; nt.links.new(cel.outputs[0], fl.inputs[0])
    wn = nt.nodes.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "3D"; nt.links.new(fl.outputs[0], wn.inputs["Vector"])
    acesa = M("MULTIPLY", M("GREATER_THAN", wn.outputs["Value"], 0.62), janela)
    vid = (0.06, 0.09, 0.14)
    col = mix_rgb(nt, janela, ac.outputs["Color"], vid)
    nt.links.new(col, b.inputs["Base Color"])
    rg = nt.nodes.new("ShaderNodeMapRange"); rg.inputs[3].default_value = 0.6; rg.inputs[4].default_value = 0.08
    nt.links.new(janela, rg.inputs[0]); nt.links.new(rg.outputs[0], b.inputs["Roughness"])
    b.inputs["Emission Color"].default_value = (1.0, 0.72, 0.42, 1)
    nt.links.new(M("MULTIPLY", acesa, 2.6), b.inputs["Emission Strength"])
    b.inputs["Coat Weight"].default_value = 0.1
    return m

# ------------------------------------------------------------------ construções estilo Roblox (parts)
def construir(b, sd, piv, px, py, hA, r):
    L = lambda x, y: (x - px, y - py)
    def ok(x, y, m=0.0):
        return all(na_placa(r, x + dx, y + dy) for dx in (-m, 0, m) for dy in (-m, 0, m))
    def chao(x, y):
        return float(hA(x, y))
    def P(x, y, z, dx, dy, dz, m, giro=0.0):
        return part(*L(x, y), z, dx, dy, dz, m, giro, pai=piv)
    def C(x, y, z, rr, h, m, seg=16, r2=None):
        return cil(*L(x, y), z, rr, h, m, pai=piv, seg=seg, r2=r2)
    def K(x, y, z, rr, h, m, seg=16):
        return cone(*L(x, y), z, rr, h, m, pai=piv, seg=seg)
    def rot2(x, y, a, ox, oy):
        c, s_ = math.cos(a), math.sin(a)
        return ox + x * c - y * s_, oy + x * s_ + y * c
    cx0, cy0 = sd["x"], sd["y"]
    if not ok(cx0, cy0):
        I, J = np.nonzero(REG == r); q = len(I) // 2; cx0, cy0 = float(CX[I[q], J[q]]), float(CY[I[q], J[q]])

    if b == "cidade":
        # cidade densa: todos os prédios num objeto só; janelas por shader
        bm = bmesh.new()
        lc = bm.loops.layers.float_color.new("cor"); lj = bm.loops.layers.float_color.new("jan")
        def caixa_bm(x, y, z, w, d, h, cor, jan=1.0, giro=0.0):
            mtx = Matrix.Translation((x - px, y - py, z + h / 2)) @ Matrix.Rotation(giro, 4, "Z") @ Matrix.Diagonal((w, d, h, 1))
            vs = bmesh.ops.create_cube(bm, size=1.0, matrix=mtx)["verts"]
            fs = {f for v in vs for f in v.link_faces}
            for f in fs:
                for l in f.loops:
                    l[lc] = (*cor, 1); l[lj] = (jan, jan, jan, 1)
        bloco, rua = .19, .042; passo = bloco + rua
        cores = [(.9, .8, .62), (.78, .33, .25), (.3, .5, .85), (.93, .93, .95), (.98, .72, .3), (.36, .42, .5),
                 (.5, .75, .52), (.88, .45, .55), (.25, .27, .34), (.95, .55, .25), (.7, .72, .76), (.55, .4, .3)]
        I, J = np.nonzero(REG == r)
        xs, ys = CX[I, J], CY[I, J]
        mxr = max(float(np.ptp(xs)), float(np.ptp(ys))) / 2
        gx0 = math.floor(xs.min() / passo) * passo; gy0 = math.floor(ys.min() / passo) * passo
        nb = 0; ruas = []
        for gx in np.arange(gx0, xs.max(), passo):
            for gy in np.arange(gy0, ys.max(), passo):
                bx, by = gx + rua + bloco / 2, gy + rua + bloco / 2
                if not ok(bx, by, .04): continue
                z = chao(bx, by)
                caixa_bm(bx, by, z, bloco, bloco, .008, (.58, .58, .56), 0)
                z += .008
                ruas.append((gx, gy)); nb += 1
                if R() < .06:
                    caixa_bm(bx, by, z, bloco * .9, bloco * .9, .003, (.25, .45, .2), 0)
                    espalhar("parque", C_FOLHA, [(*L(bx + (R() - .5) * bloco * .6, by + (R() - .5) * bloco * .6), z, .6 + R() * .4) for _ in range(5)], piv)
                    continue
                dc = math.hypot(bx - cx0, by - cy0) / max(mxr, .3)
                k = 3 if R() < .55 else 2
                lote = bloco / k
                for ix in range(k):
                    for iy in range(k):
                        lx = bx - bloco / 2 + (ix + .5) * lote; ly = by - bloco / 2 + (iy + .5) * lote
                        if not ok(lx, ly, .02): continue
                        w = lote * (.84 + R() * .12); d = lote * (.84 + R() * .12)
                        h = .03 + R() ** 1.5 * .12 + max(0, 1 - dc) ** 2 * R() * .55
                        cor = cores[int(R() * len(cores))]
                        caixa_bm(lx, ly, z, w, d, h, cor, 1)
                        caixa_bm(lx, ly, z + h, w * .9, d * .9, .004, (.2, .2, .22), 0)
                        if h > .2 and R() < .5:
                            caixa_bm(lx, ly, z + h, w * .55, d * .55, h * .18, cor, 1)
                        if R() < .7:
                            caixa_bm(lx + (R() - .5) * w * .4, ly + (R() - .5) * d * .4, z + h + .004, .012, .01, .007, (.75, .75, .78), 0)
        carros = [(.85, .1, .1), (.1, .3, .85), (.95, .95, .95), (.08, .08, .08), (.95, .75, .1), (.2, .65, .3), (.6, .6, .62)]
        for (gx, gy) in ruas:
            for _ in range(4):
                if R() < .5:
                    x, y, g = gx + rua / 2 + (R() - .5) * .016, gy + R() * passo, math.pi / 2
                else:
                    x, y, g = gx + R() * passo, gy + rua / 2 + (R() - .5) * .016, 0
                if not ok(x, y, .015): continue
                z = chao(x, y); c_ = carros[int(R() * len(carros))]
                caixa_bm(x, y, z, .022, .011, .007, c_, 0, g); caixa_bm(x, y, z + .007, .012, .01, .004, (.12, .15, .2), 0, g)
        me = D.meshes.new("cidade"); bm.to_mesh(me); bm.free()
        me.materials.append(mat_predios())
        ob = D.objects.new("cidade_%d" % r, me); ligar(ob); ob.parent = piv
        log("cidade", nb, "quarteirões", len(me.polygons), "faces")

    elif b == "obby":
        lava = mat_lava_luz((1, .3, .04), 2.5)
        zb = chao(cx0, cy0)
        o = C(cx0, cy0, zb, .36, .006, lava, seg=48)
        cores = [(1, .2, .2), (.15, .5, 1), (1, .85, .1), (.2, .9, .35), (.75, .3, 1), (1, .5, .1), (.1, .9, .9)]
        n_ = 26
        for k in range(n_):
            a = k / n_ * 5.5; rr = .42 - k * .012
            x, y = cx0 + math.cos(a) * rr, cy0 + math.sin(a) * rr
            z = zb + .01 + k * .018
            cor = cores[k % len(cores)]
            neon = (k % 5 == 3)
            P(x, y, z, .07, .07, .016, plast(cor, .35, emis=2.5 if neon else 0), a)
            if k % 7 == 0:
                P(x, y, z + .016, .03, .03, .004, plast((.1, 1, .3), .3, emis=3))
            if k % 4 == 2:
                P(x + .045, y, z + .016, .012, .06, .012, plast((1, .05, .05), .3, emis=4), a)
        P(cx0, cy0, zb + .01 + n_ * .018, .16, .16, .03, plast((1, .85, .1), .25, emis=1.5))
        # torre de início e plataformas soltas no resto do baseplate
        for _ in range(30):
            x, y = cx0 + (R() - .5) * 2, cy0 + (R() - .5) * 2
            if not ok(x, y, .05) or math.hypot(x - cx0, y - cy0) < .65: continue
            cor = cores[int(R() * len(cores))]
            P(x, y, chao(x, y), .04 + R() * .08, .04 + R() * .08, .01 + R() * .12, plast(cor, .4))

    elif b == "terror":
        mad = plast((.16, .11, .08), .9); tel = plast((.1, .1, .12), .8); jan = plast((1, .55, .2), .5, emis=3)
        x, y = cx0, cy0; z = chao(x, y)
        P(x, y, z, .42, .26, .14, mad); P(x - .06, y, z + .14, .26, .22, .1, mad)
        for s_ in (-1, 1):
            t = P(x, y + s_ * .07, z + .14, .44, .16, .012, tel); t.rotation_euler = (s_ * .55, 0, 0)
        P(x + .16, y + .09, z + .14, .05, .05, .16, mad)
        for k in range(6):
            P(x - .18 + k * .07, y - .131, z + .05, .025, .004, .035, jan if R() < .5 else tel)
        lap = plast((.45, .46, .48), .85)
        for _ in range(40):
            tx, ty = x + (R() - .5) * .9, y - .25 - R() * .5
            if ok(tx, ty): P(tx, ty, chao(tx, ty), .02, .007, .03 + R() * .01, lap, (R() - .5) * .4)
        # névoa baixa cobrindo a placa
        bpy.ops.mesh.primitive_cube_add(size=1); nv = bpy.context.active_object
        I, J = np.nonzero(REG == r)
        nv.scale = (float(np.ptp(CX[I, J])) * .75, float(np.ptp(CY[I, J])) * .75, .16)
        nv.location = (float(CX[I, J].mean()) - px, float(CY[I, J].mean()) - py, sd["base"] + .1)
        nv.data.materials.append(mat_nuvem(1.6, (.75, .72, .85))); nv.parent = piv

    elif b == "castelo":
        ped = plast((.62, .6, .57), .85); tet = plast((.18, .26, .62), .5); tet2 = plast((.65, .16, .14), .5)
        x, y = cx0, cy0; z = chao(x, y)
        lado = .5
        for s_ in (-1, 1):
            P(x + s_ * lado / 2, y, z, .035, lado, .07, ped); P(x, y + s_ * lado / 2, z, lado, .035, .07, ped)
        for sx in (-1, 1):
            for sy in (-1, 1):
                C(x + sx * lado / 2, y + sy * lado / 2, z, .045, .12, ped); K(x + sx * lado / 2, y + sy * lado / 2, z + .12, .058, .08, tet)
        P(x, y, z, .18, .18, .18, ped)
        for sx in (-1, 1):
            for sy in (-1, 1):
                C(x + sx * .09, y + sy * .09, z, .03, .24, ped); K(x + sx * .09, y + sy * .09, z + .24, .04, .07, tet2)
        K(x, y, z + .18, .11, .1, tet, seg=4)
        bra = plast((.9, .88, .8), .8); mar = plast((.45, .28, .16), .8)
        for k in range(18):
            a = R() * 6.28; rr = .4 + R() * .45
            hx, hy = x + math.cos(a) * rr, y + math.sin(a) * rr
            if not ok(hx, hy, .04): continue
            zz = chao(hx, hy)
            P(hx, hy, zz, .05, .035, .03, bra, a); t = P(hx, hy, zz + .03, .056, .04, .018, mar, a)

    elif b == "deserto":
        mad = plast((.55, .36, .2), .9); mad2 = plast((.42, .27, .15), .9)
        x, y = cx0, cy0
        for k in range(8):
            s_ = -1 if k % 2 else 1; off = (k // 2 - 1.5) * .09
            hx, hy = x + off, y + s_ * .08
            if not ok(hx, hy, .04): continue
            z = chao(hx, hy)
            P(hx, hy, z, .07, .06, .045 + R() * .03, mad if k % 3 else mad2)
            P(hx, hy - s_ * .035, z + .03, .07, .02, .003, mad2)
        if ok(x + .2, y + .2):
            z = chao(x + .2, y + .2)
            for dx in (-.015, .015):
                for dy in (-.015, .015): P(x + .2 + dx, y + .2 + dy, z, .004, .004, .06, mad2)
            C(x + .2, y + .2, z + .06, .025, .03, mad)

    elif b == "praia":
        mad = plast((.5, .35, .22), .9)
        I, J = np.nonzero(REG == r)
        feitos = 0
        for _ in range(400):
            q = int(R() * len(I)); x, y = float(CX[I[q], J[q]]), float(CY[I[q], J[q]])
            h = chao(x, y) - sd["base"]
            if -.01 < h < .01 and feitos < 3:
                a = R() * 6.28
                for k in range(6):
                    dx, dy = math.cos(a) * k * .025, math.sin(a) * k * .025
                    P(x + dx, y + dy, sd["base"] + .004, .028, .03, .004, mad, a)
                feitos += 1
            if h < -.04 and R() < .02:
                cor = [(.95, .95, .95), (.85, .2, .15), (.2, .4, .85)][int(R() * 3)]; a = R() * 6.28
                P(x, y, sd["base"], .045, .016, .01, plast(cor, .4), a)
                P(x, y, sd["base"] + .01, .016, .01, .008, plast((.9, .9, .9), .4), a)

    elif b == "floresta":
        cores = [(.95, .45, .1), (.15, .45, .85), (.85, .2, .2), (.25, .6, .3)]
        x, y = cx0, cy0
        for k in range(5):
            a = k / 5 * 6.28; tx, ty = x + math.cos(a) * .08, y + math.sin(a) * .08
            if ok(tx, ty): K(tx, ty, chao(tx, ty), .025, .03, plast(cores[k % 4], .7), seg=4)
        if ok(x, y): C(x, y, chao(x, y), .012, .006, mat_lava_luz((1, .5, .1), 12))
        if ok(x + .15, y - .1, .05):
            z = chao(x + .15, y - .1)
            P(x + .15, y - .1, z, .09, .06, .04, plast((.45, .3, .18), .9)); P(x + .15, y - .1, z + .04, .1, .07, .02, plast((.3, .2, .14), .9))

    elif b == "outono":
        x, y = cx0, cy0
        if ok(x, y, .05):
            z = chao(x, y)
            P(x, y, z, .08, .06, .035, plast((.4, .25, .15), .9)); P(x, y, z + .035, .09, .07, .018, plast((.25, .22, .22), .8))

    elif b == "campo":
        ver = plast((.62, .12, .1), .8); bra = plast((.92, .92, .9), .8); tet = plast((.25, .25, .28), .6)
        x, y = cx0, cy0; z = chao(x, y)
        P(x, y, z, .14, .09, .06, ver); P(x, y, z + .06, .15, .1, .02, tet)
        for k in range(3):
            C(x + .12 + k * .045, y, z, .018, .1, plast((.75, .76, .78), .3)); K(x + .12 + k * .045, y, z + .1, .019, .02, plast((.75, .76, .78), .3))
        P(x - .14, y + .05, z, .06, .05, .035, bra); P(x - .14, y + .05, z + .035, .065, .055, .015, tet)

    elif b == "lava":
        x, y = cx0, cy0; z = chao(x, y)
        bpy.ops.mesh.primitive_cube_add(size=1); fu = bpy.context.active_object
        fu.scale = (.5, .5, 1.1); fu.location = (x - px, y - py, z + .75); fu.data.materials.append(mat_nuvem(2.5, (.22, .2, .22))); fu.parent = piv

    elif b == "void":
        cri = plast((.75, .65, 1), .1, emis=3)
        for _ in range(25):
            x, y = cx0 + (R() - .5) * 1.6, cy0 + (R() - .5) * 1.6
            if not ok(x, y): continue
            z = chao(x, y) + .04 + R() * .35
            h = .03 + R() * .08
            K(x, y, z, .012 + R() * .012, h, cri, seg=5); c2 = K(x, y, z, .012, h * .5, cri, seg=5); c2.rotation_euler = (math.pi, 0, 0)


# ------------------------------------------------------------------ constrói as placas
NUV = mat_nuvem()
RAIZ = vazio("logo", (0, 0, 0)); RAIZ.rotation_euler = (0, 0, math.radians(15))
cont = 0
for r, sd in enumerate(seeds):
    I, J = np.nonzero(REG == r)
    if len(I) == 0: continue
    b = sd["b"]; base = sd["base"]
    voa = (not sd["big"]) and R() < (.25 if sd.get("furo") else .38)
    px = float(CX[I, J].mean()); py = float(CY[I, J].mean())
    piv = vazio("placa_%d_%s" % (r, b), (px, py, 0)); piv.parent = RAIZ
    if voa:
        dd = math.hypot(px, py) or 1; k = (-.2 if sd.get("furo") else .4) + R() * .9
        piv.location = (px + px / dd * k, py + py / dd * k, .9 + R() * 2.6)
        piv.rotation_euler = ((R() - .5) * .35, (R() - .5) * .35, (R() - .5) * 1.0)
    hA = lambda x, y: altura(b, x, y, sd) + base

    # vértices do topo (cantos das células)
    cantos = np.concatenate([I * (n + 1) + J, (I + 1) * (n + 1) + J, (I + 1) * (n + 1) + J + 1, I * (n + 1) + J + 1])
    uq, inv = np.unique(cantos, return_inverse=True)
    vi = uq // (n + 1); vj = uq % (n + 1)
    vx = X0 + vi * STEP; vy = X0 + vj * STEP
    vz = hA(vx, vy)
    faces = inv.reshape(4, -1).T
    me = D.meshes.new("topo"); me.from_pydata(np.stack([vx - px, vy - py, vz], -1).tolist(), [], faces.tolist())
    me.update(); me.shade_smooth() if hasattr(me, "shade_smooth") else None
    for pl in me.polygons: pl.use_smooth = True
    nrm = np.zeros(len(vx) * 3, dtype=np.float32); me.vertices.foreach_get("normal", nrm); nz = nrm.reshape(-1, 3)[:, 2]
    msk, cor = mascara(b, vx, vy, vz - base, nz, sd)
    ca = me.color_attributes.new("mask", "FLOAT_COLOR", "POINT")
    ca.data.foreach_set("color", np.concatenate([msk, np.ones((len(vx), 1))], -1).astype(np.float32).ravel())
    cc = me.color_attributes.new("cor", "FLOAT_COLOR", "POINT")
    cc.data.foreach_set("color", np.concatenate([cor, np.ones((len(vx), 1))], -1).astype(np.float32).ravel())
    me.materials.append(mat_do(b))
    top = D.objects.new("topo_%d" % r, me); ligar(top); top.parent = piv

    # paredes nas bordas
    M = (REG == r)
    wv = []; wf = []; wp = []
    def parede(x1, y1, x2, y2):
        z1 = float(hA(x1, y1)); z2 = float(hA(x2, y2))
        f1 = base - .5 - .25 * float(vn(x1 * 9, y1 * 9)); f2 = base - .5 - .25 * float(vn(x2 * 9, y2 * 9))
        k0 = len(wv)
        for t in (0, .25, .5, .75, 1):
            wv.append((x1 - px, y1 - py, z1 + (f1 - z1) * t)); wv.append((x2 - px, y2 - py, z2 + (f2 - z2) * t))
            wp.extend([t * (z1 - f1), t * (z2 - f2)])
        for q in range(4):
            a = k0 + q * 2; wf.append((a, a + 2, a + 3, a + 1))
    def viz(ii, jj):
        return 0 <= ii < n and 0 <= jj < n and M[ii, jj]
    for i, j in zip(I.tolist(), J.tolist()):
        x = X0 + i * STEP; y = X0 + j * STEP
        if not viz(i - 1, j): parede(x, y + STEP, x, y)
        if not viz(i + 1, j): parede(x + STEP, y, x + STEP, y + STEP)
        if not viz(i, j - 1): parede(x, y, x + STEP, y)
        if not viz(i, j + 1): parede(x + STEP, y + STEP, x, y + STEP)
    if wf:
        wm = D.meshes.new("parede"); wm.from_pydata(wv, [], wf)
        pa = wm.attributes.new("prof", "FLOAT", "POINT"); pa.data.foreach_set("value", wp)
        tint = LADO_TINT.get(b, (1, 1, 1))
        mw = PAREDE if tint == (1, 1, 1) else mat_parede("parede_" + b, tint)
        wm.materials.append(mw)
        wo = D.objects.new("parede_%d" % r, wm); ligar(wo); wo.parent = piv
    if voa:
        span = math.sqrt(len(I)) * STEP
        rk = cone(0, 0, base - .5 - span * .7, span * .55, span * .7, mat_parede("rocha_%d" % r, LADO_TINT.get(b, (1, 1, 1))), pai=piv, seg=9)
        rk.rotation_euler = (math.pi, 0, 0); rk.location.z = base - .5 - span * .35
        dm = rk.modifiers.new("d", "DISPLACE"); tx = D.textures.new("rk%d" % r, "CLOUDS"); tx.noise_scale = .12; dm.texture = tx; dm.strength = .06
        sb = rk.modifiers.new("s", "SUBSURF"); sb.levels = 2; sb.render_levels = 2
        rk.modifiers.move(1, 0)
    # água
    lvl = {"praia": 0.0, "floresta": .045}.get(b)
    if lvl is not None:
        sel = np.minimum(hA(CX[I, J] - STEP / 2, CY[I, J] - STEP / 2), hA(CX[I, J] + STEP / 2, CY[I, J] + STEP / 2)) - base < lvl + .005
        if sel.any():
            I2, J2 = I[sel], J[sel]
            c2 = np.concatenate([I2 * (n + 1) + J2, (I2 + 1) * (n + 1) + J2, (I2 + 1) * (n + 1) + J2 + 1, I2 * (n + 1) + J2 + 1])
            u2, inv2 = np.unique(c2, return_inverse=True)
            ax = X0 + (u2 // (n + 1)) * STEP - px; ay = X0 + (u2 % (n + 1)) * STEP - py
            am = D.meshes.new("agua"); am.from_pydata(np.stack([ax, ay, np.full_like(ax, base + lvl)], -1).tolist(), [], inv2.reshape(4, -1).T.tolist())
            am.materials.append(AGUA); ao = D.objects.new("agua_%d" % r, am); ligar(ao); ao.parent = piv

    # ---------------- detalhes por mapa
    area = len(I) * STEP * STEP
    def ponto():
        q = int(R() * len(I)); x = float(CX[I[q], J[q]] + (R() - .5) * STEP); y = float(CY[I[q], J[q]] + (R() - .5) * STEP)
        return x, y, float(hA(x, y))
    L = lambda x, y: (x - px, y - py)
    def arvores(col, dens, cond, esc=(.75, 1.35)):
        pts = []
        for _ in range(int(area * dens)):
            x, y, z = ponto()
            if cond(x, y, z - base): pts.append((*L(x, y), z, esc[0] + R() * (esc[1] - esc[0])))
        espalhar("arv_%d_%s" % (r, col.name if col else "x"), col, pts, piv)

    if b == "floresta":
        arvores(C_CONIF, 1100, lambda x, y, h: h > .06 and fbm(x * 1.3 + 40, y * 1.3, 3) > .4)
        arvores(C_FOLHA, 500, lambda x, y, h: h > .06 and fbm(x * 1.3 + 40, y * 1.3, 3) > .45)
    elif b == "outono":
        arvores(C_OUT, 1300, lambda x, y, h: fbm(x * 1.6 + 20, y * 1.6, 3) > .4)
    elif b == "castelo":
        arvores(C_FOLHA, 300, lambda x, y, h: math.hypot(x - sd["x"], y - sd["y"]) > 1.15)
    elif b == "neve":
        arvores(C_CONIF, 700, lambda x, y, h: h < .2)
    elif b == "praia":
        arvores(C_PALM, 650, lambda x, y, h: h > .035)
    elif b == "terror":
        arvores(C_MORTA, 700, lambda x, y, h: True, esc=(.7, 1.3))
    elif b == "deserto":
        arvores(C_CACTO, 70, lambda x, y, h: h < .2)
    elif b == "campo":
        arvores(C_FOLHA, 80, lambda x, y, h: True)
    # nuvens nos picos
    if b == "neve" and sd["big"]:
        picos = sorted((ponto() for _ in range(600)), key=lambda p: -p[2])
        esc_ = []
        for p in picos:
            if len(esc_) >= 4: break
            if all(math.hypot(q[0] - p[0], q[1] - p[1]) > .55 for q in esc_): esc_.append(p)
        for (x, y, z) in esc_:
            for q in range(2):
                bpy.ops.mesh.primitive_cube_add(size=1)
                nv = bpy.context.active_object; nv.name = "nuvem"
                nv.scale = (.7 + R() * .5, .55 + R() * .4, .22 + R() * .1)
                nv.location = (x - px + (R() - .5) * .4, y - py + (R() - .5) * .4, z * (.82 + q * .2) + .05)
                nv.rotation_euler = (0, 0, R() * 3)
                nv.data.materials.append(NUV); nv.parent = piv
    if sd["big"]:
        construir(b, sd, piv, px, py, hA, r)
    cont += 1
log("placas criadas", cont)

# ------------------------------------------------------------------ compositor: brilho, separação de cor, desfoque nas bordas, vinheta
s.use_nodes = True
ct = s.node_tree; ct.nodes.clear()
rl = ct.nodes.new("CompositorNodeRLayers"); comp = ct.nodes.new("CompositorNodeComposite")
gl = ct.nodes.new("CompositorNodeGlare"); gl.glare_type = "FOG_GLOW"; gl.quality = "HIGH"; gl.threshold = 0.85; gl.size = 8; gl.mix = -0.5
ct.links.new(rl.outputs["Image"], gl.inputs["Image"])
ld = ct.nodes.new("CompositorNodeLensdist"); ld.use_fit = True; ld.inputs["Dispersion"].default_value = 0.012
ct.links.new(gl.outputs["Image"], ld.inputs["Image"])
db = ct.nodes.new("CompositorNodeDBlur"); db.iterations = 10; db.center_x = .5; db.center_y = .49; db.zoom = .14
ct.links.new(ld.outputs["Image"], db.inputs["Image"])
em = ct.nodes.new("CompositorNodeEllipseMask"); em.x = .5; em.y = .49; em.width = .78; em.height = .44
bl = ct.nodes.new("CompositorNodeBlur"); bl.size_x = 220; bl.size_y = 220; bl.filter_type = "GAUSS"
ct.links.new(em.outputs["Mask"], bl.inputs["Image"])
mx = ct.nodes.new("CompositorNodeMixRGB")
ct.links.new(bl.outputs["Image"], mx.inputs[0]); ct.links.new(db.outputs["Image"], mx.inputs[1]); ct.links.new(ld.outputs["Image"], mx.inputs[2])
em2 = ct.nodes.new("CompositorNodeEllipseMask"); em2.x = .5; em2.y = .5; em2.width = 1.25; em2.height = .8
bl2 = ct.nodes.new("CompositorNodeBlur"); bl2.size_x = 300; bl2.size_y = 300
ct.links.new(em2.outputs["Mask"], bl2.inputs["Image"])
vg = ct.nodes.new("CompositorNodeMapRange"); vg.inputs[3].default_value = .62; vg.inputs[4].default_value = 1.0
ct.links.new(bl2.outputs["Image"], vg.inputs[0])
mv = ct.nodes.new("CompositorNodeMixRGB"); mv.blend_type = "MULTIPLY"; mv.inputs[0].default_value = 1
ct.links.new(mx.outputs["Image"], mv.inputs[1]); ct.links.new(vg.outputs[0], mv.inputs[2])
cb = ct.nodes.new("CompositorNodeColorBalance"); cb.correction_method = "LIFT_GAMMA_GAIN"
cb.lift = (0.94, 1.0, 1.07); cb.gamma = (0.99, 1.0, 1.02); cb.gain = (1.07, 1.0, 0.9)
ct.links.new(ld.outputs["Image"], cb.inputs["Image"])
ct.links.new(cb.outputs["Image"], comp.inputs["Image"])

log("cena pronta; renderizando")
renderizar()
log("fim")
