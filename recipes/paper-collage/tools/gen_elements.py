#!/usr/bin/env python3
"""Generate collage elements with Gemini image models: one object per image, vintage black-and-white photo, on a flat
chroma-green background (cut out later by key_sticker.py). Resumable: an element whose PNG exists is skipped.

    gen_elements.py elements.json OUTDIR [--only id,id] [--model gemini-3-pro-image-preview] [--workers 4]
elements.json: [{"id": "knife", "prompt": "a Swiss army knife with blades and tools opened"}]  (optional: "aspect", "size": "2K", "style")
"""
import argparse, json, os, sys, time
from concurrent.futures import ThreadPoolExecutor

STYLE = ("Vintage black-and-white documentary photograph of the object alone, 1950s look, sharp detail, even studio light, "
         "the whole object fully visible with generous margin, no frame, no border, no photo-print edge, no people, no hands, "
         "no text, no logos. Isolated on a perfectly flat, uniform pure chroma green background (#00B140) filling the whole "
         "image edge to edge, no shadow, no gradient.")


def key():
    k = os.environ.get("GEMINI_API_KEY")
    if not k:
        sys.exit("GEMINI_API_KEY not set")
    return k


def gen(client, model, it, out):
    from google.genai import types
    dst = os.path.join(out, it["id"] + ".png")
    if os.path.exists(dst):
        return it["id"], "cached"
    prompt = f'{it["prompt"]}. {it.get("style", STYLE)}'
    err = None
    for attempt in range(4):
        try:
            ic = dict(aspect_ratio=it.get("aspect", "1:1"))
            if it.get("size"): ic["image_size"] = it["size"]          # "2K" / "4K" on gemini-3-pro-image-preview
            cfg = types.GenerateContentConfig(response_modalities=["IMAGE"], image_config=types.ImageConfig(**ic))
            r = client.models.generate_content(model=model, contents=prompt, config=cfg)
            for part in r.candidates[0].content.parts:
                if getattr(part, "inline_data", None) and part.inline_data.data:
                    open(dst + ".part", "wb").write(part.inline_data.data)
                    os.replace(dst + ".part", dst)
                    return it["id"], "ok"
            err = "no image in the response"
        except Exception as e:      # noqa: BLE001
            err = f"{type(e).__name__}: {str(e)[:160]}"
        time.sleep(3 + 4 * attempt)
    return it["id"], "FAILED " + err


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("out")
    ap.add_argument("--only"); ap.add_argument("--model", default="gemini-3-pro-image-preview"); ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    from google import genai
    client = genai.Client(api_key=key())
    os.makedirs(a.out, exist_ok=True)
    items = [it for it in json.load(open(a.spec)) if not a.only or it["id"] in a.only.split(",")]
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        for i, s in ex.map(lambda it: gen(client, a.model, it, a.out), items):
            print(f"{i}: {s}", flush=True)


if __name__ == "__main__":
    main()
