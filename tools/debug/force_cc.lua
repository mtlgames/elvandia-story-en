-- Open the Class Change screen directly from the World Map item/upgrade screen (state 6 of 0x1AA1A8).
-- Pair with tools/debug/poke.lua (setting Ashley to Lv 10 and putting a Medium Light Glaesum at 0x3705D4).
L.on_frame(function()
  local c = pcsx2.read32(0x471740)
  if c == 0 then return end
  if L.frame == (FORCE or 1) then
    pcsx2.write32(c + 0xc94, ITEM or 0x3705d4)
    pcsx2.write32(c + 0xc, 0)
    pcsx2.write32(c + 4, 6)
  end
end)
