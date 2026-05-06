"""Next Best Action CoPilot — On-Device AI Retail Shelf Demo.

Gradio web UI that lets a retail associate compare a baseline shelf planogram
to the current state and receive a prioritized, step-by-step action plan
generated on the NPU via phi-4-mini through Foundry Local (or in demo mode
with pre-written responses).
"""

import os
import glob
import base64
import gradio as gr

from inference import NextBestActionEngine
from generate_samples import generate_all
from create_logo import create_surface_logo

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
APP_DIR = os.path.dirname(os.path.abspath(__file__))
SAMPLES_DIR = os.path.join(APP_DIR, "samples")
BASELINE_DIR = os.path.join(SAMPLES_DIR, "baseline")
CURRENT_DIR = os.path.join(SAMPLES_DIR, "current")
ASSETS_DIR = os.path.join(APP_DIR, "assets")
LOGO_PATH = os.path.join(ASSETS_DIR, "surface_logo.png")


def _ensure_samples():
    """Generate sample images and logo if they don't exist yet."""
    if not os.path.isdir(BASELINE_DIR) or not os.listdir(BASELINE_DIR):
        print("Generating sample images …")
        generate_all(APP_DIR)
    if not os.path.exists(LOGO_PATH):
        print("Generating Surface logo …")
        create_surface_logo(LOGO_PATH)


def _list_samples(folder):
    imgs = sorted(glob.glob(os.path.join(folder, "*.png")))
    return imgs


# ---------------------------------------------------------------------------
# Engine singleton
# ---------------------------------------------------------------------------
engine = NextBestActionEngine()

SAMPLE_META = {
    "beverages_aisle": {"icon": "🥤", "title": "Beverages aisle", "blurb": "Water, soda, juice, energy drinks"},
    "snacks_aisle":    {"icon": "🍪", "title": "Snacks aisle",    "blurb": "Chips, crackers, candy, cookies"},
    "cereal_aisle":    {"icon": "🥣", "title": "Cereal aisle",    "blurb": "Cereals, oatmeal, granola, breakfast bars"},
    "dairy_aisle":     {"icon": "🥛", "title": "Dairy aisle",     "blurb": "Milk, yogurt, cheese, butter"},
}

# ---------------------------------------------------------------------------
# Core callback
# ---------------------------------------------------------------------------

def _format_elapsed(seconds: float) -> str:
    if seconds < 1.0:
        return f"{int(seconds * 1000)} ms"
    return f"{seconds:.1f} s"


def _device_label(device: str) -> str:
    return {
        "vision-npu": "Surface NPU · Phi-3.5-vision",
        "npu": "Surface NPU · Foundry Local",
        "demo": "Sample mode · pre-cached",
    }.get(device, device)


def _status_strip(device: str, model_id: str | None, elapsed: float) -> str:
    chip_device = _device_label(device)
    if device == "vision-npu":
        chip_model = "phi-3.5-vision-instruct (DirectML)"
    elif device == "npu":
        chip_model = (model_id or "phi-4-mini")
    else:
        chip_model = "phi-3.5-vision (cached)"
    chip_time = _format_elapsed(elapsed)
    accent = "#27ae60" if device in ("vision-npu", "npu") else "#2980b9"
    icon = "⚡ Generated on " if device in ("vision-npu", "npu") else "🎬 "
    return (
        f'<div class="result-status" style="border-color:{accent}">'
        f'<span class="chip chip-accent" style="background:{accent}">'
        f'{icon}{chip_device}</span>'
        f'<span class="chip">Model: <code>{chip_model}</code></span>'
        f'<span class="chip">⏱ {chip_time}</span>'
        f"</div>"
    )


def analyze_shelf(baseline_img, current_img):
    """Run analysis on the two images and return step-by-step action plan."""
    if baseline_img is None or current_img is None:
        return "⚠️  Please provide both a **baseline** image and a **current** image."

    baseline_path = baseline_img
    current_path = current_img

    analysis, device, elapsed = engine.analyze(baseline_path, current_path)
    return _status_strip(device, engine.model_id, elapsed) + "\n\n" + analysis


