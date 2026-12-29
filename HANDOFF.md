# 內容網站交接檔

用問題型教學文章替四個 App 帶 Google 搜尋流量。專案總交接檔：lawrence124875/english-app-builds 分支 promo-videos 的 promo-videos/HANDOFF.md。

## 結構
- `build.py`：產生 `_site/`。原有手寫頁面（`index.html`、`tarot-cards/`、`terms/`、`app-ads.txt`）原樣複製，網址不變
- `src/langs/<語言>.json`：每種語言一檔，介面文字、App 名稱與介紹；`order` 決定語言列表順序，`dir` 可設 `rtl`（阿拉伯文）。各語言分檔，平行的語言 PR 不會互相衝突
- `src/style.css` 依 `lang` 切換中日韓泰阿字型
- `src/content/<語言>/<app>/<slug>.md`：文章。app 只能是 `qimen`、`iching`、`tarot`、`english`、`chinese`（`build.py` 的 `PLAY`）
  - 語言 JSON 的 `apps` 沒有某 App 時，該語首頁不顯示那張卡片（奇門目前只有 zh-TW）
  - 前置欄位：`title`、`description`（必填）、`order`（排序）
  - 不同語言用相同的 `<app>/<slug>` 配對，自動產生 hreflang
  - 奇門、塔羅、易經文章自動加「供自我反思與娛樂」；內文出現 NGSL 時自動加出處
  - 文末下載按鈕與延伸閱讀自動產生
- Sitemap（2026-12-24 拆分）：`sitemap.xml` 是索引，指向 `sitemap-root.xml` 與每語一檔 `sitemap-<語言>.xml`（各約 70 KB，原本單檔 1.2 MB），都放根目錄；新增語言會自動多一檔。robots.txt 只指向索引。CI 會核對索引、檔案與實際頁面一致
- `src/style.css`：共用樣式，內嵌進每頁
- `tools/og.py`：產生 `og/` 分享預覽圖（不複製進 `_site`，`og/` 會）
- 每頁自動加 JSON-LD 結構化資料（文章：Article＋BreadcrumbList；首頁：WebSite＋3 個 MobileApplication），並產生 `llms.txt` 供 AI 搜尋引用（GEO）
- 每語每 App 一個落地頁 `/<語言>/<app>/`（介紹、下載後第一步、全部文章）；文章開頭用 description 自動產生「重點」摘要框（GEO 用的直接答案），下載框附 `first_step`。新語言要在 `src/langs/<語言>.json` 補 `summary`、`app_page`、`apps.*.first_step`
- 下載連結一律由 `build.py` 的 `play_url(package, lang, app, medium)` 產生（Play Console「使用者取得」報表可看）：utm_source=website、utm_medium=home／category（App 落地頁）／article／footer（目前頁尾沒有下載連結）、utm_campaign=`<語言>_<app>`（app 為 qimen／qiangua／tarot／english；根目錄首頁的語言記為 root）。社群貼文用 threads／instagram／facebook／x，不要混用。2026-12-24 前的舊值是 lclab_site。JSON-LD 與 llms.txt 用不帶參數的網址
- GA4：資源「LC Lab」（lawrence124875 帳號，ID `G-N3HEE5KMM7`），程式碼在 `src/analytics.js`，由 `build.py` 放進 18 語全部頁面與根目錄 `index.html`；點下載連結送 `play_click` 事件（參數 app、lang、page_path）。隱私權與條款頁不放。app、lang 已在 GA4 註冊為事件範圍自訂維度（2026-12-24 起有資料）
- Cookie 同意：歐洲時區（含英國、瑞士、土耳其）的訪客先看到提示，按同意後才從 Google 載入追蹤碼，拒絕就完全不載入；頁尾「Cookie 設定」可隨時更改。其他地區直接載入。文字在 `src/consent.json`，新增語言時要補一組
- SEO/GEO（2026-12-14）：每頁 og:locale、og:site_name，文章 og:type=article；文章 JSON-LD 帶 datePublished/dateModified（取自 git，CI 用完整歷史）與 image；sitemap 帶 lastmod；App 落地頁加「常見問題」與 FAQPage（字串在語言 JSON 的 `faq*`）；MobileApplication 帶各語名稱、落地頁網址與下載連結；llms.txt 加 Facts 與各語 App 名稱；404.html 不收錄；根目錄 index.html 補 canonical、16 語連結、Organization 資料
- IndexNow（Bing、Naver 等）：根目錄金鑰檔 `<金鑰>.txt`，推到 main 部署後 `tools/indexnow.py` 送出 2 天內有更新的網址；commit 訊息含 `[indexnow-all]` 送全部
- `.github/workflows/site.yml`：PR 只建置並檢查 title、description、canonical、hreflang、sitemap；推到 main 後部署 Pages

## 原則
- 文章全部重新撰寫，不用 App 內的牌義、卦辭、爻辭、單字清單；只談方法與觀念
- 每種語言各自撰寫，標題用當地搜尋句型，不逐字翻譯
- 開新分支發 PR，不直接推 main

