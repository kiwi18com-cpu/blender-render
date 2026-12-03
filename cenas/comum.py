# Base comum das cenas (Blender 4.2, Cycles CPU).
# Convencao: camera olha para +Y; "tela" e o plano XZ (Z pra cima).
import bpy, bmesh, math, os, sys, time
from mathutils import Vector

D = bpy.data
AQUI = os.path.dirname(os.path.abspath(__file__))
FONTES = os.path.normpath(os.path.join(AQUI, "..", "fontes"))
FPS = 30

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MODO = ARGS[0] if len(ARGS) > 0 else "quadros"
ARG = ARGS[1] if len(ARGS) > 1 else "1"
SAIDA = ARGS[2] if len(ARGS) > 2 else os.path.join(AQUI, "..", "out")
AMOSTRAS = int(ARGS[3]) if len(ARGS) > 3 else 96
ESCALA = int(ARGS[4]) if len(ARGS) > 4 else 100


def cena():
    return bpy.context.scene


# ---------------------------------------------------------------- render
def preparar(fim, fundo=(0, 0, 0), exposicao=0.0, olhar="AgX - Punchy", desfoque_mov=0.5):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = cena()
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = AMOSTRAS
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.02
    s.cycles.use_denoising = True
    try:
        s.cycles.denoiser = "OPENIMAGEDENOISE"
        s.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        s.cycles.denoising_prefilter = "ACCURATE"
    except Exception:
        pass
    s.cycles.max_bounces = 12
    s.cycles.diffuse_bounces = 3
    s.cycles.glossy_bounces = 6
    s.cycles.transmission_bounces = 12
    s.cycles.transparent_max_bounces = 16
    s.cycles.volume_bounces = 0
    s.cycles.caustics_reflective = False
    s.cycles.caustics_refractive = False
    s.cycles.blur_glossy = 1.0
    s.cycles.sample_clamp_indirect = 8.0
    s.render.resolution_x = 1920
    s.render.resolution_y = 1080
    s.render.resolution_percentage = ESCALA
    s.render.fps = FPS
    s.frame_start = 1
    s.frame_end = fim
    s.render.use_motion_blur = desfoque_mov > 0
    s.render.motion_blur_shutter = max(desfoque_mov, 0.01)
    s.render.film_transparent = False
    s.render.filter_size = 1.5
    s.render.use_persistent_data = True
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGB"
    s.render.image_settings.color_depth = "8"
    s.render.image_settings.compression = 15
    s.display_settings.display_device = "sRGB"
    s.view_settings.view_transform = "AgX"
    try:
        s.view_settings.look = olhar
    except Exception:
        s.view_settings.look = "None"
    s.view_settings.exposure = exposicao
    w = D.worlds.new("mundo")
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*fundo, 1)
    return s


HDRI = os.path.normpath(os.path.join(AQUI, "..", "hdri"))


