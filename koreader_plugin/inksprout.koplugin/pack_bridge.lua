-- InkSprout Optional Local Pack Bridge
-- Loads an optional local Sprout-compatible asset pack from packs/sprout/
-- inside InkSprout's single unified UI, returning to InkSprout home instead of exiting KOReader,
-- and logging completion events into InkSprout's unified sync/events.jsonl.

local UIManager = require("ui/uimanager")
local Screen = require("device").screen
local Geom = require("ui/geometry")
local GestureRange = require("ui/gesturerange")
local ImageWidget = require("ui/widget/imagewidget")
local InputContainer = require("ui/widget/container/inputcontainer")

local M = {}

local function hit(x, y, a, b, w, h)
    return x >= a and x < a + w and y >= b and y < b + h
end

local function shuffle(t)
    for i = #t, 2, -1 do
        local j = math.random(i)
        t[i], t[j] = t[j], t[i]
    end
end

local MEMORY_SIZES = { { 4, 4 }, { 4, 5 }, { 5, 6 }, { 6, 6 } }

local PackBoard = InputContainer:extend{
    modal = true,
    covers_fullscreen = true,
    stop_events_propagation = true,
}

function PackBoard:init()
    self.w, self.h = Screen:getWidth(), Screen:getHeight()
    self.dimen = Geom:new{ x = 0, y = 0, w = self.w, h = self.h }
    self.ges_events.PackTap = { GestureRange:new{ ges = "tap", range = self.dimen } }

    self.progress = G_reader_settings:readSetting("sprout_rounds_v1") or {}
    self.state = G_reader_settings:readSetting("sprout_state_v2") or {}
    self.draws = self.state.draws310 or {}
    self.state.draws310 = self.draws

    local d = dofile(self.pack_root .. "/data.lua")
    self.pages, self.seqs, self.bookpos, self.quiz, self.catalog = unpack(d)
    local p = dofile(self.pack_root .. "/play.lua")
    self.pools, self.sud, self.mazes = unpack(p)

    self.page = self.start_page or "home"
    self.layers = {}
    self.filled = {}
    self.path3 = { 0 }
    self:render()
end

function PackBoard:clearImages()
    for _, layer in ipairs(self.layers) do
        layer.img:free()
    end
    self.layers = {}
end

function PackBoard:store()
    G_reader_settings:saveSetting("sprout_state_v2", self.state)
    G_reader_settings:saveSetting("sprout_rounds_v1", self.progress)
    G_reader_settings:flush()
end

function PackBoard:onCloseWidget()
    self.closed = true
    self:clearImages()
    self:store()
    if self.on_exit then self.on_exit() end
end

function PackBoard:paintTo(bb, x, y)
    for _, layer in ipairs(self.layers) do
        layer.img:paintTo(bb, x + layer.x, y + layer.y)
    end
end

function PackBoard:layer(name, x, y, w, h)
    local function X(v) return math.floor(v * self.w / 600) end
    local function Y(v) return math.floor(v * self.h / 800) end
    table.insert(self.layers, {
        x = X(x),
        y = Y(y),
        img = ImageWidget:new{
            file = self.pack_root .. "/art/" .. name .. ".png",
            width = X(w),
            height = Y(h),
            file_do_cache = name:sub(1, 4) == "pair",
        },
    })
end

function PackBoard:cell(i)
    local step = math.floor(math.min(576 / self.cols, 684 / self.rows))
    local side = step - 6
    return math.floor((600 - step * self.cols) / 2) + (i - 1) % self.cols * step + 3,
        math.floor(444 - step * self.rows / 2) + math.floor((i - 1) / self.cols) * step + 3,
        side, side
end

