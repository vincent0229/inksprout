-- InkSprout KOReader Plugin (Storybook Fullscreen Edition)
-- Offline-first E-Ink early learning engine with fullscreen visual navigation,
-- non-blocking overlay feedback, Leitner 5-box SRS, family companion tracking,
-- offline mini-dashboard, eye-care timer, and USB sync.

local UIManager = require("ui/uimanager")
local Screen = require("device").screen
local Geom = require("ui/geometry")
local GestureRange = require("ui/gesturerange")
local ImageWidget = require("ui/widget/imagewidget")
local InputContainer = require("ui/widget/container/inputcontainer")
local WidgetContainer = require("ui/widget/container/widgetcontainer")
local InfoMessage = require("ui/widget/infomessage")
local lfs = require("libs/libkoreader-lfs")
local _ = require("gettext")

local Plugin = WidgetContainer:extend{
    name = "inksprout",
    is_doc_only = false,
}

local INTERVALS = { 1, 3, 7, 15, 30 }

local function ensureDir(path)
    if lfs.attributes(path, "mode") ~= "directory" then
        lfs.mkdir(path)
    end
end

local function readFile(path)
    local f = io.open(path, "r")
    if not f then return nil end
    local c = f:read("*a")
    f:close()
    return c
end

local function writeFile(path, content)
    local f = io.open(path, "w")
    if not f then return false end
    f:write(content)
    f:close()
    return true
end

local function appendLine(path, line)
    local f = io.open(path, "a")
    if not f then return false end
    f:write(line .. "\n")
    f:close()
    return true
end

local WEEKDAY_KEYS = { "sun", "mon", "tue", "wed", "thu", "fri", "sat" }

local function weekdayKey(dateStr)
    local y, m, d = dateStr:match("(%d+)-(%d+)-(%d+)")
    if not y then return WEEKDAY_KEYS[tonumber(os.date("%w")) + 1] or "mon" end
    local t = os.time({ year = tonumber(y), month = tonumber(m), day = tonumber(d), hour = 12 })
    local w = tonumber(os.date("%w", t)) or 1
    return WEEKDAY_KEYS[w + 1] or "mon"
end

local function addDays(dateStr, days)
    local y, m, d = dateStr:match("(%d+)-(%d+)-(%d+)")
    if not y then return os.date("%Y-%m-%d", os.time() + days * 86400) end
    local t = os.time({ year = tonumber(y), month = tonumber(m), day = tonumber(d), hour = 12 })
    return os.date("%Y-%m-%d", t + days * 86400)
end

local function hit(x, y, a, b, w, h)
    return x >= a and x < a + w and y >= b and y < b + h
end

local function shuffleCopy(list)
    local arr = {}
    for i = 1, #list do arr[i] = list[i] end
    for i = #arr, 2, -1 do
        local j = math.random(i)
        arr[i], arr[j] = arr[j], arr[i]
    end
    return arr
end

-- ===========================================================================
-- Fullscreen Layered Storybook Board (600x800 logical coordinate space)
-- ===========================================================================
local SproutBoard = InputContainer:extend{
    modal = true,
    covers_fullscreen = true,
    stop_events_propagation = true,
}

function SproutBoard:init()
    self.w, self.h = Screen:getWidth(), Screen:getHeight()
    self.dimen = Geom:new{ x = 0, y = 0, w = self.w, h = self.h }
    self.ges_events.SproutTap = { GestureRange:new{ ges = "tap", range = self.dimen } }
    self.layers = {}
    self.closed = false
    self.screen = "home"
    self.back_screen = "home"
    self.selected_theme = "__ALL__"
    self.queue = {}
    self.idx = 1
    self.phase = "quiz"
    self.banner = nil
    self.pending_token = nil
    self:render()
end

function SproutBoard:clearLayers()
    for _, layer in ipairs(self.layers) do
        if layer.img then layer.img:free() end
    end
    self.layers = {}
end

function SproutBoard:onCloseWidget()
    self.closed = true
    self.pending_token = nil
    self:clearLayers()
end

function SproutBoard:paintTo(bb, x, y)
    for _, layer in ipairs(self.layers) do
        layer.img:paintTo(bb, x + layer.x, y + layer.y)
    end