def mundo_degrade(cores_camera, luz=(0.05, 0.05, 0.05), forca_luz=1.0, radial=False, angulo=0.0, hdri=None, hdri_forca=1.0, hdri_tinta=(1, 1, 1), hdri_giro=0.0, hdri_somar=False):
    """Camera ve um degrade em espaco de tela; o resto da cena e iluminado por uma cor lisa.
    cores_camera: lista de (posicao 0..1, (r,g,b))."""
    w = cena().world
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    bg_luz = nt.nodes.new("ShaderNodeBackground")
    bg_luz.inputs[0].default_value = (*luz, 1)
    bg_luz.inputs[1].default_value = forca_luz
    if hdri and os.path.exists(os.path.join(HDRI, hdri)):
        # luz e reflexos de um estudio real (HDRI CC0 do Poly Haven); a camera continua vendo o degrade
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = D.images.load(os.path.join(HDRI, hdri), check_existing=True)
        tce = nt.nodes.new("ShaderNodeTexCoord")
        mpe = nt.nodes.new("ShaderNodeMapping")
        mpe.inputs["Rotation"].default_value = (0, 0, math.radians(hdri_giro))
        nt.links.new(tce.outputs["Generated"], mpe.inputs["Vector"])
        nt.links.new(mpe.outputs["Vector"], env.inputs["Vector"])
        tin = nt.nodes.new("ShaderNodeMix")
        tin.data_type = "RGBA"
        tin.blend_type = "MULTIPLY"
        tin.inputs[0].default_value = 1.0
        nt.links.new(env.outputs["Color"], tin.inputs[6])
        tin.inputs[7].default_value = (*hdri_tinta, 1)
        if hdri_somar:
            # soma o estudio por cima da luz lisa (mantem a cor da cena)
            bg_env = nt.nodes.new("ShaderNodeBackground")
            nt.links.new(tin.outputs[2], bg_env.inputs[0])
            bg_env.inputs[1].default_value = hdri_forca
            soma = nt.nodes.new("ShaderNodeAddShader")
            nt.links.new(bg_luz.outputs[0], soma.inputs[0])
            nt.links.new(bg_env.outputs[0], soma.inputs[1])
            bg_luz = soma
        else:
            nt.links.new(tin.outputs[2], bg_luz.inputs[0])
            bg_luz.inputs[1].default_value = hdri_forca
        print("HDRI:", hdri, flush=True)
    elif hdri:
        print("HDRI FALTANDO:", hdri, flush=True)
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    grad = nt.nodes.new("ShaderNodeTexGradient")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    if radial:
        grad.gradient_type = "SPHERICAL"
        mp.inputs["Location"].default_value = (-0.5, -0.5, 0)
        mp.inputs["Scale"].default_value = (1.7, 1.7 * 9 / 16 * 1.0, 1)
        # centro em (0.5,0.5) e corrige aspecto 16:9
        mp.inputs["Scale"].default_value = (1.6, 0.9, 1)
        mp.inputs["Location"].default_value = (-0.8, -0.45, 0)
    else:
        mp.inputs["Rotation"].default_value = (0, 0, math.radians(angulo))
    nt.links.new(tc.outputs["Window"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], grad.inputs["Vector"])
    nt.links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
    els = ramp.color_ramp.elements
    els[0].position = cores_camera[0][0]
    els[0].color = (*cores_camera[0][1], 1)
    els[1].position = cores_camera[-1][0]
    els[1].color = (*cores_camera[-1][1], 1)
    for pos, cor in cores_camera[1:-1]:
        e = els.new(pos)
        e.color = (*cor, 1)
    ramp.color_ramp.interpolation = "EASE"
    nt.links.new(ramp.outputs["Color"], bg_cam.inputs["Color"])
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg_luz.outputs[0], mix.inputs[1])
    nt.links.new(bg_cam.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])


def hf(nome):
    """Primeiro quadro de uma parte renderizada em HyperFrames (projeto/hf/<nome>/f_0001.png), ou None."""
    p = os.path.join(PROJ, "hf", nome, "f_0001.png") if PROJ else None
    return p if p and os.path.exists(p) else None


PROJ = None


