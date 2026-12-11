# Noctorium (remake com Hunyuan3D): 5 lajes geradas no Hunyuan3D cortadas em 5 pedaços irregulares
# que juntos formam a logo do Roblox (quadrado inclinado com furo vazio), vistos de cima no espaço.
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


# ------------------------------------------------------------------ forma da logo e os 5 cortes
HS, HH = 4.0, 1.0                      # meio-lado do quadrado e do furo
def no_quadrado(ang, h):
    c, s_ = math.cos(ang), math.sin(ang)
    k = h / max(abs(c), abs(s_))
    return np.array([c * k, s_ * k])
def borda(a0, a1, h, passo=math.radians(2)):
    """pontos sobre a borda do quadrado de a0 até a1 (sentido do sinal), com os cantos exatos."""
    sent = 1 if a1 >= a0 else -1
    angs = list(np.arange(a0, a1, sent * passo)) + [a1]
    cantos = [math.radians(45 + 90 * q) for q in range(-8, 9)]
    angs += [c for c in cantos if min(a0, a1) < c < max(a0, a1)]
    angs = sorted(set(round(a, 9) for a in angs), reverse=(sent < 0))
    return [no_quadrado(a, h) for a in angs]

CORTES = [math.radians(a) for a in (14, 86, 158, 226, 298)]
def corte(ang, semente):
    """linha irregular do furo até a borda de fora."""
    p0 = no_quadrado(ang, HH); p1 = no_quadrado(ang, HS)
    d = p1 - p0; L = np.linalg.norm(d); t_ = d / L; nn = np.array([-t_[1], t_[0]])
    pts = []
    N = 34
    for i in range(N + 1):
        t = i / N
        off = (math.sin(t * 7.1 + semente) * .5 + math.sin(t * 15.3 + semente * 2.3) * .3 + math.sin(t * 31 + semente * 5.1) * .2)
        off *= .42 * math.sin(math.pi * t) ** .7
        pts.append(p0 + d * t + nn * off)
    return pts
LINHAS = [corte(a, 1.7 + k * 2.9) for k, a in enumerate(CORTES)]

def poligono(k):
    a0 = CORTES[k]; a1 = CORTES[(k + 1) % 5] + (2 * math.pi if k == 4 else 0)
    c0 = LINHAS[k]; c1 = LINHAS[(k + 1) % 5]
    pts = list(c0) + borda(a0, a1, HS)[1:-1] + list(reversed(c1)) + borda(a1, a0, HH)[1:-1]
    return np.array(pts)

def denso(P, passo=0.03):
    out = []
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        n_ = max(1, int(math.ceil(np.linalg.norm(b - a) / passo)))
        for q in range(n_):
            out.append(a + (b - a) * q / n_)
    return np.array(out)

def dentro_pol(P, x, y):
    res = np.zeros(x.shape, bool)
    xa, ya = P[:, 0], P[:, 1]; xb, yb = np.roll(xa, -1), np.roll(ya, -1)
    for i in range(len(P)):
        c = ((ya[i] > y) != (yb[i] > y))
        xi = (xb[i] - xa[i]) * (y - ya[i]) / ((yb[i] - ya[i]) + 1e-12) + xa[i]
        res ^= c & (x < xi)
    return res

