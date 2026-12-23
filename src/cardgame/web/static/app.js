// Browser side of the game. It never decides what is legal: the server sends
// the legal targets for every card and minion, and this file only shows them
// and sends the player's clicks back as actions.

const AI_STEP_DELAY_MS = 1100;

// Shown in the art window when there is no image in assets/cards/
const CARD_ART = {
  "Goblin": "👺",
  "Al Kharid Warrior": "⚔️",
  "Barbarian": "🪓",
  "Hill Giant": "🗿",
  "Wind Strike": "🌪️",
  "Shark": "🦈",
};

// Cosmetic only: shown on cards that have no rules text
const FLAVOR = {
  "Goblin": "Lumbridge's most famous resident.",
  "Al Kharid Warrior": "Guards the palace for a handful of coins.",
  "Barbarian": "Fights for glory. And loot.",
};

const ui = {
  game: null,        // the latest state from the server
  selected: null,    // {kind: "play" | "attack", index, targets} while aiming
  busy: false,       // true while waiting for the server or replaying the AI
  images: {},        // card slug -> image url
  viewerName: null,  // hot-seat: whose eyes we are looking through
};

const $ = (id) => document.getElementById(id);

// ---------- Talking to the server ----------

async function api(path, body) {
  const options = body === undefined
    ? {}
    : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) {
    throw new Error(typeof data.detail === "string" ? data.detail : "That is not allowed");
  }
  return data;
}

async function startGame(vsAi) {
  hideOverlay();
  ui.viewerName = null;
  const data = await api("/api/new-game", { vs_ai: vsAi });
  applyState(data, { animate: false });
  showBanner(data.my_turn ? "Your turn" : `${data.enemy.name}'s turn`);
}

async function sendAction(action) {
  ui.busy = true;
  clearSelection();
  render();
  try {
    const data = await api("/api/action", action);
    applyState(data.after_action);
    if (data.ai_steps.length > 0) {
      showBanner(`${data.enemy.name}'s turn`);
      await sleep(AI_STEP_DELAY_MS * 0.6);
    }
    for (const step of data.ai_steps) {
      showBanner(step.text);
      await sleep(AI_STEP_DELAY_MS * 0.35);
      applyState(step.state);
      await sleep(AI_STEP_DELAY_MS * 0.65);
    }
    ui.busy = false;
    applyState(data);
    if (data.ai_steps.length > 0 && !data.winner) showBanner("Your turn");
  } catch (error) {
    ui.busy = false;
    toast(error.message);
    render();
  }
}

// ---------- State changes and their effects ----------

function applyState(next, { animate = true } = {}) {
  const prev = ui.game;
  ui.game = next;
  if (animate && prev) {
    // Remember what changed, then show it after the new DOM exists
    const effects = diffEffects(prev, next);
    render(effects.summoned);
    effects.floats.forEach(([selector, amount]) => floatNumber(selector, amount));
  } else {
    render();
  }

  if (next.winner) {
    showGameOver(next);
  } else if (!next.vs_ai && next.my_turn && ui.viewerName && ui.viewerName !== next.you.name) {
    showPassDevice(next.you.name);
  }
  ui.viewerName = next.you.name;
}

function diffEffects(prev, next) {
  const floats = [];
  const summoned = new Set();
  // In hot-seat the "you" side flips, so only compare when it is the same hero
  if (prev.you.name !== next.you.name) return { floats, summoned };

  for (const side of ["you", "enemy"]) {
    const heroDelta = next[side].hitpoints - prev[side].hitpoints;
    if (heroDelta) floats.push([heroSelector(side), heroDelta]);

    const before = prev[side].board;
    const after = next[side].board;
    if (after.length > before.length) {
      // A played minion is always put at the end of the board
      summoned.add(`${side}:${after.length - 1}`);
    } else if (after.length === before.length) {
      after.forEach((minion, i) => {
        const delta = minion.health - before[i].health;
        if (delta) floats.push([minionSelector(side, i), delta]);
      });
    }
  }
  return { floats, summoned };
}

// ---------- Rendering ----------

