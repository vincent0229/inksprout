-- InkSprout KOReader Plugin
-- Offline-first E-Ink early learning engine with Leitner 5-box SRS,
-- family companion tracking, offline mini-dashboard, eye-care timer, and USB sync.

local UIManager = require("ui/uimanager")
local Screen = require("device").screen
local Geom = require("ui/geometry")
local GestureRange = require("ui/gesturerange")
local ImageWidget = require("ui/widget/imagewidget")
local InputContainer = require("ui/widget/container/inputcontainer")
local WidgetContainer = require("ui/widget/container/widgetcontainer")
local ButtonDialog = require("ui/widget/buttondialog")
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

-- Fullscreen card view (600x800 logical coordinate system)
local CardBoard = InputContainer:extend{
    modal = true,
    covers_fullscreen = true,
    stop_events_propagation = true,
}

function CardBoard:init()
    self.w, self.h = Screen:getWidth(), Screen:getHeight()
    self.dimen = Geom:new{ x = 0, y = 0, w = self.w, h = self.h }
    self.ges_events.SproutTap = { GestureRange:new{ ges = "tap", range = self.dimen } }
    self.idx = 1
    self.phase = "learn" -- "learn" or "quiz"
    self.img = nil
    self:loadCurrent()
end

function CardBoard:clearImg()
    if self.img then
        self.img:free()
        self.img = nil
    end
end

function CardBoard:onCloseWidget()
    self:clearImg()
    if self.on_done then self.on_done() end
end

function CardBoard:paintTo(bb, x, y)
    if self.img then
        self.img:paintTo(bb, x, y)
    end
end

function CardBoard:loadCurrent()
    self:clearImg()
    local card = self.queue[self.idx]
    if not card then
        UIManager:close(self)
        UIManager:show(InfoMessage:new{
            text = self.plugin:msg("win") .. "\n本次任务全部完成啦！",
            timeout = 2.5,
        })
        return
    end
    if self.phase == "learn" and (not card.learn_img or card.learn_img == "") then
        self.phase = "quiz"
    end
    local img_name = (self.phase == "learn") and card.learn_img or card.quiz_img
    local img_path = self.plugin.path .. "/art/" .. img_name .. ".png"
    self.img = ImageWidget:new{
        file = img_path,
        width = self.w,
        height = self.h,
    }
    UIManager:setDirty(self, "ui", self.dimen)
end

function CardBoard:advanceCard()
    self.idx = self.idx + 1
    local nxt = self.queue[self.idx]
    if nxt and nxt.learn_img and nxt.learn_img ~= "" and not self.plugin:isLearned(nxt.id) then
        self.phase = "learn"
    else
        self.phase = "quiz"
    end
    self:loadCurrent()
end

function CardBoard:onSproutTap(_, ev)
    if self.plugin:checkEyeCareLimit() then
        UIManager:close(self)
        return true
    end

    local x = ev.pos.x * 600 / self.w
    local y = ev.pos.y * 800 / self.h

    -- Top-left back button
    if hit(x, y, 0, 0, 180, 90) then
        UIManager:close(self)
        return true
    end

    local card = self.queue[self.idx]
    if not card then
        UIManager:close(self)
        return true
    end

    if self.phase == "learn" then
        -- Bottom action button: "我记住啦 · 去挑战"
        if y >= 620 then
            self.phase = "quiz"
            self:loadCurrent()
        end
        return true
    end

    -- Quiz phase: 3 option buttons at x = 18 + 190*(j-1), y = 580, w = 178, h = 150
    for j = 1, 3 do
        if hit(x, y, 18 + 190 * (j - 1), 580, 178, 150) then
            if j == card.answer then
                self.plugin:recordAttempt(card, true)
                UIManager:show(InfoMessage:new{
                    text = self.plugin:msg("win"),
                    timeout = 1.0,
                })
                UIManager:scheduleIn(1.05, function()
                    if self.img then
                        self:advanceCard()
                    end
                end)
            else
                self.plugin:recordAttempt(card, false)
                UIManager:show(InfoMessage:new{
                    text = self.plugin:msg("retry"),
                    timeout = 1.2,
                })
            end
            return true
        end
    end
    return true
end

