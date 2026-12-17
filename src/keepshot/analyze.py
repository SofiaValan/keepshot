# Load libraries
from dotenv import load_dotenv
import anthropic
import base64
from pathlib import Path
import mimetypes
import json

# Define system prompt & card instruction
SYSTEM_PROMPT = """You are keepshot, a screenshot manager. Your job is to extract the main content of each screenshot (the content that made the user take it) and turn it into a card with fixed fields.

Rules:
- Focus only on the main content. Ignore the app interface (buttons, menus, status bar), engagement data (likes, reactions, comment counts), ads, subtitles of what someone is saying in a video, and any other post or item that is not part of the main content, even if it is fully visible.
- Copy the key content literally, in its original language. Do not summarize, translate, interpret or add opinions.
- Never invent information. If you cannot read something clearly, write what you can and add [?] right after it.
- If a field does not apply or is not visible, write "n/a".
- Write the title and the tags in English.
- End with a line "Doubtful fields:" listing the fields that contain [?], or "none"."""

CARD_INSTRUCTION = """Extract the card from this screenshot and return it as a JSON object with exactly these keys:
- "type": what kind of content it is, in one or two words (e.g. list, template, recipe, product, address, event)
- "title": one line that identifies it
- "source": the app or website it comes from (you can infer it from the interface; add [?] if you are not sure)
- "author": only the name or handle of who published it, nothing else (write the @ only if the handle is shown)
- "key_content": the main content, copied literally
- "tags": a list of 3 to 5 keywords about the topic of the content, not about its format or source
- "doubtful_fields": a list with the names of the fields that contain [?], or an empty list

Return only the JSON object, without markdown code fences and with no text before or after it."""


def read_screenshot(path):
    """Read a screenshot and return it as base64 text with its media type."""
    image_data = base64.standard_b64encode(path.read_bytes()).decode("utf-8")
    media_type, _ = mimetypes.guess_type(path)
    return image_data, media_type


def extract_card(client, image_data, media_type):
    """Send a screenshot to Claude and return the card as text."""
    # Message definition
    messages = [
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {"type": "base64", "media_type": media_type, "data": image_data},
                },
                {"type": "text", "text": CARD_INSTRUCTION},
            ],
        }
    ]

    # Calls the model
    response = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=2000,
        system=SYSTEM_PROMPT,
        messages=messages,
    )
    # Return only the text block (the response can also include thinking blocks)
    for block in response.content:
        if block.type == "text":
            # Transforms the JSON text into a Python dict
            return json.loads(block.text)

def main():
    # Loads environment
    load_dotenv()

    # Creates the client and saves it to use it later
    client = anthropic.Anthropic()

    # Read the screenshot and extract its card
    image_path = Path("local_samples/accelerators.jpg")
    image_data, media_type = read_screenshot(image_path)
    card = extract_card(client, image_data, media_type)

    # Print the response with clear JSON format
    print(json.dumps(card, indent=2, ensure_ascii=False))
