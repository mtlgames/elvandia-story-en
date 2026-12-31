-- Write memory while a scene runs, for screens a warp can't open by itself (docs/re/debug.md):
--   tour.py SCENE KEYS --script tools/debug/poke.lua --var "POKE='370598=0A,371B39=2B'"   bytes, every frame up to 20
--   --var "REGS='0017C0EC:v0=7'"   set a register each time an address runs
--   a byte can wait for a frame: 'AAAAAA=2E@600' (once)
for addr, val, at in (POKE or ""):gmatch("(%x+)=(%x+)@?(%d*)") do
  local a, v, f = tonumber(addr, 16), tonumber(val, 16), tonumber(at)
  L.on_frame(function()
    if f and L.frame == f or not f and L.frame <= 20 then pcsx2.write8(a, v) end
  end)
end
for at, reg, val in (REGS or ""):gmatch("(%x+):(%w+)=(%x+)") do
  L.on_exec(tonumber(at, 16), function() pcsx2.set_reg(reg, tonumber(val, 16)) end)
end
