-- Pandoc filter shared by the PDF and website builds.
--   PDF:     builds the title block from the metadata; draws the key-judgments
--            box; sets run-in leads and the "Who acts / Tradeoff" labels;
--            keeps each policy option from starting at the foot of a page;
--            sets each table as a float so that it is never split across pages;
--            attaches each chart's text alternative; fills in the document subject.
--   Website: swaps PNG charts for their SVG versions (the text alternative written
--            in the paper becomes the image's alt text), gives each chart its width
--            and height, and wraps tables so they can scroll sideways on a phone.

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
    "{\\statusline{" .. get("status") .. "}}\\par", -- the status alone: the paper carries no publication date
    "\\vspace{2.2em}",
    "{\\papertitle " .. get("title") .. "\\par}",
    "\\vspace{0.9em}",
    "{\\papersubtitle " .. get("subtitle") .. "\\par}",
    "\\vspace{2.0em}",
    "{\\preparedfor " .. get("authoredby") .. "\\par}",
    "\\vspace{0.35em}",
    "{\\preparedfor " .. get("preparedfor") .. "\\par}",
    "\\end{titleblock}",
  }, "\n")
  meta["include-before"] = pandoc.MetaBlocks({ latex(block) })
  meta["title-meta"] = meta["title"]
  meta["subject"] = meta["subtitle"] -- shown in the PDF's document properties
  meta["author-meta"] = meta["authorname"] -- the author, in the same place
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

-- Website: the size of a chart in pixels, read from the head of its SVG file (drawn in points).
local function svg_size(path)
  local file = io.open(path, "r")
  if not file then
    return nil
  end
  local head = file:read(2000) or ""
  file:close()
  local w, h = head:match('<svg[^>]-viewBox="[%d%.]+ [%d%.]+ ([%d%.]+) ([%d%.]+)"')
  if not (w and h) then
    return nil
  end
  return math.floor(tonumber(w) * 4 / 3 + 0.5), math.floor(tonumber(h) * 4 / 3 + 0.5)
end

function Image(img)
  if is_html then
    img.src = img.src:gsub("%.png$", ".svg")
    img.attributes["loading"] = "lazy"
    -- A chart loads only when the reader nears it. Its width and height tell the browser how
    -- much room to keep, so the text below does not jump when the chart arrives. The style
    -- sheet still fits the chart to the column.
    local w, h = svg_size(img.src)
    if w then
      img.attributes["width"] = tostring(w)
      img.attributes["height"] = tostring(h)
    end
    return img
  end
  if is_latex then
    img.attributes["width"] = "74%" -- full width on the website, a little smaller on paper
    -- Pandoc keeps the text alternative written in the paper (alt="...") as the image's
    -- description. A chart without one carries its caption there, which the reader has already.
    local alt = pandoc.utils.stringify(img.caption)
    if alt == "" or alt:match("^Figure %d") then
      return img
    end
    img.caption = {}
    -- A screen reader reads this text in place of the chart.
    return {
      pandoc.RawInline("latex", "\\BeginAccSupp{method=pdfstringdef,unicode,Alt={" .. tex_escape(alt) .. "}}"),
      img,
      pandoc.RawInline("latex", "\\EndAccSupp{}"),
    }
  end
  return nil
end

-- PDF tables. Pandoc sets every table as a longtable, which may break across
-- pages and cannot float. Every table in this paper fits on one page, so each
-- is rebuilt as a floating table: it stays in one piece, and if it does not fit
-- where it is mentioned the text carries on and the table opens the next page.
local function floating_table(tbl)
  local tex = pandoc.write(pandoc.Pandoc({ tbl }), "latex")
  local colspec = tex:match("\\begin{longtable}%[%]{(.-)}\n\\caption")
  local caption = tex:match("\\caption{(.-)}\\tabularnewline\n")
  local head = tex:match("\\tabularnewline\n(.-)\\endfirsthead")
  local body = tex:match("\\endlastfoot\n(.-)\\end{longtable}")
  if not (colspec and caption and head and body) then
    return nil -- unexpected shape: leave pandoc's longtable as it is
  end
  body = body:gsub("\\\\\n", "\\\\[0.2em]\n") -- a little air between rows
  return latex(table.concat({
    "\\begin{table}[!htbp]",
    "\\caption{" .. caption .. "}",
    "\\tablefont",
    "\\begin{tabular}{" .. colspec .. "}",
    head .. body .. "\\bottomrule\\noalign{}",
    "\\end{tabular}",
    "\\end{table}",
  }, "\n"))
end

local table_count = 0

function Table(tbl)
  if is_html then
    table_count = table_count + 1
    -- The scrolling region is named after the table: its caption up to the first full stop.
    -- A table without a caption is named after the heading above it (see Pandoc below).
    local caption = pandoc.utils.stringify(tbl.caption.long)
    local label = caption:match("^(Table %d+%.%s.-%.)") or "Table " .. table_count
    -- Label each cell with its column heading, so that on a phone the style
    -- sheet can stack a row's cells and still say what each one is.
    local heads = {}
    if tbl.head.rows[1] then
      for i, cell in ipairs(tbl.head.rows[1].cells) do
        heads[i] = pandoc.utils.stringify(cell.contents)
      end
    end
    for _, body in ipairs(tbl.bodies) do
      for _, row in ipairs(body.body) do
        for i, cell in ipairs(row.cells) do
          if heads[i] then
            cell.attr.attributes["data-label"] = heads[i]
          end
        end
      end
    end
    return pandoc.Div({ tbl }, pandoc.Attr("table-" .. table_count, { "table-wrap" }, { tabindex = "0", role = "region", ["aria-label"] = label }))
  end
  if is_latex then
    return floating_table(tbl)
  end
  return nil
end

-- Website: a table with no caption takes the heading above it as its name.
function Pandoc(doc)
  if not is_html then
    return nil
  end
  local heading = nil
  for _, block in ipairs(doc.blocks) do
    if block.t == "Header" then
      heading = pandoc.utils.stringify(block.content)
    elseif block.t == "Div" and block.classes:includes("table-wrap") and heading
      and (block.attributes["aria-label"] or ""):match("^Table %d+$") then
      block.attributes["aria-label"] = heading
    end
  end
  return doc
end
