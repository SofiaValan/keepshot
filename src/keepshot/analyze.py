def main():
    # Load libraries
    from dotenv import load_dotenv
    import anthropic

    # Loads environment
    load_dotenv()
    
    # Creates the client and saves it to use it later
    client = anthropic.Anthropic()

    # Calls the model
    response = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=1000,
        system="Eres un asistente que responde en español, de forma breve.",
        messages=[
            {"role": "user", "content": "Cómo se hace la tortilla de patatas"},
        ],
    )

    # Print the response
    print(response.content[0].text)