function PackBoard:drawGame()
    local s = self.sud[self.page]
    if s then
        local n, t, lv, sol = unpack(s)
        for _, i in ipairs(s[5]) do
            local x, y = 72 + i % n * t, 181 + math.floor(i / n) * t
            if self.filled[i] then
                self:layer("tile" .. lv .. "_" .. sol[i + 1], x + 5, y + 5, t - 10, t - 10)
            elseif self.chosen == i then
                for _, ofs in ipairs({ 6, t - 12 }) do
                    self:layer("barh", x + 6, y + ofs, t - 12, 6)
                    self:layer("barv", x + ofs, y + 6, 6, t - 12)
                end
            end
        end
    end
    local m = self.mazes[self.page]
    if m then
        local n, t = unpack(m)
        for j, i in ipairs(self.path3) do
            local last = (j == #self.path3)
            local w = last and (t - 16) or 16
            self:layer(
                last and "hopper" or "trail",
                48 + i % n * t + (t - w) / 2,
                167 + math.floor(i / n) * t + (t - w) / 2,
                w, w
            )
        end
    end
    if self.message then
        self:layer(self.message, 32, 708, 536, 74)
    end
end

function PackBoard:render()
    self:clearImages()
    local p = self.page
    self:layer(p == "memory" and ("board" .. self.level) or p, 0, 0, 600, 800)
    if p == "memory" then
        for i = 1, #self.deck do
            local show = self.found[i] or self.first == i or self.second == i
            self:layer("pair" .. (show and self.deck[i] or 0), self:cell(i))
        end
    elseif self.retry then
        self:layer("retry", 25, 466, 550, 92)
    end
    self:drawGame()
end

function PackBoard:go(p)
    self.retry = false
    if self.bookpos[p] then
        self.state[self.bookpos[p]] = p
        G_reader_settings:saveSetting("sprout_state_v2", self.state)
    elseif self.bookpos[self.page] then
        self:store()
    end
    self.message = nil
    self.pending3 = nil
    self.page = p
    self:render()
    UIManager:setDirty(self, p == "home" and "full" or "ui", self.dimen)
    return true
end

function PackBoard:logPack(kind, is_correct)
    if self.plugin and self.plugin.recordPackActivity then
        self.plugin:recordPackActivity(kind or self.page, is_correct)
    end
end

function PackBoard:finish()
    self.progress[self.mode] = (self.progress[self.mode] or 0) + 1
    self:store()
    self:logPack("pack_mode_" .. tostring(self.mode or "play"), true)
    return self:go("end")
end

function PackBoard:pick(key, list)
    local d = self.draws[key] or {}
    self.draws[key] = d
    if not d.order or #d.order ~= #list or d.at > #list then
        d.order = {}
        for i = 1, #list do d.order[i] = i end
        shuffle(d.order)
        if #list > 1 and d.order[1] == d.last then
            d.order[1], d.order[2] = d.order[2], d.order[1]
        end
        d.at = 1
    end
    d.last = d.order[d.at]
    d.at = d.at + 1
    return list[d.last]
end

function PackBoard:nextGame(pool)
    self.pool = pool
    local page = self:pick(pool, self.pools[pool])
    self.filled = {}
    self.path3 = { 0 }
    self.chosen = self.sud[page] and self.sud[page][5][1]
    return self:go(page)
end

function PackBoard:refresh3(message)
    self.message = message
    self:render()
    UIManager:setDirty(self, "ui", self.dimen)
    if message == "win3" then
        self:logPack(self.pool or self.page, true)
        local token = {}
        self.pending3 = token
        UIManager:scheduleIn(1.1, function()
            if self.closed or self.pending3 ~= token or self.message ~= "win3" then return end
            self.pending3 = nil
            if self.quiz[self.page] then return self:ask() end
            return self:nextGame(self.pool)
        end)
    elseif message == "retry3" then
        self:logPack(self.pool or self.page, false)
        local token = {}
        self.pending3 = token
        UIManager:scheduleIn(0.75, function()
            if not self.closed and self.pending3 == token and self.message == "retry3" then
                self:refresh3()
            end
        end)
    end
    return true
end

function PackBoard:gameTap(x, y)
    if self.message == "win3" and y > 92 then return true end
    local s = self.sud[self.page]
    if s then
        local n, t, _, sol, holes = unpack(s)
        if hit(x, y, 72, 181, 456, 456) then
            local i = math.floor((y - 181) / t) * n + math.floor((x - 72) / t)
            for _, v in ipairs(holes) do
                if i == v and not self.filled[i] then
                    self.chosen = i
                    return self:refresh3()
                end
            end
            return true
        end
        if hit(x, y, 72, 663, 456, 115) and self.chosen then
            if math.floor((x - 72) / t) + 1 ~= sol[self.chosen + 1] then
                return self:refresh3("retry3")
            end
            self.filled[self.chosen] = true
            for _, v in ipairs(holes) do
                if not self.filled[v] then
                    self.chosen = v
                    return self:refresh3()
                end
            end
            self.chosen = nil
            return self:refresh3("win3")
        end
    end
    local m = self.mazes[self.page]
    if m then
        local n, t, edges = unpack(m)
        if hit(x, y, 48, 167, n * t, n * t) then
            local i = math.floor((y - 167) / t) * n + math.floor((x - 48) / t)
            local path = self.path3
            for _, v in ipairs(edges[path[#path] + 1]) do
                if v == i then
                    if path[#path - 1] == i then
                        table.remove(path)
                    else
                        table.insert(path, i)
                    end
                    return self:refresh3(i == n * n - 1 and "win3" or nil)
                end
            end
            return true
        end
    end
end

function PackBoard:memory(level)
    self.mode = 4
    self.level = level
    self.cols, self.rows = unpack(MEMORY_SIZES[level])
    local options = {}
    for i = 1, 28 do options[i] = i end
    shuffle(options)
    self.deck = {}
    for i = 1, self.cols * self.rows / 2 do
        self.deck[2 * i - 1] = options[i]
        self.deck[2 * i] = options[i]
    end
    shuffle(self.deck)
    self.found = {}
    self.first = nil
    self.second = nil
    self.pairs = 0
    return self:go("memory")
end

function PackBoard:flip(i)
    if self.second or self.found[i] or self.first == i then return true end
    local deck = self.deck
    local function active()
        return self.page == "memory" and self.deck == deck and not self.closed
    end
    if not self.first then
        self.first = i
    elseif deck[i] == deck[self.first] then
        self.found[i] = true
        self.found[self.first] = true
        self.first = nil
        self.pairs = self.pairs + 1
    else
        self.second = i
    end
    self:go("memory")
    if self.second then
        UIManager:scheduleIn(0.45, function()
            if active() then
                self.first = nil
                self.second = nil
                self:go("memory")
            end
        end)
    elseif self.pairs * 2 == #deck then
        UIManager:scheduleIn(0.8, function()
            if active() then self:finish() end
        end)
    end
    return true
end

function PackBoard:ask()
    local q = self.seqs[self.group]
    return self:go(self:pick(self.group, q))
end

function PackBoard:onPackTap(_, ev)
    if self.plugin and self.plugin:checkEyeCareLimit() then
        UIManager:close(self)
        return true
    end
    local x, y = ev.pos.x * 600 / self.w, ev.pos.y * 800 / self.h
    local p = self.page
    if self:gameTap(x, y) then return true end
    if p == "memory" then
        if hit(x, y, 0, 0, 145, 97) then return self:go("levels") end
        if hit(x, y, 455, 0, 145, 97) then return self:go("home") end
        if not self.second and self.pairs * 2 < #self.deck then
            for i = 1, #self.deck do
                if hit(x, y, self:cell(i)) then return self:flip(i) end
            end
        end
    elseif p == "end" then
        if y > 625 then return self:go("home") end
    elseif self.quiz[p] then
        local q = self.quiz[p]
        if hit(x, y, 0, 0, 160, 110) then return self:go(self.back) end
        for j = 1, 3 do
            if hit(x, y, 14 + 193 * (j - 1), 557, 185, 168) then
                if j == q[1] then
                    self.state[self.group] = (self.state[self.group] or 0) + 1
                    self.retry = false
                    self.done = self.done + 1
                    if self.done % 3 == 0 then
                        self.progress[self.mode] = (self.progress[self.mode] or 0) + 1
                    end
                    return self:refresh3("win3")
                end
                self.retry = true
                self:render()
                UIManager:setDirty(self, "ui", self.dimen)
            end
        end
    else
        for _, a in ipairs(self.pages[p] or {}) do
            if hit(x, y, a[1], a[2], a[3], a[4]) then
                local k = a[5]
                if k:sub(1, 1) == "@" then return self:nextGame(k:sub(2)) end
                if k == "skip" then return self:nextGame(self.pool) end
                if k == "yes" or k == "no" then
                    return self:refresh3(k == "yes" and "win3" or "retry3")
                end
                if k == "undo" then
                    if #self.path3 > 1 then table.remove(self.path3) end
                    return self:refresh3()
                end
                if k == "reset" then
                    self.path3 = { 0 }
                    return self:refresh3()
                end
                if self.bookpos[p] then
                    self.noteOrigin = p
                elseif a[1] == 187 and self.bookpos[k] and self.noteOrigin and self.bookpos[self.noteOrigin] == self.bookpos[k] then
                    k = self.noteOrigin
                end
                -- Clicking top-right "回主页" returns cleanly to InkSprout menu instead of exiting KOReader
                if k == "exit" then
                    UIManager:close(self)
                    return true
                end
                if k == "memory" then return self:go("levels") end
                local level = k:match("^level([1-4])$")
                if level then return self:memory(tonumber(level)) end
                if k == "finish5" then
                    self.mode = 5
                    return self:finish()
                end
                if k:sub(1, 6) == "resume" then
                    local bk = k:sub(7)
                    k = self.state[bk] or (bk .. "p0")
                end
                if self.seqs[k] then
                    self.group = k
                    self.back = p
                    self.done = 0
                    self.mode = k:sub(1, 2) == "cn" and 1 or (k:sub(1, 2) == "en" and 3 or 2)
                    return self:ask()
                end
                return self:go(self.catalog[k] or k)
            end
        end
    end
    return true
end

function M.hasPack(plugin_path)
    local f = io.open(plugin_path .. "/packs/sprout/data.lua", "r")
    if f then
        f:close()
        return true
    end
    return false
end

function M.open(plugin, start_page, on_exit)
    local board = PackBoard:new{
        plugin = plugin,
        pack_root = plugin.path .. "/packs/sprout",
        start_page = start_page or "home",
        on_exit = on_exit,
    }
    UIManager:show(board)
end

return M
