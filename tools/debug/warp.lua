-- Elvandia Story (SLPM-66585) Debug Warp & Cheats (PCSX2 QA fork, Lua 5.4).
-- From a cold boot, skips the Spike copyright logo & intro movie cleanly, lands on the target
-- scene/menu/chapter/ending, and tracks SCENE_FLAG/SCENE_VAL for scene_states.py regen.
--
-- Usage:
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='wmap_shop'" --frames 1200 --sheet
--   scene_states.py regen tools/debug/scenes.tsv --rom ROM --warp tools/debug/warp.lua --out work/states --jobs 3
--
-- Opt-in cheats (--var NAME=1):
--   GOD=1   pin all 34 party units' current HP (+0x1B) to their max HP (+0x09)
--   FAST=1  force instant dialogue text speed (options bitfield 0x0037A8EC bits 3..4 = 2)
--   NOENC=1 skip opening event cutscenes automatically when entering a battle map

local function peek(a) return pcsx2.read8(a) end
local function poke(a, v) pcsx2.write8(a, v) end
local function peek32(a) return pcsx2.read32(a) end
local function poke32(a, v) pcsx2.write32(a, v) end

-- Key verified EE RAM addresses (SLPM_665.85):
--   0x0046D508  u32  Top-level game mode: 0x28 (40) Title, 0x2D (45) World Map, 0x0B (11) Tactical Map/Event/Battle
--   0x0046D50C  u32  Mode sub-state (Mode 11: 0/1 loading, 6 active map/event/battle, 7 3D combat, 16 skip)
--   0x004748AC  u32  Title copyright-logo-seen flag (1 skips Spike logo cleanly)
--   0x004748B0  u32  Pointer to Title context (tstate at +0: 10 load+movie, 15 load no-movie, 20 start movie, 31 Title idle)
--   0x0046FDD8  u32  Pointer to World Map context (+0 state 100=idle, +4 flags bit 16=submenu enable, bits 0..3=submenu id)
--   0x0046DA7C  u32  Mid-battle resume flag (0 = fresh chapter start)
--   0x0046F3DC  u32  Movie player number (0 = s00.ipu intro, 2 = s02.ipu ending staff roll)
--   0x0035AC60  u32  Currently loaded map ID (e.g. 100, 10900, 21000, 2800, 5)
--   0x0036A2E8       Live save state struct (size 0x82E8):
--                    +0x06 chapter (1..28), +0x07 route (0=K,1=S,2=H,3=Y), +0x08 gold, +0x0C map_id,
--                    +0x6248 recruit mask (0x00370530), +0x62A8 units (34 x 0x58), +0x7850 item box (250 x 3)
--   0x0037A8EC  u32  Options bitfield (bits 3..4 = text speed, 2 = instant)

local function seed_rich_party(ch, route, gold)
  poke(0x0036A2EE, ch or 10)
  poke(0x0036A2EF, route or 1)
  poke32(0x0036A2F0, gold or 50000)
  poke32(0x00370530, 0x00FFFFFF)  -- recruit 24 units so party/status/equip lists are populated
  -- Seed weapons (cat=1), armor/shields (cat=2), consumables (cat=3) into item box (0x00371B38)
  local items = {
    {1, 1, 35}, {1, 2, 30}, {1, 5, 25}, {1, 10, 20},
    {2, 1, 30}, {2, 2, 25}, {2, 5, 20},
    {3, 1, 5},  {3, 2, 5},  {3, 3, 5},
  }
  for i, it in ipairs(items) do
    local base = 0x00371B38 + (i - 1) * 3
    poke(base, it[1]); poke(base + 1, it[2]); poke(base + 2, it[3])
  end
end

