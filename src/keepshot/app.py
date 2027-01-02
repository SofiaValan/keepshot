from pathlib import Path

import gradio as gr
from litellm import AuthenticationError, NotFoundError, RateLimitError, APIConnectionError
from pydantic import ValidationError

from keepshot.analyze import read_screenshot, extract_card, screenshot_to_card, ERROR_MESSAGES, error_message
from keepshot.theme import THEME, CSS, HEAD, HERO, LINKS

# Screenshot for people who do not have one at hand
EXAMPLE_PATH = Path(__file__).parent / "example.png"

def card_to_markdown(card):
    """Turns a card (a dict) into readable text with format."""
    tags = " ".join(f"`{tag}`" for tag in card["tags"])
    return f"""## {card['title']}

**Type:** {card['type']}
**Source:** {card['source']}
**Author:** {card['author']}

**Content:**
{card['key_content']}

{tags}"""

def analyze_screenshot(image_path, model):
    """Turns a screenshot into a card and its cost, both as text. Errors are shown on screen."""
    if image_path is None:
        raise gr.Error("Upload a screenshot first")
    try:
        card, usage = screenshot_to_card(image_path, model)
        return card_to_markdown(card), f"This card cost ${usage['cost_usd']:.4f}"
    except tuple(ERROR_MESSAGES) as e:
        raise gr.Error(error_message(e))

# Models offered in the selector: name on screen and LiteLLM name (provider/model)
MODELS = [
    ("Claude Haiku", "anthropic/claude-haiku-5-5"),
    ("Gemini Flash", "gemini/gemini-3.8-flash"),
]

def main():
    # Builds the screen. Blocks lets me place each piece where I want
    with gr.Blocks(title="keepshot") as demo:
        gr.HTML(HERO, elem_id="hero")

        with gr.Row():
            # Left: what the user gives
            with gr.Column(scale=2):
                # Uploaded image, saved as PNG; the function receives its path
                image = gr.Image(type="filepath", format="png", show_label=False, sources=["upload", "clipboard"], elem_id="shot")
                # Model selector; the first model is selected by default
                model = gr.Dropdown(choices=MODELS, value=MODELS[0][1], show_label=False, container=False, elem_id="model")
                with gr.Row():
                    example = gr.Button("Try an example", elem_id="example")
                    button = gr.Button("Get my card", variant="primary", elem_id="go")

            # Right: what the user gets
            with gr.Column(scale=3):
                card = gr.Markdown("## Your card will appear here", buttons=["copy"], line_breaks=True, elem_id="card")

        # Bottom line: cost of the card on the left, links to the code on the right
        with gr.Row(elem_id="bottom"):
                        cost = gr.Markdown("Each card costs about 1 cent or less")
            gr.HTML(LINKS)

        # When the button is clicked, Gradio calls analyze_screenshot with image and model and shows the results in card and cost
        button.click(fn=analyze_screenshot, inputs=[image, model], outputs=[card, cost])
        # Puts the example in the screenshot box
        example.click(fn=lambda: str(EXAMPLE_PATH), outputs=image)

    # Starts the app on a local address (http://127.0.0.1:7860)
    demo.launch(theme=THEME, css=CSS, head=HEAD, allowed_paths=[str(EXAMPLE_PATH)])
