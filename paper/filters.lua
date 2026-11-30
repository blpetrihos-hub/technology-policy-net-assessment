-- Pandoc filter shared by the PDF and website builds.
--   PDF:     builds the title block from the metadata; draws the key-judgments
--            box; sets run-in leads and the "Who acts / Tradeoff" labels;
--            keeps each policy option from starting at the foot of a page.
--   Website: swaps PNG charts for their SVG versions and wraps tables so they
--            can scroll sideways on a phone.

local is_latex = FORMAT:match("latex") ~= nil
local is_html = FORMAT:match("html") ~= nil

local function latex(s)
  return pandoc.RawBlock("latex", s)
end

local function tex_escape(s)
  s = s:gsub("\\", "\\textbackslash{}")
  s = s:gsub("([&%%$#_{}])", "\\%1")
  s = s:gsub("–", "--")
  return s
end

function Meta(meta)
  if not is_latex then
    return nil
  end
  local function get(name)
    return meta[name] and tex_escape(pandoc.utils.stringify(meta[name])) or ""
  end
  local block = table.concat({
    "\\begin{titleblock}",
    "{\\statusline{" .. get("status") .. " \\textbullet{} " .. get("date") .. "}}\\par",
    "\\vspace{2.2em}",
    "{\\papertitle " .. get("title") .. "\\par}",
    "\\vspace{0.9em}",
    "{\\papersubtitle " .. get("subtitle") .. "\\par}",
    "\\vspace{2.0em}",
    "{\\preparedfor " .. get("preparedfor") .. "\\par}",
    "\\vspace{0.5em}",
    "{\\disclaimer " .. get("disclaimer") .. "\\par}",
    "\\end{titleblock}",
  }, "\n")
  meta["include-before"] = pandoc.MetaBlocks({ latex(block) })
  meta["title-meta"] = meta["title"]
  meta["title"] = nil
  meta["subtitle"] = nil
  meta["date"] = nil
  return meta
end

local function wrap(div, before, after)
  local blocks = { latex(before) }
  for _, b in ipairs(div.content) do
    blocks[#blocks + 1] = b
  end
  blocks[#blocks + 1] = latex(after)
  return blocks
end

function Div(div)
  if not is_latex then
    return nil
  end
  if div.classes:includes("keyjudgments") then
    return wrap(div, "\\begin{keyjudgments}", "\\end{keyjudgments}")
  end
  if div.classes:includes("option") then
    return wrap(div, "\\begin{policyoption}", "\\end{policyoption}")
  end
  return nil
end

function Span(span)
  if not is_latex then
    return nil
  end
  local macro = nil
  if span.classes:includes("lead") then
    macro = "\\runinlead{"
  elseif span.classes:includes("label") then
    macro = "\\optionlabel{"
  end
  if macro then
    local out = { pandoc.RawInline("latex", macro) }
    for _, i in ipairs(span.content) do
      out[#out + 1] = i
    end
    out[#out + 1] = pandoc.RawInline("latex", "}")
    return out
  end
  return nil
end

-- Notes: American style puts a period or comma inside a closing quotation mark.
-- The citation processor leaves the note's final period outside, so move it in.
local CLOSE_QUOTE = "\226\128\157" -- right double quotation mark

local function push_into_trailing_quote(el, ch)
  if el.t == "Quoted" then
    el.content:insert(pandoc.Str(ch))
    return true
  end
  if el.t == "Str" and el.text:sub(-#CLOSE_QUOTE) == CLOSE_QUOTE then
    el.text = el.text:sub(1, -#CLOSE_QUOTE - 1) .. ch .. CLOSE_QUOTE
    return true
  end
  if (el.t == "Link" or el.t == "Span" or el.t == "Cite") and #el.content > 0 then
    return push_into_trailing_quote(el.content[#el.content], ch)
  end
  return false
end

local function fix_quote_punctuation(inlines)
  local i = 2
  while i <= #inlines do
    local el = inlines[i]
    if el.t == "Str" then
      local ch = el.text:sub(1, 1)
      if (ch == "." or ch == ",") and push_into_trailing_quote(inlines[i - 1], ch) then
        el.text = el.text:sub(2)
        if el.text == "" then
          inlines:remove(i)
          i = i - 1
        end
      end
    end
    i = i + 1
  end
  return inlines
end

function Note(note)
  return note:walk({ Inlines = fix_quote_punctuation })
end

function Image(img)
  if is_html then
    img.src = img.src:gsub("%.png$", ".svg")
    img.attributes["loading"] = "lazy"
    return img
  end
  return nil
end

function Table(tbl)
  if is_html then
    return pandoc.Div({ tbl }, pandoc.Attr("", { "table-wrap" }, { tabindex = "0", role = "region", ["aria-label"] = "Table" }))
  end
  return nil
end
