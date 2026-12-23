// Browser side of the game. It never decides what is legal: the server sends
// the legal targets for every card and minion, and this file only shows them
// and sends the player's clicks back as actions.

const AI_STEP_DELAY_MS = 1100;
const MAX_BOARD_SIZE = 5;

// Shown in the art window when there is no image in assets/cards/
const CARD_ART = {
  "Goblin": "👺",
  "Al Kharid Warrior": "⚔️",
  "Barbarian": "🪓",
  "Hill Giant": "🗿",
  "Wind Strike": "🌪️",
  "Shark": "🦈",
};
const DEFAULT_ART = "✨";
// Names longer than this get a smaller font, so they fit on the card
const LONG_NAME_LENGTH = 13;

// Cosmetic only: shown on cards that have no rules text
const FLAVOR = {
  "Goblin": "Lumbridge's most famous resident.",
  "Al Kharid Warrior": "Guards the palace for a handful of coins.",
  "Barbarian": "Fights for glory. And loot.",
};

// Everything the page needs to remember between clicks
const ui = {
  game: null,        // the latest state from the server
  selected: null,    // while aiming: {kind: "play" or "attack", index, targets}
  busy: false,       // true while waiting for the server or replaying the AI
  images: {},        // card slug -> image url
  viewerName: null,  // hot-seat: the hero whose side we are looking at
};

function getById(id) {
  return document.getElementById(id);
}

// ---------- Talking to the server ----------

async function getJson(path) {
  const response = await fetch(path);
  return await readResponse(response);
}

async function postJson(path, body) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return await readResponse(response);
}

async function readResponse(response) {
  const data = await response.json();
  if (!response.ok) {
    // The server explains illegal moves in "detail"
    let message = "That is not allowed";
    if (typeof data.detail === "string") {
      message = data.detail;
    }
    throw new Error(message);
  }
  return data;
}

async function startGame(vsAi) {
  hideOverlay();
  ui.viewerName = null;
  const data = await postJson("/api/new-game", { vs_ai: vsAi });
  showState(data, false);
  if (data.my_turn) {
    showBanner("Your turn");
  } else {
    showBanner(data.enemy.name + "'s turn");
  }
}

async function sendAction(action) {
  ui.busy = true;
  clearSelection();
  render();

  let data;
  try {
    data = await postJson("/api/action", action);
  } catch (error) {
    ui.busy = false;
    toast(error.message);
    render();
    return;
  }

  // First show the result of the player's own action
  showState(data.after_action, true);

  // Then replay the AI's turn one step at a time, so it can be followed
  if (data.ai_steps.length > 0) {
    showBanner(data.enemy.name + "'s turn");
    await sleep(AI_STEP_DELAY_MS * 0.6);
  }
  for (const step of data.ai_steps) {
    showBanner(step.text);
    await sleep(AI_STEP_DELAY_MS * 0.35);
    showState(step.state, true);
    await sleep(AI_STEP_DELAY_MS * 0.65);
  }

  ui.busy = false;
  showState(data, true);
  if (data.ai_steps.length > 0 && !data.winner) {
    showBanner("Your turn");
  }
}

// ---------- Showing a new state ----------

function showState(newState, animate) {
  const oldState = ui.game;
  ui.game = newState;

  if (animate && oldState !== null) {
    const changes = findChanges(oldState, newState);
    render(changes.summoned);
    // The numbers are placed on top of the new cards, so render first
    for (const change of changes.healthChanges) {
      floatNumber(change.selector, change.amount);
    }
  } else {
    render([]);
  }

  if (newState.winner) {
    showGameOver(newState);
  } else if (isNewHotSeatPlayer(newState)) {
    showPassDevice(newState.you.name);
  }
  ui.viewerName = newState.you.name;
}

function isNewHotSeatPlayer(state) {
  if (state.vs_ai || !state.my_turn) {
    return false;
  }
  return ui.viewerName !== null && ui.viewerName !== state.you.name;
}

