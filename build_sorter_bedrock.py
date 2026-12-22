#!/usr/bin/env python3
# Clean-Room MIT Builder for Mifjpn-Sorter-Bedrock.mcaddon (Script API Sorter BP + UI RP)
import os, io, json, uuid, shutil, zipfile
from PIL import Image, ImageDraw

def duuid(k):
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, "mifjpn.sorter.addon.v2." + k))

SORTER_JS = """import { world, system } from "@minecraft/server";

function itemGroup(typeId) {
  const id = typeId.toLowerCase();
  if (id.indexOf("sword") !== -1 || id.indexOf("pickaxe") !== -1 || id.indexOf("axe") !== -1 || id.indexOf("shovel") !== -1 || id.indexOf("hoe") !== -1 || id.indexOf("bow") !== -1 || id.indexOf("trident") !== -1 || id.indexOf("mace") !== -1) return "0_tools";
  if (id.indexOf("helmet") !== -1 || id.indexOf("chestplate") !== -1 || id.indexOf("leggings") !== -1 || id.indexOf("boots") !== -1 || id.indexOf("shield") !== -1 || id.indexOf("elytra") !== -1) return "1_armor";
  if (id.indexOf("ingot") !== -1 || id.indexOf("diamond") !== -1 || id.indexOf("emerald") !== -1 || id.indexOf("netherite") !== -1 || id.indexOf("redstone") !== -1 || id.indexOf("lapis") !== -1 || id.indexOf("quartz") !== -1 || id.indexOf("coal") !== -1 || id.indexOf("raw_") !== -1) return "2_valuables";
  if (id.indexOf("cooked") !== -1 || id.indexOf("bread") !== -1 || id.indexOf("apple") !== -1 || id.indexOf("stew") !== -1 || id.indexOf("beef") !== -1 || id.indexOf("pork") !== -1 || id.indexOf("carrot") !== -1 || id.indexOf("potato") !== -1 || id.indexOf("berries") !== -1 || id.indexOf("melon_slice") !== -1) return "3_food";
  return "4_general";
}

function sortRange(container, startSlot, endSlot) {
  const raw = [];
  for (let i = startSlot; i <= endSlot; i++) {
    const it = container.getItem(i);
    if (it) raw.push(it.clone());
  }
  if (raw.length === 0) return { count: 0, merged: 0 };

  const merged = [];
  let mergeOps = 0;
  for (let i = 0; i < raw.length; i++) {
    const cur = raw[i];
    let rem = cur.amount;
    for (let j = 0; j < merged.length; j++) {
      const dst = merged[j];
      if (dst.amount < dst.maxAmount && dst.isStackableWith(cur)) {
        const move = Math.min(dst.maxAmount - dst.amount, rem);
        dst.amount = dst.amount + move;
        rem = rem - move;
        mergeOps++;
        if (rem <= 0) break;
      }
    }
    if (rem > 0) {
      cur.amount = rem;
      merged.push(cur);
    }
  }

  merged.sort((a, b) => {
    const ga = itemGroup(a.typeId);
    const gb = itemGroup(b.typeId);
    if (ga !== gb) return ga < gb ? -1 : 1;
    if (a.typeId !== b.typeId) return a.typeId < b.typeId ? -1 : 1;
    return b.amount - a.amount;
  });

  for (let i = startSlot; i <= endSlot; i++) {
    const idx = i - startSlot;
    container.setItem(i, idx < merged.length ? merged[idx] : undefined);
  }
  return { count: merged.length, merged: mergeOps };
}

function notify(player, msg) {
  try { player.onScreenDisplay.setActionBar(msg); } catch (e) {}
  try { player.dimension.playSound("random.click", player.location, { volume: 0.6, pitch: 1.25 }); } catch (e) {}
}

if (world.afterEvents && world.afterEvents.entityHitBlock) {
  world.afterEvents.entityHitBlock.subscribe((ev) => {
    const ent = ev.damagingEntity;
    const blk = ev.hitBlock;
    if (!ent || ent.typeId !== "minecraft:player" || !ent.isSneaking || !blk) return;
    const inv = blk.getComponent("minecraft:inventory");
    if (!inv || !inv.container) return;
    system.run(() => {
      const res = sortRange(inv.container, 0, inv.container.size - 1);
      notify(ent, "[Sorter] Container sorted (" + res.count + " stacks, " + res.merged + " merged)");
    });
  });
}

if (world.afterEvents && world.afterEvents.itemUse) {
  world.afterEvents.itemUse.subscribe((ev) => {
    const p = ev.source;
    if (!p || p.typeId !== "minecraft:player" || !p.isSneaking) return;
    const rot = p.getRotation();
    if (!rot || rot.x < 78) return;
    const inv = p.getComponent("minecraft:inventory");
    if (!inv || !inv.container || inv.container.size <= 9) return;
    system.run(() => {
      const res = sortRange(inv.container, 9, inv.container.size - 1);
      notify(p, "[Sorter] Inventory sorted [hotbar kept] (" + res.count + " stacks)");
    });
  });
}

if (system.afterEvents && system.afterEvents.scriptEventReceive) {
  system.afterEvents.scriptEventReceive.subscribe((ev) => {
    if (ev.id !== "mifjpn:sort") return;
    const p = ev.sourceEntity;
    if (!p || p.typeId !== "minecraft:player") return;
    const inv = p.getComponent("minecraft:inventory");
    if (!inv || !inv.container || inv.container.size <= 9) return;
    const res = sortRange(inv.container, 9, inv.container.size - 1);
    notify(p, "[Sorter] Inventory sorted (" + res.count + " stacks, " + res.merged + " merged)");
  });
}
"""