def load_sample_pair(sample_name):
    """Load a matching baseline/current pair by aisle name."""
    bp = os.path.join(BASELINE_DIR, f"{sample_name}.png")
    cp = os.path.join(CURRENT_DIR, f"{sample_name}.png")
    b = bp if os.path.exists(bp) else None
    c = cp if os.path.exists(cp) else None
    return b, c


def load_and_analyze(sample_name):
    """One-click: load a sample pair and immediately analyze."""
    b, c = load_sample_pair(sample_name)
    if b is None or c is None:
        return None, None, "⚠️  Sample images not found."
    return b, c, analyze_shelf(b, c)


# ---------------------------------------------------------------------------
# Gradio interface
# ---------------------------------------------------------------------------

CUSTOM_CSS = """
.header-row {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 1.2rem;
    padding: 0.7rem 1.5rem;
    background: linear-gradient(135deg, #0f1b2d 0%, #1a3a5c 100%);
    border-radius: 12px;
    margin-bottom: 0.5rem;
}
.header-logo img {
    height: 54px;
    width: auto;
}
.header-text {
    text-align: center;
}
.main-title {
    font-size: 1.7rem;
    font-weight: 800;
    color: #ffffff;
    margin: 0;
    letter-spacing: 0.02em;
}
.demo-badge {
    display: inline-block;
    background: linear-gradient(90deg, #e74c3c, #c0392b);
    color: #ffffff;
    font-size: 1.6rem;
    font-weight: 900;
    padding: 2px 18px;
    border-radius: 8px;
    margin-left: 0.6rem;
    letter-spacing: 0.15em;
    vertical-align: middle;
    text-shadow: 1px 1px 2px rgba(0,0,0,0.3);
    animation: pulse-demo 2s infinite;
}
@keyframes pulse-demo {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.85; }
}
.sub-title {
    font-size: 0.95rem;
    color: #a0b4c8;
    margin: 0.2rem 0 0 0;
}
.intro-pitch {
    text-align: center;
    color: #4a5b6e;
    font-size: 1.0rem;
    margin: 0.4rem auto 1.0rem;
    max-width: 720px;
    line-height: 1.5;
}
.intro-pitch b { color: #1a3a5c; }
.section-label {
    font-weight: 600;
    color: #1a3a5c;
    margin-top: 0.3rem;
    margin-bottom: 0.4rem;
    font-size: 0.95rem;
    letter-spacing: 0.02em;
}
.empty-output {
    background: #f5f8fb;
    border: 1px dashed #c5d2e0;
    border-radius: 10px;
    padding: 1.4rem 1.6rem;
    color: #4a5b6e;
    line-height: 1.6;
}
.empty-output h3 {
    margin: 0 0 0.6rem 0;
    color: #1a3a5c;
}
.result-status {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    align-items: center;
    border-left: 4px solid #2980b9;
    background: #f5f8fb;
    padding: 0.55rem 0.85rem;
    border-radius: 8px;
    margin-bottom: 0.9rem;
}
.result-status .chip {
    display: inline-flex;
    align-items: center;
    background: #ffffff;
    border: 1px solid #d8e0e8;
    color: #1a3a5c;
    font-size: 0.85rem;
    padding: 3px 10px;
    border-radius: 999px;
}
.result-status .chip-accent {
    color: #ffffff;
    border: none;
    font-weight: 600;
}
.result-status .chip code {
    background: transparent;
    padding: 0;
    font-size: 0.85rem;
}
.tech-footer code {
    font-size: 0.85rem;
}
.action-plan {
    border-left: 4px solid #2980b9;
    padding-left: 1rem;
}
"""


_EMPTY_OUTPUT_HTML = (
    '<div class="empty-output">'
    "<h3>👋 Pick a sample aisle above to see it in action</h3>"
    "Each sample loads a planogram baseline and a photo of the same shelf "
    "after it’s been shopped — missing items, fallen products, misplaced "
    "SKUs. The on-device model produces a prioritized restocking plan in "
    "seconds. You can also upload your own pair of images."
    "</div>"
)