function render(summoned = new Set()) {
  const game = ui.game;
  if (!game) return;
  const aiming = ui.selected !== null;
  document.body.classList.toggle("aiming", aiming);

  $("enemy-hand").innerHTML = "<div class='card-back'></div>".repeat(game.enemy.hand_size);
  $("enemy-hero").innerHTML = heroHTML(game.enemy, "enemy");
  $("my-hero").innerHTML = heroHTML(game.you, "you");

  $("enemy-board").innerHTML = game.enemy.board
    .map((m, i) => minionHTML(m, "enemy-board", i, summoned.has(`enemy:${i}`)))
    .join("");
  $("my-board").innerHTML = game.you.board
    .map((m, i) => minionHTML(m, "my-board", i, summoned.has(`you:${i}`)))
    .join("");

  const hand = game.you.hand;
  $("my-hand").innerHTML = hand.map((card, i) => handCardHTML(card, i, hand.length)).join("");

  const endTurn = $("end-turn");
  endTurn.disabled = !game.my_turn || ui.busy || !!game.winner;
  endTurn.classList.toggle("nothing-left", game.my_turn && !ui.busy && !anythingToDo(game));

  if (!aiming) hideArrow();
}

function anythingToDo(game) {
  return game.you.hand.some((c) => c.targets.length > 0)
    || game.you.board.some((m) => m.targets.length > 0);
}

function heroHTML(hero, side) {
  const zone = side === "enemy" ? "enemy-hero" : "my-hero";
  const isTarget = side === "enemy" && isTargetIndex(null);
  const gems = Array.from({ length: hero.max_prayer }, (_, i) =>
    `<div class="gem ${i < hero.prayer ? "full" : ""}"></div>`).join("");
  const counts = side === "enemy"
    ? `📜 Deck ${hero.deck_size} · ✋ Hand ${hero.hand_size}`
    : `📜 Deck ${hero.deck_size}`;
  return `
    <div class="hero ${isTarget ? "target" : ""}" data-zone="${zone}" title="${esc(hero.name)}">
      ${side === "enemy" ? "🧙" : "🧝"}
      <div class="hp ${hero.hitpoints <= 5 ? "low" : ""}">${hero.hitpoints}</div>
    </div>
    <div class="hero-info">
      <div class="hero-name">${esc(hero.name)}</div>
      <div class="prayer">${gems}</div>
      <div class="prayer-text">🙏 Prayer ${hero.prayer}/${hero.max_prayer}</div>
      <div class="counts">${counts}</div>
    </div>`;
}

function handCardHTML(card, index, handSize) {
  const playable = ui.game.my_turn && !ui.busy && card.targets.length > 0;
  const selected = ui.selected?.kind === "play" && ui.selected.index === index;
  // Fan the cards out like a hand of playing cards
  const offset = index - (handSize - 1) / 2;
  const style = `--tilt: ${offset * 3}; --lift: ${Math.abs(offset) * 4}`;
  const classes = [playable ? "playable" : "unplayable", selected ? "selected" : ""];
  return cardHTML(card, { zone: "hand", index, classes, style });
}

function minionHTML(minion, zone, index, summoned) {
  const mine = zone === "my-board";
  const classes = [
    minion.guard ? "guard" : "",
    mine && ui.game.my_turn && !ui.busy && minion.targets.length > 0 ? "ready" : "",
    !mine && isTargetIndex(index) ? "target" : "",
    mine && ui.selected?.kind === "attack" && ui.selected.index === index ? "selected" : "",
    summoned ? "summoned" : "",
  ];
  const extras = (minion.guard ? `<div class="shield" title="Guard">🛡️</div>` : "")
    + (mine && !minion.can_attack ? `<div class="zzz" title="Can't attack this turn">z<sup>z</sup></div>` : "");
  return cardHTML({ ...minion, kind: "minion" }, { zone, index, classes, extras });
}

function cardHTML(card, { zone, index, classes = [], style = "", extras = "" }) {
  const isMinion = card.kind === "minion";
  const damaged = isMinion && card.max_health !== undefined && card.health < card.max_health;
  const stats = isMinion
    ? `<div class="stat attack" title="Attack">${card.attack}</div>
       <div class="stat health ${damaged ? "damaged" : ""}" title="Health">${card.health}</div>`
    : "";
  return `
    <div class="card ${isMinion ? "minion-card" : "spell-card"} ${classes.join(" ")}"
         data-zone="${zone}" data-index="${index}" style="${style}">
      <div class="cost" title="Prayer cost">${card.cost}</div>
      <div class="art">${artHTML(card.name)}</div>
      <div class="name-banner">${esc(card.name)}</div>
      <div class="type-line">${isMinion ? "Minion" : "Spell"}</div>
      <div class="text-box">${textHTML(card)}</div>
      ${stats}
      ${extras}
    </div>`;
}

