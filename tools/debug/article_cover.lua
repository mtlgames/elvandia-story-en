-- Render all 10 >250-byte story/dictionary ELF articles through the real 0x0018EA48 article popup
-- on wmap_dictionary.p2s, shooting each one and logging TEXT <HEX> for textcover.py.
local queue = {}
do
  assert(ADDRFILE and ADDRFILE ~= "", "article_cover.lua: ADDRFILE required")
  local path = (ADDRFILE:match("^%a:") or ADDRFILE:match("^/")) and ADDRFILE or (ROOT .. ADDRFILE)
  local f = assert(io.open(path, "r"), "article_cover.lua: cannot open " .. path)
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

local idx = 0
local hold = 0
local started = false

L.on_frame(function(n)
  local p = pcsx2.read32(0x004707D0) & 0x1FFFFFFF
  local cur = (p >= 0x00100000 and p < 0x01FFFF00) and (pcsx2.read32(p + 4) & 0x1FFFFFFF) or 0
  if not started then
    -- Press circle at f30 to open the dictionary article popup
    if n >= 30 and n < 36 then pcsx2.set_input("circle") end
    if cur >= 0x0037A000 then
      started = true
      idx = 1
      hold = 0
      pcsx2.write32(p + 4, queue[idx].addr)
    end
  elseif idx <= #queue then
    pcsx2.write32(p + 4, queue[idx].addr)
    hold = hold + 1
    if hold == 18 then
      L.shot(string.format("art_%02d_%s.png", idx, queue[idx].id:gsub("[^%w_%-]", "_")))
      idx = idx + 1
      hold = 0
      if idx > #queue then
        L.log(string.format("ARTICLE_COVER_DONE %d/%d f%d", #queue, #queue, n))
        L.stop()
      end
    end
  end
end)