-- Plugin lifecycle & data management
function Plugin:init()
    self.json = dofile(self.path .. "/json.lua")
    self.pack_bridge = self:safeDofile(self.path .. "/pack_bridge.lua")
    self.has_explore_pack = self.pack_bridge and self.pack_bridge.hasPack(self.path) or false
    self.sync_dir = self.path .. "/sync"
    ensureDir(self.sync_dir)
    self.events_file = self.sync_dir .. "/events.jsonl"
    self.state_file = self.sync_dir .. "/srs_state.json"
    self.clock_file = self.sync_dir .. "/clock.json"

    self.deck = self:safeDofile(self.path .. "/deck_data.lua") or {}
    self.cfg = self:safeDofile(self.path .. "/family_config.lua") or {
        app_title = "InkSprout 墨芽启蒙",
        child = { name = "小芽", role = "小小工程师" },
        session_limit_minutes = 15,
        daily_new_limit = { cn = 3, en = 3, math = 4 },
        companions = { { id = "dad", label = "爸爸", role = "队长" } },
        messages = {
            welcome = "收到总部呼叫！今天的新任务送达啦",
            win = "太棒了！获得 1 颗能量星！",
            retry = "差一点点，再试一次哦！",
            rest = "能量耗尽啦，休息一下保护眼睛吧！",
        },
    }

    self.srs = self:loadSRS()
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

function Plugin:msg(key)
    return (self.cfg.messages and self.cfg.messages[key]) or ""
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

function Plugin:recordPackActivity(pack_item, is_correct)
    local today = self:todayStr()
    local comp = self:currentCompanion()
    local ev = {
        ts = os.time(),
        date = today,
        card_id = "pack_" .. tostring(pack_item),
        subject = "explore",
        result = is_correct and "correct" or "wrong",
        companion = comp.id,
    }
    appendLine(self.events_file, self.json.encode(ev))
    if is_correct then
        self.today_done = self.today_done + 1
    end
end

function Plugin:openExplorePack(start_page)
    if not self.has_explore_pack or not self.pack_bridge then
        UIManager:show(InfoMessage:new{ text = "尚未安装趣味探索扩展包。", timeout = 2 })
        return
    end
    if not self.session_start then
        self.session_start = os.time()
    end
    self.pack_bridge.open(self, start_page or "home", function()
        self:showHome()
    end)
end

function Plugin:checkEyeCareLimit()
    if not self.session_start then return false end
    local limit_sec = (self.cfg.session_limit_minutes or 15) * 60
    if os.time() - self.session_start >= limit_sec then
        UIManager:show(InfoMessage:new{
            text = self:msg("rest") .. "\n（已连续学习满 " .. tostring(self.cfg.session_limit_minutes or 15) .. " 分钟）",
            timeout = 4,
        })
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

function Plugin:startSession(mode)
    if #self.deck == 0 then
        UIManager:show(InfoMessage:new{ text = "尚未找到卡片数据，请在 Mac 上运行 ./scripts/sync_kindle.sh 生成并同步。", timeout = 3 })
        return
    end
    local q = self:buildQueue(mode)
    if #q == 0 then
        UIManager:show(InfoMessage:new{ text = "今天这个板块的卡片都完成啦！可以去玩其他板块或连 Mac 更新新内容。", timeout = 2.5 })
        return
    end
    if not self.session_start then
        self.session_start = os.time()
    end
    local first = q[1]
    local start_phase = (first.learn_img and first.learn_img ~= "" and not self:isLearned(first.id)) and "learn" or "quiz"
    local board = CardBoard:new{
        plugin = self,
        queue = q,
        phase = start_phase,
        on_done = function()
            self:showHome()
        end,
    }
    UIManager:show(board)
end