def compositor(brilho=0.0, limiar=1.0, tamanho=8, dispersao=0.008, vinheta=0.25, fundo=None):
    """fundo: caminho do 1o quadro do fundo em HyperFrames; o 3D (filme transparente) entra por cima dele."""
    s = cena()
    s.use_nodes = True
    nt = s.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    comp = nt.nodes.new("CompositorNodeComposite")
    ult = rl.outputs["Image"]
    if fundo:
        s.render.film_transparent = True
        s.cycles.film_transparent_glass = True
        s.cycles.film_transparent_roughness = 0.3
        im = D.images.load(fundo, check_existing=True)
        im.source = "SEQUENCE"
        ni = nt.nodes.new("CompositorNodeImage")
        ni.image = im
        ni.frame_duration = s.frame_end
        ni.frame_start = 1
        ni.frame_offset = 0
        ni.use_auto_refresh = True
        esc = nt.nodes.new("CompositorNodeScale")
        esc.space = "RENDER_SIZE"
        esc.frame_method = "STRETCH"
        nt.links.new(ni.outputs["Image"], esc.inputs["Image"])
        ao = nt.nodes.new("CompositorNodeAlphaOver")
        nt.links.new(esc.outputs["Image"], ao.inputs[1])
        nt.links.new(ult, ao.inputs[2])
        ult = ao.outputs["Image"]
        print("FUNDO HF:", fundo, flush=True)
    if brilho > -1:
        g = nt.nodes.new("CompositorNodeGlare")
        g.glare_type = "FOG_GLOW"
        g.quality = "HIGH"
        g.threshold = limiar
        g.size = tamanho
        g.mix = brilho
        nt.links.new(ult, g.inputs["Image"])
        ult = g.outputs["Image"]
    if vinheta > 0:
        # vinheta: elipse suave multiplicando a imagem
        em = nt.nodes.new("CompositorNodeEllipseMask")
        em.width, em.height = 1.15, 1.15
        bl = nt.nodes.new("CompositorNodeBlur")
        bl.filter_type = "GAUSS"
        bl.use_relative = True
        bl.factor_x = bl.factor_y = 25
        bl.size_x = bl.size_y = 400
        mx = nt.nodes.new("CompositorNodeMixRGB")
        mx.blend_type = "MULTIPLY"
        mx.inputs[0].default_value = vinheta
        nt.links.new(em.outputs["Mask"], bl.inputs["Image"])
        inv = nt.nodes.new("CompositorNodeMixRGB")
        inv.blend_type = "MIX"
        inv.inputs[0].default_value = 1.0
        inv.inputs[1].default_value = (0, 0, 0, 1)
        nt.links.new(bl.outputs["Image"], inv.inputs[2])
        nt.links.new(ult, mx.inputs[1])
        nt.links.new(inv.outputs["Image"], mx.inputs[2])
        ult = mx.outputs["Image"]
    if dispersao > 0:
        ld = nt.nodes.new("CompositorNodeLensdist")
        ld.use_fit = True
        # entradas: 0 imagem, 1 distorcao, 2 dispersao (o nome muda entre versoes)
        ld.inputs[1].default_value = 0.0
        ld.inputs[2].default_value = dispersao
        nt.links.new(ult, ld.inputs["Image"])
        ult = ld.outputs["Image"]
    nt.links.new(ult, comp.inputs["Image"])


def renderizar():
    s = cena()
    os.makedirs(SAIDA, exist_ok=True)
    if MODO == "quadros":
        quadros = [int(x) for x in ARG.split(",") if x.strip()]
        for f in quadros:
            t0 = time.time()
            s.frame_set(f)
            s.render.filepath = os.path.join(SAIDA, "f_%04d.png" % f)
            bpy.ops.render.render(write_still=True)
            print("QUADRO %d em %.1fs" % (f, time.time() - t0), flush=True)
    else:
        a, b = [int(x) for x in ARG.split("-")]
        s.frame_start, s.frame_end = a, b
        s.render.filepath = os.path.join(SAIDA, "f_####")
        t0 = time.time()
        bpy.ops.render.render(animation=True)
        print("FAIXA %s em %.1fs (%.1fs/quadro)" % (ARG, time.time() - t0, (time.time() - t0) / (b - a + 1)), flush=True)


# ---------------------------------------------------------------- objetos
def ligar(ob, colecao=None):
    (colecao or cena().collection).objects.link(ob)
    return ob


def vazio(nome="vazio", loc=(0, 0, 0), pai=None):
    ob = D.objects.new(nome, None)
    ob.location = loc
    ligar(ob)
    if pai:
        ob.parent = pai
    return ob


def caixa(nome, dx, dy, dz, raio=0.05, seg=8, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), pai=None):
    """Caixa arredondada (dx largura, dy profundidade, dz altura)."""
    me = D.meshes.new(nome)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= dx
        v.co.y *= dy
        v.co.z *= dz
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = D.objects.new(nome, me)
    ligar(ob)
    r = min(raio, min(dx, dy, dz) / 2 * 0.999)
    if r > 0:
        md = ob.modifiers.new("chanfro", "BEVEL")
        md.width = r
        md.segments = seg
        md.limit_method = "NONE"
        md.harden_normals = True
        md.miter_outer = "MITER_ARC"
    if mat:
        me.materials.append(mat)
    ob.location = loc
    ob.rotation_euler = rot
    if pai:
        ob.parent = pai
    return ob