## 進度
- 謙卦、光穗塔羅、智慧聽覺巡航：16 語 × 19 篇已上線（2026-12-11 加法 fr、義 it；2026-12-13 加德 de、土 tr、波 pl）
- 奇門羅盤（com.lclab.qimen）：16 語 × 7 篇已上線（新手入門、八門、排盤、吉方位、擇時、值符值使、轉盤飛盤；2026-12-13 補齊 15 語）
- 2026-12-21 加荷蘭語 nl、瑞典語 sv：謙卦 6＋塔羅 7＋奇門 7＝各 20 篇，網站 18 語。英文 App 在這兩語沒上架，所以不放。三款 App 介面在 nl/sv 是英文，語言 JSON 的 `ui_note` 會顯示在首頁卡片、落地頁、文末下載框，`faq_lang_q` 另加一題常見問題（其他語言沒有這兩鍵就不顯示）

- 中文聽覺巡航（chinese）：16 語 × 6 篇（自學入門、拼音聲調、繁簡選擇、詞彙量、TBCL 與 HSK、用聽的學）。App 未上架，`build.py` 的 `UNRELEASED` 讓卡片、介紹頁、文末都只顯示 `coming_soon`，不放商店連結，JSON-LD 也不放下載網址與價格；常見問題用 `apps.chinese.faq`。內文出現 TBCL 時自動加 `tbcl_note`

## 待做
- 中文聽覺巡航上架後：從 `UNRELEASED` 移除 `chinese`（下載按鈕、first_step、一般常見問題會自動出現），並更新各語 `home_title`、`home_description` 的 App 數量、根目錄 index.html 卡片
- 目前無。新增奇門文章時：16 語同 slug；術語照 qimen-compass `tools/l10n/glossary.json`；不寫「占卜、算命」；不引用 App 內判讀文句（qimen-content）
- th、ar 奇門文章建議日後請母語者校閱

## 後續可做
- Search Console 有數據後，依各國曝光補文章或調整標題

## 使用者手動事項
- 搜尋平台狀態（2026-12-21）：sitemap 562 網址＝18 語（zh-TW 41、nl/sv 各 24、其餘 15 語各 31）＋8 個根目錄頁
  - Google Search Console（要用 lawrence124875 那個 Google 帳號，網址加 /u/1/）：12/24 複查 sitemap 仍「無法擷取」、從未讀取，但即時測試顯示 Google 抓得到 sitemap.xml，檔案沒問題。同日拆成索引＋19 個小檔後重送 `sitemap.xml`，另單獨送 `sitemap-zh-TW.xml` 作對照，12/28 複查兩者仍「無法擷取」、從未讀取，可見與檔案大小無關，判斷是 Google 端未處理，不要再改或重送。已收錄 57 頁（12/25 資料），收錄靠每日送索引與外部連結。12/21 資料已收錄 36 頁（11 月下旬約 11 頁），含繁中四款介紹頁；另 10 頁「已檢索尚未建立索引」。送索引每日約 10 頁，由「每日網站檢查」任務統一送，其他討論串不要另外送，以免搶配額；進度記在該任務專案檔 site-seo/index-requests.md
  - 外部連結：12/24 四個公開 App repo 的 README 已加介紹頁與三篇教學連結（GitHub 連結多為 nofollow，主要幫助被發現）。PTT Android 板禁止開發者自行宣傳，須先送板主審核，不要直接發
  - AlternativeTo（帳號 Lawrence124875）：12/24 四款 App 已送出、走免費排隊（不買 25／35 美元加速），審核可能很久且不保證審到；狀態看 alternativeto.net/my-submissions/。每款附 2–3 個同類 App；原始碼欄填 Source available 並附公開 repo 連結；價格明細未填（選填）
  - Bing Webmaster：12/21 重送 sitemap（處理中，前次讀到 514）；IndexNow 已收到 561 個網址
  - Naver：IndexNow 送出回應 200；Search Advisor 後台 Claude in Chrome 不能開，要他自己看
  - Yandex：IndexNow（api.indexnow.org）會轉給 Yandex；2026-12-21 Webmaster 已加網站並驗證、sitemap 已排入處理（Yandex 該工具部分功能暫停中），驗證檔 `yandex_c8b5a7dbab53fc82.html` 放根目錄（build.py 不放進 sitemap）
- Search Console「成效」報表的各國曝光，作為後續語言優先順序的參考
- 已上線：16 語 × 19 篇，推到 main 後由 Actions 部署 Pages
- Search Console 已驗證並提交 sitemap；Bing 從 Search Console 匯入；Naver 已驗證。驗證 meta 放在根目錄 `index.html` 的 head
- 分享預覽圖：`og/<home|iching|tarot|english>.png`（1200×630，英文字，各語言共用），由 `python tools/og.py` 產生；`build.py` 依文章分類自動帶 og:image 與 twitter:card，語言首頁用 home

## 後續可做
- 約 4–6 週後看 Search Console「成效」報表，依各國曝光補文章或調整標題，並作為語言優先順序參考
