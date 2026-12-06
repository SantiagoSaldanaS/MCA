(function (global) {
  'use strict';

  const BASE =
    'https://raw.githubusercontent.com/InventivetalentDev/minecraft-assets/1.21.1/assets/minecraft/textures';
  const ISO_BASE = 'https://mc.nerothe.com/img/1.21.4';
  const DIRT_URL = `${BASE}/block/dirt.png`;
  const CRAFTING_TABLE_TOP_URL = `${BASE}/block/crafting_table_top.png`;

  const TEXTURE_ALIASES = {
    crafting_table: 'block/crafting_table_front.png',
    enchanting_table: 'block/enchanting_table_top.png',
    piston: 'block/piston_side.png',
    sticky_piston: 'block/piston_top_sticky.png',
    furnace: 'block/furnace_front.png',
    bookshelf: 'block/bookshelf.png',
    oak_log: 'block/oak_log.png',
    oak_planks: 'block/oak_planks.png',
    cobblestone: 'block/cobblestone.png',
    obsidian: 'block/obsidian.png',
    glass: 'block/glass.png',
    torch: 'block/torch.png',
    rail: 'block/rail.png',
    hopper: 'item/hopper.png',
    cake: 'item/cake.png',
    beacon: 'block/beacon.png',
    chest: ['item/chest.png', 'block/oak_planks.png'],
  };

  function normalizeItemName(itemName) {
    return String(itemName || '')
      .trim()
      .toLowerCase()
      .replace(/^minecraft:/, '')
      .replace(/\s+/g, '_');
  }

  function createFallbackBadge(clean, sizePx, title) {
    const badge = document.createElement('span');
    badge.className = 'mc-icon-fallback';
    badge.title = title;
    badge.textContent = clean.replace(/_/g, ' ') || '?';
    badge.style.display = 'inline-flex';
    badge.style.alignItems = 'center';
    badge.style.justifyContent = 'center';
    badge.style.width = `${sizePx}px`;
    badge.style.height = `${sizePx}px`;
    badge.style.padding = '2px';
    badge.style.boxSizing = 'border-box';
    badge.style.overflow = 'hidden';
    badge.style.textAlign = 'center';
    badge.style.lineHeight = '1.05';
    badge.style.fontSize = `${Math.max(8, Math.floor(sizePx * 0.24))}px`;
    badge.style.fontWeight = '600';
    badge.style.wordBreak = 'break-word';
    badge.style.color = '#f3f4f6';
    badge.style.backgroundColor = 'rgba(24, 24, 27, 0.78)';
    badge.style.border = '1px solid rgba(255, 255, 255, 0.25)';
    badge.style.borderRadius = '3px';
    return badge;
  }

  function createIcon(itemName, sizePx = 40) {
    const label = String(itemName || '');
    const clean = normalizeItemName(label);
    const wrapper = document.createElement('span');
    wrapper.className = 'mc-icon';
    wrapper.style.display = 'inline-flex';
    wrapper.style.alignItems = 'center';
    wrapper.style.justifyContent = 'center';
    wrapper.style.width = `${sizePx}px`;
    wrapper.style.height = `${sizePx}px`;
    wrapper.style.verticalAlign = 'middle';

    if (!clean) {
      wrapper.appendChild(createFallbackBadge('', sizePx, label));
      return wrapper;
    }

    const isoCandidate = `${ISO_BASE}/minecraft_${clean}.png`;

    const aliasEntry = TEXTURE_ALIASES[clean];
    const aliasCandidates = aliasEntry
      ? (Array.isArray(aliasEntry) ? aliasEntry : [aliasEntry]).map(
          (path) => `${BASE}/${path}`
        )
      : [];

    const defaultCandidates = [
      `${BASE}/item/${clean}.png`,
      `${BASE}/block/${clean}.png`,
      `${BASE}/block/${clean}_top.png`,
      `${BASE}/block/${clean}_front.png`,
    ];

    const candidates = Array.from(
      new Set([isoCandidate, ...aliasCandidates, ...defaultCandidates])
    );

    const img = document.createElement('img');
    img.width = sizePx;
    img.height = sizePx;
    img.alt = label;
    img.title = label;
    img.decoding = 'async';
    img.loading = 'lazy';
    img.style.width = `${sizePx}px`;
    img.style.height = `${sizePx}px`;
    img.style.imageRendering = 'pixelated';
    img.style.objectFit = 'contain';
    img.style.display = 'block';

    let attempt = 0;
    img.onerror = function () {
      attempt += 1;
      if (attempt < candidates.length) {
        img.src = candidates[attempt];
      } else {
        img.onerror = null;
        wrapper.replaceChild(createFallbackBadge(clean, sizePx, label), img);
      }
    };

    img.src = candidates[0];
    wrapper.appendChild(img);
    return wrapper;
  }

  global.MCAssets = {
    BASE,
    ISO_BASE,
    DIRT_URL,
    CRAFTING_TABLE_TOP_URL,
    TEXTURE_ALIASES,
    createIcon,
  };
})(window);