-- PROJECT 2: Scene registry.
-- Kinds:
--   title            Stay on Title Menu (or open Title submenu via title_sel: 1=Load, 3=Options)
--   movie            Play movie/<prefix><num>.ipu from Title movie hook (num=2 -> s02.ipu Ending Staff Roll)
--   newgame_telop    Genuine New Game into Chapter 1 Prologue (telop00.tm2 narration & chapter intro)
--   wmap             World Map hub (ch, route, optional submenu via wmap_menu + post-open inputs)
--   map              Tactical Map / Event / Battle (ch, route, map_id, optional skip_event + post-battle inputs)
local SCENES = {
  -- Title & system menus
  title             = { kind = "title" },
  title_menu        = { kind = "title", press = { {180, "start"} } },
  title_options     = { kind = "title", title_sel = 3 },
  title_load        = { kind = "title", title_sel = 1 },

  -- World Map across all 3 story routes + early/late chapters
  worldmap_ch2      = { kind = "wmap", ch = 2,  route = 0 },
  worldmap_ch10_true  = { kind = "wmap", ch = 10, route = 1 },
  worldmap_ch10_shine = { kind = "wmap", ch = 10, route = 2 },
  worldmap_ch10_dark  = { kind = "wmap", ch = 10, route = 3 },
  worldmap_ch28_true  = { kind = "wmap", ch = 28, route = 1 },

  -- World Map submenus (each opens an entry / list where applicable)
  wmap_status       = { kind = "wmap", ch = 10, route = 1, wmap_menu = 1, press = { {60, "circle"} } },
  wmap_codex        = { kind = "wmap", ch = 10, route = 1, wmap_menu = 2, press = { {90, "circle"} } },
  wmap_dictionary   = { kind = "wmap", ch = 10, route = 1, wmap_menu = 3, press = { {90, "circle"} } },
  wmap_options      = { kind = "wmap", ch = 10, route = 1, wmap_menu = 4 },
  wmap_save         = { kind = "wmap", ch = 10, route = 1, wmap_menu = 5 },
  wmap_upgrade      = { kind = "wmap", ch = 10, route = 1, wmap_menu = 8, press = { {60, "circle"} } },
  wmap_shop         = { kind = "wmap", ch = 10, route = 1, wmap_menu = 9, shop_node = 1 },
  wmap_shop_buy     = { kind = "wmap", ch = 10, route = 1, wmap_menu = 9, shop_node = 1, press = { {180, "circle"} } },

  -- Chapter intros, dialogue, and tactical maps across routes
  ch1_intro_telop   = { kind = "newgame_telop" },
  ch1_dialogue      = { kind = "map", ch = 1,  route = 0, map_id = 100 },
  ch1_battle_prep   = { kind = "map", ch = 1,  route = 0, map_id = 100, skip_event = true },
  ch1_battle_map    = { kind = "map", ch = 1,  route = 0, map_id = 100, skip_event = true, press = { {180, "circle"} } },
  ch1_battle_status = { kind = "map", ch = 1,  route = 0, map_id = 100, skip_event = true, press = { {180, "circle"}, {310, "triangle"} } },
  ch1_battle_menu   = { kind = "map", ch = 1,  route = 0, map_id = 100, skip_event = true, press = { {180, "circle"}, {310, "circle"} } },
  ch10_dark_map     = { kind = "map", ch = 10, route = 3, map_id = 10900 },
  ch10_shine_map    = { kind = "map", ch = 10, route = 2, map_id = 21000 },
  ch28_true_map     = { kind = "map", ch = 28, route = 1, map_id = 2800 },
  ch26_true_dlg     = { kind = "map", ch = 26, route = 1, map_id = 2600 },
  ch11_recruit      = { kind = "map", ch = 11, route = 1, map_id = 1100 },  -- banner after two messages
  ch2_battle_prep   = { kind = "map", ch = 2,  route = 0, map_id = 200, skip_event = true, title = "The Road to Freedom" },  -- its script sets a win and a lose goal
  battle_test_map   = { kind = "map", ch = 1,  route = 0, map_id = 5 },

  -- Ending & credits staff roll (movie/s02.ipu)
  ending_staffroll  = { kind = "movie", movie_num = 2 },
}

-- PROJECT 4: Opt-in cheats applied every frame
local function cheats()
  if GOD then
    for i = 0, 33 do
      local base = 0x00370590 + i * 0x58
      local mhp = peek(base + 0x09)
      if mhp > 0 then poke(base + 0x1B, mhp) end
    end
  end
  if FAST then
    local opt = peek32(0x0037A8EC)
    poke32(0x0037A8EC, (opt & ~0x18) | 0x10)
  end
