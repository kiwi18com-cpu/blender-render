# Imagens por IA nos Spaces do Hugging Face.
# Uso: python imagem_ia.py api ESPACO [ESPACO...]
#      python imagem_ia.py editar NOME "instrução" URL_IMAGEM [espaço]
#      python imagem_ia.py gerar NOME "descrição" [largura] [altura]
import os, sys, shutil, json
from gradio_client import Client, handle_file
TOKEN = os.environ.get("HF_TOKEN") or None

def api(espacos):
    for e in espacos:
        print("\n==================", e)
        try:
            Client(e, token=TOKEN).view_api(print_info=True)
        except Exception as ex:
            print("ERRO:", ex)

if __name__ == "__main__" and sys.argv[1] == "api":
    api(sys.argv[2:])

def salvar(res, dest):
    if isinstance(res, (list, tuple)):
        res = res[-1] if res[-1] else res[0]
    if isinstance(res, dict):
        res = res.get("path") or res.get("url")
    shutil.copy(res, dest)
    print("salvo:", dest, os.path.getsize(dest), "bytes", flush=True)

RENDER = "https://github.com/kiwi18com-cpu/blender-render/releases/download/renders/noct_v01_0001.png"
INSTR = ("Transform this image into an ultra-realistic cinematic movie poster key art. Keep the exact composition, "
         "the camera looking down from above, and the exact shape of the tilted square logo with the square hole in its center. "
         "Every puzzle piece of the logo is a different highly detailed miniature world seen from above: a dense realistic city "
         "with skyscrapers and streets, snowy mountain peaks with soft clouds around them, tropical beach with turquoise water, "
         "autumn forest with orange trees, a volcano with glowing lava rivers, a medieval castle with a village, a desert canyon, "
         "green farmland, a dark misty forest. Photorealistic terrain and textures, thousands of tiny realistic trees, realistic water, "
         "rock cliffs on the broken edges, some broken pieces floating around, warm golden hour sunlight with long shadows, "
         "deep space background full of stars, epic, ultra detailed, sharp, Unreal Engine 5 cinematic quality.")
DESC = ("Ultra-realistic cinematic movie poster key art, vertical. View from above looking down at a giant floating logo shaped like "
        "a tilted square with a square hole in the center, built from many broken puzzle pieces of different miniature worlds "
        "fitting together: dense city with skyscrapers, snowy mountains with clouds, tropical beach with turquoise sea, autumn forest, "
        "volcano with lava rivers, medieval castle and village, desert canyon, farmland, dark misty forest. Rock cliffs along the cracks, "
        "small pieces floating around, golden hour sunlight, deep space with stars all around, motion streaks at the edges, epic scale, "
        "ultra detailed, Unreal Engine 5, 8k.")

def noct():
    trabalhos = [
        ("kontext_a", "black-forest-labs/FLUX.1-Kontext-Dev", dict(input_image=handle_file(RENDER), prompt=INSTR, seed=11, randomize_seed=False, guidance_scale=2.8, steps=30, api_name="/infer")),
        ("kontext_b", "black-forest-labs/FLUX.1-Kontext-Dev", dict(input_image=handle_file(RENDER), prompt=INSTR, seed=77, randomize_seed=False, guidance_scale=3.2, steps=30, api_name="/infer")),
        ("fluxdev", "black-forest-labs/FLUX.1-dev", dict(prompt=DESC, seed=5, randomize_seed=False, width=768, height=1344, guidance_scale=3.5, num_inference_steps=30, api_name="/infer")),
        ("qwen", "Qwen/Qwen-Image-Edit", dict(image=handle_file(RENDER), prompt=INSTR, seed=3, randomize_seed=False, true_guidance_scale=4.0, num_inference_steps=40, rewrite_prompt=False, api_name="/infer")),
    ]
    for nome, esp, kw in trabalhos:
        try:
            print("==>", nome, esp, flush=True)
            out = Client(esp, token=TOKEN).predict(**kw)
            salvar(out[0] if isinstance(out, (list, tuple)) else out, f"saida/noct_{nome}.png")
        except Exception as ex:
            print("FALHOU", nome, ":", ex, flush=True)

if __name__ == "__main__" and sys.argv[1] == "noct":
    noct()
