# Import libraries
import base64
import json
import mimetypes
import time
from pathlib import Path
from io import BytesIO

from PIL import Image
from dotenv import load_dotenv
from litellm import completion, AuthenticationError, NotFoundError, RateLimitError, APIConnectionError, completion_cost
from pydantic import BaseModel, field_validator, ValidationError

# Allowed card types (single source for the prompt and the validation)
CARD_TYPES = {
    "list": "several separate items you could look up one by one by their name (books, accelerators, startups, hackathons, questions to pick from)",
    "content_template": "a text or structure to copy and reuse, usually with blanks to fill in (post formats, message templates)",
    "profile": "the profile of a person or a company",
    "product": "something for sale (clothes, cosmetics, objects), on a shop page or in a post",
    "event": "a single event with a date and a place",
    "ai_prompt": "a text meant to be pasted into an AI",
    "book": "a single book",
    "article": "a text whose main content is one argument, opinion, story or explanation written as prose (a post, a comment, a paper); if the main content is a list of items, a template, a prompt, a tool, a product or an opportunity, use that type instead",
    "podcast": "a single podcast episode",
    "tool": "a ready-to-use tool, kit or system (a repo, a Notion template, a pack of agents for an AI, an app)",
    "opportunity": "a single call you can apply to (call for papers, grant, fellowship, volunteering); a list of several opportunities is a list",
    "other": "anything that does not fit the types above",
}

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
- Write the title and the tags in English."""

CARD_INSTRUCTION = f"""Extract the card from this screenshot and return it as a JSON object with exactly these keys:
- "type": what kind of content it is, one of:
{chr(10).join(f'  - {name}: {definition}' for name, definition in CARD_TYPES.items())}
- "title": one line that identifies it
- "source": the app or website where it was seen, written as its name, not its domain (for example "Notion", not "app.notion.com"). The user saves screenshots from Instagram, LinkedIn, Substack, Notion, Google, Amazon and shop websites, never from Threads or TikTok. You can infer it from the interface; add [?] if you are not sure. If it cannot be known, write "n/a" and do not guess a brand. Never write a browser name (Chrome, Safari) as the source.
- "author": only the name or handle of the person or account that published it, not the name of a show, book or brand inside the content (write the @ only if the handle is shown)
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

def call_model(model, messages):
    """Sends the messages to the model and returns its JSON answer as text, and the usage as a dict."""
    # Calls the model

    start = time.perf_counter()
    response = completion(
        model=model,
        max_tokens=4000,
        messages=messages,
    )

    latency = time.perf_counter() - start

    # Keeps only the JSON object, in case the model adds text before or after it
    text = response.choices[0].message.content
    json_text = text[text.find("{"): text.rfind("}") + 1]

    # Collects the tokens and the cost of this call, to measure how much each screenshot costs
    usage = {
        "input_tokens": response.usage.prompt_tokens,
        "output_tokens": response.usage.completion_tokens,
        "cost_usd": completion_cost(completion_response=response),
        "latency_s": latency,
    }
    return json_text, usage

def extract_card(model, image_data, media_type):
    """Sends a screenshot to the chosen model and returns its card (a ScreenshotCard) and the usage as a dict."""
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

    # Calls the model and gets its JSON answer and the usage
    json_text, usage = call_model(model, messages)
    
    # Validates the JSON text against the card shape and returns a ScreenshotCard
    return ScreenshotCard.model_validate_json(json_text), usage

def screenshot_to_card(path, model):
    """Reads a screenshot and returns its card and usage as a dict."""
    image_data, media_type = read_screenshot(path)
    card, usage = extract_card(model, image_data, media_type)
    return card.model_dump(), usage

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
    model = "anthropic/claude-haiku-5-5"

    # Read the screenshot and extract its card
    image_path = Path("eval/screenshots/captura_37.png")

    try:
        card, _ = screenshot_to_card(image_path, model)
        # Print the card as readable JSON
        print(json.dumps(card, indent=2, ensure_ascii=False))

    except tuple(ERROR_MESSAGES) as e:
        # qué hacer si falla con ese error
        print(error_message(e))
