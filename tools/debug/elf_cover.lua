-- Display any sequence of existing ELF string pointers (from build/strings.tsv) through the game's
-- real dialogue box (show_dialogue 0x001622E8 -> draw_str 0x00201538) in one cold boot.
-- Logs "TEXT <HEX> f<frame>" when the engine actually draws each pointer (for textcover.py).
--
-- Usage:
--   emu.py build/elvandia_en.iso --out work/qa/cover/elf_01 --script tools/debug/elf_cover.lua \
--          --var "ADDRFILE='work/qa/cover/chunk_01.tsv'" --frames 25000 --smoke
--
-- ADDRFILE format: id<TAB>HEX_ADDR (same as build/strings.tsv; strings must be <= 255 bytes).

local SETTLE = HOLD or 4  -- fast settle after mstate == 0x190

local queue = {}
do
  assert(ADDRFILE and ADDRFILE ~= "", "elf_cover.lua: ADDRFILE required")
  local path = (ADDRFILE:match("^%a:") or ADDRFILE:match("^/")) and ADDRFILE or (ROOT .. ADDRFILE)
  local f = assert(io.open(path, "r"), "elf_cover.lua: cannot open " .. path)
  for line in f:lines() do
    line = line:gsub("\r$", "")
    if line ~= "" and not line:match("^#") then
      local id, hex = line:match("^([^\t]+)\t([0-9A-Fa-f]+)")
      if id and hex then
        queue[#queue + 1] = { id = id, addr = tonumber(hex, 16) }
      end
    end
  end
  f:close()
end
assert(#queue > 0, "elf_cover.lua: empty ADDRFILE")

local stage = "boot"
local idx = 0
local ready_frames = 0
local advanced = false
local done_all = false
local seen = {}

local function mark(a)
  a = a & 0x1FFFFFFF
  if a < 0x0037A000 or a >= 0x0058C000 then return end
  if not seen[a] then
    seen[a] = true
    L.log(string.format("TEXT %X f%d", a, L.frame))
  end
end

-- Log when the real engine draws or starts a string
L.on_exec(0x00201538, function() mark(pcsx2.get_reg("a2")) end)
L.on_exec(0x00201EF0, function() mark(pcsx2.get_reg("a0")) end)

-- Hook 1: show_dialogue(speaker, body, a2, a3) — pass the real ELF RAM pointer directly!
L.on_exec(0x001622E8, function()
  if stage ~= "viewing" or done_all then return end
  if idx < #queue then
    idx = idx + 1
    local item = queue[idx]
    pcsx2.set_reg("a1", item.addr)
    mark(item.addr)
    ready_frames = 0
    advanced = false
  end
end)

-- Hook 2: Ratonga `msg` wait loop completion — rewind to replay queue[idx+1] on the same msg op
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
    pcsx2.write32(0x004748AC, 1)
  end
  if mode == 11 then
    local opt = pcsx2.read32(0x0037A8EC)
    pcsx2.write32(0x0037A8EC, (opt & ~0x18) | 0x10)
  end

  if stage == "boot" and mode == 40 and tstate == 10 then
    pcsx2.write32(tctx, 15)
    stage = "wait_title"
  elseif stage == "wait_title" and mode == 40 and tstate == 31 then
    pcsx2.write8(0x0036A2EE, 1)
    pcsx2.write8(0x0036A2EF, 0)
    pcsx2.write32(0x0036A2F4, 100)
    pcsx2.write32(tctx + 0xB04, 1)
    pcsx2.write32(tctx, 0x2328)
    stage = "loading"
  elseif stage == "loading" and mode == 11 then
    pcsx2.write32(0x0046DA7C, 0)
    stage = "viewing"
  elseif stage == "viewing" and idx > 0 and not done_all then
    local mctx = pcsx2.read32(0x004748C8)
    local mstate = (mctx >= 0x00100000 and mctx < 0x02000000) and pcsx2.read32(mctx) or 0
    if mstate == 0x190 then
      ready_frames = ready_frames + 1
      if not advanced and ready_frames >= SETTLE then
        advanced = true
        if SHOT_EVERY_N and (idx % SHOT_EVERY_N == 1 or idx == #queue) then
          L.shot(string.format("elf_%04d_%s.png", idx, queue[idx].id:gsub("[^%w_%-]", "_")))
        end
        if idx >= #queue then
          done_all = true
          L.log(string.format("ELF_COVER_DONE %d/%d f%d", idx, #queue, n))
          L.stop()
        end
      elseif advanced and ((ready_frames - SETTLE) % 8) < 3 then
        pcsx2.set_input("circle")
      end
    else
      ready_frames = 0
    end
  end
end)
