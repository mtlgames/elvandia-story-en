-- Write into a structure the game keeps behind a pointer, during a tour (docs/re/debug.md):
--   tour.py SCENE KEYS --script tools/debug/put.lua --var "PUT='46ff68+70=text|...'"   text at [46ff68]+70, every frame from AT
--   --var "WORD='4711a8+0=64@200|...'"   one 32-bit write, at frame 200 (AT without @)
local at = AT or 5
for ptr, off, text in ((PUT or "") .. "|"):gmatch("(%x+)%+(%x+)=([^|]*)|") do
  L.on_frame(function()
    local p = pcsx2.read32(tonumber(ptr, 16))
    if L.frame < at or p == 0 then return end
    for i = 1, #text do pcsx2.write8(p + tonumber(off, 16) + i - 1, text:byte(i)) end
    pcsx2.write8(p + tonumber(off, 16) + #text, 0)
  end)
end
for ptr, off, val, f in ((WORD or "") .. "|"):gmatch("(%x+)%+(%x+)=(%x+)@?(%d*)|") do
  L.on_frame(function()
    local p = pcsx2.read32(tonumber(ptr, 16))
    if L.frame == (tonumber(f) or at) then
      L.log(string.format("WORD %s -> %x", ptr, p))
      if p ~= 0 then pcsx2.write32(p + tonumber(off, 16), tonumber(val, 16)) end
    end
  end)
end
