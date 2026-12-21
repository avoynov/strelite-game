// First: a save the player imported is put in place before anything reads it.
import './save/boot';
import { applyTextSize, readTextSize } from './textSize';
import { RESERVE } from './sim/waves';
import { commanderFor, recordCommander } from './commanderStore';
import { Application } from 'pixi.js';
import './style.css';
import { getLang, onLangChange, t } from './i18n';
import { armedGun, BoardRenderer, type Armed, type Ghost, type Selection } from './render/boardRenderer';
import { isTrapId, type TrapId } from './sim/traps';
import { readTrapAuto } from './trapPrefs';
import { readGroundTier, writeGroundTier } from './groundPrefs';
import { groundTier, newestGround } from './render/towers/towerArt';
import { PALETTE } from './render/palette';
import { PortraitArt } from './render/portraitArt';
import { TowerArt } from './render/towers/spriteTowerView';
import { ENEMIES, TICK, TOWERS } from './sim/content';
import { FixedStep } from './sim/fixedStep';
import { Game, isWreck, type ActionResult } from './sim/game';
import { buildArcMap, type Mode } from './sim/maps';
import { readAimPrefs } from './aimPrefs';
import { LevelSelect } from './ui/levels';
import { attachGestures } from './ui/gestures';
import { Arsenal } from './ui/arsenal';
import { Lab, itemName } from './ui/lab';
import { ResearchStore } from './researchStore';
import { BaseStore } from './baseStore';
import { ProgressStore } from './progressStore';
import { starsFor, type OrderEvent } from './sim/progress';
import { battleTakings, researchItem } from './sim/research';
import { BASE_MAP, baseTakings, BUILDING_KINDS, buildingHp, jobPrice, liberate, occupy, treasuryLoss, type BuildingKind } from './sim/base';
import { attackStrength, defenceStrength } from './sim/strength';
import { Hud, rankName, type BaseHud, type BaseResult, type MissionResult } from './ui/hud';
import { GameAudio } from './audio/audio';
import { baseStart, gameFromStart, Recorder, ReplayRunner, type Replay, type ReplayStart } from './sim/replay';
import { ReplayStore } from './replayStore';
import { Chronicle, ReplayBar } from './ui/replayView';
import type { Upgrades } from './sim/research';
import type { SoundName } from './audio/synth';
import { installWay, onInstallChange, promptInstall } from './pwa/install';
import { AUTO_STEPS, FrameWatch, qualityFor, readChoice, saveAutoStep, saveChoice, startStep, type QualityChoice } from './perf';
import { PauseMenu } from './ui/pauseMenu';
import { Coach } from './ui/coach';
import { coachSteps } from './ui/coachSteps';
import { UnitCards } from './ui/unitCard';
import { Hints, hintForLeak } from './ui/hints';
import { dueWhileAway, type AwayItem } from './save/away';
import { showAway } from './ui/away';
import { CHEAT_GOLD, readCheats, writeCheats } from './cheats';
import type { AbilityId } from './sim/abilities';
import { CHALLENGE_HQ, type ChallengeId } from './sim/challenges';
import type { EnemyId, TowerId } from './sim/content';
import { installTips } from './ui/tip';

const ART_URL = `${import.meta.env.BASE_URL}art`;
/** The running path or arc battle, so closing the game does not lose it. */
const BATTLE_KEY = 'strelite.battle';
/** Away this long, coming back shows what finished meanwhile. */
const AWAY_MIN_MS = 60_000;

/** Each gun's report. The flamethrower is a held loop instead; the railgun has its own event. */
// The new guns borrow the nearest old sound until they get their own.
const SHOT_SOUND: Partial<Record<TowerId, SoundName>> = {
  crossbow: 'crossbow', scorpion: 'scorpion', zis3: 'zis3', howitzer: 'howitzer', trebuchet: 'trebuchet',
  zadnoper: 'scorpion', rockets: 'crossbow', tarkan: 'zis3', ricochet: 'howitzer', harpoon: 'scorpion',
};
const DEATH_SOUND: Record<EnemyId, SoundName> = {
  infantry: 'deathSoft', moto: 'deathVehicle', drone: 'deathAir', truck: 'deathVehicle', apc: 'deathVehicle', tank: 'deathVehicle', fortress: 'deathBig',
  wagon: 'deathVehicle', rider: 'deathSoft', glider: 'deathAir', armorcar: 'deathVehicle', sapper: 'deathSoft', shield: 'deathVehicle', boat: 'deathAir', dreadnought: 'deathBig',
  siegetower: 'deathVehicle', banner: 'deathSoft', smokecart: 'deathVehicle',
};

applyTextSize(readTextSize(), false);

const MODES: readonly Mode[] = ['path', 'arc', 'siege'];
const asMode = (v: string | null): Mode | null => MODES.find((m) => m === v) ?? null;

/**
 * Where the game opens: the base (the game's hub, mode 'siege'), unless the
 * address asks for a mission (`?mode=path|arc`) or a mission was left running.
 */
function readMode(): Mode {
  return asMode(new URLSearchParams(location.search).get('mode')) ?? readBattle()?.mode ?? 'siege';
}

let mode: Mode = readMode();
installTips();
/** Each mode keeps its own progress through the levels. */
const levelKey = () => (mode === 'path' ? 'strelite.level' : `strelite.level.${mode}`);
const wonKey = () => (mode === 'path' ? 'strelite.won' : `strelite.won.${mode}`);

function readNumber(key: string): number {
  try {
    return Math.max(0, Math.floor(Number(localStorage.getItem(key)) || 0));
  } catch {
    return 0;
  }
}

function saveString(key: string, v: string): void {
  try {
    localStorage.setItem(key, v);
  } catch {
    // Private mode or blocked storage: it just is not remembered.
  }
}

const saveNumber = (key: string, n: number) => saveString(key, String(n));


/** Highest map level won so far. */
const wonLevel = () => readNumber(wonKey());
/** The next mission of a kind: the first level not won yet. */
const missionLevel = (m: 'path' | 'arc') => readNumber(m === 'path' ? 'strelite.won' : 'strelite.won.arc') + 1;

/** Map level to play: `?level=N` wins, else the last one played (never past the next unwon), else 1. */
function startLevel(): number {
  const fromUrl = Number(new URLSearchParams(location.search).get('level'));
  if (fromUrl >= 1) return Math.floor(fromUrl);
  return Math.min(Math.max(1, readNumber(levelKey())), wonLevel() + 1);
}

function readBattle(): { mode: Mode; level: number; save: unknown } | null {
  try {
    const raw = JSON.parse(localStorage.getItem(BATTLE_KEY) ?? 'null') as { mode?: unknown; level?: unknown } | null;
    const m = asMode(typeof raw?.mode === 'string' ? raw.mode : null);
    const level = Number(raw?.level);
    return m && level >= 1 ? { mode: m, level: Math.floor(level), save: raw } : null;
  } catch {
    return null;
  }
}

function clearBattle(): void {
  try {
    localStorage.removeItem(BATTLE_KEY);
  } catch {
    // Nothing saved anyway.
  }
}