def placa(nome, dx, dz, esp, raio, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), pai=None, seg=10):
    """Painel com cantos arredondados no plano XZ e quinas suaves (perfil): cantos de raio 'raio' vistos de frente."""
    me = D.meshes.new(nome)
    bm = bmesh.new()
    r = min(raio, dx / 2 * 0.999, dz / 2 * 0.999)
    pts = []
    n = 10
    for cx, cz, a0 in ((dx / 2 - r, dz / 2 - r, 0), (-dx / 2 + r, dz / 2 - r, 90), (-dx / 2 + r, -dz / 2 + r, 180), (dx / 2 - r, -dz / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    vf = [bm.verts.new((x, -esp / 2, z)) for x, z in pts]
    vt = [bm.verts.new((x, esp / 2, z)) for x, z in pts]
    bm.faces.new(vf)
    bm.faces.new(list(reversed(vt)))
    k = len(pts)
    for i in range(k):
        j = (i + 1) % k
        bm.faces.new((vf[i], vf[j], vt[j], vt[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = D.objects.new(nome, me)
    ligar(ob)
    md = ob.modifiers.new("chanfro", "BEVEL")
    md.width = min(esp * 0.45, r * 0.5)
    md.segments = seg
    md.limit_method = "ANGLE"
    md.angle_limit = math.radians(50)
    md.harden_normals = True
    md.miter_outer = "MITER_ARC"
    if mat:
        me.materials.append(mat)
    ob.location = loc
    ob.rotation_euler = rot
    if pai:
        ob.parent = pai
    return ob


def esfera(nome, r, mat=None, loc=(0, 0, 0), pai=None):
    me = D.meshes.new(nome)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=r)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = D.objects.new(nome, me)
    ligar(ob)
    if mat:
        me.materials.append(mat)
    ob.location = loc
    if pai:
        ob.parent = pai
    return ob


def toro(nome, R, r, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), pai=None):
    me = D.meshes.new(nome)
    bm = bmesh.new()
    nu, nv = 96, 32
    vs = []
    for i in range(nu):
        a = 2 * math.pi * i / nu
        row = []
        for j in range(nv):
            b = 2 * math.pi * j / nv
            x = (R + r * math.cos(b)) * math.cos(a)
            y = (R + r * math.cos(b)) * math.sin(a)
            z = r * math.sin(b)
            row.append(bm.verts.new((x, y, z)))
        vs.append(row)
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((vs[i][j], vs[(i + 1) % nu][j], vs[(i + 1) % nu][(j + 1) % nv], vs[i][(j + 1) % nv]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = D.objects.new(nome, me)
    ligar(ob)
    if mat:
        me.materials.append(mat)
    ob.location = loc
    ob.rotation_euler = rot
    if pai:
        ob.parent = pai
    return ob


def disco(nome, r, esp, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), pai=None, chanfro=0.04):
    """Moeda: cilindro deitado no plano XZ (face pra -Y) com borda arredondada."""
    me = D.meshes.new(nome)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=128, radius1=r, radius2=r, depth=esp)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = D.objects.new(nome, me)
    ligar(ob)
    md = ob.modifiers.new("chanfro", "BEVEL")
    md.width = min(chanfro, esp * 0.49)
    md.segments = 8
    md.limit_method = "ANGLE"
    md.harden_normals = True
    if mat:
        me.materials.append(mat)
    ob.location = loc
    ob.rotation_euler = (math.radians(90) + rot[0], rot[1], rot[2])
    if pai:
        ob.parent = pai
    return ob


def prisma(nome, pts2d, esp, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), pai=None, chanfro=0.02):
    """Forma 2D (no plano XZ) extrudada em Y."""
    me = D.meshes.new(nome)
    bm = bmesh.new()
    vf = [bm.verts.new((x, -esp / 2, z)) for x, z in pts2d]
    vt = [bm.verts.new((x, esp / 2, z)) for x, z in pts2d]
    bm.faces.new(vf)
    bm.faces.new(list(reversed(vt)))
    k = len(pts2d)
    for i in range(k):
        j = (i + 1) % k
        bm.faces.new((vf[i], vf[j], vt[j], vt[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = D.objects.new(nome, me)
    ligar(ob)
    if chanfro > 0:
        md = ob.modifiers.new("chanfro", "BEVEL")
        md.width = chanfro
        md.segments = 5
        md.limit_method = "ANGLE"
        md.harden_normals = True
    if mat:
        me.materials.append(mat)
    ob.location = loc
    ob.rotation_euler = rot
    if pai:
        ob.parent = pai
    return ob


_fontes = {}


def fonte(nome):
    if nome not in _fontes:
        _fontes[nome] = D.fonts.load(os.path.join(FONTES, nome), check_existing=True)
    return _fontes[nome]


def texto(corpo, tam, fonte_nome="Montserrat-700.ttf", mat=None, loc=(0, 0, 0), rot=(0, 0, 0), extr=0.0, chanfro=0.0,
          alin="CENTER", pai=None, espaco=1.0, nome="texto"):
    """Texto de frente pra camera (plano XZ)."""
    cu = D.curves.new(nome, "FONT")
    cu.body = corpo
    try:
        cu.font = fonte(fonte_nome)
    except Exception:
        cu.font = fonte("Montserrat-VF.ttf")
    cu.size = tam
    cu.extrude = extr
    cu.bevel_depth = chanfro
    cu.bevel_resolution = 4
    cu.align_x = alin
    cu.align_y = "CENTER"
    cu.space_character = espaco
    cu.resolution_u = 24
    ob = D.objects.new(nome, cu)
    ligar(ob)
    if mat:
        cu.materials.append(mat)
    ob.location = loc
    ob.rotation_euler = (math.radians(90) + rot[0], rot[1], rot[2])
    if pai:
        ob.parent = pai
    return ob


def linha(nome, pts, raio, mat=None, pai=None, loc=(0, 0, 0)):
    cu = D.curves.new(nome, "CURVE")
    cu.dimensions = "3D"
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (*c, 1)
    cu.bevel_depth = raio
    cu.bevel_resolution = 4
    cu.use_fill_caps = True
    ob = D.objects.new(nome, cu)
    ligar(ob)
    if mat:
        cu.materials.append(mat)
    ob.location = loc
    if pai:
        ob.parent = pai
    return ob


def textura_plano(nome, dx, dz, caminho, modo="emis", forca=1.0, brilho=True, rug=0.35, loc=(0, 0, 0), rot=(0, 0, 0), pai=None):
    """Plano no XZ (frente pra -Y) com uma imagem 2D nitida (PNG com transparencia).
    modo 'emis': tela que brilha (com verniz brilhante por cima se brilho=True).
    modo 'cor': impresso/adesivo (recebe luz da cena)."""
    me = D.meshes.new(nome)
    bm = bmesh.new()
    vs = [bm.verts.new(c) for c in ((-dx / 2, 0, -dz / 2), (dx / 2, 0, -dz / 2), (dx / 2, 0, dz / 2), (-dx / 2, 0, dz / 2))]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new("UVMap")
    for lp, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp[uv].uv = c
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    if me.polygons[0].normal.y > 0:
        me.flip_normals()
    ob = D.objects.new(nome, me)
    ligar(ob)
    img = D.images.load(caminho, check_existing=True)
    img.alpha_mode = "STRAIGHT"
    seq = os.path.basename(caminho) == "f_0001.png"
    if seq:
        img.source = "SEQUENCE"
    m = D.materials.new(nome + "_m")
    m.use_nodes = True
    m.blend_method = "HASHED"
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = img
    if seq:
        tx.image_user.frame_duration = cena().frame_end
        tx.image_user.frame_start = 1
        tx.image_user.frame_offset = 0
        tx.image_user.use_auto_refresh = True
    tx.interpolation = "Cubic"
    tx.extension = "CLIP"
    if modo == "emis":
        b.inputs["Base Color"].default_value = (0, 0, 0, 1)
        nt.links.new(tx.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = forca
        b.inputs["Roughness"].default_value = 0.4
        if brilho:
            b.inputs["Coat Weight"].default_value = 1.0
            b.inputs["Coat Roughness"].default_value = 0.03
    else:
        nt.links.new(tx.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = rug
        if forca > 0:
            nt.links.new(tx.outputs["Color"], b.inputs["Emission Color"])
            b.inputs["Emission Strength"].default_value = forca
    nt.links.new(tx.outputs["Alpha"], b.inputs["Alpha"])
    me.materials.append(m)
    ob.location = loc
    ob.rotation_euler = rot
    if pai:
        ob.parent = pai
    ob.visible_shadow = modo != "emis"
    return ob


# ---------------------------------------------------------------- materiais
def mat(nome, cor=(0.8, 0.8, 0.8), rug=0.4, metal=0.0, transm=0.0, ior=1.45, coat=0.0, coat_rug=0.03,
        emis=None, forca=0.0, alfa=1.0, sheen=0.0, sss=0.0, espec=0.5):
    m = D.materials.new(nome)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*cor, 1)
    b.inputs["Roughness"].default_value = rug
    b.inputs["Metallic"].default_value = metal
    b.inputs["Transmission Weight"].default_value = transm
    b.inputs["IOR"].default_value = ior
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = coat_rug
    b.inputs["Alpha"].default_value = alfa
    b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Subsurface Weight"].default_value = sss
    b.inputs["Specular IOR Level"].default_value = espec
    if emis:
        b.inputs["Emission Color"].default_value = (*emis, 1)
        b.inputs["Emission Strength"].default_value = forca
    return m


def bsdf(m):
    return m.node_tree.nodes["Principled BSDF"]


def vidro(nome, cor=(1, 1, 1), rug=0.02, ior=1.45):
    return mat(nome, cor=cor, rug=rug, transm=1.0, ior=ior)


def luz_pura(nome, cor, forca):
    """Emissao pura (neon, tela)."""
    m = D.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*cor, 1)
    e.inputs["Strength"].default_value = forca
    nt.links.new(e.outputs[0], o.inputs["Surface"])
    return m


def mat_degrade(nome, c1, c2, eixo="Z", rug=0.3, coat=0.5, emis_forca=0.0, ini=0.0, fim=1.0):
    """Cor em degrade pelas coordenadas Generated do objeto."""
    m = mat(nome, rug=rug, coat=coat)
    nt = m.node_tree
    b = bsdf(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].position = ini
    rp.color_ramp.elements[0].color = (*c1, 1)
    rp.color_ramp.elements[1].position = fim
    rp.color_ramp.elements[1].color = (*c2, 1)
    rp.color_ramp.interpolation = "EASE"
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs[eixo], rp.inputs["Fac"])
    nt.links.new(rp.outputs["Color"], b.inputs["Base Color"])
    if emis_forca > 0:
        nt.links.new(rp.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emis_forca
    return m


# ---------------------------------------------------------------- luzes e camera
def luz_area(nome, forca, tam, loc, alvo=(0, 0, 0), cor=(1, 1, 1), tam_y=None, visivel_reflexo=True):
    l = D.lights.new(nome, "AREA")
    l.energy = forca
    l.color = cor
    if tam_y:
        l.shape = "RECTANGLE"
        l.size = tam
        l.size_y = tam_y
    else:
        l.size = tam
    ob = D.objects.new(nome, l)
    ligar(ob)
    ob.location = loc
    mirar(ob, alvo)
    ob.visible_camera = False
    ob.visible_glossy = visivel_reflexo
    return ob


def softbox(nome, dx, dz, forca, loc, alvo=(0, 0, 0), cor=(1, 1, 1)):
    """Plano emissivo invisivel pra camera: gera reflexos com forma (janela de estudio)."""
    ob = placa(nome, dx, dz, 0.01, min(dx, dz) * 0.2, mat=luz_pura(nome + "_m", cor, forca), loc=loc)
    mirar(ob, alvo, eixo="-Y")
    ob.visible_camera = False
    ob.visible_shadow = False
    return ob


def mirar(ob, alvo, eixo="-Z"):
    d = Vector(alvo) - Vector(ob.location)
    up = "Y" if eixo == "-Z" else "Z"
    ob.rotation_euler = d.to_track_quat(eixo, up).to_euler()


def camera(loc=(0, -8, 0), lente=50, alvo=None, foco=None, f=2.8):
    cd = D.cameras.new("cam")
    cd.lens = lente
    cd.sensor_width = 36
    cd.clip_start = 0.05
    cd.clip_end = 500
    ob = D.objects.new("cam", cd)
    ligar(ob)
    ob.location = loc
    if alvo is not None:
        mirar(ob, alvo)
    else:
        ob.rotation_euler = (math.radians(90), 0, 0)
    cena().camera = ob
    if foco is not None:
        cd.dof.use_dof = True
        cd.dof.focus_object = foco
        cd.dof.aperture_fstop = f
        cd.dof.aperture_blades = 7
        cd.dof.aperture_rotation = math.radians(10)
    return ob


def tremor(ob, forca=0.004, escala=40.0, fase=0):
    """Respiracao de camera na mao (ruido nas rotacoes)."""
    if not ob.animation_data or not ob.animation_data.action:
        ob.keyframe_insert("rotation_euler", frame=1)
    act = ob.animation_data.action
    for i in range(3):
        fc = act.fcurves.find("rotation_euler", index=i)
        if fc is None:
            ob.keyframe_insert("rotation_euler", index=i, frame=1)
            fc = act.fcurves.find("rotation_euler", index=i)
        md = fc.modifiers.new("NOISE")
        md.strength = forca * (1.0 if i != 1 else 0.5)
        md.scale = escala
        md.phase = fase + i * 17.3


# ---------------------------------------------------------------- animacao
def anim(dono, attr, chaves, indice=-1):
    """chaves: [(quadro, valor, interp, easing)] - interp/easing valem pro trecho que comeca nessa chave.
    interp: BEZIER, LINEAR, CONSTANT, SINE, QUAD, CUBIC, QUART, QUINT, EXPO, CIRC, BACK, ELASTIC, BOUNCE
    easing: AUTO, EASE_IN, EASE_OUT, EASE_IN_OUT"""
    for ch in chaves:
        q, v = ch[0], ch[1]
        if indice >= 0:
            getattr(dono, attr)[indice] = v
        else:
            setattr(dono, attr, v)
        dono.keyframe_insert(attr, index=indice, frame=q)
    idb = dono.id_data
    caminho = dono.path_from_id(attr) if dono != idb else attr
    act = idb.animation_data.action
    for fc in act.fcurves:
        if fc.data_path != caminho:
            continue
        if indice >= 0 and fc.array_index != indice:
            continue
        for ch in chaves:
            q = ch[0]
            interp = ch[2] if len(ch) > 2 else "BEZIER"
            eas = ch[3] if len(ch) > 3 else "AUTO"
            for kp in fc.keyframe_points:
                if abs(kp.co.x - q) < 0.01:
                    kp.interpolation = interp
                    kp.easing = eas
                    if interp == "BACK":
                        kp.back = ch[4] if len(ch) > 4 else 1.6
                    if interp == "BEZIER":
                        kp.handle_left_type = "AUTO_CLAMPED"
                        kp.handle_right_type = "AUTO_CLAMPED"


def deriva(ob, attr, indice, amp, periodo, fase=0.0, q0=1, q1=300):
    """Movimento continuo senoidal (flutuar)."""
    base = getattr(ob, attr)[indice]
    for q in range(q0, q1 + 1, 6):
        getattr(ob, attr)[indice] = base + amp * math.sin(2 * math.pi * (q / periodo) + fase)
        ob.keyframe_insert(attr, index=indice, frame=q)
    getattr(ob, attr)[indice] = base


def segundos(s):
    return int(round(s * FPS)) + 1