// Compares two states and returns what to animate:
// - healthChanges: a list of {selector, amount} for hitpoints that went up or down
// - summoned: a list of "side:index" strings for minions that were just played
function findChanges(oldState, newState) {
  const healthChanges = [];
  const summoned = [];

  // In hot-seat the "you" side flips between players, so don't compare then
  if (oldState.you.name !== newState.you.name) {
    return { healthChanges, summoned };
  }

  for (const side of ["you", "enemy"]) {
    const heroChange = newState[side].hitpoints - oldState[side].hitpoints;
    if (heroChange !== 0) {
      healthChanges.push({ selector: heroSelector(side), amount: heroChange });
    }

    const boardBefore = oldState[side].board;
    const boardAfter = newState[side].board;
    if (boardAfter.length > boardBefore.length) {
      // A played minion is always put at the end of the board
      summoned.push(side + ":" + (boardAfter.length - 1));
    } else if (boardAfter.length === boardBefore.length) {
      for (let i = 0; i < boardAfter.length; i++) {
        const change = boardAfter[i].health - boardBefore[i].health;
        if (change !== 0) {
          healthChanges.push({ selector: minionSelector(side, i), amount: change });
        }
      }
    }
  }
  return { healthChanges, summoned };
}

// ---------- Drawing the page ----------

// `summoned` lists the minions that should play the "just summoned" animation
function render(summoned = []) {
  const game = ui.game;
  if (game === null) {
    return;
  }
  const aiming = ui.selected !== null;
  document.body.classList.toggle("aiming", aiming);

  getById("enemy-hand").innerHTML = enemyHandHTML(game.enemy.hand_size);
  getById("enemy-hero").innerHTML = heroHTML(game.enemy, "enemy");
  getById("my-hero").innerHTML = heroHTML(game.you, "you");
  getById("enemy-board").innerHTML = boardHTML(game.enemy.board, "enemy", summoned);
  getById("my-board").innerHTML = boardHTML(game.you.board, "you", summoned);
  getById("my-hand").innerHTML = handHTML(game.you.hand);

  const endTurnButton = getById("end-turn");
  const canEndTurn = game.my_turn && !ui.busy && !game.winner;
  endTurnButton.disabled = !canEndTurn;
  // Make the button glow when there is nothing else to do
  endTurnButton.classList.toggle("nothing-left", canEndTurn && !hasAnythingToDo(game));

  if (!aiming) {
    hideArrow();
  }
}

function hasAnythingToDo(game) {
  for (const card of game.you.hand) {
    if (card.targets.length > 0) {
      return true;
    }
  }
  for (const minion of game.you.board) {
    if (minion.targets.length > 0) {
      return true;
    }
  }
  return false;
}

function enemyHandHTML(handSize) {
  let html = "";
  for (let i = 0; i < handSize; i++) {
    html += "<div class='card-back'></div>";
  }
  return html;
}

function heroHTML(hero, side) {
  let zone = "my-hero";
  let portrait = "🧝";
  let counts = "📜 Deck " + hero.deck_size;
  let targetClass = "";
  if (side === "enemy") {
    zone = "enemy-hero";
    portrait = "🧙";
    counts = "📜 Deck " + hero.deck_size + " · ✋ Hand " + hero.hand_size;
    if (isTarget(null)) {
      targetClass = "target";
    }
  }

  let lowClass = "";
  if (hero.hitpoints <= 5) {
    lowClass = "low";
  }

  // One diamond per prayer point: filled if it can still be spent this turn
  let gems = "";
  for (let i = 0; i < hero.max_prayer; i++) {
    if (i < hero.prayer) {
      gems += "<div class='gem full'></div>";
    } else {
      gems += "<div class='gem'></div>";
    }
  }

  return `
    <div class="hero ${targetClass}" data-zone="${zone}" title="${escapeHTML(hero.name)}">
      ${portrait}
      <div class="hp ${lowClass}">${hero.hitpoints}</div>
    </div>
    <div class="hero-info">
      <div class="hero-name">${escapeHTML(hero.name)}</div>
      <div class="prayer">${gems}</div>
      <div class="prayer-text">🙏 Prayer ${hero.prayer}/${hero.max_prayer}</div>
      <div class="counts">${counts}</div>
    </div>`;
}