end

function SproutBoard:addLayer(name, x, y, w, h, art_dir)
    local base_dir = art_dir or (self.plugin.path .. "/art")
    local path = base_dir .. "/" .. name .. ".png"
    if not lfs.attributes(path, "mode") and art_dir then
        path = self.plugin.path .. "/art/" .. name .. ".png"
    end
    if not lfs.attributes(path, "mode") then return end
    local sx = math.floor(x * self.w / 600)
    local sy = math.floor(y * self.h / 800)
    local sw = math.floor(w * self.w / 600)
    local sh = math.floor(h * self.h / 800)
    table.insert(self.layers, {
        x = sx,
        y = sy,
        img = ImageWidget:new{
            file = path,
            width = sw,
            height = sh,
        },
    })
end

function SproutBoard:render()
    self:clearLayers()
    local s = self.screen
    if s == "home" then
        self:addLayer("ui_home", 0, 0, 600, 800)
        local comp = self.plugin:currentCompanion()
        if comp and comp.id then
            self:addLayer("ui_comp_" .. comp.id, 316, 644, 250, 68)
        end
    elseif s == "menu_cn" or s == "menu_en" or s == "menu_math" then
        self:addLayer("ui_" .. s, 0, 0, 600, 800)
    elseif s == "mode_cn" or s == "mode_en" then
        self:addLayer("ui_" .. s, 0, 0, 600, 800)
    elseif s == "end" then
        self:addLayer("ui_end", 0, 0, 600, 800)
    elseif s == "rest" then
        self:addLayer("ui_rest", 0, 0, 600, 800)
    elseif s == "browse" or s == "session" then
        local card = self.queue[self.idx]
        if card then
            local img_name
            if s == "browse" then
                img_name = (card.learn_img and card.learn_img ~= "") and card.learn_img or card.quiz_img
            else
                if self.phase == "learn" and card.learn_img and card.learn_img ~= "" then
                    img_name = card.learn_img
                else
                    img_name = card.quiz_img
                end
            end
            self:addLayer(img_name, 0, 0, 600, 800, card._art_dir)
        end
    end

    if self.banner == "win" then
        self:addLayer("ui_banner_win", 32, 486, 536, 82)
    elseif self.banner == "retry" then
        self:addLayer("ui_banner_retry", 32, 486, 536, 82)
    end
end

function SproutBoard:go(screen_name, full_refresh)
    self.banner = nil
    self.pending_token = nil
    self.screen = screen_name
    self:render()
    local refresh_mode = (full_refresh or screen_name == "home") and "full" or "ui"
    UIManager:setDirty(self, refresh_mode, self.dimen)
    return true
end

function SproutBoard:showBanner(kind)
    self.banner = kind
    self:render()
    UIManager:setDirty(self, "ui", self.dimen)
    local token = {}
    self.pending_token = token
    if kind == "win" then
        UIManager:scheduleIn(0.95, function()
            if self.closed or self.pending_token ~= token then return end
            self.pending_token = nil
            self.banner = nil
            self:advanceSession()
        end)
    elseif kind == "retry" then
        UIManager:scheduleIn(0.85, function()
            if self.closed or self.pending_token ~= token then return end
            self.pending_token = nil
            self.banner = nil
            self:render()
            UIManager:setDirty(self, "ui", self.dimen)
        end)
    end
    return true
end

function SproutBoard:startBrowse(subject, theme, back_screen)
    local list = self.plugin:cardsBySubjectTheme(subject, theme)
    if #list == 0 then
        UIManager:show(InfoMessage:new{ text = "该主题暂时还没有图卡哦。", timeout = 2 })
        return true
    end
    self.queue = list
    self.idx = 1
    self.back_screen = back_screen or ("menu_" .. subject)
    return self:go("browse")
end