def build_app():
    _ensure_samples()
    sample_names = [
        os.path.splitext(os.path.basename(f))[0]
        for f in _list_samples(BASELINE_DIR)
    ]

    with gr.Blocks(
        title="Next Best Action CoPilot",
    ) as app:

        # --- Header with Surface logo, title, and DEMO badge ---
        logo_b64 = ""
        if os.path.exists(LOGO_PATH):
            with open(LOGO_PATH, "rb") as f:
                logo_b64 = base64.b64encode(f.read()).decode()

        logo_html = (
            f'<div class="header-logo"><img src="data:image/png;base64,{logo_b64}" alt="Surface Copilot+ PC"></div>'
            if logo_b64 else ""
        )

        gr.HTML(
            '<div class="header-row">'
            f'{logo_html}'
            '<div class="header-text">'
            '<div class="main-title">Next Best Action CoPilot'
            '<span class="demo-badge">DEMO</span></div>'
            '<div class="sub-title">'
            "On-Device AI Shelf Restoration Assistant&ensp;·&ensp;Powered by NPU"
            "</div></div></div>"
        )

        gr.HTML(
            '<div class="intro-pitch">'
            "Compare a <b>planogram baseline</b> to a <b>live shelf photo</b> and get a "
            "<b>prioritized restocking plan</b> &mdash; generated on-device on the Surface NPU "
            "via Foundry Local. No cloud round-trip, no customer data leaving the store."
            "</div>"
        )

        # --- One-click sample buttons ---
        gr.HTML('<div class="section-label">Try a sample aisle</div>')
        sample_buttons = {}
        with gr.Row():
            for name in sample_names:
                meta = SAMPLE_META.get(name, {"icon": "🛒", "title": name.replace("_", " ").title(), "blurb": ""})
                btn = gr.Button(
                    f"{meta['icon']}  {meta['title']}",
                    variant="secondary",
                )
                sample_buttons[name] = btn

        with gr.Row():
            with gr.Column(scale=1):
                gr.Markdown("### 📋 Baseline (Planogram)")
                baseline_img = gr.Image(
                    label="Baseline Image",
                    type="filepath",
                    height=350,
                )
            with gr.Column(scale=1):
                gr.Markdown("### 📸 Current State")
                current_img = gr.Image(
                    label="Current Image",
                    type="filepath",
                    height=350,
                )

        with gr.Row():
            analyze_btn = gr.Button(
                "🔍  Analyze & Generate Action Plan",
                variant="primary",
                size="lg",
            )

        with gr.Row():
            output = gr.Markdown(
                label="Action Plan",
                value=_EMPTY_OUTPUT_HTML,
            )

        model_info = engine.model_id or "phi-4-mini"
        endpoint_info = engine.endpoint or "(not started)"
        vision_info = (
            f"Phi-3.5-vision · {engine.vision.execution_provider}"
            if engine.vision is not None
            else f"Not loaded ({engine.vision_status})"
        )
        with gr.Accordion("Technical details", open=False):
            gr.Markdown(
                "**How it works:** A retail associate selects (or uploads) a baseline "
                "planogram and a photo of the shelf's current state. Phi-3.5-vision "
                "runs on the Surface NPU via DirectML, compares the two images, and "
                "produces a prioritized action plan to restore the shelf.\n\n"
                "**Privacy:** All inference runs on-device. Images and the generated "
                "plan never leave the Surface.\n\n"
                f"**Active path:** `{engine.device.upper()}`\n\n"
                f"**Vision model:** `{vision_info}`\n\n"
                f"**Foundry Local fallback:** `{model_info}` "
                f"(status: {engine.foundry_status}, endpoint: {endpoint_info})",
                elem_classes=["tech-footer"],
            )

        # --- Callbacks ---
        # Each sample button: load images, then analyze, in one click.
        for name, btn in sample_buttons.items():
            btn.click(
                fn=lambda n=name: load_and_analyze(n),
                inputs=None,
                outputs=[baseline_img, current_img, output],
            )
        analyze_btn.click(
            fn=analyze_shelf,
            inputs=[baseline_img, current_img],
            outputs=[output],
        )

    return app


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app = build_app()
    app.launch(inbrowser=True, css=CUSTOM_CSS, theme=gr.themes.Soft(primary_hue="blue"))