function boardHTML(board, side, summoned) {
  let html = "";
  for (let i = 0; i < board.length; i++) {
    const justSummoned = summoned.includes(side + ":" + i);
    html += minionHTML(board[i], side, i, justSummoned);
  }
  return html;
}

function minionHTML(minion, side, index, justSummoned) {
  const mine = side === "you";
  const classes = [];
  if (minion.guard) {
    classes.push("guard");
  }
  if (mine && ui.game.my_turn && !ui.busy && minion.targets.length > 0) {
    classes.push("ready");
  }
  if (!mine && isTarget(index)) {
    classes.push("target");
  }
  if (mine && isSelected("attack", index)) {
    classes.push("selected");
  }
  if (justSummoned) {
    classes.push("summoned");
  }

  let extras = "";
  if (minion.guard) {
    extras += `<div class="shield" title="Guard">🛡️</div>`;
  }
  if (mine && !minion.can_attack) {
    extras += `<div class="zzz" title="Can't attack this turn">z<sup>z</sup></div>`;
  }

  let zone = "enemy-board";
  if (mine) {
    zone = "my-board";
  }
  return cardHTML(minion, zone, index, classes, "", extras);
}

function handHTML(hand) {
  let html = "";
  for (let i = 0; i < hand.length; i++) {
    html += handCardHTML(hand[i], i, hand.length);
  }
  return html;
}

function handCardHTML(card, index, handSize) {
  const classes = [];
  if (ui.game.my_turn && !ui.busy && card.targets.length > 0) {
    classes.push("playable");
  } else {
    classes.push("unplayable");
  }
  if (isSelected("play", index)) {
    classes.push("selected");
  }

  // Fan the cards out like a hand of playing cards: the middle card is
  // straight, the outer cards are tilted and a little lower.
  const offsetFromMiddle = index - (handSize - 1) / 2;
  const tilt = offsetFromMiddle * 3;
  const lift = Math.abs(offsetFromMiddle) * 4;
  // With many cards, let them overlap so they fit on the screen
  const overlap = Math.max(0, handSize - 5) * 12;
  const style = `--tilt: ${tilt}; --lift: ${lift}; --overlap: ${overlap}px`;

  return cardHTML(card, "hand", index, classes, style, "");
}

// The same card layout is used in the hand and on the board
function cardHTML(card, zone, index, classes, style, extras) {
  const isMinion = card.kind === "minion";
  let typeClass = "spell-card";
  let typeName = "Spell";
  let stats = "";
  if (isMinion) {
    typeClass = "minion-card";
    typeName = "Minion";
    let healthClass = "";
    // Cards in the hand have no max_health; minions on the board do
    if (card.max_health !== undefined && card.health < card.max_health) {
      healthClass = "damaged";
    }
    stats = `
      <div class="stat attack" title="Attack">${card.attack}</div>
      <div class="stat health ${healthClass}" title="Health">${card.health}</div>`;
  }

  let nameClass = "";
  if (card.name.length > LONG_NAME_LENGTH) {
    nameClass = "long-name";
  }

  return `
    <div class="card ${typeClass} ${classes.join(" ")}"
         data-zone="${zone}" data-index="${index}" style="${style}">
      <div class="cost" title="Prayer cost">${card.cost}</div>
      <div class="art">${artHTML(card.name)}</div>
      <div class="name-banner ${nameClass}">${escapeHTML(card.name)}</div>
      <div class="type-line">${typeName}</div>
      <div class="text-box">${cardTextHTML(card)}</div>
      ${stats}
      ${extras}
    </div>`;
}

function artHTML(cardName) {
  const image = ui.images[slug(cardName)];
  if (image) {
    return `<img src="${image}" alt="">`;
  }
  let art = CARD_ART[cardName];
  if (art === undefined) {
    art = DEFAULT_ART;
  }
  return `<span class="emoji">${art}</span>`;
}