function SproutBoard:startSessionQueue(q, back_screen, direct_quiz)
    if #q == 0 then
        UIManager:show(InfoMessage:new{
            text = "今天这个板块的记忆曲线任务都完成啦！\n可以去主题分类里自由翻看或挑题玩。",
            timeout = 2.5,
        })
        return true
    end
    if not self.plugin.session_start then
        self.plugin.session_start = os.time()
    end
    self.queue = q
    self.idx = 1
    self.direct_quiz = direct_quiz and true or false
    self.back_screen = back_screen or "home"
    local first = q[1]
    if not self.direct_quiz and first.learn_img and first.learn_img ~= "" and not self.plugin:isLearned(first.id) then
        self.phase = "learn"
    else
        self.phase = "quiz"
    end
    return self:go("session")
end

function SproutBoard:advanceSession()
    self.idx = self.idx + 1
    local nxt = self.queue[self.idx]
    if not nxt then
        return self:go("end", true)
    end
    if not self.direct_quiz and nxt.learn_img and nxt.learn_img ~= "" and not self.plugin:isLearned(nxt.id) then
        self.phase = "learn"
    else
        self.phase = "quiz"
    end
    return self:go("session")
end

function SproutBoard:handleMenuAction(action, arg)
    if action == "exit" then
        UIManager:close(self)
        return true
    elseif action == "go_home" then
        return self:go("home", true)
    elseif action == "toggle_companion" then
        local list = self.plugin.cfg.companions or {}
        if #list > 0 then
            self.plugin.companion_idx = (self.plugin.companion_idx % #list) + 1
        end
        self:render()
        UIManager:setDirty(self, "ui", self.dimen)
        return true
    elseif action == "show_stats" then
        self.plugin:showOfflineDashboard()
        return true
    elseif action == "start_daily" then
        return self:startSessionQueue(self.plugin:buildQueue("daily"), "home", false)
    elseif action == "menu_cn" or action == "menu_en" or action == "menu_math" then
        return self:go(action)
    elseif action == "srs_cn" then
        return self:startSessionQueue(self.plugin:buildQueue("cn"), "menu_cn", false)
    elseif action == "srs_en" then
        return self:startSessionQueue(self.plugin:buildQueue("en"), "menu_en", false)
    elseif action == "srs_math" then
        return self:startSessionQueue(self.plugin:buildQueue("math"), "menu_math", true)
    elseif action == "pick_theme_cn" then
        self.selected_theme = arg or "__ALL__"
        return self:go("mode_cn")
    elseif action == "pick_theme_en" then
        self.selected_theme = arg or "__ALL__"
        return self:go("mode_en")
    elseif action == "start_browse_cn" then
        return self:startBrowse("cn", self.selected_theme, "mode_cn")
    elseif action == "start_browse_en" then
        return self:startBrowse("en", self.selected_theme, "mode_en")
    elseif action == "start_quiz_cn" then
        local q = shuffleCopy(self.plugin:cardsBySubjectTheme("cn", self.selected_theme))
        return self:startSessionQueue(q, "mode_cn", true)
    elseif action == "start_quiz_en" then
        local q = shuffleCopy(self.plugin:cardsBySubjectTheme("en", self.selected_theme))
        return self:startSessionQueue(q, "mode_en", true)
    elseif action == "play_math_theme" then
        local q = shuffleCopy(self.plugin:cardsBySubjectTheme("math", arg or "__ALL__"))
        return self:startSessionQueue(q, "menu_math", true)
    elseif action == "start_safety" then
        return self:startSessionQueue(self.plugin:buildQueue("safety"), "home", true)
    elseif action == "start_science" then
        return self:startSessionQueue(self.plugin:buildQueue("science"), "home", false)
    end
    return true
end

function SproutBoard:onSproutTap(_, ev)
    local x = ev.pos.x * 600 / self.w
    local y = ev.pos.y * 800 / self.h
    local s = self.screen

    -- End / Rest screens
    if s == "end" or s == "rest" then
        if y >= 580 or hit(x, y, 0, 0, 150, 90) then
            return self:go("home", true)
        end
        return true
    end

    -- Menu screens driven by hotspots from deck_data.lua
    if s == "home" or s == "menu_cn" or s == "menu_en" or s == "menu_math" or s == "mode_cn" or s == "mode_en" then
        local spots = (self.plugin.menus and self.plugin.menus[s]) or {}
        for _, sp in ipairs(spots) do
            if hit(x, y, sp[1], sp[2], sp[3], sp[4]) then
                return self:handleMenuAction(sp[5], sp[6])
            end
        end
        return true
    end

    -- Eye-care check during active learning/browsing
    if self.plugin:checkEyeCareLimit() then
        return self:go("rest", true)
    end

    -- Top navigation for browse & session
    if hit(x, y, 0, 0, 145, 90) then
        return self:go(self.back_screen)
    end
    if hit(x, y, 455, 0, 145, 90) then
        return self:go("home", true)
    end

    local card = self.queue[self.idx]
    if not card then
        return self:go("home", true)
    end

    -- Free Browse Mode
    if s == "browse" then
        if y >= 660 then
            if x < 300 then
                self.idx = (self.idx > 1) and (self.idx - 1) or #self.queue
            else
                self.idx = (self.idx < #self.queue) and (self.idx + 1) or 1
            end
            return self:go("browse")
        end
        return true
    end

    -- Session Mode (SRS / Theme Quiz)
    if self.phase == "learn" then
        if y >= 660 then
            if x < 300 then
                if self.idx > 1 then
                    self.idx = self.idx - 1
                    return self:go("session")
                else
                    return self:go(self.back_screen)
                end
            else
                self.phase = "quiz"
                return self:go("session")
            end
        end
        return true
    end

    -- Quiz Phase: ignore taps while celebrating a correct answer
    if self.banner == "win" then
        return true
    end

    for j = 1, 3 do
        if hit(x, y, 18 + 190 * (j - 1), 588, 184, 166) then
            if j == card.answer then
                self.plugin:recordAttempt(card, true)
                return self:showBanner("win")
            else
                self.plugin:recordAttempt(card, false)
                return self:showBanner("retry")
            end
        end
    end
    return true
end

-- ===========================================================================
-- Plugin Lifecycle, SRS Engine & Offline Stats
-- ===========================================================================
function Plugin:init()
    math.randomseed(os.time())
    self.json = dofile(self.path .. "/json.lua")
    self.sync_dir = self.path .. "/sync"
    ensureDir(self.sync_dir)
    self.events_file = self.sync_dir .. "/events.jsonl"
    self.state_file = self.sync_dir .. "/srs_state.json"
    self.clock_file = self.sync_dir .. "/clock.json"

    local raw_deck = self:safeDofile(self.path .. "/deck_data.lua") or {}
    if type(raw_deck.cards) == "table" then
        self.deck = raw_deck.cards
        self.menus = raw_deck.menus or {}
    else
        self.deck = raw_deck
        self.menus = {}
    end

    self.cfg = self:safeDofile(self.path .. "/family_config.lua") or {
        app_title = "InkSprout 墨芽启蒙",
        child = { name = "小芽", role = "小小工程师" },
        session_limit_minutes = 15,
        daily_new_limit = { cn = 3, en = 3, math = 4, safety = 1, science = 1 },
        companions = { { id = "dad", label = "爸爸", role = "队长" } },
        messages = {
            welcome = "收到总部呼叫！今天的新任务送达啦",
            win = "太棒了！获得 1 颗能量星！",
            retry = "差一点点，再试一次哦！",
            rest = "能量耗尽啦，休息一下保护眼睛吧！",
        },
    }

    self.srs = self:loadSRS()
    self.loaded_packs = {}
    self:loadExternalPacks()
    self.companion_idx = 1
    self:applyTodayCompanion()
    self.session_start = nil
    self.today_done = 0

    self.ui.menu:registerToMainMenu(self)
end

function Plugin:todayPlan()
    local sched = self.cfg.weekly_schedule
    if type(sched) == "table" then
        local wk = weekdayKey(self:todayStr())
        if sched[wk] then return sched[wk], wk end
    end
    return {
        label = "每日综合任务",
        review_first = true,
        new_limit = self.cfg.daily_new_limit or { cn = 3, en = 3, math = 4, safety = 1, science = 1 },
        explore_hint = "自由探索",
    }, "daily"
end

function Plugin:applyTodayCompanion()
    local plan = self:todayPlan()
    if not plan or not plan.companion then return end
    for idx, c in ipairs(self.cfg.companions or {}) do
        if c.id == plan.companion then
            self.companion_idx = idx
            return
        end
    end
end

function Plugin:safeDofile(p)
    local ok, res = pcall(dofile, p)
    if ok then return res end
    return nil
end

function Plugin:loadExternalPacks()
    local packs_root = self.path .. "/packs"
    if lfs.attributes(packs_root, "mode") ~= "directory" then return end
    local names = {}
    for entry in lfs.dir(packs_root) do
        if entry ~= "." and entry ~= ".." and entry:sub(1, 1) ~= "." then
            table.insert(names, entry)
        end
    end
    table.sort(names)
    for _, entry in ipairs(names) do
        local pack_dir = packs_root .. "/" .. entry
        if lfs.attributes(pack_dir, "mode") == "directory" then
            local manifest = self:safeDofile(pack_dir .. "/pack.lua")
            if type(manifest) == "table" then
                local cards = (type(manifest.cards) == "table") and manifest.cards or manifest
                local added = 0
                for _, c in ipairs(cards) do
                    if type(c) == "table" and c.id and c.subject then
                        c._art_dir = pack_dir .. "/art"
                        table.insert(self.deck, c)
                        added = added + 1
                    end
                end
                if added > 0 then
                    table.insert(self.loaded_packs, {
                        id = manifest.id or entry,
                        title = manifest.title or entry,
                        count = added,
                    })
                end
            end
        end
    end
end

function Plugin:todayStr()
    local sys_today = os.date("%Y-%m-%d")
    local raw = readFile(self.clock_file)
    if raw then
        local c = self.json.decode(raw)
        if c and c.synced_date and sys_today < c.synced_date then
            return c.synced_date
        end
    end
    return sys_today
end

function Plugin:loadSRS()
    local raw = readFile(self.state_file)
    if raw then
        local decoded = self.json.decode(raw)
        if type(decoded) == "table" then return decoded end
    end
    return {}
end

function Plugin:saveSRS()
    writeFile(self.state_file, self.json.encode(self.srs))
end

function Plugin:isLearned(cid)
    local st = self.srs[cid]
    return st and (st.box or 0) >= 1
end

function Plugin:currentCompanion()
    local list = self.cfg.companions or {}
    return list[self.companion_idx] or { id = "dad", label = "爸爸" }
end

function Plugin:cardsBySubjectTheme(subject, theme)
    local res = {}
    for _, c in ipairs(self.deck) do
        if c.subject == subject and (not theme or theme == "__ALL__" or c.theme == theme) then
            table.insert(res, c)
        end
    end
    return res
end

function Plugin:recordAttempt(card, is_correct)
    local today = self:todayStr()
    local comp = self:currentCompanion()
    local ev = {
        ts = os.time(),
        date = today,
        card_id = card.id,
        subject = card.subject,
        result = is_correct and "correct" or "wrong",
        companion = comp.id,
    }
    appendLine(self.events_file, self.json.encode(ev))

    local st = self.srs[card.id] or { box = 0, seen = 0, correct = 0, wrong = 0, last_date = "", next_due = "" }
    st.seen = (st.seen or 0) + 1
    st.last_date = today
    if is_correct then
        st.correct = (st.correct or 0) + 1
        st.box = math.min((st.box or 0) + 1, 5)
        st.next_due = addDays(today, INTERVALS[st.box])
        self.today_done = self.today_done + 1
    else
        st.wrong = (st.wrong or 0) + 1
        st.box = 1
        st.next_due = addDays(today, 1)
    end
    self.srs[card.id] = st
    self:saveSRS()
end

function Plugin:checkEyeCareLimit()
    if not self.session_start then return false end
    local limit_sec = (self.cfg.session_limit_minutes or 15) * 60
    if os.time() - self.session_start >= limit_sec then
        self.session_start = nil
        return true
    end
    return false
end

function Plugin:computeOfflineStats()
    local today = self:todayStr()
    local total = #self.deck
    local learned, mastered, due = 0, 0, 0
    local subj = {
        cn = { l = 0, t = 0 },
        en = { l = 0, t = 0 },
        math = { l = 0, t = 0 },
        safety = { l = 0, t = 0 },
        science = { l = 0, t = 0 },
    }
    for _, c in ipairs(self.deck) do
        if subj[c.subject] then subj[c.subject].t = subj[c.subject].t + 1 end
        local st = self.srs[c.id]
        if st and (st.box or 0) >= 1 then
            learned = learned + 1
            if subj[c.subject] then subj[c.subject].l = subj[c.subject].l + 1 end
            if (st.box or 0) >= 4 then mastered = mastered + 1 end
            if st.next_due and st.next_due ~= "" and st.next_due <= today then
                due = due + 1
            end
        end
    end
    return { total = total, learned = learned, mastered = mastered, due = due, subj = subj }
end

function Plugin:buildQueue(mode)
    local today = self:todayStr()
    local due_list, new_list = {}, {}
    local plan = self:todayPlan()
    local lim = (mode == "daily" and plan and type(plan.new_limit) == "table")
        and plan.new_limit
        or (self.cfg.daily_new_limit or { cn = 3, en = 3, math = 4, safety = 1, science = 1 })
    local added = { cn = 0, en = 0, math = 0, safety = 0, science = 0 }

    for _, c in ipairs(self.deck) do
        if mode == "daily" or c.subject == mode then
            local st = self.srs[c.id]
            if st and (st.box or 0) >= 1 then
                if st.next_due and st.next_due ~= "" and st.next_due <= today then
                    table.insert(due_list, c)
                end
            else
                local max_n = (mode == "daily") and (lim[c.subject] or 0) or 6
                if (added[c.subject] or 0) < max_n then
                    table.insert(new_list, c)
                    added[c.subject] = (added[c.subject] or 0) + 1
                end
            end
        end
    end

    local q = {}
    for _, c in ipairs(due_list) do table.insert(q, c) end
    for _, c in ipairs(new_list) do table.insert(q, c) end
    return q
end

function Plugin:showOfflineDashboard()
    local st = self:computeOfflineStats()
    local child = self.cfg.child or { name = "小芽", role = "小小工程师" }
    local plan = self:todayPlan()
    local text = table.concat({
        "【" .. child.name .. " · 离线成长轻看板】",
        "日期：" .. self:todayStr() .. "（陪伴：" .. self:currentCompanion().label .. "）",
        "课表：" .. (plan.label or "每日综合任务"),
        "--------------------------",
        "总卡片进度：" .. st.learned .. " / " .. st.total .. " 张已探索",
        "长期掌握徽章：" .. st.mastered .. " 枚（Box 4–5）",
        "今日到期复习：" .. st.due .. " 张",
        "本次会话完成：" .. self.today_done .. " 题",
        "--------------------------",
        "语文启蒙：" .. st.subj.cn.l .. " / " .. st.subj.cn.t,
        "英语启蒙：" .. st.subj.en.l .. " / " .. st.subj.en.t,
        "数学乐园：" .. st.subj.math.l .. " / " .. st.subj.math.t,
        "安全警长：" .. st.subj.safety.l .. " / " .. st.subj.safety.t,
        "趣味科普：" .. st.subj.science.l .. " / " .. st.subj.science.t,
        "已加载扩展包：" .. tostring(#(self.loaded_packs or {})) .. " 个（packs/ 热插拔）",
        "--------------------------",
        "提示：连接 Mac 运行 sync_kindle.sh 可生成完整成长看板。",
    }, "\n")
    UIManager:show(InfoMessage:new{ text = text })
end

function Plugin:openBoard()
    if #self.deck == 0 then
        UIManager:show(InfoMessage:new{
            text = "尚未找到卡片数据，请在 Mac 上运行 ./scripts/sync_kindle.sh 生成并同步。",
            timeout = 3,
        })
        return
    end
    local board = SproutBoard:new{ plugin = self }
    UIManager:show(board)
end

function Plugin:addToMainMenu(items)
    items.inksprout = {
        text = self.cfg.app_title or _("InkSprout 墨芽启蒙"),
        sorting_hint = "tools",
        callback = function()
            self:openBoard()
        end,
    }
end

return Plugin