end

local cfg = (SCENE ~= nil and SCENE ~= "") and SCENES[SCENE] or nil
if SCENE ~= nil and SCENE ~= "" and not cfg then
  error("warp.lua: unknown scene " .. tostring(SCENE))
end

-- No SCENE (--sav-cases mode): skip boot logo/movie cleanly, let --sav-route drive Load -> World Map!
local sav_mode = (cfg == nil)
local warped = sav_mode
local stage = "boot"
local t0 = 0
local title_hook_done = false
local wmap_hook_done = false
local newgame_patch_done = false
local first_msg_frame = 0
local last_ok = nil

-- Hook 1: Title menu selection (0x0015FD94, right after 0x00160258 returns selection in v0)
L.on_exec(0x0015FD94, function()
  if cfg and cfg.kind == "title" and cfg.title_sel and stage == "title_pick" and not title_hook_done then
    title_hook_done = true
    pcsx2.set_reg("v0", cfg.title_sel)
    L.log("WARP " .. SCENE .. " title_sel=" .. cfg.title_sel .. " frame " .. L.frame)
  end
end)

-- MOVIE='m07' with SCENE='ending_staffroll': any movie instead (play_movie(prefix, number, skippable) at 0x00160C08);
-- the log then pairs emulated frames with the player's own frame counter
if MOVIE then
  L.on_exec(0x00160C08, function()
    pcsx2.set_reg("a0", MOVIE:byte(1))
    pcsx2.set_reg("a1", tonumber(MOVIE:sub(2)))
  end)
  L.on_frame(function(n)
    if n % 60 == 0 then L.log("MOVIE " .. n .. " " .. peek32(0x003E50F0)) end
  end)
end

-- Hook 2: Post-NewGame state patch (0x0015FFC4, right after 0x0015EF88 init and before set_game_mode(0x2D))
L.on_exec(0x0015FFC4, function()
  if cfg and cfg.kind == "wmap" and not newgame_patch_done then
    newgame_patch_done = true
    seed_rich_party(cfg.ch, cfg.route, 50000)
    L.log(string.format("PATCH wmap ch=%d route=%d frame %d", cfg.ch, cfg.route, L.frame))
  end
end)

-- Hook 3: World Map submenu launcher (0x0017C0EC, right after 0x0017B428)
L.on_exec(0x0017C0EC, function()
  if cfg and cfg.kind == "wmap" and cfg.wmap_menu and stage == "open_submenu" and not wmap_hook_done then
    wmap_hook_done = true
    local wctx = peek32(0x0046FDD8)
    local wf = peek32(wctx + 4)
    poke32(wctx + 4, wf | 0x00010000)  -- enable submenu dispatch!
    if cfg.shop_node then
      poke32(wctx + 0xE4, cfg.shop_node)
    end
    pcsx2.set_reg("v0", cfg.wmap_menu)
    L.log("WARP " .. SCENE .. " wmap_menu=" .. cfg.wmap_menu .. " frame " .. L.frame)
  end
end)

-- Hook 4: First dialogue box on a map (used to trigger clean START event skip for battle_map scenes)
L.on_exec(0x001622E8, function()
  if first_msg_frame == 0 then
    first_msg_frame = L.frame
  end
end)

local function run_presses(press_list, dt)
  if not press_list then return end
  for _, p in ipairs(press_list) do
    if dt >= p[1] and dt < p[1] + 6 then
      pcsx2.set_input(p[2])
      return
    end
  end
end