// Rules text like "Passive: Guard" is shown with the trigger in bold.
// Cards without rules text show their flavor text instead.
function cardTextHTML(card) {
  if (card.text) {
    const lines = card.text.split("\n");
    const htmlLines = [];
    for (const line of lines) {
      htmlLines.push(boldTrigger(line));
    }
    return htmlLines.join("<br>");
  }
  const flavor = FLAVOR[card.name];
  if (flavor) {
    return `<span class="flavor">"${escapeHTML(flavor)}"</span>`;
  }
  return "";
}

// "Passive: Guard" -> "<b>Passive:</b> Guard"
function boldTrigger(line) {
  const colon = line.indexOf(":");
  if (colon === -1) {
    return escapeHTML(line);
  }
  const trigger = line.slice(0, colon + 1);
  const rest = line.slice(colon + 1);
  return "<b>" + escapeHTML(trigger) + "</b>" + escapeHTML(rest);
}

// ---------- Mouse and keyboard ----------

// One click listener for the whole page. Every clickable card or hero has a
// data-zone attribute, so we look up which one (if any) was clicked.
document.addEventListener("click", function (event) {
  if (ui.busy || ui.game === null || ui.game.winner) {
    return;
  }
  const clicked = event.target.closest("[data-zone]");

  if (ui.selected !== null) {
    // While aiming: a red target finishes the move, anything else cancels it
    if (clicked !== null && clicked.classList.contains("target")) {
      chooseTarget(clicked);
      return;
    }
    const clickedSameCard = clicked !== null && isSelectedElement(clicked);
    cancelAiming();
    if (clicked === null || clickedSameCard) {
      return;
    }
  }
  if (clicked === null) {
    return;
  }

  const index = Number(clicked.dataset.index);
  if (clicked.dataset.zone === "hand") {
    clickHandCard(index, clicked);
  } else if (clicked.dataset.zone === "my-board") {
    clickMyMinion(index, clicked);
  }
});

// Right click or Escape cancels aiming
document.addEventListener("contextmenu", function (event) {
  if (ui.selected !== null) {
    event.preventDefault();
    cancelAiming();
  }
});

document.addEventListener("keydown", function (event) {
  if (event.key === "Escape" && ui.selected !== null) {
    cancelAiming();
  }
});

document.addEventListener("mousemove", function (event) {
  if (ui.selected !== null) {
    drawArrow(event.clientX, event.clientY);
  }
});

getById("end-turn").addEventListener("click", function (event) {
  // Don't let the page-wide click listener handle this click too
  event.stopPropagation();
  if (!ui.busy && ui.game !== null && ui.game.my_turn) {
    sendAction({ type: "end_turn" });
  }
});

function clickHandCard(index, cardElement) {
  const game = ui.game;
  const card = game.you.hand[index];

  if (!game.my_turn) {
    refuse(cardElement, "It is not your turn");
    return;
  }
  // No legal targets means the card can't be played right now. Explain why.
  if (card.targets.length === 0) {
    if (card.cost > game.you.prayer) {
      refuse(cardElement, "Not enough prayer (needs " + card.cost + ")");
    } else if (card.kind === "minion" && game.you.board.length >= MAX_BOARD_SIZE) {
      refuse(cardElement, "Your board is full");
    } else {
      refuse(cardElement, "You can't play that right now");
    }
    return;
  }

  if (card.needs_target) {
    // Start aiming; the next click on a red target plays the card
    ui.selected = { kind: "play", index: index, targets: card.targets };
    render();
  } else {
    sendAction({ type: "play", hand_index: index, target_index: null });
  }
}

function clickMyMinion(index, minionElement) {
  const minion = ui.game.you.board[index];

  if (!ui.game.my_turn) {
    refuse(minionElement, "It is not your turn");
    return;
  }
  if (minion.targets.length === 0) {
    if (minion.can_attack) {
      refuse(minionElement, "Nothing to attack");
    } else {
      refuse(minionElement, minion.name + " can't attack this turn");
    }
    return;
  }

  // Start aiming; the next click on a red target attacks it
  ui.selected = { kind: "attack", index: index, targets: minion.targets };
  render();
}

