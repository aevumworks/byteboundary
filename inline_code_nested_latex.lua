-- Opt-in LaTeX-only workaround. Do not change HTML or other output formats.
if FORMAT ~= "latex" then return {} end
local function plain_code(code)
  code.classes = {}
  return code
end
local function nested(el)
  return el:walk({Code = plain_code})
end
return {{Emph = nested, Link = nested}}
