-- Log every unique ELF string pointer drawn or formatted during a QA tour run (for textcover.py).
-- Writes "TEXT <HEX> f<frame>" once per unique address inside the ELF data/new-segment ranges.
local seen = {}

local function mark(a)
  a = a & 0x1FFFFFFF
  if a < 0x0037A000 or a >= 0x0058C000 then return end
  if not seen[a] then
    seen[a] = true
    L.log(string.format("TEXT %X f%d", a, L.frame))
  end
end

-- draw_str(ctx, pos, str)
L.on_exec(0x00201538, function()
  mark(pcsx2.get_reg("a2"))
end)

-- str_width(str, is_prop)
L.on_exec(0x00201EF0, function()
  mark(pcsx2.get_reg("a0"))
end)

-- sysmsg(str)
L.on_exec(0x00178770, function()
  mark(pcsx2.get_reg("a0"))
end)

-- article popup (0x0018EAC0: s0 = *(u32*)(*(u32*)0x4707D0 + 4)) and notice/yesno window (0x00178A40)
L.on_exec(0x0018EAC0, function()
  mark(pcsx2.get_reg("s0"))
end)
L.on_exec(0x00178A40, function()
  mark(pcsx2.get_reg("a0"))
end)

-- show_dialogue(speaker, body, a2, a3)
L.on_exec(0x001622E8, function()
  mark(pcsx2.get_reg("a0"))
  mark(pcsx2.get_reg("a1"))
end)

-- _vfprintf_r(reent, fp, fmt, va_list): catches sprintf/snprintf/vsprintf/vsnprintf fmt and %s args
L.on_exec(0x002B6AD8, function()
  local fmt = pcsx2.get_reg("a2") & 0x1FFFFFFF
  mark(fmt)
  local ap = pcsx2.get_reg("a3") & 0x1FFFFFFF
  if ap >= 0x00100000 and ap < 0x01FFFF00 then
    for i = 0, 5 do
      mark(pcsx2.read32(ap + i * 8))
    end
  end
end)
