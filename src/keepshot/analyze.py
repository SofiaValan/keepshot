def main():
    # Load libraries
    from dotenv import load_dotenv
    import anthropic
    import base64
    from pathlib import Path
    import mimetypes

    # Define system prompt & card instruction
    SYSTEM_PROMPT = """You are keepshot, a screenshot manager. Your job is to extract the main content of each screenshot (the content that made the user take it) and turn it into a card with fixed fields.

    Rules:
    - Focus only on the main content. Ignore the app interface (buttons, menus, status bar), engagement data (likes, reactions, comment counts), ads, subtitles of what someone is saying in a video, and any other post or item that is not part of the main content, even if it is fully visible.
    - Copy the key content literally, in its original language. Do not summarize, translate, interpret or add opinions.
    - Never invent information. If you cannot read something clearly, write what you can and add [?] right after it.
    - If a field does not apply or is not visible, write "n/a".
    - Write the title and the tags in English.
    - End with a line "Doubtful fields:" listing the fields that contain [?], or "none"."""

    CARD_INSTRUCTION = """Extract the card from this screenshot with these fields:
    - Type: what kind of content it is, in one or two words (e.g. list, template, recipe, product, address, event)
    - Title: one line that identifies it
    - Source: the app or website it comes from (you can infer it from the interface; add [?] if you are not sure)
    - Author: only the name or handle of who published it, nothing else (write the @ only if the handle is shown)
    - Key content: the main content, copied literally
    - Tags: 3 to 5 keywords about the topic of the content, not about its format or source"""

    # Loads environment
    load_dotenv()

    # Read the screenshot and encode it as base64 text (the API only accepts text)
    image_path = Path("local_samples/accelerators.jpg")
    image_data = base64.standard_b64encode(image_path.read_bytes()).decode("utf-8")
    media_type, _ = mimetypes.guess_type(image_path)
    
    # Creates the client and saves it to use it later
    client = anthropic.Anthropic()

    # Message definition
    messages=[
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
        system= SYSTEM_PROMPT,
        messages=messages,
    )

    # Print the response
    for block in response.content:
        if block.type == "text":
            print(block.text)