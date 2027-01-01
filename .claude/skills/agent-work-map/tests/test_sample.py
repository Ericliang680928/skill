#!/usr/bin/env python3
"""Build invented Claude Code and Codex records plus git repositories, run the skill on them, compare with what was put in.

  test_sample.py WORKDIR [--draw] [--lang en] [--busy]

--busy makes a fuller year: more projects, about four times the commits, merged pull requests. The pictures in the README come from it.

Nothing here comes from a real person or project. WORKDIR must be new or empty; the user's own records are not touched.
"""
import collections as C, datetime as dt, json, os, random, re, subprocess, sys, uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "scripts"
W = Path(sys.argv[1]).resolve()
if W.exists() and any(W.iterdir()):
    sys.exit(f"{W} is not empty")
random.seed(11)
rid = lambda: str(uuid.UUID(int=random.getrandbits(128), version=4))
Y = dt.date.today().year if dt.date.today().timetuple().tm_yday > 60 else dt.date.today().year - 1
START, END = dt.datetime(Y, 1, 5, 9).astimezone(), min(dt.datetime.now().astimezone() - dt.timedelta(hours=2), dt.datetime(Y, 12, 28, 18).astimezone())
ME = ("Sam Sample", "sam@example.com")
# name, label, group, Claude commits, Codex commits, features
PROJ = [("recipe-box", "食譜盒子", "app", 190, 20, ["搜尋", "買菜清單", "匯入食譜", "分享連結", "離線模式", "營養標示", "週計畫", "計時器", "照片上傳", "深色模式", "多人共用", "語音朗讀"]),
        ("trail-notes", "步道筆記", "app", 120, 60, ["地圖", "GPX 匯入", "天氣", "離線地圖", "收藏", "海拔圖", "分享卡", "照片牆"]),
        ("plant-diary", "植物日記", "app", 70, 10, ["澆水提醒", "辨識", "成長曲線", "照片比對", "匯出"]),
        ("shop-api", "小店 API", "backend", 30, 170, ["訂單", "庫存", "退款", "折扣碼", "報表", "權限", "Webhook", "發票", "搜尋索引", "快取"]),
        ("shop-admin", "小店後台", "backend", 20, 95, ["商品管理", "訂單列表", "出貨單", "角色權限", "儀表板", "批次匯入"]),
        ("queue-worker", "佇列工人", "backend", 0, 48, ["重試", "排程", "監控", "死信處理"]),
        ("ledger-cli", "記帳指令", "tool", 25, 44, ["匯入", "分類規則", "月報", "匯率"]),
        ("photo-sorter", "照片整理", "tool", 52, 0, ["去重複", "依日期搬移", "地點標記"]),
        ("note-search", "筆記搜尋", "tool", 34, 12, ["索引", "模糊比對", "快捷鍵"]),
        ("dotfiles", "終端機設定", "tool", 16, 6, ["快捷指令", "編輯器"]),
        ("weather-card", "天氣卡片", "tool", 11, 0, ["每日卡片"]),
        ("blog", "部落格", "site", 60, 14, ["改版", "RSS", "標籤頁", "留言", "圖片壓縮"]),
        ("portfolio", "作品集", "site", 28, 5, ["首頁動畫", "專案頁", "聯絡表單"]),
        ("wedding-page", "婚禮頁面", "site", 18, 0, ["邀請函", "交通資訊"]),
        ("chess-coach", "西洋棋教練", "learn", 40, 22, ["開局練習", "錯題本", "引擎分析"]),
        ("rust-exercises", "Rust 練習", "learn", 3, 30, ["所有權", "非同步", "小型直譯器"]),
        ("sound-toy", "聲音玩具", "learn", 21, 4, ["合成器", "節奏機"]),
        ("tiny-ray", "小光線追蹤", "learn", 0, 17, ["材質", "多執行緒"]),
        ("standup-bot", "站會機器人", "tool", 9, 8, ["每日提醒", "摘要"]),
        ("price-watch", "價格追蹤", "tool", 7, 13, ["抓價", "通知"])]
