# Texto -> imagem (FLUX) -> modelo 3D (Hunyuan3D) pelos Spaces do Hugging Face.
# Uso: python modelo3d.py api            (mostra as APIs dos Spaces)
#      python modelo3d.py gerar NOME "descrição" [url_da_imagem]
import os, sys, shutil, json
from gradio_client import Client, handle_file

TOKEN = os.environ.get("HF_TOKEN") or None
ESPACOS_3D = ["tencent/Hunyuan3D-2.1", "tencent/Hunyuan3D-2"]
ESPACO_IMG = "black-forest-labs/FLUX.1-schnell"

def api():
    print("token presente:", bool(TOKEN))
    for e in [ESPACO_IMG] + ESPACOS_3D:
        print("\n==================", e)
        try:
            c = Client(e, token=TOKEN)
            c.view_api(print_info=True)
        except Exception as ex:
            print("ERRO:", ex)

if __name__ == "__main__":
    if sys.argv[1] == "api":
        api()

ESTILO = (", single object, full view, centered, isolated on a plain light grey background, "
          "studio product photo, soft even lighting, no shadows, highly detailed, sharp focus, 3d game asset")

def copiar(src, dest):
    if isinstance(src, dict):
        src = src.get("path") or src.get("value")
    shutil.copy(src, dest)
    print("salvo:", dest, os.path.getsize(dest), "bytes")
    return dest

def gerar(nome, descricao, imagem_url=""):
    os.makedirs("saida", exist_ok=True)
    if imagem_url:
        img = handle_file(imagem_url)
        ref = None
    else:
        print("gerando imagem de referência...")
        c = Client(ESPACO_IMG, token=TOKEN)
        res, seed = c.predict(prompt=descricao + ESTILO, seed=0, randomize_seed=True, width=1024, height=1024,
                              num_inference_steps=4, api_name="/infer")
        ref = copiar(res, f"saida/{nome}_ref.png")
        img = handle_file(ref)
    for e in ESPACOS_3D:
        try:
            print("gerando 3D em", e)
            c = Client(e, token=TOKEN)
            kw = dict(image=img, steps=30, guidance_scale=5.0, seed=1234, octree_resolution=380,
                      check_box_rembg=True, num_chunks=8000, randomize_seed=True, api_name="/generation_all")
            if e.endswith("Hunyuan3D-2"):
                kw["caption"] = None
            out = c.predict(**kw)
            print("retorno:", [type(o).__name__ for o in out], out[3] if len(out) > 3 else "")
            branco, textura = out[0], out[1]
            copiar(branco, f"saida/{nome}_sem_textura.glb")
            copiar(textura, f"saida/{nome}.glb")
            try:
                ex = c.predict(file_out=handle_file(branco if isinstance(branco, str) else branco["path"]),
                               file_out2=handle_file(textura if isinstance(textura, str) else textura["path"]),
                               file_type="glb", reduce_face=False, export_texture=True, target_face_num=200000,
                               api_name="/on_export_click")
                copiar(ex[1], f"saida/{nome}_export.glb")
            except Exception as ex2:
                print("export extra falhou:", ex2)
            return
        except Exception as ex:
            print("falhou em", e, ":", ex)
    sys.exit(1)

if __name__ == "__main__" and sys.argv[1] == "gerar":
    gerar(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "")
