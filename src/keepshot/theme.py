import gradio as gr

# Brand colors, the same as in my LinkedIn posts
NAVY = "#050a30"
INK = "#f4f4f4"
SOFT = "#c3c6d6"
GREY = "#71747f"
TURQUOISE = "#13e2c9"

# Everything on the same flat background, with no panels (the names come from Gradio)
COLORS = {
    "body_background_fill": NAVY,
    "body_text_color": INK,
    "body_text_color_subdued": SOFT,
    "background_fill_primary": NAVY,
    "background_fill_secondary": NAVY,
    "block_background_fill": NAVY,
    "block_border_width": "0px",
    "border_color_primary": GREY,
    "input_background_fill": NAVY,
    "color_accent": TURQUOISE,
    "button_primary_background_fill": TURQUOISE,
    "button_primary_background_fill_hover": INK,
    "button_primary_text_color": NAVY,
}

# Same colors in light and dark mode (Gradio's dark names end in _dark)
THEME = gr.themes.Base(font=gr.themes.GoogleFont("Inter")).set(
    **COLORS, **{f"{name}_dark": color for name, color in COLORS.items() if name != "color_accent"}
)

# Loads Playfair Display, the font of the titles
HEAD = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700&display=swap">'

# The top of the page: asterisk and name, subtitle and what it does
HERO = """
<h1><svg width="36" height="36" viewBox="0 0 54 54"><g stroke="#13e2c9" stroke-width="7.5" stroke-linecap="round"><path d="M27 4V50M4 27H50M10.7 10.7L43.3 43.3M43.3 10.7L10.7 43.3"/></g></svg>keepshot</h1>
<h2>Screenshot everything, use <span>all of it</span></h2>
<p>Upload a screenshot. Keepshot tells you <b>what it is</b>, <b>where it's from</b> and <b>what it says</b>.</p>
"""

# Links at the bottom of the page
LINKS = """
<a href="https://github.com/SofiaValan/keepshot" target="_blank">Code on GitHub</a>
<a href="https://github.com/SofiaValan/keepshot#evaluation" target="_blank">How I evaluated it</a>
"""

CSS = f"""
.gradio-container {{ width: 100% !important; max-width: 1120px !important; margin: 0 auto !important; padding: 0 32px !important; }}
footer {{ display: none !important; }}

/* Page title */
#hero, #hero > div {{ padding: 0 !important; }}
#hero h1 {{ font: 700 48px/1.1 'Playfair Display', serif; color: {INK}; margin: 8px 0 6px; display: flex; align-items: center; gap: 14px; }}
#hero h2 {{ font: 700 24px/1.3 'Playfair Display', serif; color: {INK}; margin: 0 0 4px; }}
#hero h2 span {{ color: {TURQUOISE}; }}
#hero p {{ font-size: 17px; line-height: 1.5; color: {SOFT}; margin: 0; }}

/* Screenshot: grey rounded outline. Its height follows the window, so the page needs no scroll */
#shot {{ height: max(260px, calc(100vh - 400px)) !important; border: 2px solid {GREY} !important; border-radius: 28px !important; }}
#shot.fullscreen {{ height: 100vh !important; border: none !important; border-radius: 0 !important; }}
#shot .wrap, #shot .wrap * {{ color: {SOFT} !important; }}

/* Card: turquoise rounded outline. Same height always: only the text scrolls, the copy button stays */
#card {{ height: max(394px, calc(100vh - 266px)) !important; overflow: hidden !important; border: 2px solid {TURQUOISE} !important; border-radius: 28px !important; padding: 64px 20px 24px 32px !important; }}
#card .md {{ display: block; height: calc(max(394px, 100vh - 266px) - 92px); overflow-y: auto; padding-right: 20px; scrollbar-width: thin; scrollbar-color: {GREY} transparent; }}
#card h2 {{ font: 700 30px/1.2 'Playfair Display', serif; margin: 0 0 24px; }}
#card p {{ font-size: 16px; line-height: 1.7; margin: 0 0 16px; }}
#card code {{ display: inline-block; background: none; border: 1px solid {GREY}; border-radius: 999px; padding: 4px 12px; margin: 0 4px 8px 0; font: 13px/1.4 'Inter', sans-serif; color: {SOFT}; }}

/* Small icons (copy, close), moved away from the rounded corners */
#shot .icon-button-wrapper.top-panel, #card .icon-button-wrapper.top-panel {{ top: 16px; right: 16px; border: none; }}

#card .icon-button-wrapper button {{ width: 36px; height: 36px; color: {TURQUOISE} !important; }}
#card .icon-button-wrapper button * {{ width: 22px; height: 22px; color: {TURQUOISE} !important; }}

/* Scroll bar of the card: thin, grey and with no white background, also in Safari */
#card .md::-webkit-scrollbar {{ width: 8px; background: transparent; }}
#card .md::-webkit-scrollbar-thumb {{ background: {GREY}; border-radius: 999px; }}

/* Model selector */
#model .wrap {{ border: 1px solid {GREY}; border-radius: 999px; padding: 4px 12px; }}
#model input {{ color: {INK}; }}
#model .options {{ border: 1px solid {GREY}; border-radius: 16px; }}

/* Buttons */
#go, #example {{ border-radius: 999px; font-size: 16px; padding: 14px; }}
#example {{ background: none; border: 1px solid {GREY}; color: {INK}; }}

/* Bottom line */
#bottom, #bottom p {{ font-size: 14px; color: {SOFT}; }}
#bottom a {{ color: {TURQUOISE}; margin-left: 24px; }}
#bottom .html-container {{ text-align: right; padding: 0; }}
"""