# ------------------------------------------------------------------ modelos do Hunyuan3D
URL = "https://github.com/kiwi18com-cpu/blender-render/releases/download/modelos/"
def importar(nome):
    p = _pega(URL + nome, "/tmp/hy/" + nome)
    antes = set(D.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    novos = [o for o in D.objects if o not in antes]
    malhas = [o for o in novos if o.type == "MESH"]
    vs, fs, ms, base = [], [], [], 0
    for o in malhas:
        o.data.transform(o.matrix_world)
    for o in novos:
        if o.type != "MESH": D.objects.remove(o)
    for o in malhas:
        o.parent = None; o.matrix_world = Matrix.Identity(4)
    if len(malhas) > 1:
        with bpy.context.temp_override(active_object=malhas[0], selected_editable_objects=malhas, object=malhas[0]):
            bpy.ops.object.join()
    ob = malhas[0]
    log("importado", nome, len(ob.data.polygons), "faces")
    return ob

PAREDE = mat_parede("parede")
RAIZ = vazio("logo", (0, 0, 0)); RAIZ.rotation_euler = (0, 0, math.radians(15))
ARQS = ["pedaco_%d.glb" % (i + 1) for i in range(5)]
GIROS = [0, 90, 180, 270, 90]
for k in range(5):
    P = poligono(k)
    mn, mx_ = P.min(0), P.max(0); ctr = (mn + mx_) / 2; tam = mx_ - mn
    ob = importar(ARQS[k])
    me = ob.data
    nv = len(me.vertices)
    co = np.zeros(nv * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    # gira, centraliza e escala a laje pra cobrir o pedaço (corta por dentro, longe das beiradas da laje)
    g = math.radians(GIROS[k]); cg, sg = math.cos(g), math.sin(g)
    co[:, 0], co[:, 1] = co[:, 0] * cg - co[:, 1] * sg, co[:, 0] * sg + co[:, 1] * cg
    lo, hi = co.min(0), co.max(0)
    # altura do "chão": mediana das alturas do topo numa grade
    esc = max(tam[0] / (hi[0] - lo[0]), tam[1] / (hi[1] - lo[1])) * 1.16
    co[:, 0] = (co[:, 0] - (lo[0] + hi[0]) / 2) * esc + ctr[0]
    co[:, 1] = (co[:, 1] - (lo[1] + hi[1]) / 2) * esc + ctr[1]
    co[:, 2] = (co[:, 2] - hi[2]) * esc * 0.8
    me.vertices.foreach_set("co", co.ravel()); me.update()
    # raios de cima pra achar a altura do chão na borda do pedaço
    from mathutils.bvhtree import BVHTree
    bm = bmesh.new(); bm.from_mesh(me)
    bvh = BVHTree.FromBMesh(bm)
    # apaga tudo que fica fora do pedaço
    npf = len(me.polygons)
    cen = np.zeros(npf * 3, np.float32); me.polygons.foreach_get("center", cen); cen = cen.reshape(-1, 3)
    fora = ~dentro_pol(P, cen[:, 0], cen[:, 1])
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(fora)[0].tolist()], context="FACES")
    bm.to_mesh(me); bm.free(); me.update()
    for m_ in me.materials:
        if m_ and m_.use_nodes:
            bb = m_.node_tree.nodes.get("Principled BSDF")
            if bb and not bb.inputs["Metallic"].is_linked: bb.inputs["Metallic"].default_value = 0.0
    log("pedaço", k + 1, "faces", len(me.polygons))
    # parede de rocha ao redor do pedaço, colada no chão
    B = denso(P, 0.025)
    zs = []
    for (x, y) in B:
        hs_ = []
        for dx in (-.05, 0, .05):
            for dy in (-.05, 0, .05):
                h = bvh.ray_cast(Vector((x + dx, y + dy, 60)), Vector((0, 0, -1)))
                if h[0] is not None: hs_.append(h[0].z)
        zs.append(min(hs_) if hs_ else np.nan)
    zs = np.array(zs)
    if np.isnan(zs).all(): zs[:] = 0
    zs = np.where(np.isnan(zs), np.nanmedian(zs), zs)
    w_ = 7; zp = np.concatenate([zs[-w_:], zs, zs[:w_]])
    zs = np.array([np.median(zp[i:i + 2 * w_ + 1]) for i in range(len(zs))]) - 0.006
    prof = 0.85 + 0.35 * np.abs(np.sin(np.arange(len(B)) * .21 + k)) * np.abs(np.sin(np.arange(len(B)) * .057 + 2 * k))
    wv, wf, wp = [], [], []
    nb = len(B)
    for i in range(nb):
        for q, t in enumerate((0, .2, .45, .7, 1)):
            wv.append((B[i, 0], B[i, 1], zs[i] - prof[i] * t)); wp.append(prof[i] * t)
    for i in range(nb):
        j = (i + 1) % nb
        for q in range(4):
            a, b_ = i * 5 + q, j * 5 + q
            wf.append((a, b_, b_ + 1, a + 1))
    wf.append(tuple(i * 5 + 4 for i in reversed(range(nb))))
    wm = D.meshes.new("parede"); wm.from_pydata(wv, [], wf)
    pa = wm.attributes.new("prof", "FLOAT", "POINT"); pa.data.foreach_set("value", wp)
    wm.materials.append(PAREDE)
    wo = D.objects.new("parede_%d" % k, wm); ligar(wo)
    # separa um pouco os pedaços (o furo e as fendas aparecem) e solta cada um num leve desnível
    piv = vazio("pedaco_%d" % (k + 1), (0, 0, 0)); piv.parent = RAIZ
    meio = (CORTES[k] + CORTES[(k + 1) % 5] + (2 * math.pi if k == 4 else 0)) / 2
    piv.location = (math.cos(meio) * .07, math.sin(meio) * .07, (R() - .5) * .3)
    piv.rotation_euler = ((R() - .5) * .03, (R() - .5) * .03, (R() - .5) * .02)
    ob.parent = piv; wo.parent = piv
    # nivela os pedaços pelo chão (mediana da altura do topo dentro do pedaço)
    amo = []
    while len(amo) < 300:
        x, y = mn[0] + R() * tam[0], mn[1] + R() * tam[1]
        if dentro_pol(P, np.array([x]), np.array([y]))[0]:
            h = bvh.ray_cast(Vector((x, y, 60)), Vector((0, 0, -1)))
            amo.append(h[0].z if h[0] is not None else np.nan)
    chao = float(np.nanmedian(amo)) if not np.isnan(amo).all() else 0.0
    piv.location.z -= chao
    log("pedaço", k + 1, "chão", round(chao, 3), "escala", round(esc, 3))

# lascas de rocha soltas em volta (dão profundidade)
for q in range(34):
    furo = q >= 24
    lim = (HH + .25 + R() * .4) if furo else (HS + .2 + R() * 1.0)
    t = R() * 8; side = int(t // 2); u = (t % 2 - 1) * lim
    x, y = [(u, -lim), (lim, u), (-u, lim), (-lim, -u)][side]
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1)
    r_ = bpy.context.active_object; r_.name = "lasca"
    sz = (.05 + R() * .22) * (.6 if furo else 1)
    r_.scale = (sz * (.8 + R() * .6), sz * (.8 + R() * .6), sz * (.6 + R() * .5))
    r_.location = (x, y, -1.2 + R() * 3.4); r_.rotation_euler = (R() * 3, R() * 3, R() * 3)
    dm = r_.modifiers.new("d", "DISPLACE"); tx = D.textures.new("l%d" % q, "VORONOI"); tx.noise_scale = .5; dm.texture = tx; dm.strength = .35
    r_.data.materials.append(PAREDE); r_.parent = RAIZ
    pa = r_.data.attributes.new("prof", "FLOAT", "POINT"); pa.data.foreach_set("value", [0.6] * len(r_.data.vertices))
log("pedaços montados")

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