function Plugin:showOfflineDashboard()
    local st = self:computeOfflineStats()
    local child = self.cfg.child or { name = "小芽", role = "小小工程师" }
    local text = table.concat({
        "【" .. child.name .. " · 离线成长轻看板】",
        "日期：" .. self:todayStr() .. "（当前陪伴：" .. self:currentCompanion().label .. "）",
        "--------------------------",
        "总卡片进度：" .. st.learned .. " / " .. st.total .. " 张已探索",
        "长期掌握徽章：" .. st.mastered .. " 枚（Box 4–5）",
        "今日到期复习：" .. st.due .. " 张",
        "本次会话完成：" .. self.today_done .. " 题",
        "--------------------------",
        "语文识字：" .. st.subj.cn.l .. " / " .. st.subj.cn.t,
        "英语包裹：" .. st.subj.en.l .. " / " .. st.subj.en.t,
        "数学工程：" .. st.subj.math.l .. " / " .. st.subj.math.t,
        "安全警长：" .. st.subj.safety.l .. " / " .. st.subj.safety.t,
        "趣味科普：" .. st.subj.science.l .. " / " .. st.subj.science.t,
        "--------------------------",
        "提示：连接 Mac 运行 sync_kindle.sh 可生成完整记忆曲线与家庭陪伴看板。",
    }, "\n")
    UIManager:show(InfoMessage:new{ text = text })
end

function Plugin:showHome()
    local st = self:computeOfflineStats()
    local comp = self:currentCompanion()
    local plan = self:todayPlan()
    local title = (self.cfg.app_title or "InkSprout 墨芽启蒙")
        .. "\n" .. (plan.label or "每日任务") .. " ｜ 推荐：" .. (plan.explore_hint or "自由探索")
        .. "\n待复习 " .. st.due .. " 张 ｜ 徽章 " .. st.mastered .. " 枚 ｜ 陪伴：" .. comp.label

    local dialog
    local buttons = {
        {
            {
                text = "★ 开始今日课表任务（记忆曲线）",
                callback = function()
                    UIManager:close(dialog)
                    self:startSession("daily")
                end,
            },
        },
        {
            {
                text = "★ 语文识字",
                callback = function()
                    UIManager:close(dialog)
                    self:startSession("cn")
                end,
            },
            {
                text = "★ 英语包裹",
                callback = function()
                    UIManager:close(dialog)
                    self:startSession("en")
                end,
            },
            {
                text = "★ 数学工程",
                callback = function()
                    UIManager:close(dialog)
                    self:startSession("math")
                end,
            },
        },
        {
            {
                text = "◆ 安全小课堂",
                callback = function()
                    UIManager:close(dialog)
                    self:startSession("safety")
                end,
            },
            {
                text = "◆ 趣味科普卡",
                callback = function()
                    UIManager:close(dialog)
                    self:startSession("science")
                end,
            },
        },
    }

    if self.has_explore_pack then
        table.insert(buttons, {
            {
                text = "◎ 国学读本",
                callback = function()
                    UIManager:close(dialog)
                    self:openExplorePack("library")
                end,
            },
            {
                text = "◎ 迷宫探险",
                callback = function()
                    UIManager:close(dialog)
                    self:openExplorePack("maze")
                end,
            },
            {
                text = "◎ 数独启蒙",
                callback = function()
                    UIManager:close(dialog)
                    self:openExplorePack("sudoku")
                end,
            },
        })
        table.insert(buttons, {
            {
                text = "◎ 记忆翻牌",
                callback = function()
                    UIManager:close(dialog)
                    self:openExplorePack("levels")
                end,
            },
            {
                text = "◎ 逻辑与观察",
                callback = function()
                    UIManager:close(dialog)
                    self:openExplorePack("logic")
                end,
            },
            {
                text = "★ 全部趣味乐园",
                callback = function()
                    UIManager:close(dialog)
                    self:openExplorePack("home")
                end,
            },
        })
    end

    table.insert(buttons, {
        {
            text = "● 切换陪伴角色（" .. comp.label .. "）",
            callback = function()
                local list = self.cfg.companions or {}
                if #list > 0 then
                    self.companion_idx = (self.companion_idx % #list) + 1
                end
                UIManager:close(dialog)
                self:showHome()
            end,
        },
    })
    table.insert(buttons, {
        {
            text = "■ 离线成长轻看板",
            callback = function()
                self:showOfflineDashboard()
            end,
        },
        {
            text = "退出",
            callback = function()
                UIManager:close(dialog)
            end,
        },
    })

    dialog = ButtonDialog:new{
        title = title,
        buttons = buttons,
    }
    UIManager:show(dialog)
end

function Plugin:addToMainMenu(items)
    items.inksprout = {
        text = self.cfg.app_title or _("InkSprout 墨芽启蒙"),
        sorting_hint = "tools",
        callback = function()
            self:showHome()
        end,
    }
end

return Plugin