function artHTML(name) {
  const image = ui.images[slug(name)];
  if (image) return `<img src="${image}" alt="">`;
  return `<span class="emoji">${CARD_ART[name] ?? "✨"}</span>`;
}

function textHTML(card) {
  if (card.text) {
    // "Passive: Guard" -> bold trigger, line breaks between powers
    return card.text
      .split("\n")
      .map((line) => esc(line).replace(/^([^:]+):/, "<b>$1:</b>"))
      .join("<br>");
  }
  const flavor = FLAVOR[card.name];
  return flavor ? `<span class="flavor">"${esc(flavor)}"</span>` : "";
}

// ---------- Mouse input ----------

document.addEventListener("click", (event) => {
  if (ui.busy || !ui.game || ui.game.winner) return;
  const el = event.target.closest("[data-zone]");

  if (ui.selected) {
    if (el && el.classList.contains("target")) {
      chooseTarget(el);
      return;
    }
    const sameCard = el && isSelectedElement(el);
    clearSelection();
    render();
    if (!el || sameCard) return;
  }
  if (!el) return;

  const index = Number(el.dataset.index);
  if (el.dataset.zone === "hand") clickHandCard(index, el);
  else if (el.dataset.zone === "my-board") clickMyMinion(index, el);
});

document.addEventListener("contextmenu", (event) => {
  if (ui.selected) {
    event.preventDefault();
    clearSelection();
    render();
  }
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && ui.selected) {
    clearSelection();
    render();
  }
});

document.addEventListener("mousemove", (event) => {
  if (ui.selected) drawArrow(event.clientX, event.clientY);
});

$("end-turn").addEventListener("click", (event) => {
  event.stopPropagation();
  if (!ui.busy && ui.game?.my_turn) sendAction({ type: "end_turn" });
});

function clickHandCard(index, el) {
  const game = ui.game;
  const card = game.you.hand[index];
  if (!game.my_turn) return refuse(el, "It is not your turn");
  if (card.targets.length === 0) {
    if (card.cost > game.you.prayer) return refuse(el, `Not enough prayer (needs ${card.cost})`);
    if (card.kind === "minion" && game.you.board.length >= 5) return refuse(el, "Your board is full");
    return refuse(el, "You can't play that right now");
  }
  if (card.needs_target) {
    ui.selected = { kind: "play", index, targets: card.targets };
    render();
    return;
  }
  sendAction({ type: "play", hand_index: index, target_index: null });
}

function clickMyMinion(index, el) {
  const minion = ui.game.you.board[index];
  if (!ui.game.my_turn) return refuse(el, "It is not your turn");
  if (minion.targets.length === 0) {
    return refuse(el, minion.can_attack ? "Nothing to attack" : `${minion.name} can't attack this turn`);
  }
  ui.selected = { kind: "attack", index, targets: minion.targets };
  render();
}

async function chooseTarget(targetEl) {
  const targetIndex = targetEl.dataset.zone === "enemy-hero" ? null : Number(targetEl.dataset.index);
  const { kind, index } = ui.selected;
  if (kind === "attack") {
    await lunge(minionSelector("you", index), targetEl);
    sendAction({ type: "attack", attacker_index: index, target_index: targetIndex });
  } else {
    sendAction({ type: "play", hand_index: index, target_index: targetIndex });
  }
}

function refuse(el, message) {
  el.classList.remove("shake");
  void el.offsetWidth; // restart the animation
  el.classList.add("shake");
  toast(message);
}

function clearSelection() {
  ui.selected = null;
  hideArrow();
}

function isTargetIndex(index) {
  return ui.selected !== null && ui.selected.targets.includes(index);
}

function isSelectedElement(el) {
  const zone = ui.selected.kind === "play" ? "hand" : "my-board";
  return el.dataset.zone === zone && Number(el.dataset.index) === ui.selected.index;
}

// ---------- Effects: arrow, lunge, floating numbers, banner, toast ----------

function drawArrow(x, y) {
  const zone = ui.selected.kind === "play" ? "hand" : "my-board";
  const from = document.querySelector(`[data-zone="${zone}"][data-index="${ui.selected.index}"]`);
  if (!from) return;
  const box = from.getBoundingClientRect();
  const sx = box.left + box.width / 2;
  const sy = box.top + box.height / 3;
  // Curve the arrow upwards, like a bow shot
  const cx = (sx + x) / 2;
  const cy = Math.min(sy, y) - 80;
  $("arrow").setAttribute("d", `M ${sx} ${sy} Q ${cx} ${cy} ${x} ${y}`);
}

