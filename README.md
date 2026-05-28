# HeatLens

**用 AI 預測使用者眼睛會看哪,給你網頁優化建議。**

不用埋追蹤碼、不用等真實流量、不用做 A/B test。輸入一個網址,HeatLens 會抓網頁、預測視覺熱點、把結果丟給 AI 分析,告訴你哪些重要元素被忽略、CTA 該怎麼調整、版面有什麼問題。

跟 Hotjar / Microsoft Clarity / FullStory 不同 — 那些工具需要真實用戶造訪你的頁面才能畫出熱點圖,HeatLens 用學術級眼動預測模型(DeepGaze IIE)直接從截圖預測,你拿到剛改完的設計稿就能跑。

---

## 下載安裝

到 [**Releases**](../../releases) 下載最新的 `HeatLens-Setup-x.y.z.exe`,雙擊執行,跟著精靈安裝即可。

**系統需求**:Windows 10 / 11(64-bit)

**首次啟動會自動下載**:
- Chromium 瀏覽器(~300 MB) — 用來抓網頁
- 視覺預測模型(~500 MB) — DeepGaze IIE 權重

兩者下載一次永久快取,之後啟動秒開。

---

## 怎麼用

1. **填網址** — 左欄輸入要分析的網頁 URL(任何公開可訪問的網址都行)
2. **按「分析此頁面」** — 右上紫色按鈕
3. **等 1-3 分鐘** — Playwright 抓網頁 → DeepGaze 算熱點 → AI 評審(若有啟用)
4. **看結果** — 中央切「Overlay」看熱點圖,右欄看 AI 寫的優化建議

熱點圖跟你的截圖疊在一起,**紅黃色** = 使用者眼睛會看的地方,**藍色** = 會被忽略的地方。AI 報告會列出焦點落差、被忽略的關鍵元素,給你 5-8 條具體可執行的優化建議,並按 P0 / P1 / P2 排優先級。

---

## 主要功能

- 🎯 **真實滾動行為建模** — 不把整頁當一張靜態圖,而是模擬「使用者一屏一屏滾下去看」的注意力衰減 — 第一屏權重 1.00、第二屏 0.60、第三屏 0.35...,反映實際只有少數人看到頁尾
- 🤖 **多家 AI 評審可選** — OpenAI / Gemini / Claude,也可以走 LiteLLM / 自架代理。AI 預設**關閉**,只想看熱點圖完全免費、不打 API
- 🌐 **JS 渲染、整頁截圖** — 支援現代 SPA / Vue / React 網站,自動處理 fixed nav 跟 sticky 元素重複拼接問題
- 🎨 **可自訂 CSS 注入** — 隱藏 cookie 同意框、聊天泡泡等遮蔽元素
- 🌓 **淺色 / 深色主題** — Ctrl+T 切換
- 🌏 **繁中 / English** — Ctrl+L 切換
- 📋 **報告匯出 Markdown** — 直接貼 Notion / 寄信給 PM
- 🔒 **本機運行** — 熱點計算全在你電腦上跑,網頁截圖不會上傳給第三方(只有啟用 AI 分析時截圖才會送給選定的 AI 服務)

---

## 快捷鍵

| 按鍵 | 作用 |
|---|---|
| Ctrl+T | 切換淺色 / 深色主題 |
| Ctrl+L | 切換語言(繁中 / English)|
| Ctrl+1 | 收合 / 展開左側設定欄 |
| Ctrl+2 | 收合 / 展開右側 AI 報告欄 |

---

## AI 分析(選用)

熱點圖功能本身**不需要任何 API Key**。

若想開啟 AI 自動評審,在 GUI 內勾「啟用 AI 分析」,填入 OpenAI / Gemini / Claude 任一個的 API Key,按「儲存到 .env」之後就會自動帶入。

API Key 存在你電腦上 `%LOCALAPPDATA%\HeatLens\.env`,不會傳到任何第三方伺服器(除了發給你選的 AI provider 本身)。

---

## 局限性

- HeatLens 是**預測工具**,不是行為實測。預測結果跟真實眼動實驗(Tobii / 真實流量熱點圖)會有差異,但比起單純設計師主觀判斷準很多
- 熱點亮度只反映「設計上會吸引注意的元素」,**不反映實際轉換**;高熱不等於高點擊,還是要配合 A/B test
- 滾動深度權重是業界平均值,如果你的網站有獨特的滾動深度(例如極長文章、Landing Page),熱點可能稍微樂觀
- 目前只支援 Windows。Mac / Linux 等其他平台沒有規劃

---

## 反安裝

設定 → 應用程式 → 已安裝的應用程式 → HeatLens → 解除安裝。

如要徹底清除快取的瀏覽器、模型、API key,額外手動刪掉 `%LOCALAPPDATA%\HeatLens\` 即可。

---

## License & Credits

- **DeepGaze IIE** — Matthias Kümmerer et al., [github.com/matthias-k/DeepGaze](https://github.com/matthias-k/DeepGaze)
- **CLIP** — OpenAI, [github.com/openai/CLIP](https://github.com/openai/CLIP)
- **Playwright** — Microsoft
- Built with Python + PySide6 + PyTorch

HeatLens 本身 MIT License。