def make_icon():
    img = Image.new("RGBA", (128, 128), (22, 28, 38, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([3, 3, 124, 124], outline=(110, 215, 165, 245), width=3)
    cols = [(110, 215, 165, 240), (96, 180, 245, 240), (245, 190, 96, 240)]
    for row in range(3):
        for col in range(3):
            x, y = 20 + col * 30, 20 + row * 30
            d.rounded_rectangle([x, y, x + 24, y + 24], radius=4, fill=cols[row], outline=(255, 255, 255, 180), width=1)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()

def build():
    root = os.path.dirname(os.path.abspath(__file__))
    icon_bytes = make_icon()
    rp_uuid = duuid("rp_header")

    rp_mf = {
        "format_version": 2,
        "header": {"name": "Mifjpn Inventory Sorter UI (RP)", "description": "Clean Container Highlight UI for Mifjpn Sorter (MIT)", "uuid": rp_uuid, "version": [1, 0, 0], "min_engine_version": [1, 21, 80]},
        "modules": [{"type": "resources", "description": "Sorter UI Resources", "uuid": duuid("rp_mod"), "version": [1, 0, 0]}]
    }
    rp_buf = io.BytesIO()
    with zipfile.ZipFile(rp_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", json.dumps(rp_mf, indent=2))
        zf.writestr("pack_icon.png", icon_bytes)
        zf.writestr("ui/_global_variables.json", json.dumps({"$container_title_text_color": [0.88, 0.96, 0.92]}, indent=2))
    rp_bytes = rp_buf.getvalue()

    bp_mf = {
        "format_version": 2,
        "header": {"name": "Mifjpn Inventory & Chest Sorter (BP)", "description": "Sneak+Tap Chest/Barrel/Shulker or /scriptevent mifjpn:sort Stack Merger & Sorter (MIT)", "uuid": duuid("bp_header"), "version": [1, 0, 0], "min_engine_version": [1, 21, 80]},
        "modules": [
            {"type": "data", "description": "Sorter Behavior Data", "uuid": duuid("bp_data"), "version": [1, 0, 0]},
            {"type": "script", "language": "javascript", "description": "Sorter Script API", "uuid": duuid("bp_script"), "version": [1, 0, 0], "entry": "scripts/main.js"}
        ],
        "dependencies": [
            {"module_name": "@minecraft/server", "version": "1.19.0"},
            {"uuid": rp_uuid, "version": [1, 0, 0]}
        ]
    }
    bp_buf = io.BytesIO()
    with zipfile.ZipFile(bp_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", json.dumps(bp_mf, indent=2))
        zf.writestr("pack_icon.png", icon_bytes)
        zf.writestr("scripts/main.js", SORTER_JS)
    bp_bytes = bp_buf.getvalue()

    with open(os.path.join(root, "Mifjpn-Sorter-Bedrock.mcpack"), "wb") as f:
        f.write(rp_bytes)
    addon_p = os.path.join(root, "Mifjpn-Sorter-Bedrock.mcaddon")
    with zipfile.ZipFile(addon_p, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("Mifjpn-Sorter-Bedrock-RP.mcpack", rp_bytes)
        zf.writestr("Mifjpn-Sorter-Bedrock-BP.mcpack", bp_bytes)
    print(f"[Sorter Addon OK] Mifjpn-Sorter-Bedrock.mcaddon ({os.path.getsize(addon_p):,} bytes)")

if __name__ == "__main__":
    build()
