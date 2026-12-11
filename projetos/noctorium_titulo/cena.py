# Título NOCTORIUM feito do mesmo jeito da logo: cada letra é um pedaço de terreno flutuante
# (topo com o chão de um mundo, laterais de rocha), mesma luz de cinema. Fundo transparente.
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


RNG = np.random.default_rng(91)
def R():
    return float(RNG.random())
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


s = preparar(1, olhar="AgX - Medium High Contrast", desfoque_mov=0)
s.render.resolution_x, s.render.resolution_y = 1600, 640
s.render.film_transparent = True
s.render.image_settings.color_mode = "RGBA"
s.view_settings.exposure = 0.8
s.cycles.max_bounces = 8
w = s.world; nt = w.node_tree; nt.nodes["Background"].inputs[0].default_value = (0.22, 0.3, 0.55, 1); nt.nodes["Background"].inputs[1].default_value = 0.6
sl = D.lights.new("sol", "SUN"); sl.energy = 7.0; sl.angle = math.radians(1.2); sl.color = (1.0, 0.74, 0.48)
so = D.objects.new("sol", sl); ligar(so); so.rotation_euler = (math.radians(58), 0, math.radians(-128))
fl = D.lights.new("contorno", "SUN"); fl.energy = 1.8; fl.color = (0.38, 0.6, 1.0); fl.angle = math.radians(6)
fo = D.objects.new("contorno", fl); ligar(fo); fo.rotation_euler = (math.radians(70), 0, math.radians(55))
kl = D.lights.new("espaco_rosa", "SUN"); kl.energy = 0.7; kl.color = (0.95, 0.45, 1.0); kl.angle = math.radians(15)
ko = D.objects.new("espaco_rosa", kl); ligar(ko); ko.rotation_euler = (math.radians(55), 0, math.radians(150))
cam = camera(loc=(0, -5.9, 7.05), alvo=(0, 0.1, 0))
cam.data.lens = 50

# ------------------------------------------------------------------ letras
FONTE = _pega("https://raw.githubusercontent.com/google/fonts/main/ofl/titanone/TitanOne-Regular.ttf", "/tmp/fontes/TitanOne.ttf")
try:
    fnt = D.fonts.load(FONTE)
except Exception as e:
    log("fonte falhou", e); fnt = D.fonts.load(os.path.join(FONTES, "Anton-Regular.ttf"))
cu = D.curves.new("titulo", "FONT"); cu.body = "NOCTORIUM"; cu.font = fnt
cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.size = 1.0; cu.space_character = 1.04
cu.extrude = 0.2; cu.bevel_depth = 0.014; cu.bevel_resolution = 2; cu.resolution_u = 8
tob = D.objects.new("titulo", cu); ligar(tob)
bpy.context.view_layer.objects.active = tob; tob.select_set(True)
bpy.ops.object.convert(target="MESH")
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=0.0005)
bpy.ops.mesh.separate(type="LOOSE"); bpy.ops.object.mode_set(mode="OBJECT")
letras = [o for o in D.objects if o.type == "MESH" and o.name.startswith("titulo")]
def cx_(o):
    v = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); return v.reshape(-1, 3)[:, 0].mean()
letras.sort(key=cx_)
log("letras", len(letras))

