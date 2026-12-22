# Import libraries
import base64
import json
import mimetypes
from pathlib import Path
from io import BytesIO

from PIL import Image
from dotenv import load_dotenv
from litellm import completion, AuthenticationError, NotFoundError, RateLimitError, APIConnectionError
from pydantic import BaseModel, field_validator, ValidationError

# Allowed card types (single source for the prompt and the validation)
CARD_TYPES = ["list", "content_template", "profile", "product", "event", "ai_prompt", "book", "article", "podcast", "tool", "opportunity", "other"]

# Known errors and the message shown to the user for each one
ERROR_MESSAGES = {
    FileNotFoundError: "The path is not correct or doesn't exist",
    AuthenticationError: "Wrong API key",
    NotFoundError: "Model not found",
    RateLimitError: "Too many requests, try again later",
    APIConnectionError: "Could not connect to the API",
    ValidationError: "The card doesn't match the expected format",
}

# Pydantic checks every field and its type. BaseModel is herigated from Pydantic
class ScreenshotCard(BaseModel):
    type: str
    title: str
    source: str
    author: str
    key_content: str
    tags: list[str]
    doubtful_fields: list[str]

    # This is the field Pydantic has to validate
    @field_validator("type")
    @classmethod

    # Define a function to check the value type is on the list. If not, return the error
    def type_must_be_known(cls, value):
        if value not in CARD_TYPES:
            raise ValueError(f"unknown type '{value}', expected one of {CARD_TYPES}")
        return value


# Define system prompt & card instruction
SYSTEM_PROMPT = """You are keepshot, a screenshot manager. Your job is to extract the main content of each screenshot (the content that made the user take it) and turn it into a card with fixed fields.

Rules:
- Focus only on the main content. Ignore the app interface (buttons, menus, status bar), engagement data (likes, reactions, comment counts), ads, subtitles of what someone is saying in a video, and any other post or item that is not part of the main content, even if it is fully visible.
- Copy the key content literally, in its original language. Do not summarize, translate, interpret or add opinions.
- Never invent information. If you cannot read something clearly, write what you can and add [?] right after it.
- If a field does not apply or is not visible, write "n/a".
- Write the title and the tags in English.
- End with a line "Doubtful fields:" listing the fields that contain [?], or "none"."""

CARD_INSTRUCTION = f"""Extract the card from this screenshot and return it as a JSON object with exactly these keys:
- "type": what kind of content it is, one of: {", ".join(CARD_TYPES)}. Use "other" if none fits
- "title": one line that identifies it
- "source": the app or website it comes from (you can infer it from the interface; add [?] if you are not sure)
- "author": only the name or handle of who published it, nothing else (write the @ only if the handle is shown)
- "key_content": the main content, copied literally
- "tags": a list of 3 to 5 keywords about the topic of the content, not about its format or source
- "doubtful_fields": a list with the names of the fields that contain [?], or an empty list

Return only the JSON object, without markdown code fences and with no text before or after it."""


def read_screenshot(path):
    """Read a screenshot, convert it to JPEG (much lighter than PNG) and return it as base64 text with its media type."""

    path = Path(path)
    image = Image.open(path).convert("RGB")
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=90)
    image_data = base64.standard_b64encode(buffer.getvalue()).decode("utf-8")
    return image_data, "image/jpeg"


def extract_card(model, image_data, media_type):
    """Send a screenshot to the chosen model and return the card as a dict."""
    # Message definition (OpenAI format, which LiteLLM translates for each provider)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": [
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:{media_type};base64,{image_data}"},
                },
                {"type": "text", "text": CARD_INSTRUCTION},
            ],
        },
    ]

    # Calls the model
    response = completion(
        model=model,
        max_tokens=4000,
        messages=messages,
    )

     # Validates the JSON text against the card shape and returns a ScreenshotCard
    return ScreenshotCard.model_validate_json(response.choices[0].message.content)

def screenshot_to_card(path, model):
    """Reads a screenshot and returns its card as a dict."""
    image_data, media_type = read_screenshot(path)
    card = extract_card(model, image_data, media_type)
    return card.model_dump()

def error_message(e):
    """Turns a known error into a short message for the user."""
    for error_type, message in ERROR_MESSAGES.items():
        if isinstance(e, error_type):
            return f"{message}: {e}"
    return str(e)

def main():
    # Loads environment
    load_dotenv()

    # Chooses the model (LiteLLM format: provider/model)
    model = "gemini/gemini-3.8-flash"

    # Read the screenshot and extract its card
    image_path = Path("eval/screenshots/captura_37.png")

    try:
        card = screenshot_to_card(image_path, model)
        # Print the card as readable JSON
        print(json.dumps(card, indent=2, ensure_ascii=False))

    except tuple(ERROR_MESSAGES) as e:
        # qué hacer si falla con ese error
        print(error_message(e))
