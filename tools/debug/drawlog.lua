-- Log every string the game draws, with its position, on the frames before each shot (docs/re/debug.md):
--   tour.py SCENE KEYS --script tools/debug/drawlog.lua
-- log.txt lines: DRAW <frame> <x> <y> <x scale> <text>. tools/debug/drawn.py reads them.
local EVERY = tonumber(DRAW_EVERY or 20)

local function float(a)
  return (string.unpack("<f", string.pack("<I4", pcsx2.read32(a) & 0xFFFFFFFF)))
end

L.on_exec(0x201538, function()
  if L.frame % EVERY ~= 0 then return end
  local ctx, pos, s = pcsx2.get_reg("a0"), pcsx2.get_reg("a1"), pcsx2.get_reg("a2") & 0x1FFFFFFF
  local out = {}
  for i = 0, 255 do
    local c = pcsx2.read8(s + i)
    if c == 0 then break end
    out[#out + 1] = c == 10 and "\\n" or (c >= 0x20 and c < 0x7F) and string.char(c) or string.format("<%02X>", c)
  end
  if #out == 0 then return end
  local style = pcsx2.read32((ctx & 0x1FFFFFFF) + 0x50) & 0x1FFFFFFF
  local p = pos & 0x1FFFFFFF
  L.log(string.format("DRAW %d %.1f %.1f %.3f %s", L.frame, float(p), float(p + 4), float(style + 4), table.concat(out)))
end)
