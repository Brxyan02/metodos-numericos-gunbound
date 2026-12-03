local column_widths = {
  ["Método"] = {0.20, 0.14, 0.16, 0.25, 0.25},
  ["Tolerancia"] = {0.18, 0.27, 0.27, 0.28},
  ["Caso de borde probado"] = {0.35, 0.37, 0.28},
  ["ID"] = {0.08, 0.25, 0.12, 0.40, 0.15},
  ["Semana"] = {0.19, 0.47, 0.34}
}

function Code(code)
  if #code.text < 25 then
    return nil
  end

  return pandoc.RawInline("latex", "\\url{" .. code.text .. "}")
end

function Table(table)
  if #table.head.rows == 0 then
    return table
  end

  local first_header = pandoc.utils.stringify(table.head.rows[1].cells[1].contents)
  local widths = column_widths[first_header]
  if not widths then
    return table
  end

  for index, column in ipairs(table.colspecs) do
    column[2] = widths[index]
  end

  return table
end