async function chooseTarget(targetElement) {
  // null means the enemy hero, a number means an enemy minion
  let targetIndex = null;
  if (targetElement.dataset.zone !== "enemy-hero") {
    targetIndex = Number(targetElement.dataset.index);
  }

  const index = ui.selected.index;
  if (ui.selected.kind === "attack") {
    await lunge(minionSelector("you", index), targetElement);
    sendAction({ type: "attack", attacker_index: index, target_index: targetIndex });
  } else {
    sendAction({ type: "play", hand_index: index, target_index: targetIndex });
  }
}

function refuse(element, message) {
  restartAnimation(element, "shake");
  toast(message);
}

function cancelAiming() {
  clearSelection();
  render();
}

function clearSelection() {
  ui.selected = null;
  hideArrow();
}

// True if we are aiming and `index` is one of the legal targets (null = enemy hero)
function isTarget(index) {
  if (ui.selected === null) {
    return false;
  }
  return ui.selected.targets.includes(index);
}

// True if the card or minion at `index` is the one we are aiming with
function isSelected(kind, index) {
  if (ui.selected === null) {
    return false;
  }
  return ui.selected.kind === kind && ui.selected.index === index;
}

function isSelectedElement(element) {
  const index = Number(element.dataset.index);
  if (element.dataset.zone === "hand") {
    return isSelected("play", index);
  }
  if (element.dataset.zone === "my-board") {
    return isSelected("attack", index);
  }
  return false;
}

// ---------- Effects: arrow, lunge, floating numbers, banner, toast ----------

function selectedElement() {
  let zone = "my-board";
  if (ui.selected.kind === "play") {
    zone = "hand";
  }
  return document.querySelector(`[data-zone="${zone}"][data-index="${ui.selected.index}"]`);
}

// Draws a curved arrow from the selected card to the mouse
function drawArrow(mouseX, mouseY) {
  const from = selectedElement();
  if (from === null) {
    return;
  }
  const box = from.getBoundingClientRect();
  const startX = box.left + box.width / 2;
  const startY = box.top + box.height / 3;
  // The curve bends through a point above the middle, like a bow shot
  const bendX = (startX + mouseX) / 2;
  const bendY = Math.min(startY, mouseY) - 80;
  const path = `M ${startX} ${startY} Q ${bendX} ${bendY} ${mouseX} ${mouseY}`;
  getById("arrow").setAttribute("d", path);
}

function hideArrow() {
  getById("arrow").setAttribute("d", "");
}

// Moves the attacker most of the way to the target and back again
async function lunge(attackerSelector, targetElement) {
  const attacker = document.querySelector(attackerSelector);
  if (attacker === null) {
    return;
  }
  const from = centerOf(attacker);
  const to = centerOf(targetElement);
  const moveX = (to.x - from.x) * 0.75;
  const moveY = (to.y - from.y) * 0.75;

  const keyframes = [
    { transform: "translate(0, 0) scale(1)" },
    { transform: `translate(${moveX}px, ${moveY}px) scale(1.1)`, offset: 0.6 },
    { transform: "translate(0, 0) scale(1)" },
  ];
  attacker.animate(keyframes, { duration: 380, easing: "ease-in" });
  // Wait until the attacker is close to the target before sending the attack
  await sleep(230);
}

// Shows "-3" or "+5" floating up from a hero or minion
function floatNumber(selector, amount) {
  const element = document.querySelector(selector);
  if (element === null) {
    return;
  }
  const center = centerOf(element);
  const number = document.createElement("div");
  if (amount < 0) {
    number.className = "float damage";
    number.textContent = String(amount);
  } else {
    number.className = "float heal";
    number.textContent = "+" + amount;
  }
  number.style.left = center.x + "px";
  number.style.top = center.y + "px";
  document.body.appendChild(number);
  setTimeout(function () {
    number.remove();
  }, 1200);

  if (amount < 0) {
    restartAnimation(element, "shake");
  }
}