L.on_frame(function(n)
  cheats()
  local mode = peek32(0x0046D508)
  local sub = peek32(0x0046D50C)
  local tctx = peek32(0x004748B0)
  local tstate = (tctx >= 0x00100000 and tctx < 0x02000000) and peek32(tctx) or -1

  -- Always skip the Spike copyright logo cleanly once Title initializes (tstate == 1)
  if mode == 40 and tstate == 1 then
    poke32(0x004748AC, 1)
  end

  if sav_mode then
    -- Fast-skip intro movie on --sav-cases runs so --sav-route lands cleanly on Title Menu at f467
    if stage == "boot" and mode == 40 and tstate == 10 then
      poke32(tctx, 15)
      stage = "sav_ready"
    end
  elseif cfg.kind == "movie" then
    if stage == "boot" and mode == 40 and tstate == 20 then
      poke32(tctx + 0xB18, cfg.movie_num)
      stage = "done"
      warped = true
      L.log("WARP " .. SCENE .. " movie=" .. cfg.movie_num .. " frame " .. n)
    end
  else
    -- Skip intro movie for all non-movie warps
    if stage == "boot" and mode == 40 and tstate == 10 then
      poke32(tctx, 15)
      stage = "wait_title"
    elseif stage == "wait_title" and mode == 40 and tstate == 31 then
      if cfg.kind == "title" then
        if cfg.title_sel then
          stage = "title_pick"
          t0 = n
        else
          stage = "title_active"
          t0 = n
          warped = true
          L.log("WARP " .. SCENE .. " frame " .. n)
        end
      elseif cfg.kind == "newgame_telop" then
        poke32(tctx + 0xB04, 2)
        poke32(tctx, 0x2328)
        stage = "done"
        warped = true
        L.log("WARP " .. SCENE .. " frame " .. n)
      elseif cfg.kind == "wmap" then
        poke32(tctx + 0xB04, 2)
        poke32(tctx, 0x2328)
        stage = "wait_wmap"
        t0 = n
      elseif cfg.kind == "map" then
        seed_rich_party(cfg.ch, cfg.route, 50000)
        if cfg.title then
          poke(0x0036A328, cfg.ch)
          local t = cfg.title .. string.rep("\0", math.max(1, 32 - #cfg.title))
          pcsx2.write_bytes(0x0036A308, t:sub(1, 32))
        end
        poke32(0x0036A2F4, cfg.map_id)
        poke32(tctx + 0xB04, 1)
        poke32(tctx, 0x2328)
        stage = "loading_map"
        t0 = n
      end
    elseif stage == "title_active" then
      run_presses(cfg.press, n - t0)
    elseif stage == "title_pick" and title_hook_done then
      stage = "done"
      warped = true
    elseif stage == "wait_wmap" and mode == 45 then
      local wctx = peek32(0x0046FDD8)
      if wctx >= 0x00100000 and wctx < 0x02000000 then
        local wstate = peek32(wctx)
        local wf = peek32(wctx + 4)
        if wstate == 100 and (wf & 0x100) ~= 0 then
          stage = "wmap_fade"
          t0 = n
        elseif (n - t0) > 120 and ((n % 40) < 6) then
          pcsx2.set_input("start")
        end
      end
    elseif stage == "wmap_fade" and n >= t0 + 90 then
      if cfg.wmap_menu then
        stage = "open_submenu"
      else
        stage = "done"
        warped = true
        L.log("WARP " .. SCENE .. " frame " .. n)
      end
    elseif stage == "open_submenu" and wmap_hook_done then
      stage = "submenu_active"
      t0 = n
      warped = true
    elseif stage == "submenu_active" then
      run_presses(cfg.press, n - t0)
    elseif stage == "loading_map" and mode == 11 then
      poke32(0x0046DA7C, 0)  -- fresh chapter start (not mid-battle resume)
      stage = "in_map"
      t0 = n
      warped = true
      L.log("WARP " .. SCENE .. " map_id=" .. cfg.map_id .. " frame " .. n)
    elseif stage == "in_map" then
      if (cfg.skip_event or NOENC) and first_msg_frame > 0 then
        local dt = n - first_msg_frame
        if dt >= 20 and dt < 28 then
          pcsx2.set_input("start")
        elseif dt >= 90 then
          run_presses(cfg.press, dt - 90)
        end
      end
    end
  end

  if SCENE_FLAG then
    local ok = warped and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= last_ok then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last_ok = ok
    end
  end
end)
