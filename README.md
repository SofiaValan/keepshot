# keepshot

**[Try keepshot](https://sofiavalan91-keepshot.hf.space)**

keepshot turns your phone screenshots into structured cards. Upload a screenshot and it extracts what matters into a card with a type, a short title, the source, the author, the key text and tags. The information is what counts, not the image: once you have the card, the screenshot can go.

## How to run

Requirements: [uv](https://docs.astral.sh/uv/) and an API key from Anthropic and/or Google (Gemini).

1. Clone the repo and install the dependencies:

   ```bash
   git clone https://github.com/SofiaValan/keepshot.git
   cd keepshot
   uv sync
   ```

2. Create a `.env` file in the project root with your keys:

   ```
   ANTHROPIC_API_KEY=your-key
   GEMINI_API_KEY=your-key
   ```

3. Start the app and open the local address it prints (usually http://127.0.0.1:7860):

   ```bash
   uv run keepshot-app
   ```

   Upload a screenshot, pick a model and get the card.

Models available: `anthropic/claude-haiku-5-5` and `gemini/gemini-3.8-flash` (via LiteLLM).

From the terminal, `uv run keepshot` runs the same extraction on the screenshot set in `analyze.py`.

## Evaluation

I labeled 58 of my own screenshots by hand and used them to adjust the prompt. Then I ran the final prompt once on 20 new screenshots it had never seen.

| Field | Haiku, 58 | Gemini, 58 | Haiku, 20 new |
|---|---|---|---|
| type | 92% | 90% | 70% |
| source | 97% | 86% | 95% |
| author | 95% | 91% | 85% |
| key_content (LLM judge) | 90% | 91% | 75% |
| tags (LLM judge) | 97% | 97% | 90% |
| Median time per screenshot | 4.0 s | 7.5 s | not measured |
| Cost per screenshot (January 2027) | $0.0009 | $0.0099 | $0.0010 |

On the 58 screenshots, type, source and author are the average of 3 runs per model. key_content and tags come from one run.

- **Model choice:** Haiku is the default. Quality is similar. However, it costs about 11 times less, and it is almost twice as fast.
- **LLM judge:** key_content and tags have no single right answer, so another model (Claude Sonnet) scores them. To check whether I could trust it, I first scored 15 cards by hand: we agreed on 14 of 15 for both fields. For title, we only agreed on 11 of 15, so I left it out of the table.
- **What fails:** new screenshots score lower. The main causes are content with no type of its own (language practice texts) and reels where the important part is an overlay on the video.