function hideArrow() {
  $("arrow").setAttribute("d", "");
}

async function lunge(attackerSelector, targetEl) {
  const attacker = document.querySelector(attackerSelector);
  if (!attacker) return;
  const a = attacker.getBoundingClientRect();
  const t = targetEl.getBoundingClientRect();
  const dx = (t.left + t.width / 2 - (a.left + a.width / 2)) * 0.75;
  const dy = (t.top + t.height / 2 - (a.top + a.height / 2)) * 0.75;
  const animation = attacker.animate(
    [
      { transform: "translate(0, 0) scale(1)" },
      { transform: `translate(${dx}px, ${dy}px) scale(1.1)`, offset: 0.6 },
      { transform: "translate(0, 0) scale(1)" },
    ],
    { duration: 380, easing: "ease-in" },
  );
  await sleep(230);
  return animation;
}

function floatNumber(selector, amount) {
  const el = document.querySelector(selector);
  if (!el) return;
  const box = el.getBoundingClientRect();
  const float = document.createElement("div");
  float.className = `float ${amount < 0 ? "damage" : "heal"}`;
  float.textContent = amount > 0 ? `+${amount}` : `${amount}`;
  float.style.left = `${box.left + box.width / 2}px`;
  float.style.top = `${box.top + box.height / 2}px`;
  document.body.appendChild(float);
  setTimeout(() => float.remove(), 1200);
  if (amount < 0) {
    el.classList.remove("shake");
    void el.offsetWidth;
    el.classList.add("shake");
  }
}

function showBanner(text) {
  const banner = $("banner");
  banner.textContent = text;
  banner.classList.remove("flash");
  void banner.offsetWidth;
  banner.classList.add("flash");
}

let toastTimer = null;
function toast(message) {
  const el = $("toast");
  el.textContent = message;
  el.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("show"), 1800);
}

// ---------- Overlays ----------

function showOverlay(html) {
  const overlay = $("overlay");
  overlay.innerHTML = `<div class="panel">${html}</div>`;
  overlay.classList.add("show");
}

function hideOverlay() {
  $("overlay").classList.remove("show");
}

function showStartMenu() {
  showOverlay(`
    <h1>Cardgame</h1>
    <p>Goblins, giants and Wind Strikes await.</p>
    <div class="buttons">
      <button data-start="ai">⚔️ Play vs AI</button>
      <button data-start="hotseat">👥 Two players</button>
    </div>`);
}

function showGameOver(game) {
  const won = game.winner === game.you.name;
  const title = game.vs_ai ? (won ? "Victory!" : "Defeat") : `${esc(game.winner)} wins!`;
  const text = game.vs_ai
    ? (won ? "The enemy hero has fallen. Songs will be sung of this day." : "Your hero has fallen... but legends rise again.")
    : "A battle for the ages.";
  setTimeout(() => showOverlay(`
    <h1>${title}</h1>
    <p>${text}</p>
    <div class="buttons">
      <button data-start="ai">⚔️ Play vs AI</button>
      <button data-start="hotseat">👥 Two players</button>
    </div>`), 900);
}

function showPassDevice(name) {
  showOverlay(`
    <h1>${esc(name)}</h1>
    <p>It's your turn. Make sure your opponent isn't peeking!</p>
    <div class="buttons"><button data-continue>Show my hand</button></div>`);
}

$("overlay").addEventListener("click", (event) => {
  event.stopPropagation();
  const button = event.target.closest("button");
  if (!button) return;
  if (button.dataset.start) startGame(button.dataset.start === "ai");
  if (button.hasAttribute("data-continue")) {
    hideOverlay();
    showBanner(`${ui.game.you.name}'s turn`);
  }
});

// ---------- Small helpers ----------

function heroSelector(side) {
  return side === "enemy" ? '[data-zone="enemy-hero"]' : '[data-zone="my-hero"]';
}

function minionSelector(side, index) {
  const zone = side === "enemy" ? "enemy-board" : "my-board";
  return `[data-zone="${zone}"][data-index="${index}"]`;
}

function slug(name) {
  return name.toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "");
}

function esc(text) {
  return String(text).replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[c]);
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

// ---------- Start ----------

async function init() {
  try {
    ui.images = await api("/api/images");
  } catch {
    ui.images = {};
  }
  ui.game = await api("/api/state");
  render();
  showStartMenu();
}

init();
