-- Elvandia Story (SLPM-66585) String Viewer (PCSX2 QA fork, Lua 5.4).
-- Displays ANY sequence of arbitrary string IDs in the game's own dialogue box from a single cold boot,
-- logging "TEXT <id> f<frame>" (for textcover.py) and capturing str_<id>.png for every displayed string.
--
-- Usage:
--   emu.py ROM --out work/qa/strview --script tools/debug/strview.lua [--var "STRFILE='path/to/strings.tsv'"]
--              [--var "HOLD=28"] [--frames 12000] --sheet
--
-- STRFILE format (TSV, raw Shift-JIS or ASCII bytes; literal \n becomes 0x0A newline):
--   id<TAB>speaker<TAB>body
--   (speaker may be empty to keep the current scene's portrait speaker)
-- If STRFILE is omitted, displays 5 built-in verification strings covering ASCII, Shift-JIS, and multiline text.
--
-- How it works:
--   1. Cold-boots fast to Chapter 1's opening dialogue (map_id=100, skipping Spike logo & intro movie).
--   2. Enables instant text speed (options bitfield 0x0037A8EC bits 3..4 = 2).
--   3. Hooks 0x001622E8 (show_dialogue(speaker, body, 1, 1)): injects each queued string from scratch EE RAM
--      (0x01F00000 speaker, 0x01F00100 body), logs "TEXT <id> f<frame>", and shoots str_<id>.png once drawn.
--   4. Hooks 0x00270720 (inside Ratonga `msg` wait loop, right after 0x00162550 returns 0 = box finished):
--      while more strings remain in the queue, resets the `msg` call's state word *(s0+0x14) = 0 and forces
--      v0 = 1 (yield), so the SAME single Ratonga `msg` call replays 0x001622E8 for 1,000+ strings in one boot!

local SPK_BUF  = 0x01F00000
local BODY_BUF = 0x01F00100
local SETTLE   = HOLD or 40  -- frames to wait after mstate == 0x190 (covers 30-frame box slide-in)

local function unescape(s)
  return (s:gsub("\\n", "\n"):gsub("\\t", "\t"))
end

local queue = {}
if STRFILE and STRFILE ~= "" then
  local path = (STRFILE:match("^%a:") or STRFILE:match("^/")) and STRFILE or (ROOT .. STRFILE)
  local f = assert(io.open(path, "rb"), "strview.lua: cannot open " .. path)
  for line in f:lines() do
    line = line:gsub("\r$", "")
    if line ~= "" and not line:match("^#") then
      local id, spk, body = line:match("^([^\t]+)\t([^\t]*)\t(.*)$")
      if id and body then
        queue[#queue + 1] = { id = id, spk = unescape(spk), body = unescape(body) }
      end
    end
  end
  f:close()
else
  queue = {
    { id = "0001", spk = "", body = "[0001] String viewer ready (single cold boot).\nDisplays any string ID in the real dialogue box." },
    { id = "0002", spk = "", body = "[0002] Second line replayed on the same msg op!\nLine 2: testing multi-line box height & margins." },
    { id = "0003", spk = "", body = "[0003] Third line: 0123456789 ABCDEFGHIJKLMNOPQRSTUVWXYZ\nabcdefghijklmnopqrstuvwxyz !?,.'\"-:;()[]" },
    { id = "0004", spk = "", body = "[0004] Width stress line: WWWWWWWWWWWWWWWWWWWWWW\nSecond line: mmmmmmmmmmmmmmmmmmmmmmmmmmmmmm" },
    { id = "0005", spk = "", body = "[0005] Fifth string: loop replay confirmed!\nAll 5 arbitrary IDs displayed from 1 msg call." },
  }
end
assert(#queue > 0, "strview.lua: empty string queue")

local stage = "boot"
local idx = 0
local ready_frames = 0
local shot_taken = false
local done_all = false

local function write_cstr(addr, s)
  if #s > 254 then s = s:sub(1, 254) end
  pcsx2.write_bytes(addr, s .. "\0")
end

-- Hook 1: show_dialogue(speaker, body, a2, a3)
L.on_exec(0x001622E8, function()
  if stage ~= "viewing" or done_all then return end
  if idx < #queue then
    idx = idx + 1
    local item = queue[idx]
    if item.spk ~= "" then
      write_cstr(SPK_BUF, item.spk)
      pcsx2.set_reg("a0", SPK_BUF)
    end
    write_cstr(BODY_BUF, item.body)
    pcsx2.set_reg("a1", BODY_BUF)
    ready_frames = 0
    shot_taken = false
    L.log(string.format("TEXT %s f%d", item.id, L.frame))
  end
end)

-- Hook 2: Ratonga `msg` wait completion (0x00270720, right after jal 0x162550 returns v0!=0 = box finished)
-- Rewind *(s0 + 0x14) = 0 and force v0 = 0 (yield) so the same `msg` op immediately draws queue[idx+1]!
L.on_exec(0x00270720, function()
  if stage ~= "viewing" or done_all then return end
  local v0 = pcsx2.get_reg("v0")
  if v0 ~= 0 and idx > 0 and idx < #queue then
    local s0 = pcsx2.get_reg("s0")
    pcsx2.write32(s0 + 0x14, 0)
    pcsx2.set_reg("v0", 0)
  end
end)

L.on_frame(function(n)
  local mode = pcsx2.read32(0x0046D508)
  local tctx = pcsx2.read32(0x004748B0)
  local tstate = (tctx >= 0x00100000 and tctx < 0x02000000) and pcsx2.read32(tctx) or -1

  if mode == 40 and tstate == 1 then
    pcsx2.write32(0x004748AC, 1)  -- skip Spike copyright logo
  end
  if mode == 11 then
    -- Force instant text speed (options bitfield 0x0037A8EC bits 3..4 = 2)
    local opt = pcsx2.read32(0x0037A8EC)
    pcsx2.write32(0x0037A8EC, (opt & ~0x18) | 0x10)
  end

  if stage == "boot" and mode == 40 and tstate == 10 then
    pcsx2.write32(tctx, 15)  -- skip intro movie
    stage = "wait_title"
  elseif stage == "wait_title" and mode == 40 and tstate == 31 then
    pcsx2.write8(0x0036A2EE, 1)
    pcsx2.write8(0x0036A2EF, 0)
    pcsx2.write32(0x0036A2F4, 100)  -- Chapter 1 map_id=100
    pcsx2.write32(tctx + 0xB04, 1)
    pcsx2.write32(tctx, 0x2328)
    stage = "loading"
  elseif stage == "loading" and mode == 11 then
    pcsx2.write32(0x0046DA7C, 0)  -- fresh chapter start
    stage = "viewing"
  elseif stage == "viewing" and idx > 0 and not done_all then
    local mctx = pcsx2.read32(0x004748C8)
    local mstate = (mctx >= 0x00100000 and mctx < 0x02000000) and pcsx2.read32(mctx) or 0
    -- 0x190 (400) = dialogue box open and text 100% drawn, waiting for confirm button
    if mstate == 0x190 then
      ready_frames = ready_frames + 1
      if not shot_taken and ready_frames >= SETTLE then
        shot_taken = true
        local safe_id = queue[idx].id:gsub("[^%w_%-]", "_")
        L.shot("str_" .. safe_id .. ".png")
        if idx >= #queue then
          done_all = true
          L.log(string.format("STRVIEW_DONE %d/%d f%d", idx, #queue, n))
          L.stop()
        end
      elseif shot_taken and ready_frames >= SETTLE + 4 and ((ready_frames - SETTLE - 4) % 24) < 3 then
        pcsx2.set_input("circle")
      end
    else
      ready_frames = 0
    end
  end
end)
