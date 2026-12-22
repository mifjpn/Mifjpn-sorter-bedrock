import { world, system } from "@minecraft/server";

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
