-- Minimal pure-Lua JSON encoder/decoder for InkSprout (zero external deps)
local M = {}

local function escape_str(s)
    local map = { ['"'] = '\\"', ['\\'] = '\\\\', ['\b'] = '\\b', ['\f'] = '\\f', ['\n'] = '\\n', ['\r'] = '\\r', ['\t'] = '\\t' }
    return '"' .. s:gsub('[%z\1-\31\\"]', function(c) return map[c] or string.format("\\u%04x", c:byte()) end) .. '"'
end

local function is_array(t)
    local n = 0
    for k, _ in pairs(t) do
        if type(k) ~= "number" or k <= 0 or math.floor(k) ~= k then return false end
        if k > n then n = k end
    end
    return n > 0
end

function M.encode(val)
    local tv = type(val)
    if val == nil then return "null"
    elseif tv == "boolean" then return val and "true" or "false"
    elseif tv == "number" then return tostring(val)
    elseif tv == "string" then return escape_str(val)
    elseif tv == "table" then
        local out = {}
        if is_array(val) then
            for i = 1, #val do out[i] = M.encode(val[i]) end
            return "[" .. table.concat(out, ",") .. "]"
        else
            for k, v in pairs(val) do
                table.insert(out, escape_str(tostring(k)) .. ":" .. M.encode(v))
            end
            return "{" .. table.concat(out, ",") .. "}"
        end
    end
    return "null"
end

function M.decode(str)
    if not str or str == "" then return nil end
    local pos = 1
    local len = #str

    local function skip_ws()
        while pos <= len and str:sub(pos, pos):match("%s") do pos = pos + 1 end
    end

    local parse_val

    local function parse_str()
        pos = pos + 1
        local res = {}
        while pos <= len do
            local c = str:sub(pos, pos)
            if c == '"' then
                pos = pos + 1
                return table.concat(res)
            elseif c == "\\" then
                pos = pos + 1
                local esc = str:sub(pos, pos)
                local m = { ['"'] = '"', ['\\'] = '\\', ['/'] = '/', b = '\b', f = '\f', n = '\n', r = '\r', t = '\t' }
                table.insert(res, m[esc] or esc)
                pos = pos + 1
            else
                table.insert(res, c)
                pos = pos + 1
            end
        end
        return table.concat(res)
    end

    local function parse_num()
        local s = str:match("^-?%d+%.?%d*[eE]?[+-]?%d*", pos)
        pos = pos + #s
        return tonumber(s)
    end

    local function parse_arr()
        pos = pos + 1
        local arr = {}
        skip_ws()
        if str:sub(pos, pos) == "]" then pos = pos + 1; return arr end
        while pos <= len do
            skip_ws()
            table.insert(arr, parse_val())
            skip_ws()
            local c = str:sub(pos, pos)
            if c == "]" then pos = pos + 1; break
            elseif c == "," then pos = pos + 1
            else break end
        end
        return arr
    end

    local function parse_obj()
        pos = pos + 1
        local obj = {}
        skip_ws()
        if str:sub(pos, pos) == "}" then pos = pos + 1; return obj end
        while pos <= len do
            skip_ws()
            if str:sub(pos, pos) ~= '"' then break end
            local k = parse_str()
            skip_ws()
            if str:sub(pos, pos) == ":" then pos = pos + 1 end
            skip_ws()
            obj[k] = parse_val()
            skip_ws()
            local c = str:sub(pos, pos)
            if c == "}" then pos = pos + 1; break
            elseif c == "," then pos = pos + 1
            else break end
        end
        return obj
    end

    parse_val = function()
        skip_ws()
        local c = str:sub(pos, pos)
        if c == '"' then return parse_str()
        elseif c == "{" then return parse_obj()
        elseif c == "[" then return parse_arr()
        elseif c == "t" then pos = pos + 4; return true
        elseif c == "f" then pos = pos + 5; return false
        elseif c == "n" then pos = pos + 4; return nil
        else return parse_num() end
    end

    local ok, res = pcall(parse_val)
    if ok then return res end
    return nil
end

return M
