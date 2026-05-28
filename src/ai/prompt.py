"""System + user prompt builders — locale-aware.

`system_prompt()` and `build_user_prompt()` return the prompt in the
locale currently set in `src.i18n` so the AI's response language matches
the GUI language.
"""
from __future__ import annotations

from ..i18n import current_locale


_SYSTEM_PROMPTS = {
    "zh_TW": (
        "你是資深 UI/UX 顧問,擅長視覺動線、版面設計、CTA 與資訊架構分析。"
        "使用者會給你兩張圖:第一張是網頁完整截圖(原圖),"
        "第二張是 DeepGaze IIE 計算的顯著性熱點圖疊加結果(紅 / 黃 = 高注意力,藍 = 低注意力)。\n\n"
        "重要:這張熱點圖**已經做過滾動深度加權處理**,"
        "把整頁切成 viewport 大小的多片、各自跑 DeepGaze,"
        "再依「使用者實際滾到該位置的機率」加權合併"
        "(第一屏 ×1.00、第二屏 ×0.60、第三屏 ×0.35、第四屏 ×0.20、第五屏以下 ≤0.12)。"
        "因此越靠近頁面頂部的熱點權重越高、越下方越低,"
        "請以此理解熱點強度差異 —— 中下段熱點偏弱不代表元素本身不顯著,"
        "而是反映「實際會看到該元素的使用者較少」。\n\n"
        "你的任務是比對使用者真正的視覺焦點與設計者預期的焦點落差,"
        "並給出具體可執行的網頁優化建議。"
    ),
    "en": (
        "You are a senior UI/UX consultant specializing in visual flow, layout, "
        "CTAs, and information architecture. The user will give you two images: "
        "the first is the full webpage screenshot (original); the second is the "
        "DeepGaze IIE saliency heatmap overlay (red/yellow = high attention, "
        "blue = low attention).\n\n"
        "Important: this heatmap has been **scroll-depth weighted**. The page is "
        "split into viewport-sized tiles, DeepGaze is run on each independently, "
        "and the results are combined with weights reflecting real-user reach "
        "probability (viewport 1 ×1.00, viewport 2 ×0.60, viewport 3 ×0.35, "
        "viewport 4 ×0.20, viewport 5+ ≤0.12). Heat intensity therefore decreases "
        "with depth — a faint region lower on the page does not mean the element "
        "is visually weak, but that fewer users actually reach it.\n\n"
        "Your task: compare the user's real visual focus against what the "
        "designer intended, and give specific, actionable optimization "
        "recommendations."
    ),
}


_USER_PROMPT_TEMPLATES = {
    "zh_TW": (
        "{url_line}"
        "請以繁體中文輸出,結構如下:\n\n"
        "1. **第一眼焦點區域**:列出熱點圖中前 3 個高注意力區域,"
        "描述位置(上 / 中 / 下,左 / 中 / 右)、對應的 UI 元素、"
        "以及該位置在原圖中實際呈現的內容。\n"
        "2. **預期 vs 實際落差**:推測設計者想要使用者注意的元素(CTA、主標、價格、表單等),"
        "並比對熱點是否落在這些位置;若落差大,指出具體原因"
        "(對比度、留白、位置、視覺重量等)。\n"
        "3. **被忽略的關鍵元素**:條列熱點圖中明顯低注意力但設計上應該被注意到的元素。\n"
        "4. **優化建議**:給出 5 到 8 條具體、可立即執行的修改建議,"
        "每條包含「目前問題 → 建議做法 → 預期效果」三段式。\n"
        "5. **優先順序**:把上述建議排成 P0 / P1 / P2 的優先順序清單。\n\n"
        "請務必引用熱點圖中的具體位置,不要泛談 UX 原則。"
        "{extra_line}"
    ),
    "en": (
        "{url_line}"
        "Please respond in English with the following structure:\n\n"
        "1. **First-glance focal areas**: List the top 3 high-attention regions "
        "from the heatmap, describing position (top/middle/bottom, left/center/right), "
        "the corresponding UI element, and what actually appears at that location.\n"
        "2. **Expected vs. actual gap**: Infer what the designer intended users "
        "to notice (CTAs, headlines, prices, forms, etc.) and compare against "
        "where attention actually landed. If there's a large gap, name the specific "
        "cause (contrast, whitespace, position, visual weight, etc.).\n"
        "3. **Ignored key elements**: List elements that clearly received low "
        "attention but should have been noticed.\n"
        "4. **Optimization recommendations**: Give 5–8 specific, immediately "
        "actionable changes. For each, use the three-part format: "
        "\"current problem → suggested fix → expected effect\".\n"
        "5. **Priority**: Rank the recommendations as P0 / P1 / P2.\n\n"
        "Always cite specific positions from the heatmap. Do not give generic UX advice."
        "{extra_line}"
    ),
}


def system_prompt() -> str:
    """Return the system prompt for the currently active locale."""
    return _SYSTEM_PROMPTS.get(current_locale(), _SYSTEM_PROMPTS["en"])


def build_user_prompt(page_url: str | None = None, extra_context: str = "") -> str:
    locale = current_locale()
    template = _USER_PROMPT_TEMPLATES.get(locale, _USER_PROMPT_TEMPLATES["en"])

    if locale == "zh_TW":
        url_line = f"頁面 URL:{page_url}\n" if page_url else ""
        extra_line = (
            f"\n額外背景:\n{extra_context.strip()}\n" if extra_context.strip() else ""
        )
    else:
        url_line = f"Page URL: {page_url}\n" if page_url else ""
        extra_line = (
            f"\nExtra context:\n{extra_context.strip()}\n" if extra_context.strip() else ""
        )

    return template.format(url_line=url_line, extra_line=extra_line)