# um mundo por letra: (texturas, tinta, emissão)
MUNDOS = [
    ("cracked_red_ground", (1.1, .62, .42), None),            # N deserto vermelho
    ("snow_field_aerial", (1.6, 1.65, 1.8), None),          # O neve
    ("aerial_grass_rock", (.9, 1.15, .75), None),              # C floresta
    ("burned_ground_01", (.35, .3, .28), (1.0, .32, .04)),     # T lava
    ("aerial_rocks_02", (.3, .22, .42), (.6, .2, 1.0)),      # O terror / cristais
    ("aerial_asphalt_01", (.75, .78, .85), None),             # R cidade
    ("coast_sand_01", (1.1, 1.0, .82), None),                 # I praia
    ("grass_ground", (.9, 1.1, .75), None),                   # U vila
    ("forest_leaves_02", (1.25, .62, .3), None),              # M outono
]
def mat_topo(nome, tex, tint, emis):
    m = D.materials.new(nome); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    co = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    c = mix_rgb(nt, 1, _tex_layer(nt, co, tex, 4.5, R() * 6), tint, "MULTIPLY")
    nt.links.new(c, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .88
    bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(c, bw.inputs[0])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .45; bp.inputs["Distance"].default_value = .01
    nt.links.new(bw.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    if emis:
        # rachaduras finas brilhando (bordas de voronoi entortadas)
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6; nz.inputs["Detail"].default_value = 4
        nt.links.new(co, nz.inputs["Vector"])
        mxv = nt.nodes.new("ShaderNodeMix"); mxv.data_type = "VECTOR"; mxv.inputs[0].default_value = .12
        nt.links.new(co, mxv.inputs[4]); nt.links.new(nz.outputs["Color"], mxv.inputs[5])
        vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 7
        nt.links.new(mxv.outputs[1], vo.inputs["Vector"])
        rp = nt.nodes.new("ShaderNodeValToRGB")
        rp.color_ramp.elements[0].position = 0.0; rp.color_ramp.elements[0].color = (*emis, 1)
        rp.color_ramp.elements[1].position = .035; rp.color_ramp.elements[1].color = (0, 0, 0, 1)
        nt.links.new(vo.outputs["Distance"], rp.inputs["Fac"])
        nt.links.new(rp.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 5
    return m
PAREDE = mat_parede("parede")
CRISTAL = mat("cristal", cor=(.6, .3, 1.0), rug=.15, emis=(.55, .2, 1.0), forca=6)
PRED = [mat("pr_%d" % q, cor=c, rug=.5) for q, c in enumerate([(.32, .35, .42), (.22, .25, .32), (.45, .47, .52), (.16, .18, .24)])]
LAVA_L = mat("lava_luz", cor=(1, .35, .05), rug=.4, emis=(1, .35, .05), forca=12)

M_PINE = modelo("pine_sapling_medium", .16); M_SHR = modelo("shrub_02", .05); M_TREE = modelo("tree_small_02", .13)
C_PIN = colecao("pinhos", [M_PINE]); C_FOL = colecao("folhas", [M_TREE, M_SHR, M_SHR])

from mathutils.bvhtree import BVHTree
TOPO = 0.2
for i, ob in enumerate(letras):
    tex, tint, emis = MUNDOS[i % len(MUNDOS)]
    me = ob.data
    me.materials.clear(); me.materials.append(mat_topo("topo_%d" % i, tex, tint, emis)); me.materials.append(PAREDE)
    nrm = np.zeros(len(me.polygons) * 3, np.float32); me.polygons.foreach_get("normal", nrm); nrm = nrm.reshape(-1, 3)
    cen = np.zeros(len(me.polygons) * 3, np.float32); me.polygons.foreach_get("center", cen); cen = cen.reshape(-1, 3)
    idx = np.where((nrm[:, 2] > .5) & (cen[:, 2] > 0), 0, 1).astype(np.int32)
    me.polygons.foreach_set("material_index", idx)
    vco = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", vco); vco = vco.reshape(-1, 3)
    pa = me.attributes.new("prof", "FLOAT", "POINT"); pa.data.foreach_set("value", (np.clip(TOPO + .014 - vco[:, 2], 0, 1) * .8).tolist())
    for p in me.polygons: p.use_smooth = False
    # flutuando de leve, cada letra um pedaço solto
    piv = vazio("letra_%d" % i, (0, 0, (R() - .5) * .12))
    piv.rotation_euler = ((R() - .5) * .06, (R() - .5) * .06, (R() - .5) * .05)
    ob.parent = piv
    # detalhes em cima
    bvh = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
    mn, mx_ = vco.min(0), vco.max(0)
    def pontos(qtd, borda=.03):
        out = []
        for _ in range(qtd * 6):
            if len(out) >= qtd: break
            x = mn[0] + R() * (mx_[0] - mn[0]); y = mn[1] + R() * (mx_[1] - mn[1])
            h = bvh.ray_cast(Vector((x, y, 5)), Vector((0, 0, -1)))
            if h[0] is None or h[1].z < .95 or h[0].z < TOPO - .001: continue
            ok = all(bvh.ray_cast(Vector((x + dx, y + dy, 5)), Vector((0, 0, -1)))[0] is not None and
                     bvh.ray_cast(Vector((x + dx, y + dy, 5)), Vector((0, 0, -1)))[1].z > .95
                     for dx, dy in ((borda, 0), (-borda, 0), (0, borda), (0, -borda)))
            if ok: out.append((x, y, h[0].z))
        return out
    if tex in ("aerial_grass_rock", "snow_field_aerial"):
        espalhar("pinhos_%d" % i, C_PIN, [(x, y, z, .7 + R() * .6) for x, y, z in pontos(22)], ob)
    if tex in ("grass_ground", "forest_leaves_02"):
        espalhar("folhas_%d" % i, C_FOL, [(x, y, z, .7 + R() * .6) for x, y, z in pontos(18)], ob)
    if tex == "aerial_asphalt_01":
        for (x, y, z) in pontos(40, .03):
            h = .05 + R() ** 2 * .3; lx = .025 + R() * .02
            cz = caixa("predio", lx, lx * (.8 + R() * .4), h, raio=.003, seg=2,
                       mat=PRED[int(R() * 4)],
                       loc=(x, y, z + h / 2), pai=ob)
    if emis and tex == "aerial_rocks_02":
        for (x, y, z) in pontos(9, .03):
            for q in range(3):
                bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=.014 + R() * .01, depth=.06 + R() * .07)
                k_ = bpy.context.active_object; k_.data.materials.append(CRISTAL); k_.parent = ob
                k_.location = (x + (R() - .5) * .03, y + (R() - .5) * .03, z + .03)
                k_.rotation_euler = ((R() - .5) * .8, (R() - .5) * .8, R() * 3)
    if emis and tex == "burned_ground_01":
        for (x, y, z) in pontos(4, .03):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=.012)
            k_ = bpy.context.active_object; k_.data.materials.append(LAVA_L); k_.parent = ob; k_.location = (x, y, z)

# lascas soltas
for q in range(16):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1)
    r_ = bpy.context.active_object
    sz = .025 + R() * .06
    r_.scale = (sz * (.8 + R() * .6), sz * (.8 + R() * .6), sz * (.6 + R() * .5))
    sx = -1 if R() < .5 else 1
    r_.location = (sx * (3.0 + R() * 1.0) if q < 6 else (R() - .5) * 6.2, (R() - .5) * 1.6 if q < 6 else (-.75 if R() < .5 else .75) - (R() - .5) * .3, -.4 + R() * .9)
    r_.rotation_euler = (R() * 3, R() * 3, R() * 3)
    dm = r_.modifiers.new("d", "DISPLACE"); tx = D.textures.new("l%d" % q, "VORONOI"); tx.noise_scale = .5; dm.texture = tx; dm.strength = .35
    r_.data.materials.append(PAREDE)
    pa = r_.data.attributes.new("prof", "FLOAT", "POINT"); pa.data.foreach_set("value", [0.6] * len(r_.data.vertices))

log("título pronto; renderizando")
renderizar()
