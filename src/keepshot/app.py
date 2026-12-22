import gradio as gr
from litellm import AuthenticationError, NotFoundError, RateLimitError, APIConnectionError
from pydantic import ValidationError

from keepshot.analyze import read_screenshot, extract_card, screenshot_to_card, ERROR_MESSAGES, error_message


def analyze_screenshot(image_path, model):
    """Turns a screenshot into a card. Errors are shown on screen."""
    try:
        card, _ = screenshot_to_card(image_path, model)
        return card
    except tuple(ERROR_MESSAGES) as e:
        raise gr.Error(error_message(e))

# Models offered in the selector (LiteLLM format: provider/model)
MODELS = ["anthropic/claude-haiku-5-5", "gemini/gemini-3.8-flash"]

def main():
    # Builds the screen: Gradio calls analyze_screenshot with the inputs
    # and shows what it returns in the output
    demo = gr.Interface(
        fn=analyze_screenshot,
        # Inputs, in the same order as analyze_screenshot's arguments
        inputs=[
            # Uploaded image, saved as PNG; the function receives its path
            gr.Image(type="filepath", format="png", label="Screenshot", height=400),
            # Model selector; the first model is selected by default
            gr.Dropdown(choices=MODELS, value=MODELS[0], label="Model"),
        ],
        # The card (the dict returned by the function), shown as JSON
        outputs=gr.JSON(label="Card"),
        title="keepshot",
        description="Upload a screenshot and get a card.",
    )
    # Starts the app on a local address (http://127.0.0.1:7860)
    demo.launch()