BUSY = "--busy" in sys.argv
MORE = """
bird-calls 鳥鳴辨識 app 420 90 錄音,辨識,地圖,物種圖鑑,每週統計,離線包,分享卡,聲譜圖,筆記,成就,深色主題,桌面小工具,通知,資料匯出
habit-garden 習慣花園 app 260 40 每日打卡,植物成長,提醒,統計,好友,主題,備份,教學
bus-now 公車到了 app 150 210 到站時間,收藏站牌,路線圖,推播,離線時刻表,無障礙,語音播報
pet-clinic 寵物診所預約 web 310 130 預約,病歷,提醒簡訊,醫師班表,線上付款,報表,多分店,候診看板,角色權限
tea-shop 茶行官網 web 120 30 首頁,商品頁,購物車,結帳,會員,文章,搜尋
camp-booking 露營訂位 web 90 180 日曆,訂位,取消規則,付款,營地地圖,評價,後台
school-lunch 午餐菜單 web 60 15 每週菜單,過敏標示,投票
film-club 電影社 web 75 0 片單,投票,場次,短評
map-tiles 地圖圖磚 backend 10 160 切圖,快取,樣式,更新排程
mail-relay 郵件轉送 backend 15 110 佇列,範本,退信,追蹤,限流
auth-kit 登入套件 backend 70 95 密碼登入,社群登入,兩步驗證,裝置管理,稽核紀錄
search-core 搜尋核心 backend 40 140 斷詞,排序,同義詞,索引更新,熱門字
render-farm 算圖農場 backend 0 85 派工,重試,進度,費用估算
meeting-notes 會議筆記 tool 180 25 逐字稿,摘要,待辦,搜尋,匯出,講者分段
clip-cutter 剪片小刀 tool 230 35 找空白,上字幕,配樂,封面,轉直式,批次,音量
invoice-bot 發票機器人 tool 55 45 辨識,對帳,分類,月報
backup-buddy 備份夥伴 tool 35 60 排程,加密,還原
css-lab 樣式實驗室 tool 48 0 色票,間距,動畫
regex-gym 正規練習場 learn 30 18 關卡,提示,排行榜
sql-quest SQL 冒險 learn 85 20 關卡,資料庫,提示,存檔,新手村
piano-steps 鋼琴入門 learn 140 0 識譜,節奏,練習曲,錄音回放,進度
math-cards 數學卡片 learn 65 12 出題,間隔複習,家長報告
robot-maze 迷宮機器人 game 160 75 關卡編輯器,尋路,音效,手把,排行榜,存檔,教學關
star-farm 星星農場 game 240 0 種植,天氣,市場,任務,對話,季節,存檔,釣魚
word-snake 文字蛇 game 45 22 規則,字庫,音效
card-duel 卡牌對決 game 95 110 牌組,對戰,電腦對手,配對,平衡調整
tide-watch 潮汐觀測 data 50 70 抓資料,圖表,預測,警示
city-trees 城市行道樹 data 88 10 清理資料,地圖,樹種統計,開放資料頁
energy-diary 用電日記 data 72 40 抓電表,圖表,異常提醒,月報
coffee-prices 咖啡豆價格 data 20 33 抓價,圖表
newsletter 電子報 content 130 0 選題,排版,寄送,封存頁,訂閱頁
podcast-kit 節目工具箱 content 105 28 剪輯,節目筆記,逐字稿,片頭,上架
talk-slides 演講投影片 content 78 0 開場,示範,圖表,講稿
handbook 團隊手冊 content 66 24 新人指南,發布流程,事故處理,會議規則
photo-essay 攝影散文 content 24 0 選圖,排版
home-hub 家中樞 tool 98 52 燈光,溫度,門鎖,場景,語音
qr-menu 掃碼點餐 web 42 65 菜單,點餐,廚房畫面,結帳
lost-pets 協尋毛孩 web 58 8 刊登,地圖,通知,審核
paper-reader 論文閱讀器 tool 84 30 標註,摘要,引用,書庫
tiny-lang 小語言 learn 36 92 語法分析,型別檢查,編譯,標準函式庫,錯誤訊息
"""
if BUSY:
    PROJ = [(n, l, g, nc * 5 // 2, nx * 5 // 2, fs) for n, l, g, nc, nx, fs in PROJ]
    for x in MORE.strip().splitlines():
        n, rest = x.split(" ", 1)
        l, g, nc, nx, fs = rest.rsplit(" ", 4)
        PROJ.append((n, l, g, int(nc) * 5 // 2, int(nx) * 5 // 2, fs.split(",")))
NO_TITLE = {"dotfiles", "weather-card"}            # nothing in these says what they are called
# unfinished topics: state, how far, what stops it, next step, steps left
AGAIN = {
    ("bird-calls", "辨識"): ("wip", "常見的 60 種鳥認得出來", None, "補上清晨的錄音再訓練一次", 3), ("bird-calls", "通知"): ("blocked", "聽到少見的鳥會寫進紀錄", "要先申請推播憑證", "申請憑證", 2),
    "離線模式": ("unmerged", "離線可以看食譜，回到線上後的同步還在分支上", None, "跑一次兩台手機的同步測試再合併", 1), "多人共用": ("blocked", "邀請連結做好了，還不能一起改同一份", "要先決定誰可以刪除別人的食譜", "決定權限規則", 2),
    "海拔圖": ("unmerged", "圖表畫得出來，長路線會卡頓", None, "把取樣點減到 500 個以內", 2), "辨識": ("wip", "常見的 40 種植物認得出來", None, "補上多肉植物的照片再訓練一次", 3), "Webhook": ("wip", "付款成功會通知，退款還不會", None, "加上退款事件", 1),
    "快取": ("retired", "寫了一半就停了", None, None, None, "資料庫自己的索引"), "批次匯入": ("blocked", "一次可以匯入一千筆", "等供應商給正式的檔案格式", "拿到格式後改欄位對照", 1), "死信處理": ("wip", "失敗的工作會留下來，還沒有重送的按鈕", None, "加上重送按鈕", 1),
    "匯率": ("retired", "每天抓一次匯率", None, None, None, "記帳時手動填匯率"), "留言": ("retired", "留言板上線過兩個月", None, None, None, "文章下方的來信連結"), "聯絡表單": ("wip", "表單送得出去，沒有擋垃圾信", None, "加上簡單的驗證", 1),
    "引擎分析": ("wip", "每一步的評分算得出來", None, "把評分畫成曲線", 2), "小型直譯器": ("unknown", "只看到兩個分支，沒有說明哪一個要留", None, None, None), "節奏機": ("retired", "十六格的節奏可以播", None, None, None, "合成器裡的循環功能"), "通知": ("blocked", "降價時會寫進紀錄", "要先申請推播憑證", "申請憑證", 2),
    "快捷鍵": ("ongoing", "每加一個功能就補一個快捷鍵", None, "補上切換分頁的快捷鍵", None), "桌面小工具": ("unmerged", "小工具會顯示今天聽到的鳥", None, "修好深色模式的文字顏色後合併", 1), "好友": ("retired", "可以互相看進度", None, None, None, "分享一張本週的圖"), "語音播報": ("wip", "國語的站名念得出來", None, "補上台語的站名", 2),
    "多分店": ("wip", "資料表已經分店，畫面還沒有切換", None, "在上方加分店選單", 3), "候診看板": ("blocked", "看板畫面完成", "診所的螢幕還沒到貨", "螢幕到貨後實際掛上去看", 1), "評價": ("unknown", "資料表開好了，沒有畫面", None, None, None), "費用估算": ("wip", "估得出單張圖的費用", None, "加上整批的估算", 2),
    "裝置管理": ("wip", "看得到登入過的裝置", None, "加上登出其他裝置", 1), "同義詞": ("ongoing", "目前收了 300 組詞", None, "把上個月的零結果搜尋整理成新詞", None), "講者分段": ("wip", "兩個人說話分得開，三個人會混在一起", None, "換一個分段模型再比一次", 3), "轉直式": ("retired", "自動裁切可以用", None, None, None, "錄影時直接拍直式"),
    "排行榜": ("wip", "分數存得起來，還沒有防作弊", None, "加上伺服器端的檢查", 2), "家長報告": ("unmerged", "每週報告的信寄得出去", None, "請一位家長看過再合併", 1), "配對": ("blocked", "同時間上線的人可以配對", "人數太少，測不出等待時間", "找二十個人一起測", 2), "釣魚": ("wip", "拋竿和收線做好了", None, "放進六種魚", 2),
    "預測": ("wip", "誤差大約十五分鐘", None, "加入氣壓資料再比一次", 3), "異常提醒": ("wip", "用電量加倍時會標紅", None, "改成寄信提醒", 1), "場景": ("wip", "離家場景可以用", None, "加上回家場景", 1), "引用": ("wip", "可以匯出一種引用格式", None, "再加兩種格式", 1), "型別檢查": ("wip", "函式的參數會檢查", None, "處理泛型", 3)}
OPEN = {"離線模式", "多人共用", "海拔圖", "辨識", "Webhook", "快取", "批次匯入", "死信處理", "匯率", "留言", "聯絡表單", "引擎分析", "小型直譯器", "節奏機", "通知", "快捷鍵", "桌面小工具", "好友", "語音播報", "多分店", "候診看板", "評價", "費用估算", "裝置管理", "同義詞", "講者分段", "轉直式", "排行榜", "家長報告", "配對", "釣魚", "預測", "異常提醒", "場景", "引用", "型別檢查"}
MODELS = dict(claude=[("claude-opus-4-5-20251101", "Claude Opus 4.5"), ("claude-sonnet-4-6", "Claude Sonnet 4.6"), ("claude-opus-4-6", "Claude Opus 4.6")], codex=[("gpt-5.2-codex", ""), ("gpt-5.4", "")])
if BUSY:
    MODELS["claude"][1:1] = [("claude-haiku-4-5-20251001", "Claude Haiku 4.5"), ("claude-sonnet-4-5-20250929", "Claude Sonnet 4.5")]
    MODELS["codex"][1:1] = [("gpt-5.3-codex", "")]
want = {a: C.Counter() for a in MODELS}
env = dict(os.environ, HOME=str(W / "home"), USERPROFILE=str(W / "home"), GIT_CONFIG_NOSYSTEM="1", CLAUDE_CONFIG_DIR=str(W / "home/.claude"), CODEX_HOME=str(W / "home/.codex"))
for k in ("CLAUDECODE", "CODEX_THREAD_ID", "CODEX_SESSION_ID"):
    env.pop(k, None)
(W / "home").mkdir(parents=True)
if BUSY:                                           # this user keeps every session record
    (W / "home/.claude").mkdir()
    (W / "home/.claude/settings.json").write_text('{"cleanupPeriodDays": 3650}')
(W / "home/.gitconfig").write_text(f"[user]\n\tname = {ME[0]}\n\temail = {ME[1]}\n[init]\n\tdefaultBranch = main\n[safe]\n\tdirectory = *\n")
iso = lambda t: t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.") + f"{t.microsecond // 1000:03d}Z"
write = lambda p, rows: (p.parent.mkdir(parents=True, exist_ok=True), p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8"))

# ---- repositories ----
plan = {}
for name, label, group, nc, nx, feats in PROJ:
    d = W / "code" / name
    d.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "."], cwd=d, env=env, check=True)
    subprocess.run(["git", "remote", "add", "origin", f"https://github.com/sam-sample/{name}.git"], cwd=d, env=env, check=True)
    who = ["claude"] * nc + ["codex"] * nx + [None] * 6
    random.shuffle(who)
    span, a0, a1 = (END - START).total_seconds(), random.random() * .5, 1
    if BUSY:                                           # some projects start late, some stop early
        a0 = random.random() * .75
        a1 = 1 if random.random() < .5 else min(1, a0 + .15 + random.random() * .6)
    ts = sorted(START + dt.timedelta(seconds=int(span * (a0 + (a1 - a0) * random.random()))) for _ in who)
    for i in range(1, len(ts)):                       # two commits of one repository are never in the same few seconds
        ts[i] = max(ts[i], ts[i - 1] + dt.timedelta(seconds=10))
    out, cs, readme = [], [], f"# {label}\n\nInvented for a test.\n".encode()
    for i, (w, t) in enumerate(zip(who, ts)):
        ft = feats[min(len(feats) - 1, int(random.random() ** 1.4 * len(feats)))] if i >= len(feats) * 2 else feats[i % len(feats)]
        if BUSY:                                       # one feature after the other, with some work on older ones
            j = int(i / len(who) * len(feats))
            ft = feats[j if i < len(feats) * 2 or random.random() < .8 else random.randint(0, j)]
        mi = min(len(MODELS[w]) - 1, int((t - START).total_seconds() / span * len(MODELS[w]))) if w else 0
        if BUSY and w and random.random() < .25:
            mi = random.randrange(len(MODELS[w]))
        subj = f"{ft}: {random.choice(['新增', '調整', '修正', '測試', '整理'])} {i + 1}" + (f" (#{i + 1})" if BUSY and w and i % 9 == 0 else "")
        how = "sign" if w == "claude" else random.choice(["session", "session", "quiet", "sign"]) if w else "none"
        body = f"\n\nCo-Authored-By: {MODELS['claude'][mi][1]} <noreply@anthropic.com>" if w == "claude" else "\n\nCo-authored-by: Codex <noreply@openai.com>" if how == "sign" else ""
        if name == "blog" and i == 5:
            body = "\n\nSee sam-sample/portfolio" + body
        msg = (subj + body + "\n").encode()
        stamp = f"{ME[0]} <{ME[1]}> {int(t.timestamp())} +0000"
        blob = f"{name} {i}\n".encode()
        out.append(b"commit refs/heads/main\nmark :%d\nauthor %s\ncommitter %s\ndata %d\n%s" % (i + 1, stamp.encode(), stamp.encode(), len(msg), msg)
                   + (b"from :%d\n" % i if i else b"") + b"M 100644 inline src/%d.txt\ndata %d\n%s\n" % (i % 40, len(blob), blob)
                   + (b"M 100644 inline README.md\ndata %d\n%s\n" % (len(readme), readme) if i == 0 and name not in NO_TITLE else b""))
        cs.append(dict(who=w, t=t.replace(microsecond=0), subject=subj, how=how, model=MODELS[w][min(mi, len(MODELS[w]) - 1)][0] if w else None, feat=ft, dir=str(d), p=name))
        if w:
            want[w]["commits"] += 1
            want[w]["prs"] += subj.endswith(")")
    subprocess.run(["git", "fast-import", "--quiet"], cwd=d, env=env, input=b"".join(out), check=True)
    for c, sha in zip(cs, subprocess.run(["git", "log", "--reverse", "--format=%H", "main"], cwd=d, env=env, capture_output=True, text=True, check=True).stdout.split()):
        c["sha"] = sha
    plan[name] = cs

if BUSY:                                           # a folder plays GitHub, with a few pull requests that were never merged
    with (W / "home/.gitconfig").open("a") as fh:
        fh.write(f'[url "file://{(W / "remote").as_posix()}/"]\n\tinsteadOf = https://github.com/sam-sample/\n')
    for name, cs in plan.items():
        r, pulls = W / "remote" / f"{name}.git", [c for c in cs if c["subject"].endswith(")")]
        subprocess.run(["git", "clone", "-q", "--bare", str(W / "code" / name), str(r)], env=env, check=True)
        refs = [f"create refs/pull/{re.search(r'#([0-9]+)', c['subject']).group(1)}/head {c['sha']}\n" for c in pulls]
        subprocess.run(["git", "update-ref", "--stdin"], cwd=r, env=env, input="".join(refs), text=True, check=True)
        for w in MODELS:
            want[w]["prs_opened"] += sum(c["who"] == w for c in pulls)
        tries = b""
        for j, c in enumerate(pulls[::14]):
            sign = {"claude": "Claude Opus 4.6 <noreply@anthropic.com>", "codex": "Codex <noreply@openai.com>"}[c["who"]]
            msg = f"try: {j}\n\nCo-Authored-By: {sign}\n".encode()
            who = f"{ME[0]} <{ME[1]}> {int(c['t'].timestamp()) + 60} +0000".encode()
            tries += b"commit refs/pull/%d/head\nauthor %s\ncommitter %s\ndata %d\n%sfrom %s\nM 100644 inline try.txt\ndata 4\ntry\n\n" % (90000 + j, who, who, len(msg), msg, c["sha"].encode())
            want[c["who"]]["prs_opened"] += 1
        note = f"{ME[0]} <{ME[1]}> {int(END.timestamp()) - 600} +0000".encode()   # a branch of the user's own, with a to-do list
        tries += b"commit refs/heads/next\nauthor %s\ncommitter %s\ndata 5\nnotes\nfrom %s\nM 100644 inline docs/TODO.md\ndata 6\n# todo\n\n" % (note, note, cs[-1]["sha"].encode())
        subprocess.run(["git", "fast-import", "--quiet"], cwd=r, env=env, input=tries, check=True)

# ---- session records ----
keep_from = dt.datetime.now().astimezone() - dt.timedelta(days=3650 if BUSY else 30)
typed = {"claude": [], "codex": []}
helper = 0
for agent in MODELS:
    all_ = sorted((c for cs in plan.values() for c in cs if c["who"] == agent), key=lambda c: c["t"])
    per = C.defaultdict(list)
    for c in all_:
        per[c["p"]].append(c)
    batches = []
    for p, cs in per.items():
        while cs:
            n = random.randint(2, 11) if BUSY else random.randint(1, 5)
            batches.append(cs[:n])
            cs = cs[n:]
    for _ in range(45 if BUSY else 14):                               # one session that worked in two projects
        a, b = random.sample([b for b in batches if len({c["p"] for c in b}) == 1], 2)
        batches.remove(a); batches.remove(b)
        batches.append(sorted(a + b, key=lambda c: c["t"]))
    batches += [[] for _ in range(40)]                # questions that made no commit, outside any project
    for b in batches:
        sid, t0 = rid(), b[0]["t"] - dt.timedelta(minutes=9) if b else START + (END - START) * random.random()
        cwd, model = b[0]["dir"] if b else str(W / "home"), b[0]["model"] if b else MODELS[agent][-1][0]
        want[agent]["sessions"] += 1
        ask = f"請幫我做{b[0]['feat']}" if b else "這個錯誤訊息是什麼意思？"
        subs = random.choice([0, 0, 0, 1, 2, 5]) if b else 0
        if agent == "claude":
            kept = t0 >= keep_from
            typed[agent].append(dict(display=ask, pastedContents={}, timestamp=int(t0.timestamp() * 1000), project=cwd, sessionId=sid))
            if not kept:
                if len({c["p"] for c in b}) > 1:
                    want[agent]["lost_links"] += 1
                continue
            base = dict(isSidechain=False, userType="external", entrypoint="cli", cwd=cwd, sessionId=sid, version="2.1.0", gitBranch="main")
            mk = lambda ty, msg, t, **k: dict(base, parentUuid=None, type=ty, message=msg, uuid=rid(), timestamp=iso(t), **k)
            use = lambda i, n, inp, m, t, **k: mk("assistant", dict(id="msg_" + rid(), type="message", role="assistant", model=m, content=[dict(type="tool_use", id=i, name=n, input=inp)]), t, **k)
            res = lambda i, s, t, **k: mk("user", dict(role="user", content=[dict(tool_use_id=i, type="tool_result", content=s, is_error=False)]), t, **k)
            R = [mk("user", dict(role="user", content=ask), t0)]
            folder = W / "home/.claude/projects" / cwd.replace("/", "-").replace("\\", "-")
            for j in range(subs):
                i, ag = "toolu_" + rid(), "a" + rid()[:12]
                R += [use(i, "Agent", dict(description="look", prompt="look", subagent_type="general-purpose"), model, t0 + dt.timedelta(seconds=30 + j)), res(i, "agentId: " + ag, t0 + dt.timedelta(seconds=40 + j))]
                sf = folder / sid / "subagents" / f"agent-{ag}.jsonl"
                write(sf, [dict(mk("user", dict(role="user", content="look"), t0 + dt.timedelta(seconds=31 + j)), isSidechain=True, agentId=ag), dict(mk("assistant", dict(id="msg_" + rid(), role="assistant", model=model, content=[dict(type="text", text="ok")]), t0 + dt.timedelta(seconds=39 + j)), isSidechain=True, agentId=ag)])
                if j % 2 == 0:
                    sf.with_suffix(".meta.json").write_text(json.dumps(dict(agentType="general-purpose", toolUseId=i)))
                want[agent]["subagents"] += 1
            if subs and helper < 3:                   # a built-in helper is not a dispatch
                helper += 1
                write(folder / sid / "subagents" / f"agent-acompact-{rid()[:8]}.jsonl", [dict(mk("user", dict(role="user", content="summarise"), t0), isSidechain=True)])
            for c in b:
                i = "toolu_" + rid()
                R += [use(i, "Bash", dict(command=f"git add -A && git commit -m '{c['subject']}'"), c["model"], c["t"] - dt.timedelta(seconds=1)), res(i, f"[main {c['sha'][:7]}] {c['subject']}\n 1 file changed", c["t"] + dt.timedelta(seconds=1))]
            write(folder / f"{sid}.jsonl", R)
        else:
            L = lambda ty, pl, t: dict(timestamp=iso(t), type=ty, payload=pl)
            url = f"https://github.com/sam-sample/{b[0]['p']}.git" if b else None
            meta = dict(id=sid, session_id=sid, timestamp=iso(t0), cwd=cwd, originator="codex-tui", cli_version="0.100.0", source="cli", model_provider="openai", git=dict(branch="main", repository_url=url) if url else {})
            R = [L("session_meta", meta, t0), L("turn_context", dict(cwd=cwd, model=model), t0), L("response_item", dict(type="message", role="user", content=[dict(type="input_text", text="<environment_context>\n</environment_context>")]), t0),
                 L("response_item", dict(type="message", role="user", content=[dict(type="input_text", text=ask)]), t0)]
            path = lambda i, t: W / "home/.codex/sessions" / t.strftime("%Y/%m/%d") / f"rollout-{t.strftime('%Y-%m-%dT%H-%M-%S')}-{i}.jsonl"
            for j in range(subs):
                ch, call, t = rid(), "call_" + rid(), t0 + dt.timedelta(seconds=30 + j)
                R += [L("response_item", dict(type="function_call", name="spawn_agent", namespace="multi_agent_v1", arguments='{"message":"look"}', call_id=call), t), L("response_item", dict(type="function_call_output", call_id=call, output=json.dumps(dict(agent_id=ch, nickname="Ada"))), t)]
                m2 = dict(meta, id=ch, source=dict(subagent=dict(thread_spawn=dict(parent_thread_id=sid, depth=1))), thread_source="subagent")
                write(path(ch, t), [L("session_meta", m2, t), L("session_meta", meta, t), L("turn_context", dict(cwd=cwd, model=model), t), L("response_item", dict(type="message", role="user", content=[dict(type="input_text", text="look")]), t)])
                want[agent]["subagents"] += 1
            if subs and helper < 6:
                helper += 1
                write(path(rid(), t0), [L("session_meta", dict(meta, id=rid(), source=dict(subagent="review")), t0), L("turn_context", dict(cwd=cwd, model=model), t0)])
            now = model
            for c in b:
                if c["model"] != now:
                    now = c["model"]
                    R.append(L("turn_context", dict(cwd=c["dir"], model=now), c["t"] - dt.timedelta(seconds=2)))
                call, q = "call_" + rid(), " -q" if c["how"] == "quiet" else ""
                R += [L("response_item", dict(type="function_call", name="exec_command", arguments=json.dumps(dict(cmd=f"git add -A && git commit{q} -m '{c['subject']}'", workdir=c["dir"]), ensure_ascii=False), call_id=call), c["t"] - dt.timedelta(seconds=1)),
                      L("response_item", dict(type="function_call_output", call_id=call, output="Process exited with code 0\nOutput:\n" + ("" if q else f"[main {c['sha'][:7]}] {c['subject']}\n 1 file changed\n")), c["t"] + dt.timedelta(seconds=1))]
            write(path(sid, t0), R)
write(W / "home/.claude/history.jsonl", typed["claude"])
for n in ("shop-admin", "trail-notes"):             # projects that moved after the sessions ran
    (W / "code/moved").mkdir(exist_ok=True)
    (W / "code" / n).rename(W / "code/moved" / n)

# ---- run it ----
topics = lambda who: dict(projects={n: dict(name=l, name_from="description" if n in NO_TITLE else "README title", group=g, topics=[dict(name=x, done=x not in OPEN, evidence="sample", match=["^" + x + ":"]) for x in fs if any(c["who"] == who and c["feat"] == x for c in plan[n])])
                                    for n, l, g, nc, nx, fs in PROJ if any(c["who"] == who for c in plan[n])})
bad = 0
for agent in MODELS:
    out = W / f"out-{agent}"
    run = lambda *a: subprocess.run([sys.executable, *map(str, a)], cwd=W, env=env, text=True, capture_output=True)
    r = run(HERE / "collect.py", "--agent", agent, "--root", W / "code", "--since", f"{Y}-01-01", "--until", str(END.date()), "--out", out, *(["--fetch-refs"] if BUSY else []))
    print(r.stdout, r.stderr)
    F = json.loads((out / "facts.json").read_text(encoding="utf-8"))
    for k in ("commits", "sessions", "subagents", "prs") + (("prs_opened",) if BUSY else ()):
        same = F["totals"][k] == want[agent][k]
        bad += not same
        print(f"{'ok  ' if same else 'FAIL'} {agent} {k}: put in {want[agent][k]}, counted {F['totals'][k]}")
    named = sum(1 for c in F["commits"] if c["model"])
    print(f"     {agent} commits with a model: {named} of {len(F['commits'])}")
    T = topics(agent)
    T["skip"] = {k: "sample" for k in F["projects"] if k not in T["projects"]}
    (out / "topics.json").write_text(json.dumps(T, ensure_ascii=False, indent=1), encoding="utf-8")
    lang = sys.argv[sys.argv.index("--lang") + 1] if "--lang" in sys.argv else "zh"
    r = run(HERE / "build.py", out, "--lang", lang)
    print(r.stdout, r.stderr)
    bad += r.returncode != 0
    hints = {p.stem: p.read_text(encoding="utf-8") for p in (out / "work").glob("*.md")}
    missed = [n for n, l, *_ in PROJ if n in T["projects"] and (f"README.md: {l} |" in hints[n]) == (n in NO_TITLE)]
    bad += bool(missed)
    print(f"{'FAIL' if missed else 'ok  '} {agent} names found in the projects themselves {missed or ''}")
    for way in ("repo", "both", "product"):           # switch the names without collecting or sorting again
        T["names"] = way
        (out / "topics.json").write_text(json.dumps(T, ensure_ascii=False, indent=1), encoding="utf-8")
        r = run(HERE / "build.py", out, "--lang", lang)
        M = {n["id"]: (n["name"], n["own"]) for n in json.loads((out / "map.json").read_text(encoding="utf-8"))["nodes"]}
        right = r.returncode == 0 and M == {n: dict(repo=(n, ""), both=(n, l), product=(l, ""))[way] for n, l, *_ in PROJ if n in T["projects"]}
        bad += not right
        print(f"{'ok  ' if right else 'FAIL'} {agent} names: {way}")
        if "--draw" in sys.argv:
            r = run(HERE / "draw.py", out)
            print(r.stdout, r.stderr)
            bad += r.returncode != 0
            for p in out.glob("*-work-map.*"):
                p.replace(p.with_name(f"{p.stem}-{way}{p.suffix}")) if way != "product" else None

    # ---- the 3D page ----
    def ok(what, right, more=""):
        global bad
        bad += not right
        print(f"{'ok  ' if right else 'FAIL'} {agent} 3D: {what} {'' if right else more}")
    r = run(HERE / "unfinished.py", out)
    left = {n["id"]: [t for t in n["topics"] if not t["done"]] for n in json.loads((out / "map.json").read_text(encoding="utf-8"))["nodes"]}
    count = sum(map(len, left.values()))
    ok("every unfinished topic is listed", r.returncode == 0 and f"{count} unfinished topics" in r.stdout and sum((out / "unfinished" / f"{k}.md").read_text(encoding="utf-8").count("\n## ") for k, v in left.items() if v) == count, r.stdout + r.stderr)
    G = dict(checked=str(END.date()), projects={k: {} for k, v in left.items() if v})
    r = run(HERE / "draw3d.py", out)
    ok("no page without the records", r.returncode != 0 and not list(out.glob("*-3d.html")))
    for k, v in left.items():
        for t in v:
            s, far, block, nxt, steps, *by = AGAIN.get((k, t["name"])) or AGAIN[t["name"]]
            links = [dict(t="branch", v="next", label="開發分支"), dict(t="file", v="next:docs/TODO.md", label="待辦清單")] if s in ("unmerged", "wip") else []
            G["projects"][k][t["name"]] = dict(state=s, far=far, block=block, next=nxt, next_src="doc" if links else "inferred", steps_left=steps, src=["docs/TODO.md@next"], links=links, replaced_by=by[0] if by else None, read_first=["docs/TODO.md"] if links else [], branch="next" if links else None)
    k0 = next(k for k, v in left.items() if v)
    t0 = left[k0][0]["name"]
    keep = G["projects"][k0][t0]
    save = lambda: (out / "progress.json").write_text(json.dumps(G, ensure_ascii=False, indent=1), encoding="utf-8")
    G["projects"][k0][t0] = dict(keep, state="done", next=None, next_src=None, steps_left=9)
    save()
    r = run(HERE / "draw3d.py", out)
    ok("wrong records are named", r.returncode != 0 and "is done after all" in r.stdout and "steps_left takes" in r.stdout, r.stdout + r.stderr)
    G["projects"][k0][t0] = dict(keep, links=[dict(t="pr", v=99999, label="made up"), dict(t="branch", v="made-up", label="made up")])
    save()
    page = next(iter(out.glob("*-3d.html")), None) or out / f"{agent}-work-map-3d.html"
    data = lambda: json.loads(re.search(r'id="data">(.*?)</script>', page.read_text(encoding="utf-8"), re.S).group(1))
    r = run(HERE / "draw3d.py", out)
    print(r.stdout, r.stderr)
    ok("links nobody can confirm stay off the page", r.returncode == 0 and r.stdout.count("left out (") >= 2 and "made-up" not in page.read_text(encoding="utf-8"), r.stderr)
    G["projects"][k0][t0] = keep
    save()
    T["projects"][k0].update(hide=True)
    (out / "topics.json").write_text(json.dumps(T, ensure_ascii=False, indent=1), encoding="utf-8")
    run(HERE / "build.py", out, "--lang", lang)
    run(HERE / "draw3d.py", out)
    text = page.read_text(encoding="utf-8")
    ok("a hidden project leaves no name, topic or link", not any(x in text for x in (f'"{k0}"', f"/{k0}", T["projects"][k0]["name"], f'"{t0}"')) and len(data()["projects"]) == len(T["projects"]))
    T["projects"][k0].pop("hide")
    (out / "topics.json").write_text(json.dumps(T, ensure_ascii=False, indent=1), encoding="utf-8")
    run(HERE / "build.py", out, "--lang", lang)
    r = run(HERE / "draw3d.py", out)
    print(r.stdout, r.stderr)
    d = data()
    urls = [l[1] for x in d["items"] for l in x.get("L", [])]
    ok("same numbers as the picture", r.returncode == 0 and (len(d["projects"]), len(d["items"]), sum(not x["d"] for x in d["items"])) == (len(left), sum(len(v["topics"]) for v in T["projects"].values()), count))
    ok("links go to the projects' own remotes" if BUSY else "no links to commits that were never pushed", (len(urls) > len(d["items"]) if BUSY else not urls) and all(u.startswith("https://github.com/sam-sample/") for u in urls), str(urls[:3]))
    ok("loads nothing from outside", not re.search(r'<link|src="|@import|url\(http', page.read_text(encoding="utf-8")))
sys.exit(1 if bad else 0)
