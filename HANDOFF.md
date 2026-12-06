# 內容網站交接檔

用問題型教學文章替四個 App 帶 Google 搜尋流量。專案總交接檔：lawrence124875/english-app-builds 分支 promo-videos 的 promo-videos/HANDOFF.md。

## 結構
- `build.py`：產生 `_site/`。原有手寫頁面（`index.html`、`tarot-cards/`、`terms/`、`app-ads.txt`）原樣複製，網址不變
- `src/langs/<語言>.json`：每種語言一檔，介面文字、App 名稱與介紹；`order` 決定語言列表順序，`dir` 可設 `rtl`（阿拉伯文）。各語言分檔，平行的語言 PR 不會互相衝突
- `src/style.css` 依 `lang` 切換中日韓泰阿字型
- `src/content/<語言>/<app>/<slug>.md`：文章。app 只能是 `qimen`、`iching`、`tarot`、`english`（`build.py` 的 `PLAY`）
  - 語言 JSON 的 `apps` 沒有某 App 時，該語首頁不顯示那張卡片（奇門目前只有 zh-TW）
  - 前置欄位：`title`、`description`（必填）、`order`（排序）
  - 不同語言用相同的 `<app>/<slug>` 配對，自動產生 hreflang
  - 奇門、塔羅、易經文章自動加「供自我反思與娛樂」；內文出現 NGSL 時自動加出處
  - 文末下載按鈕與延伸閱讀自動產生
- `src/style.css`：共用樣式，內嵌進每頁，不放追蹤碼
- `.github/workflows/site.yml`：PR 只建置並檢查 title、description、canonical、hreflang、sitemap；推到 main 後部署 Pages

## 原則
- 文章全部重新撰寫，不用 App 內的牌義、卦辭、爻辭、單字清單；只談方法與觀念
- 每種語言各自撰寫，標題用當地搜尋句型，不逐字翻譯
- 開新分支發 PR，不直接推 main

## 進度
- 謙卦、光穗塔羅、智慧聽覺巡航：11 語 × 19 篇已上線
- 奇門羅盤（com.lclab.qimen）：zh-TW 5 篇（新手入門、八門、排盤、吉方位、擇時）在 PR「Add Qimen Compass」。**App 正式版上架後才合併**（封閉測試期間 Play 連結對一般人無效）

## 待做
- 奇門文章其餘 10 語：每語一個 PR，同時在該語 `src/langs/<語言>.json` 的 `apps` 加 `qimen`（名稱用 qimen-compass `store/listing.json` 的標題）。術語寫法照 qimen-compass `tools/l10n/glossary.json`（中文＋拼音＋意譯）；關鍵字參考 qimen-content `store/ASO.md`；不寫「占卜、算命」
- 奇門文章不得引用 App 內判讀文句（qimen-content）

## 後續可做
- Search Console 有數據後，依各國曝光補文章或調整標題

## 使用者手動事項
1. **Pages 來源**：repo Settings → Pages → Build and deployment → Source 改成「GitHub Actions」（合併 PR 前做）
2. **Search Console 驗證**：到 https://search.google.com/search-console 新增資源，選「網址前置字元」填 `https://lawrence124875.github.io/`，驗證方式選「HTML 標記」，把 meta 標籤內容交給 Claude 加進 `build.py`（或選「HTML 檔案」，把檔案放到 repo 根目錄）
3. **提交 sitemap**：驗證後在 Search Console →「Sitemap」提交 `sitemap.xml`
4. 約 4–6 週後看「成效」報表，各國家的曝光可作為後續語言優先順序的參考