async function start(): Promise<void> {
  document.documentElement.lang = getLang();
  document.title = t('game.title');

  const audio = new GameAudio();
  let qualityChoice: QualityChoice = readChoice();
  let autoStep = startStep();
  let quality = qualityFor(qualityChoice, autoStep);

  const app = new Application();
  const [art, portraits] = await Promise.all([
    TowerArt.load(ART_URL),
    PortraitArt.load(ART_URL),
    app.init({
      resizeTo: window,
      background: PALETTE.background,
      antialias: quality.antialias,
      autoDensity: true,
      resolution: quality.resolution,
      // Weak phones: let the browser pick the cheaper GPU path.
      powerPreference: quality.antialias ? 'high-performance' : 'low-power',
    }),
  ]);
  art?.allowSharp(quality.sharpArt);
  app.ticker.maxFPS = quality.maxFps;
  await art?.preload();
  portraits?.preload();
  document.getElementById('board')!.appendChild(app.canvas);

  const params = new URLSearchParams(location.search);
  // `?fastresearch` runs research and building timers 600× faster, for trying things out.
  const fast = params.has('fastresearch') ? 600 : 1;
  const research = new ResearchStore(fast);
  const baseStore = new BaseStore(fast);
  /** The base spends straight from the treasury. */
  const wallet = {
    get gold() {
      return research.state.gold;
    },
    set gold(v: number) {
      research.setGold(v);
    },
  };
  /** Research follows the laboratory in the base: its level, and whether it stands. */
  const syncLab = () => {
    const b = baseStore.state.buildings;
    research.setLab({ level: b.lab.level, standing: b.lab.hp > 0, hq: b.hq.level });
  };
  // What the clocks finished while the game was closed, shown once the game is up.
  const awayAtStart = dueWhileAway(baseStore.state, research.peek(), Date.now());
  baseStore.settle();
  syncLab();
  const progress = new ProgressStore();
  /** Highest map level won in either mission, and the highest the player may fight. */
  const highestWon = () => Math.max(missionLevel('path'), missionLevel('arc')) - 1;
  const reached = () => highestWon() + 1;
  /** Count something towards today's order; when that finishes it, pay it and say so. */
  const reportOrder = (ev: OrderEvent): number => {
    const paid = progress.report(ev, reached(), highestWon());
    if (!paid) return 0;
    research.bank(paid.gold);
    hud.showToast(t('toast.orderDone', { n: paid.gold }));
    audio.play('waveClear');
    return paid.gold;
  };
  /** The reserve, when called on, pays its share more of the battle's takings. */
  const reserveK = (g: Game) => (g.reserve ? 1 + RESERVE.gold : 1);
  /** A battle's takings with the full Fortress set's share on top. */
  const withBonus = (gold: number) => Math.round(gold * (1 + research.upgrades().goldBonus));
  /** Once a battle at the base is over: how it went. */
  let baseResult: BaseResult | null = null;

  /** The challenge the next mission is fought under (picked in the level list), or null. */
  let challengeNext: ChallengeId | null = null;
  /** Research the game was set up with (a base attack's replay starts from it). */
  let setUpWith: Upgrades | null = null;
  /** Where the running mission began (its replay starts there); null in the base. */
  let missionStart: ReplayStart | null = null;
  const newGame = (level: number) => {
    setUpWith = research.upgrades();
    missionStart = null;
    if (mode === 'siege') {
      // The base: one fixed field; the attack number comes from the saved base.
      baseStore.settle();
      syncLab();
      return new Game(buildArcMap(BASE_MAP, 'siege'), {
        level: baseStore.state.attack,
        upgrades: setUpWith,
        aimPrefs: readAimPrefs(),
        trapAuto: readTrapAuto(),
        waveTimer: true,
        // The Войвода comes out of the Военен съвет while it stands.
        commander: baseStore.state.buildings.muster.hp > 0 ? commanderFor(baseStore.state.buildings.muster.level) : undefined,
        base: {
          get state() {
            return baseStore.state;
          },
          wallet,
          speed: fast,
        },
      });
    }
    missionStart = {
      mode,
      level,
      upgrades: setUpWith,
      aimPrefs: readAimPrefs(),
      // Traps, the strike and the second bugle follow the base's buildings, whatever the battle.
      hqLevel: baseStore.state.buildings.hq.level,
      musterLevel: baseStore.state.buildings.muster.level,
      challenge: challengeNext,
      trapAuto: readTrapAuto(),
      waveTimer: true,
      commander: commanderFor(baseStore.state.buildings.muster.level),
    };
    return gameFromStart(missionStart);
  };
  // A battle left running last time picks up where it stopped (unless a level was asked for in the address).
  const saved = params.has('level') ? null : readBattle();
  let game = newGame(saved && saved.mode === mode ? saved.level : startLevel());
  const resumed = !!saved && saved.mode === mode && game.restoreBattle(saved.save);
  if (saved && !resumed) clearBattle();

  // ---- replays ---------------------------------------------------------------
  // Each battle is recorded as it is fought (its start and the moves made), and
  // the last ones are kept to be watched again: from the end screen, and in the
  // headquarters' chronicle.
  const replays = new ReplayStore();
  /** The battle just over, when it was recorded. */
  let lastReplay: Replay | null = null;
  const record = (g: Game, start: ReplayStart, resumedHere = false) => {
    const copy = JSON.parse(JSON.stringify(start)) as ReplayStart;
    new Recorder(g, copy, (r) => {
      // Only the game on the field counts (one left behind may still end).
      if (g !== game) return;
      replays.add(r);
      lastReplay = r;
      chronicle.invalidate();
    }, resumedHere);
  };
  /** Missions are recorded from their first moment (or from where a closed one was picked up). */
  const recordMission = (resumedSave: unknown = null) => {
    if (!missionStart) return;
    record(game, resumedSave ? { ...missionStart, battle: resumedSave as ReplayStart['battle'] } : missionStart, !!resumedSave);
  };
  recordMission(resumed ? saved!.save : null);

  /** Path and arc modes: keep the running battle, or forget it once over. */
  const saveBattle = () => {
    if (game.base) return;
    const save = game.saveBattle();
    if (!save) {
      clearBattle();
      return;
    }
    saveString(BATTLE_KEY, JSON.stringify(save));
  };

  /**
   * Base mode: write what stands into the saved base. Building levels, jobs and
   * the occupation are the store's: a building raised or rebuilt while the
   * battle ran keeps its new level and health, carrying the damage it took.
   */
  const saveBase = () => {
    if (!game.base) return;
    const snap = game.snapshot();
    const st = baseStore.state;
    const buildings = { ...st.buildings };
    for (const k of BUILDING_KINDS) {
      const live = snap.buildings[k];
      const saved = st.buildings[k];
      // Ruins since the battle began: the store knows best (they may have been rebuilt meanwhile).
      if (live.hp <= 0 && !game.ruined.has(k)) continue;
      if (live.hp <= 0) {
        buildings[k] = { level: saved.level, hp: 0 };
        continue;
      }
      if (saved.hp <= 0) continue;
      const from = buildingHp(k, live.level);
      const to = buildingHp(k, saved.level);
      buildings[k] = { level: saved.level, hp: Math.max(1, Math.min(to, live.hp + to - from)) };
    }
    baseStore.set({ ...st, buildings, guns: snap.guns, fences: snap.fences });
  };
  let enemyStrength = { attack: 0, hq: -1, value: 0 };
  const baseHud: BaseHud = {
    state: () => baseStore.state,
    startJob: (what) => {
      saveBase();
      const kind = jobPriceKind(what);
      // During an attack nothing but guns is raised; ruins may still be rebuilt.
      if (kind === 'upgrade' && game.inBattle) return 'inBattle';
      const err = baseStore.startJob(what, wallet);
      if (!err) {
        syncLab();
        if (kind === 'upgrade') reportOrder({ type: 'upgrade' });
      }
      return err;
    },
    strength: () => {
      const hq = game.hq?.level ?? 0;
      if (enemyStrength.attack !== game.level || enemyStrength.hq !== hq) enemyStrength = { attack: game.level, hq, value: attackStrength(game.level, undefined, undefined, hq) };
      return { you: defenceStrength(game), enemy: enemyStrength.value };
    },
    result: () => baseResult,
    speed: fast,
    missions: () => ({ path: missionLevel('path'), arc: missionLevel('arc') }),
    startMission: (m, level) => goTo(m, level),
    openLevels: () => levels.open(),
    order: () => {
      const order = progress.order(reached());
      return { order, state: progress.state, reward: progress.reward(highestWon()).gold };
    },
    stars: () => ({ total: progress.totalStars(), medals: progress.medals }),
    provoked: () => {
      hud.showToast(t('toast.raid'));
      audio.play('waveStart');
    },
    // The base is set up afresh from what stands (as the replay will be), and the recording starts.
    beforeAttack: () => {
      if (!game.base || game.phase !== 'build' || game.wave > 0 || game.raidTime !== null) return;
      const reserve = game.reserve;
      goTo('siege');
      const cmd = game.commander;
      record(game, baseStart(game, { upgrades: setUpWith, aimPrefs: game.aimPrefs, trapAuto: game.trapAuto, speed: fast, clock: Date.now(), waveTimer: true, ...(cmd ? { commander: { level: cmd.level, skills: [...cmd.skills] } } : {}) }));
      // The reserve picked before the fresh set-up stays called on (and goes into the replay as a move).
      if (reserve) game.setReserve(true);
    },
    openChronicle: () => chronicle.open(),
  };
  /** Gold this battle put in the treasury when it ended; null while it runs. */
  let banked: number | null = null;
  /** A finished mission: its stars and what they (and the order) paid. */
  let missionResult: MissionResult | null = null;
  const jobPriceKind = (what: BuildingKind) => jobPrice(baseStore.state, what)?.kind ?? null;
  let board = new BoardRenderer(game, art, ART_URL);
  app.stage.addChild(board.root);
  let selection: Selection | null = null;
  let armed: Armed | null = null;
  /** The ability waiting for a tap on the board. */
  let aiming: AbilityId | null = null;
  let loop = new FixedStep(TICK, (dt) => game.step(dt));

  const hud = new Hud(document.getElementById('hud')!, game, {
    getSelection: () => selection,
    anchor: () => board.anchorOf(selection),
    setSelection: (s) => (selection = s),
    getArmed: () => armed,
    setArmed: (def) => {
      armed = def;
      selection = null;
      aiming = null;
    },
    getAiming: () => aiming,
    setAiming: (a) => {
      aiming = a;
      selection = null;
    },
    towerIcon: (def) => art?.iconCss(def, 52) ?? '',
    getSpeed: () => loop.speed,
    setSpeed: (s) => (loop.speed = s),
    // Again on the same map keeps its challenge; the next map is fought plainly.
    restart: (level = game.level) => goTo(mode, level, level === game.level ? game.challenge : null),
    openArsenal: () => arsenal.open(armedGun(armed) ?? undefined),
    openLab: () => {
      labSeen = true;
      lab.open();
    },
    toBase: () => goTo('siege'),
    banked: () => banked ?? 0,
    missionResult: () => missionResult,
    base: () => (game.base ? baseHud : null),
    pause: () => pause(),
    done: () => audio.play('build'),
    grounds: () => {
      const tiers = art?.manifest.ground?.tiers ?? [];
      const hq = game.hqLevelNow();
      const on = groundTier(art?.manifest, hq, readGroundTier(newestGround(art?.manifest, hq)))?.tier;
      return [...tiers].sort((a, b) => a.tier - b.tier).map((x) => ({ tier: x.tier, fromHq: x.fromHq, open: x.fromHq <= hq + 1, on: x.tier === on }));
    },
    setGround: (tier) => writeGroundTier(tier),
    hasReplay: () => !!lastReplay,
    watchReplay: () => {
      if (lastReplay) watchReplay(lastReplay);
    },
  });

  /** Open the base, or a mission (path or arc) at a level. */
  function goTo(next: Mode, level = 1, challenge: ChallengeId | null = null): void {
    {
      const speed = loop.speed;
      if (paused) {
        paused = false;
        loop.paused = false;
        audio.setPaused(false);
        pauseMenu.close();
      }
      saveBase();
      mode = next;
      if (next !== 'siege') saveNumber(levelKey(), level);
      board.destroy();
      clearBattle();
      challengeNext = next === 'siege' ? null : challenge;
      game = newGame(level);
      lastReplay = null;
      recordMission();
      banked = null;
      baseResult = null;
      missionResult = null;
      board = new BoardRenderer(game, art, ART_URL);
      app.stage.addChild(board.root);
      loop = new FixedStep(TICK, (dt) => game.step(dt));
      loop.speed = speed;
      selection = null;
      armed = null;
      aiming = null;
      hud.setGame(game);
      relayout();
      if (!game.base) arsenal.open(); // a mission starts with the arsenal
    }
  }

  // ---- pause ---------------------------------------------------------------

  let paused = false;
  const watch = new FrameWatch();
  const pause = () => {
    if (paused) return;
    paused = true;
    loop.paused = true;
    audio.setPaused(true);
    saveBattle();
    pauseMenu.open();
  };
  const applyQuality = () => {
    quality = qualityFor(qualityChoice, autoStep);
    art?.allowSharp(quality.sharpArt);
    app.ticker.maxFPS = quality.maxFps;
    if (app.renderer.resolution !== quality.resolution) app.renderer.resize(app.screen.width, app.screen.height, quality.resolution);
    watch.reset();
    relayout();
  };
  /** Testing switches from the pause screen: endless gold, no waiting. */
  let cheats = readCheats();
  const applyCheats = () => {
    if (cheats.gold) {
      if (game.money < CHEAT_GOLD) game.money = CHEAT_GOLD;
      if (research.state.gold < CHEAT_GOLD) research.setGold(CHEAT_GOLD);
    }
    if (cheats.instant) {
      const now = Date.now();
      research.finishNow(now);
      baseStore.finishNow(now);
      for (const tw of game.towers) if (tw.job && tw.job.endsAt > now) tw.job.endsAt = now;
    }
  };
  const pauseMenu = new PauseMenu({
    toast: (text) => hud.showToast(text),
    audio: () => audio.settings,
    setAudio: (s) => audio.set(s),
    quality: () => qualityChoice,
    setQuality: (q) => {
      qualityChoice = q;
      saveChoice(q);
      applyQuality();
    },
    installWay,
    install: () => void promptInstall().then(() => pauseMenu.invalidate()),
    inBase: () => !!game.base,
    toBase: () => goTo('siege'),
    cheats: () => cheats,
    setCheats: (c) => {
      cheats = { ...cheats, ...c };
      writeCheats(cheats);
      applyCheats();
      hud.update();
    },
    resume: () => {
      paused = false;
      loop.paused = false;
      audio.setPaused(false);
      watch.reset();
      hud.update();
    },
  });
  document.body.appendChild(pauseMenu.el);
  onInstallChange(() => pauseMenu.invalidate());

  let listMode: Mode = 'path';
  const levels = new LevelSelect({
    won: () => missionLevel(listMode === 'arc' ? 'arc' : 'path') - 1,
    stars: (level) => progress.starsOf(listMode === 'arc' ? 'arc' : 'path', level),
    totals: () => ({ total: progress.totalStars(), medals: progress.medals }),
    current: () => (game.mode === listMode ? game.level : 0),
    mode: () => listMode,
    // The list shows one kind of mission at a time; picking a level starts it.
    setMode: (m) => {
      listMode = m;
    },
    play: (level, challenge) => goTo(listMode, level, challenge),
    challenges: (level) => progress.challengesOf(listMode === 'arc' ? 'arc' : 'path', level),
    challengesOpen: () => baseStore.state.buildings.hq.level + 1 >= CHALLENGE_HQ,
    totalChallenges: () => progress.totalChallenges(),
    close: () => hud.update(),
  });
  document.body.appendChild(levels.el);

  /** The research screen shows each gun from the same three-quarter angle as the arsenal at rest. */
  const LAB_FRAME = 28;
  const lab = new Lab({
    state: () => research.state,
    lab: () => research.lab,
    start: (id) => research.start(id),
    speed: research.speed,
    portrait: (def, level) =>
      portraits?.has(def) ? portraits.portrait(def, level, LAB_FRAME, art?.manifest.directions ?? 32) : art?.portrait(def, level, LAB_FRAME),
    onArt: (fn) => art?.onChange(fn) ?? (() => {}),
    celebrate: () => audio.play('waveClear'),
    close: () => hud.update(),
  });
  document.body.appendChild(lab.el);

  // A new player's first minutes: one short line at a time, pointing at what to tap.
  let labSeen = false;
  const coach = new Coach(
    coachSteps({
      game: () => game,
      selection: () => selection,
      anchor: (sel) => board.anchorOf(sel),
      won: () => highestWon(),
      labSeen: () => labSeen || research.state.done.length > 0,
      attack: () => baseStore.state.attack,
    }),
    highestWon() > 0 || research.state.done.length > 0,
  );
  document.body.appendChild(coach.el);
  // The first time an enemy shows up, or a gun opens: a small card at the side; the battle runs on.
  const cards = new UnitCards(
    {
      enemy: (id) => art?.enemyIconCss(id, 64) ?? '',
      gun: (id) => art?.iconCss(id, 64) ?? '',
    },
    {
      enemies: (Object.keys(ENEMIES) as EnemyId[]).filter((id) => ENEMIES[id].unlockLevel <= highestWon()),
      guns: research.upgrades().guns,
    },
  );
  document.body.appendChild(cards.el);
  // Few, small hints, only when something gets through that the field has no answer to.
  const hints = new Hints();
  document.body.appendChild(hints.el);
  // A finished item is announced wherever the player is.
  let doneCount = research.state.done.length;
  let ticks = 0;
  /** Toasts wait while the game is hidden, and while the "while you were away" card says it all. */
  let quietUntil = 0;
  const loud = () => !document.hidden && Date.now() >= quietUntil;
  const showAwayItems = (items: AwayItem[]) => {
    if (!items.length) return;
    quietUntil = Date.now() + 3000;
    showAway(items, () => hud.invalidate());
  };
  showAwayItems(awayAtStart);
  window.setInterval(() => {
    const done = research.state.done;
    if (loud()) for (const id of done.slice(doneCount)) {
      const item = researchItem(id);
      if (item) hud.showToast(t('toast.researchDone', { name: itemName(item) }));
    }
    // Research counts the moment it is done, in the base and in battle alike: a gun level the lab
    // has just opened can be raised straight away, without going back to the base first.
    if (done.length !== doneCount) {
      lab.invalidate();
      game.setUpgrades(research.upgrades());
      hud.invalidate();
    }
    doneCount = done.length;
    cards.sawGuns(research.upgrades().guns);
    // The base is saved every second, and its builders finish on the clock.
    saveBase();
    const before = baseStore.state;
    if (baseStore.settle()) {
      const after = baseStore.state;
      syncLab();
      lab.invalidate();
      game.setUpgrades(research.upgrades());
      // A battle away from the base goes by the base's headquarters: a new level opens at once.
      if (!game.base) game.setHqOutside(after.buildings.hq.level);
      hud.invalidate();
      if (loud()) for (const k of BUILDING_KINDS) {
        const a = after.buildings[k];
        const b = before.buildings[k];
        if (a.level !== b.level && (k === 'hq' || k === 'lab' || k === 'treasury')) hud.showToast(t('toast.jobDone', { name: t(`building.${k}`), n: a.level + 1 }));
        else if (a.hp > 0 && b.hp <= 0) hud.showToast(t('toast.built', { name: t(`building.${k}`) }));
      }
      // In peace the base is rebuilt at once with the new levels; during an attack they count from the next.
      if (game.base && game.phase === 'build' && game.wave === 0) {
        if (viewing) restartAfterReplay = true;
        else hud.restartAt(game.level);
      }
    }
    // A new order is sealed at local midnight.
    if (progress.roll()) hud.invalidate();
    // The running battle every few seconds, in case the app is killed without warning.
    if (++ticks % 5 === 0 && !paused) saveBattle();
  }, 1000);
  // Leaving the app pauses the battle and saves it; coming back shows the pause screen.
  const onHide = () => {
    saveBase();
    if (viewing) {
      viewing.playing = false;
      return;
    }
    if (!paused && game.phase !== 'won' && game.phase !== 'lost' && !arsenal.isOpen && !lab.isOpen && !levels.isOpen) pause();
    else saveBattle();
  };
  /** The base and research as they were when the player left, to tell what finished meanwhile. */
  let leftWith: { at: number; base: typeof baseStore.state; research: ReturnType<typeof research.peek> } | null = null;
  document.addEventListener('visibilitychange', () => {
    audio.setHidden(document.hidden);
    if (document.hidden) {
      onHide();
      leftWith ??= { at: Date.now(), base: baseStore.state, research: research.peek() };
    } else if (leftWith) {
      const now = Date.now();
      // A short look away gets the usual toasts instead.
      if (now - leftWith.at >= AWAY_MIN_MS) showAwayItems(dueWhileAway(leftWith.base, leftWith.research, now));
      leftWith = null;
    }
    watch.reset();
  });
  window.addEventListener('pagehide', onHide);

  /** A building of the base was destroyed: its job is lost, and its penalty strikes now. */
  function onRuined(kind: BuildingKind): void {
    const st = baseStore.state;
    baseStore.set({ ...st, buildings: { ...st.buildings, [kind]: { ...st.buildings[kind], hp: 0 } }, jobs: st.jobs.filter((j) => j.what !== kind) });
    if (kind === 'lab') {
      // The research running is lost with its gold; with none running, the last one done (redone at half price).
      const running = research.state.active.length > 0;
      const lost = research.loseToRuin();
      syncLab();
      lab.invalidate();
      const names = lost.map((id) => researchItem(id)).filter((x) => !!x).map((x) => itemName(x)).join(', ');
      hud.showToast(names ? t(running ? 'toast.labLost' : 'toast.labLostHalf', { name: names }) : t('toast.ruined', { name: t('building.lab') }));
    } else if (kind === 'treasury') {
      const loss = treasuryLoss(baseStore.state, wallet.gold);
      if (loss > 0) wallet.gold -= loss;
      hud.showToast(loss > 0 ? t('toast.treasuryLoss', { n: loss }) : t('toast.ruined', { name: t('building.treasury') }));
    } else if (kind !== 'hq') hud.showToast(t('toast.ruined', { name: t(`building.${kind}`) }));
  }

  // Before the level: browse the guns; the one on screen when leaving is armed for placing.
  const arsenal = new Arsenal({
    // Clean render of the gun alone; the board atlas (with its soil patch) until one exists.
    portrait: (def, level, frame) =>
      portraits?.has(def) ? portraits.portrait(def, level, frame, art?.manifest.directions ?? 32) : art?.portrait(def, level, frame),
    onArt: (fn) => art?.onChange(fn) ?? (() => {}),
    directions: art?.manifest.directions ?? 32,
    close: (def) => {
      if (def) armed = def;
      selection = null;
      hud.update();
    },
    // Guns not researched yet show as locked.
    isUnlocked: (def) => game.isUnlocked(def),
    veterans: () =>
      game.base
        ? [...game.towers]
            .filter((tw) => (tw.vet ?? 0) > 0)
            .sort((a, b) => (b.vet ?? 0) - (a.vet ?? 0))
            .slice(0, 3)
            .map((tw) => ({ def: tw.def, level: tw.level, kills: tw.vet ?? 0, rank: rankName(game.rank(tw)) }))
        : [],
    // Enemies whose art is in (the new ones wait for theirs), by the map they first come on.
    enemies: () =>
      (Object.keys(ENEMIES) as EnemyId[])
        .sort((a, b) => ENEMIES[a].unlockLevel - ENEMIES[b].unlockLevel)
        .map((id) => ({ id, seen: cards.hasSeen(id), css: art?.enemyIconCss(id, 96) ?? '' }))
        .filter((e) => e.css),
  });
  document.body.appendChild(arsenal.el);

  const relayout = () => {
    // In the base the arsenal, lab and level list open as windows over it.
    document.body.classList.toggle('in-base', !!game.base);
    hud.update();
    const { top, bottom } = hud.insets();
    const pad = 6;
    const view = { x: pad, y: top + pad, w: app.screen.width - 2 * pad, h: app.screen.height - top - bottom - 2 * pad };
    board.layout(view, app.screen.width, app.screen.height, app.renderer.resolution);
  };

  // ---- build ghost -----------------------------------------------------------
  // While a gun, fences or a trap are picked, a half-grey picture of it waits on
  // the nearest free spot to the middle of the build area (Clash of Clans style).
  // A gun's ghost is its outline to confirm; fences and traps go down with a tap,
  // and the ghost then moves on: along the line for fences, next door for traps.

  /** Fences and traps: where the ghost stands now. */
  let ghostCell: { x: number; y: number } | null = null;
  /** The last fence or trap laid, and the step from the one before (to carry a wall on). */
  let lastLaid: { x: number; y: number } | null = null;
  let lastStep: { x: number; y: number } | null = null;
  /** What the ghost was last worked out for; it is looked for again only when this changes. */
  let ghostKey = '';
  let ghost: Ghost | null = null;

  const spotFree = (what: Armed, c: { x: number; y: number }) =>
    what === 'fence' ? game.fenceError(c.x, c.y) === null : isTrapId(what) ? game.trapError(what, c.x, c.y) === null : game.canBuildAt(what, c.x, c.y);

  /** Where the next fence or trap is offered: on along the wall, next to the last one, else nearest the middle. */
  const nextSpot = (what: 'fence' | TrapId): { x: number; y: number } | null => {
    if (lastLaid) {
      const steps = [lastStep, { x: 1, y: 0 }, { x: 0, y: 1 }, { x: -1, y: 0 }, { x: 0, y: -1 }];
      for (const d of what === 'fence' ? steps : []) {
        if (!d) continue;
        const c = { x: lastLaid.x + d.x, y: lastLaid.y + d.y };
        if (game.map.grid.inBounds(c.x, c.y) && spotFree(what, c)) return c;
      }
      return game.buildSpot(what, { x: lastLaid.x + 0.5, y: lastLaid.y + 0.5 });
    }
    return game.buildSpot(what);
  };

  /** Lay one fence or trap on a cell, remembering it so the ghost carries on from there. */
  const lay = (what: 'fence' | TrapId, c: { x: number; y: number }) => {
    const r = what === 'fence' ? game.buildFence(c.x, c.y) : game.buildTrap(what, c.x, c.y);
    if (r.ok) {
      lastStep = lastLaid && Math.abs(c.x - lastLaid.x) + Math.abs(c.y - lastLaid.y) === 1 ? { x: c.x - lastLaid.x, y: c.y - lastLaid.y } : null;
      lastLaid = c;
      ghostCell = null;
    }
    return r;
  };

  /** Work out the ghost for this frame (and the outline of a picked gun). */
  const updateGhost = (): Ghost | null => {
    if (!armed) {
      ghostCell = lastLaid = lastStep = null;
      ghostKey = '';
      return null;
    }
    const key = JSON.stringify([armed, selection, game.towers.length, game.fences.length, game.traps.length, game.buildings.map((b) => b.hp > 0), game.hq?.level, game.phase]);
    if (key === ghostKey) return ghost;
    ghostKey = key;
    const gun = armedGun(armed);
    if (gun) {
      if (game.gunLimit !== null && game.towers.length >= game.gunLimit) {
        // The arsenal holds no more guns: put the gun down and say so.
        armed = null;
        if (selection?.kind === 'place') selection = null;
        ghost = null;
        hud.showToast(t('reason.gunCap'));
        return null;
      }
      if (!selection) {
        const c = game.buildSpot(gun);
        if (c) selection = { kind: 'place', def: gun, cx: c.x, cy: c.y };
        ghostKey = JSON.stringify([armed, selection, game.towers.length, game.fences.length, game.traps.length, game.buildings.map((b) => b.hp > 0), game.hq?.level, game.phase]);
      }
      ghost = selection?.kind === 'place' ? { kind: 'gun', def: selection.def, cx: selection.cx, cy: selection.cy, ok: game.canBuildAt(selection.def, selection.cx, selection.cy) } : null;
      return ghost;
    }
    const what = armed as 'fence' | TrapId;
    if (selection?.kind === 'place') selection = null;
    if (isTrapId(what) && game.traps.length >= game.trapLimit) {
      // No room for another trap: put the trap down and say so.
      armed = null;
      ghost = null;
      hud.showToast(t('reason.trapCap'));
      return null;
    }
    if (!ghostCell || !spotFree(what, ghostCell)) ghostCell = nextSpot(what);
    ghost = ghostCell ? (what === 'fence' ? { kind: 'fence', cx: ghostCell.x, cy: ghostCell.y } : { kind: 'trap', trap: what, cx: ghostCell.x, cy: ghostCell.y }) : null;
    return ghost;
  };

  /** A one-finger drag that builds instead of panning: a line of fences or traps, or a gun's outline carried along. */
  let dragging: { kind: 'paint'; what: 'fence' | TrapId; at: { x: number; y: number }; laid: number; fail: ActionResult | null } | { kind: 'move'; dx: number; dy: number } | null = null;
  const dragBuild = {
    start: (sx: number, sy: number): boolean => {
      if (viewing) return false;
      const cell = board.cellAt(sx, sy);
      if (!cell || !armed) return false;
      if (selection?.kind === 'place') {
        const size = TOWERS[selection.def].size;
        const inside = cell.x >= selection.cx && cell.x < selection.cx + size && cell.y >= selection.cy && cell.y < selection.cy + size;
        if (!inside) return false;
        dragging = { kind: 'move', dx: cell.x - selection.cx, dy: cell.y - selection.cy };
        return true;
      }
      if (armed !== 'fence' && !isTrapId(armed)) return false;
      const what = armed;
      // Start on a free spot (or, for a wall, on a fence to carry it on); anywhere else the drag pans.
      const onFence = what === 'fence' && !!game.fenceAt(cell.x, cell.y);
      if (!onFence && !spotFree(what, cell)) return false;
      selection = null;
      dragging = { kind: 'paint', what, at: cell, laid: 0, fail: null };
      if (onFence) lastLaid = cell;
      else {
        const r = lay(what, cell);
        if (r.ok) dragging.laid++;
        else dragging.fail = r;
      }
      hud.update();
      return true;
    },
    move: (sx: number, sy: number): void => {
      const d = dragging;
      if (!d) return;
      const cell = board.cellAt(sx, sy);
      if (!cell) return;
      if (d.kind === 'move') {
        if (selection?.kind !== 'place') return;
        selection = { ...selection, cx: cell.x - d.dx, cy: cell.y - d.dy };
        hud.update();
        return;
      }
      // Walk tile by tile (no diagonal steps) so the wall stays joined.
      while (d.at.x !== cell.x || d.at.y !== cell.y) {
        const ex = cell.x - d.at.x;
        const ey = cell.y - d.at.y;
        const next = Math.abs(ex) >= Math.abs(ey) ? { x: d.at.x + Math.sign(ex), y: d.at.y } : { x: d.at.x, y: d.at.y + Math.sign(ey) };
        d.at = next;
        if (d.what === 'fence' && game.fenceAt(next.x, next.y)) {
          lastLaid = next;
          continue;
        }
        if (!spotFree(d.what, next) && !(isTrapId(d.what) && game.traps.length >= game.trapLimit)) continue;
        const r = lay(d.what, next);
        if (r.ok) d.laid++;
        else if (!d.fail) d.fail = r;
      }
      hud.update();
    },
    end: (): void => {
      const d = dragging;
      dragging = null;
      if (d?.kind === 'paint') {
        if (d.laid) {
          saveBase();
          hud.showResult({ ok: true });
        }
        if (d.fail) hud.showResult(d.fail);
      }
      hud.update();
    },
  };

  // A tap places the picked gun's outline, puts down a fence, or selects the gun or fence standing there.
  attachGestures(app.canvas, () => (viewing ? viewing.board.camera : board.camera), (sx, sy) => {
    if (viewing) return;
    if (aiming) {
      // The strike or the bugle goes where the finger is.
      const p = board.gridAt(sx, sy);
      const r = aiming === 'volley' ? game.volley(p.x, p.y) : game.bugle(p.x, p.y);
      aiming = null;
      hud.showResult(r);
      hud.update();
      return;
    }
    const cell = board.cellAt(sx, sy);
    const tower = cell ? game.towerAt(cell.x, cell.y) : undefined;
    const fence = cell ? game.fenceAt(cell.x, cell.y) : undefined;
    const building = cell ? game.buildingAt(cell.x, cell.y) : undefined;
    const trap = cell ? game.trapAt(cell.x, cell.y) : undefined;
    const cmd = game.commander && !game.commander.down ? game.commander : null;
    const at = board.gridAt(sx, sy);
    if (cmd && !armed && !tower && !building && Math.hypot(at.x - cmd.x, at.y - cmd.y) < 0.9) {
      // The Войвода: a tap picks him (or lets him go).
      selection = selection?.kind === 'commander' ? null : { kind: 'commander' };
    } else if (cmd && selection?.kind === 'commander' && !building && !tower) {
      // Picked, he walks to where the next tap points.
      hud.showResult(game.moveCommander(at.x, at.y));
    } else if (building) {
      // Tapping the muster opens the day's sealed order.
      if (building.kind === 'muster' && building.hp > 0) progress.markRead();
      selection = selection?.kind === 'building' && selection.what === building.kind ? null : { kind: 'building', what: building.kind };
    } else if (tower) {
      selection = selection?.kind === 'tower' && selection.id === tower.id ? null : { kind: 'tower', id: tower.id };
    } else if (fence) {
      selection = selection?.kind === 'fence' && selection.id === fence.id ? null : { kind: 'fence', id: fence.id };
    } else if (trap) {
      selection = selection?.kind === 'trap' && selection.id === trap.id ? null : { kind: 'trap', id: trap.id };
    } else if (armed && (isTrapId(armed) || armed === 'fence')) {
      // Traps and fences go down with a tap (on the ghost or anywhere free); the ghost moves on to the next spot.
      selection = null;
      if (cell) {
        const r = lay(armed, cell);
        if (r.ok) saveBase();
        hud.showResult(r);
      }
    } else if (armed) {
      // Centre the footprint on the finger.
      const g = board.gridAt(sx, sy);
      const size = TOWERS[armed].size;
      selection = { kind: 'place', def: armed, cx: Math.round(g.x - size / 2), cy: Math.round(g.y - size / 2) };
      if (!game.canBuildAt(armed, selection.cx, selection.cy)) {
        const err = game.placementError(armed, selection.cx, selection.cy);
        hud.showToast(t(err === 'occupied' ? 'reason.occupied' : err ? 'hint.notBuildable' : 'reason.blocks'));
      }
    } else {
      selection = null;
    }
    hud.update();
  }, dragBuild);

  onLangChange(() => {
    document.title = t('game.title');
    pauseMenu.invalidate();
    hud.invalidate();
    arsenal.invalidate();
    lab.invalidate();
    levels.invalidate();
    relayout();
  });
  window.addEventListener('resize', () => requestAnimationFrame(relayout));
  relayout();
  if (resumed) {
    // Back to a battle left running: it waits on the pause screen until the player is ready.
    hud.showToast(t('toast.resumed'));
    pause();
  } else if (!params.has('noarsenal') && !game.base) arsenal.open();

  // Every button clicks.
  document.addEventListener('click', (ev) => {
    if ((ev.target as HTMLElement).closest('button:not(:disabled)')) audio.play('click');
  }, { capture: true });

  /** A sound placed where it happens: panned across the screen, quieter off it. */
  const playAt = (b: BoardRenderer, name: SoundName, gx: number, gy: number, gain = 1) => {
    const p = b.gridToScreen(gx, gy);
    const w = app.screen.width;
    const h = app.screen.height;
    const off = p.x < -w * 0.1 || p.x > w * 1.1 || p.y < -h * 0.1 || p.y > h * 1.1;
    audio.play(name, Math.max(-1, Math.min(1, (p.x / w) * 2 - 1)) * 0.7, gain * (off ? 0.35 : 1));
  };

  /** What happened in a step, on the board and in sound; `live` also does what the battle itself brings (toasts, orders, saves). */
  const showEvents = (g: Game, b: BoardRenderer, live: boolean) => {
    for (const ev of g.drainEvents()) {
      if (ev.type === 'shot') {
        b.onShot(ev.towerId, ev.projectileId);
        const tw = g.towerById(ev.towerId);
        const snd = tw && SHOT_SOUND[tw.def];
        if (tw && snd) playAt(b, snd, tw.x, tw.y);
      }
      else if (ev.type === 'burst') {
        b.onBurst(ev.x, ev.y, ev.radius);
        playAt(b, 'burst', ev.x, ev.y, Math.min(1, 0.6 + ev.radius * 0.2));
      }
      else if (ev.type === 'impact') {
        b.onImpact(ev.x, ev.y, ev.air);
        playAt(b, 'impact', ev.x, ev.y);
      }
      else if (ev.type === 'rail') {
        b.onRail(ev.towerId, ev.x1, ev.y1, ev.x2, ev.y2);
        playAt(b, 'railgun', ev.x1, ev.y1);
      }
      else if (ev.type === 'trap' && ev.kind !== 'mine') playAt(b, 'impact', ev.x, ev.y);
      else if (ev.type === 'heal') b.addFloat('+', ev.x, ev.y, 0x7bd36a);
      else if (ev.type === 'disarmed') b.addFloat(t('trap.disarmed'), ev.x, ev.y, 0xe0624f);
      else if (ev.type === 'flash') b.onFlash(ev.towerId, ev.x, ev.y, ev.aim, ev.cone, ev.range, ev.big);
      else if (ev.type === 'bounce') {
        b.onBounce(ev.x1, ev.y1, ev.x2, ev.y2);
        playAt(b, 'impact', ev.x2, ev.y2);
      }
      else if (ev.type === 'kill') {
        b.onKill(ev.enemyId);
        b.addFloat(`+${ev.reward}`, ev.x, ev.y, 0xf2c94c, 'air' in ENEMIES[ev.def]);
        playAt(b, DEATH_SOUND[ev.def], ev.x, ev.y, ev.def === 'moto' ? 0.6 : 1);
        if (live) reportOrder({ type: 'kill', def: ev.def });
      }
      else if (ev.type === 'rankUp') {
        const tw = g.towerById(ev.towerId);
        if (tw) {
          if (live) hud.showToast(t('toast.rankUp', { name: t(`tower.${tw.def}`), rank: rankName(ev.rank) }));
          b.addFloat(rankName(ev.rank), tw.x, tw.y, 0xf2c94c);
        }
      }
      else if (ev.type === 'leak') {
        audio.play('leak');
        if (!live) continue;
        const field = g.towers.map((tw) => ({ def: tw.def, level: tw.level, standing: !isWreck(tw) && tw.job?.kind !== 'build' }));
        hints.offer(hintForLeak(ev.def, field, research.upgrades().guns));
      }
      else if (ev.type === 'blast') {
        b.onBurst(ev.x, ev.y, ev.radius);
        playAt(b, 'burst', ev.x, ev.y);
      }
      else if (ev.type === 'strike') {
        b.onStrike(ev.kind, ev.x1, ev.y1, ev.x2, ev.y2);
        const def = g.enemies.find((e) => e.id === ev.enemyId)?.def;
        playAt(b, ev.kind === 'ram' ? 'ram' : def === 'tank' || def === 'fortress' ? 'tankGun' : 'rifle', ev.x1, ev.y1);
      }
      else if (ev.type === 'wrecked') {
        b.onWrecked(ev.x, ev.y, ev.size);
        playAt(b, 'wrecked', ev.x, ev.y);
        if (!live) continue;
        if (ev.building) onRuined(ev.building);
        else if (!ev.fence) hud.showToast(t('toast.gunWrecked'));
      }
      else if (ev.type === 'built') {
        audio.play('build');
        const tw = g.towerById(ev.towerId);
        if (tw && live) hud.showToast(ev.kind === 'build' ? t('toast.built', { name: t(`tower.${tw.def}`) }) : t('toast.jobDone', { name: t(`tower.${tw.def}`), n: tw.level + 1 }));
      }
      else if (ev.type === 'volley') {
        b.onVolley(ev.ox, ev.oy, ev.hx, ev.hy, ev.hidden, ev.clip, ev.x, ev.y);
        if (!ev.clip) playAt(b, ev.kinds.includes('rail') ? 'railgun' : ev.kinds.includes('shell') ? 'howitzer' : 'trebuchet', ev.ox, ev.oy);
      }
      else if (ev.type === 'volleyFire') {
        b.onVolleyFire();
        playAt(b, ev.kinds.includes('rail') ? 'railgun' : 'howitzer', g.hq?.x ?? ev.x, g.hq?.y ?? ev.y);
      }
      else if (ev.type === 'volleyHit') {
        b.onVolleyHit(ev.kind, ev.ox, ev.oy, ev.x, ev.y, ev.radius, ev.drop);
        playAt(b, 'burst', ev.x, ev.y, Math.min(1, 0.6 + ev.radius * 0.2));
      }
      else if (ev.type === 'bugle') {
        audio.play('waveStart');
        if (live) hud.showToast(t('toast.bugle', { n: ev.riders }));
      }
      else if (ev.type === 'waveStart') {
        audio.play('waveStart');
        if (!live) continue;
        if (ev.wave === 1) hints.newBattle();
        if (g.base && ev.wave === 1) saveBase();
        saveBattle();
      }
      else if (ev.type === 'waveClear') {
        if (live) hud.showToast(t('toast.waveClear', { n: ev.wave, bonus: ev.bonus }));
        // The last wave's stinger is the win fanfare instead.
        if (ev.wave < g.totalWaves) audio.play('waveClear');
        if (live) saveBattle();
      }
      else if (ev.type === 'commanderShot') {
        b.onStrike('shoot', ev.x1, ev.y1, ev.x2, ev.y2);
        playAt(b, 'rifle', ev.x1, ev.y1, 0.8);
      }
      else if (ev.type === 'commanderSkill') {
        if (ev.skill === 'strike') b.onStrike('ram', ev.x, ev.y, ev.x, ev.y);
        audio.play('waveStart');
        if (live) hud.showToast(t(`commander.skill.${ev.skill}`));
      }
      else if (ev.type === 'commanderDown') {
        if (!live) continue;
        hud.showToast(t('commander.down'));
        if (selection?.kind === 'commander') selection = null;
      }
      else if (ev.type === 'won') audio.play('won');
      else if (ev.type === 'lost') audio.play('lost');
    }
  };

  // ---- watching a replay ------------------------------------------------------
  // The battle plays again on a game and board of its own; the one on the field
  // waits hidden, and its screens with it.

  interface Viewing {
    replay: Replay;
    runner: ReplayRunner;
    board: BoardRenderer;
    playing: boolean;
    speed: number;
    acc: number;
    /** The step being sought, while the slider was moved. */
    target: number | null;
  }
  let viewing: Viewing | null = null;
  /** A base rebuild that came due while a replay was on; done on leaving it. */
  let restartAfterReplay = false;
  const replayBar = new ReplayBar({
    close: () => stopReplay(),
    toggle: () => {
      if (!viewing) return;
      if (viewing.runner.done) {
        seekReplay(0);
        viewing.playing = true;
      } else viewing.playing = !viewing.playing;
    },
    setSpeed: (sp) => {
      if (viewing) viewing.speed = sp;
    },
    seek: (step) => seekReplay(step),
  });
  document.body.appendChild(replayBar.el);
  const chronicle = new Chronicle({
    attacks: () => replays.attacks,
    battles: () => replays.battles,
    watch: (id) => {
      const r = replays.find(id);
      if (r) watchReplay(r);
    },
    close: () => hud.update(),
  });
  document.body.appendChild(chronicle.el);

  const layoutReplay = () => {
    if (!viewing) return;
    const top = (replayBar.el.querySelector('.rp-top') as HTMLElement).getBoundingClientRect().bottom;
    const bar = (replayBar.el.querySelector('.rp-bar') as HTMLElement).getBoundingClientRect().top;
    const pad = 6;
    const view = { x: pad, y: top + pad, w: app.screen.width - 2 * pad, h: Math.max(80, bar - top - 2 * pad) };
    viewing.board.layout(view, app.screen.width, app.screen.height, app.renderer.resolution);
  };
  /** A fresh run of the replay from its start, on a new board. */
  const runReplay = (v: Viewing) => {
    v.board.destroy();
    v.runner = new ReplayRunner(v.replay);
    v.board = new BoardRenderer(v.runner.game, art, ART_URL);
    app.stage.addChild(v.board.root);
    v.acc = 0;
    layoutReplay();
  };
  function watchReplay(r: Replay): void {
    if (viewing) stopReplay();
    chronicle.close();
    selection = null;
    armed = null;
    loop.paused = true;
    audio.setLoop('greekfire', 0);
    board.root.visible = false;
    document.body.classList.add('replaying');
    const runner = new ReplayRunner(r);
    const b = new BoardRenderer(runner.game, art, ART_URL);
    app.stage.addChild(b.root);
    // Straight to the fighting: the quiet setting up before the first wave is skipped (the slider goes back to it).
    const first = r.waves[0] ?? 0;
    viewing = { replay: r, runner, board: b, playing: true, speed: 2, acc: 0, target: first > 0 ? Math.max(0, first - Math.round(2 / TICK)) : null };
    replayBar.show(r);
    layoutReplay();
  }
  function stopReplay(): void {
    if (!viewing) return;
    viewing.board.destroy();
    viewing = null;
    replayBar.hide();
    document.body.classList.remove('replaying');
    board.root.visible = true;
    loop.paused = paused;
    audio.setLoop('greekfire', 0);
    watch.reset();
    if (restartAfterReplay) {
      restartAfterReplay = false;
      if (game.base && game.phase === 'build' && game.wave === 0) hud.restartAt(game.level);
    }
    relayout();
  }
  function seekReplay(step: number): void {
    if (!viewing) return;
    const to = Math.max(0, Math.min(viewing.replay.steps, Math.round(step)));
    if (to < viewing.runner.step) runReplay(viewing);
    viewing.target = to;
  }
  /** A frame of the replay: seeking runs ahead without sound, playing goes at its speed. */
  const replayFrame = (v: Viewing, frame: number) => {
    let alpha = 1;
    if (v.target !== null) {
      const t0 = performance.now();
      while (v.runner.step < v.target && performance.now() - t0 < 28) v.runner.advance();
      v.runner.game.drainEvents();
      if (v.runner.step >= v.target) v.target = null;
      v.acc = 0;
    } else if (v.playing && !v.runner.done) {
      v.acc += Math.min(frame, 0.25) * v.speed;
      while (v.acc >= TICK && !v.runner.done) {
        v.runner.advance();
        v.acc -= TICK;
      }
      alpha = v.runner.done ? 1 : v.acc / TICK;
      showEvents(v.runner.game, v.board, false);
    }
    if (v.runner.done) v.playing = false;
    let flames = 0;
    for (const tw of v.runner.game.towers) if (tw.def === 'greekfire' && tw.firing) flames++;
    audio.setLoop('greekfire', !v.playing || !flames ? 0 : Math.min(1, 0.55 + 0.15 * flames));
    v.board.render(alpha, null, null, v.playing && v.target === null ? frame * v.speed : 0, null);
    replayBar.update({
      replay: v.replay,
      step: v.runner.step,
      playing: v.playing,
      speed: v.speed,
      wave: v.runner.game.wave,
      totalWaves: v.runner.game.totalWaves,
      seeking: v.target !== null,
      astray: v.runner.done && !v.runner.matches(),
    });
  };
  window.addEventListener('resize', () => requestAnimationFrame(layoutReplay));

  // `?debug` exposes a hook for automated browser checks.
  if (new URLSearchParams(location.search).has('debug')) {
    Object.assign(window, {
      strelite: {
        gridToScreen: (x: number, y: number) => board.gridToScreen(x, y),
        game: () => game,
        board: () => board,
        camera: () => board.camera,
        arm: (def: Armed | null) => (armed = def),
        research: () => research,
        base: () => baseStore,
        levels: () => levels,
        audio: () => audio,
        replays: () => replays,
        watch: (r: Replay) => watchReplay(r),
        viewing: () => viewing,
      },
    });
  }

  app.ticker.add((ticker) => {
    if (cheats.gold || cheats.instant) applyCheats();
    coach.tick(paused || arsenal.isOpen || lab.isOpen || levels.isOpen);
    for (const e of game.enemies) cards.sawEnemy(e.def);
    const frame = ticker.deltaMS / 1000;
    if (viewing) {
      replayFrame(viewing, frame);
      return;
    }
    const alpha = loop.advance(frame);
    showEvents(game, board, true);
    // When the battle ends, the gold it earned and did not spend goes to the treasury (plus a win bonus).
    // The flamethrowers roar while any of them pours fire.
    let flames = 0;
    for (const tw of game.towers) if (tw.def === 'greekfire' && tw.firing) flames++;
    audio.setLoop('greekfire', paused || !flames ? 0 : Math.min(1, 0.55 + 0.15 * flames));
    // Auto quality: slow frames during a wave step the graphics down, and the next start remembers it.
    if (qualityChoice === 'auto' && !paused && game.phase === 'wave' && autoStep < AUTO_STEPS - 1 && watch.frame(frame)) {
      autoStep++;
      saveAutoStep(autoStep);
      applyQuality();
      hud.showToast(t('toast.quality'));
    }
    if (banked === null && (game.phase === 'won' || game.phase === 'lost')) {
      clearBattle();
      // The Войвода grows with every battle he stood in; felled, he heals in real time.
      if (game.commander) {
        const c = recordCommander(game.commander.kills, game.phase === 'won', game.commander.down);
        if (c.up) hud.showToast(t('commander.levelUp', { n: c.level }));
      }
      if (game.base) {
        // The base: kills already went to the treasury; the defence reward comes on top. Nothing is wiped.
        const won = game.phase === 'won';
        banked = game.retake ? 0 : Math.round(withBonus(baseTakings(game.goldEarned, won, game.level)) * reserveK(game));
        research.bank(banked);
        saveBase();
        const st = baseStore.state;
        if (game.retake) {
          const next = won ? liberate(st) : { ...st, occupied: game.survivors() };
          baseStore.set(next);
          baseResult = won ? { kind: 'retakeWon', bonus: 0, n: next.buildings.hq.level + 1 } : { kind: 'retakeLost', bonus: 0, n: next.occupied?.length ?? 0 };
        } else if (won) {
          baseStore.set({ ...st, attack: st.attack + 1 });
          baseResult = { kind: 'won', bonus: banked, n: 0 };
          reportOrder({ type: 'defend', clean: game.ruined.size === 0 });
        } else if (game.hqFell) {
          // The army that took the headquarters holds it; no attacks until it is won back.
          const army = game.survivors();
          baseStore.set(occupy(st, army));
          baseResult = { kind: 'fell', bonus: banked, n: army.length };
        } else baseResult = { kind: 'broken', bonus: banked, n: 0 };
      } else {
        const won = game.phase === 'won';
        banked = Math.round(withBonus(battleTakings(game.money, game.goldEarned, won, game.level)) * reserveK(game));
        research.bank(banked);
        const m = game.mode === 'arc' ? 'arc' : 'path';
        const stars = progress.recordStars(m, game.level, starsFor(won, game.lives, game.startLives));
        const medalGold = stars.medals.reduce((a, b) => a + b, 0);
        if (stars.gold + medalGold > 0) research.bank(stars.gold + medalGold);
        if (stars.medals.length) audio.play('waveClear');
        if (won && game.level > wonLevel()) saveNumber(wonKey(), game.level);
        const order = won ? reportOrder({ type: 'win', mode: m, kinds: game.builtKinds.size, leaked: game.lives < game.startLives }) : 0;
        const ch = game.challenge;
        const chGold = won && ch ? progress.recordChallenge(m, game.level, ch) : 0;
        if (chGold > 0) research.bank(chGold);
        missionResult = { stars: stars.stars, before: stars.before, starGold: stars.gold, medals: stars.medals, medalCount: progress.medals, order, ...(ch ? { challenge: { id: ch, gold: chGold } } : {}) };
      }
    }
    if (selection?.kind === 'tower' && !game.towerById(selection.id)) selection = null;
    if (selection?.kind === 'building' && !game.building(selection.what)) selection = null;
    if (selection?.kind === 'fence' && !game.fenceById(selection.id)) selection = null;
    if (game.base) board.marks = { envelope: !progress.state.read, medals: progress.medals };
    if (selection?.kind === 'trap' && !game.trapById(selection.id)) selection = null;
    if (selection?.kind === 'fences') {
      const ids = selection.ids.filter((id) => game.fenceById(id));
      selection = ids.length ? { kind: 'fences', ids } : null;
    }
    const gh = updateGhost();
    board.render(alpha, selection, armed, paused ? 0 : frame * loop.speed, gh);
    hud.update();
  });
}

void start();
