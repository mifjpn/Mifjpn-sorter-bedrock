#!/usr/bin/env python3
import os, shutil, json, uuid, wave, zipfile
import numpy as np
from PIL import Image, ImageDraw

SR = 24000
u5 = lambda s: str(uuid.uuid5(uuid.NAMESPACE_DNS, s))

def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)

def save_wav(path, sig):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pk = float(np.max(np.abs(sig)))
    if pk > 1e-6:
        sig = sig / pk * 0.85
    pcm = np.clip(sig * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

def pack_zip(bdir, out):
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for r, _, fs in os.walk(bdir):
            for fn in sorted(fs):
                fp = os.path.join(r, fn)
                zf.write(fp, os.path.relpath(fp, bdir).replace(os.sep, "/"))
    shutil.rmtree(os.path.dirname(bdir), ignore_errors=True)

def build():
    root = os.path.dirname(os.path.abspath(__file__))
    bdir = os.path.join(root, "_tmp", "srt")
    ut = os.path.join(bdir, "textures", "ui")
    os.makedirs(ut, exist_ok=True)
    c = Image.new("RGBA", (64, 64), (24, 28, 36, 235))
    ImageDraw.Draw(c).rectangle([0, 0, 63, 63], outline=(62, 74, 94, 255), width=3)
    c.save(os.path.join(ut, "item_cell.png"))
    write_json(os.path.join(ut, "item_cell.json"), {"nineslice_size": 6, "base_size": [64, 64]})
    h = Image.new("RGBA", (64, 64), (80, 210, 175, 52))
    ImageDraw.Draw(h).rectangle([0, 0, 63, 63], outline=(95, 240, 200, 255), width=4)
    h.save(os.path.join(ut, "highlight_slot.png"))
    write_json(os.path.join(ut, "highlight_slot.json"), {"nineslice_size": 6, "base_size": [64, 64]})
    ds = chr(36)
    write_json(os.path.join(bdir, "ui", "_global_variables.json"), {
        ds + "generic_button_text_color": [0.92, 0.96, 1.0],
        ds + "title_text_color": [0.45, 0.92, 0.80],
        ds + "pocket_title_text_color": [0.45, 0.92, 0.80],
        ds + "main_header_text_color": [0.88, 0.94, 0.98]
    })
    write_json(os.path.join(bdir, "manifest.json"), {
        "format_version": 2,
        "header": {"name": "Mifjpn Inventory Sorter UI", "description": "Dark-slate inventory grid & quick-sort slot highlights (MIT)", "uuid": u5("mifjpn.srt.h"), "version": [1,0,0], "min_engine_version": [1,26,0]},
        "modules": [{"type": "resources", "description": "Sorter UI", "uuid": u5("mifjpn.srt.r"), "version": [1,0,0]}]
    })
    ic = Image.new("RGBA", (128, 128), (20, 24, 32, 255))
    d = ImageDraw.Draw(ic)
    d.rectangle([4, 4, 123, 123], outline=(95, 240, 200, 240), width=3)
    for r in range(3):
        for k in range(3):
            d.rectangle([20 + k*31, 20 + r*31, 44 + k*31, 44 + r*31], outline=(95, 240, 200, 255), width=3)
    ic.save(os.path.join(bdir, "pack_icon.png"))
    pack_zip(bdir, os.path.join(root, "Mifjpn-Sorter-Bedrock.mcpack"))

if __name__ == "__main__":
    build()