function showBanner(text) {
  const banner = getById("banner");
  banner.textContent = text;
  restartAnimation(banner, "flash");
}

let toastTimer = null;
function toast(message) {
  const element = getById("toast");
  element.textContent = message;
  element.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(function () {
    element.classList.remove("show");
  }, 1800);
}

// ---------- Overlays: start menu, game over, pass the device ----------

const NEW_GAME_BUTTONS = `
  <div class="buttons">
    <button data-start="ai">⚔️ Play vs AI</button>
    <button data-start="hotseat">👥 Two players</button>
  </div>`;

function showOverlay(html) {
  const overlay = getById("overlay");
  overlay.innerHTML = `<div class="panel">${html}</div>`;
  overlay.classList.add("show");
}

function hideOverlay() {
  getById("overlay").classList.remove("show");
}

function showStartMenu() {
  showOverlay(`
    <h1>Cardgame</h1>
    <p>Goblins, giants and Wind Strikes await.</p>
    ${NEW_GAME_BUTTONS}`);
}

function showGameOver(game) {
  let title;
  let text;
  if (!game.vs_ai) {
    title = escapeHTML(game.winner) + " wins!";
    text = "A battle for the ages.";
  } else if (game.winner === game.you.name) {
    title = "Victory!";
    text = "The enemy hero has fallen. Songs will be sung of this day.";
  } else {
    title = "Defeat";
    text = "Your hero has fallen... but legends rise again.";
  }
  // Wait a moment, so the last hit can be seen before the overlay covers it
  setTimeout(function () {
    showOverlay(`<h1>${title}</h1><p>${text}</p>${NEW_GAME_BUTTONS}`);
  }, 900);
}

function showPassDevice(name) {
  showOverlay(`
    <h1>${escapeHTML(name)}</h1>
    <p>It's your turn. Make sure your opponent isn't peeking!</p>
    <div class="buttons"><button data-continue>Show my hand</button></div>`);
}

getById("overlay").addEventListener("click", function (event) {
  event.stopPropagation();
  const button = event.target.closest("button");
  if (button === null) {
    return;
  }
  if (button.dataset.start === "ai") {
    startGame(true);
  } else if (button.dataset.start === "hotseat") {
    startGame(false);
  } else if (button.hasAttribute("data-continue")) {
    hideOverlay();
    showBanner(ui.game.you.name + "'s turn");
  }
});

// ---------- Small helpers ----------

function heroSelector(side) {
  if (side === "enemy") {
    return '[data-zone="enemy-hero"]';
  }
  return '[data-zone="my-hero"]';
}

function minionSelector(side, index) {
  let zone = "my-board";
  if (side === "enemy") {
    zone = "enemy-board";
  }
  return `[data-zone="${zone}"][data-index="${index}"]`;
}

function centerOf(element) {
  const box = element.getBoundingClientRect();
  return { x: box.left + box.width / 2, y: box.top + box.height / 2 };
}

// CSS animations only run when a class is added. To run one again, remove the
// class, make the browser notice (reading offsetWidth does that), and add it back.
function restartAnimation(element, className) {
  element.classList.remove(className);
  element.offsetWidth;
  element.classList.add(className);
}

// "Hill Giant" -> "hill_giant", the file name used in assets/cards/
function slug(cardName) {
  return cardName.toLowerCase().replaceAll(" ", "_");
}

// Makes text safe to put inside HTML, so e.g. "<" is shown instead of starting a tag
function escapeHTML(text) {
  return String(text)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function sleep(milliseconds) {
  return new Promise(function (resolve) {
    setTimeout(resolve, milliseconds);
  });
}

// ---------- Start ----------

async function init() {
  try {
    ui.images = await getJson("/api/images");
  } catch (error) {
    ui.images = {};
  }
  ui.game = await getJson("/api/state");
  render();
  showStartMenu();
}

init();
