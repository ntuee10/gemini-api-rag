# YouTube Channel RAG Tool

A powerful Retrieval-Augmented Generation (RAG) tool that allows you to chat with any YouTube channel's video transcripts using Google's Gemini API File Search and Apify.

## Features

- 🎥 **Scrape YouTube Channels**: Extract videos from any YouTube channel with their transcripts/subtitles
- 📝 **Automatic Transcript Processing**: Converts video subtitles into structured text files
- 🔍 **Gemini File Search**: Uses Google's state-of-the-art RAG system for accurate information retrieval
- 💬 **Interactive Chat**: Ask questions about video content and get grounded, citation-backed answers
- 🎨 **Beautiful CLI**: Rich terminal interface with progress indicators and formatted output

## How It Works

1. **Scrape**: The tool uses Apify's YouTube scraper to fetch video metadata and subtitles from a channel
2. **Process**: Creates individual transcript files for each video with title, URL, and full transcript
3. **Index**: Uploads all transcripts to Gemini API File Search, which automatically chunks, embeds, and indexes the content
4. **Chat**: Provides an interactive chat interface where you can ask questions about the videos

## Prerequisites

- Python 3.8 or higher
- A [Google Gemini API key](https://aistudio.google.com/app/apikey)
- An [Apify API token](https://console.apify.com/account/integrations)

## Installation

1. **Clone the repository** (or download the files):
   ```bash
   git clone <your-repo-url>
   cd gemini-api-rag
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**:
   ```bash
   cp .env.example .env
   ```

4. **Edit the `.env` file** and add your API keys:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   APIFY_API_TOKEN=your_apify_api_token_here
   ```

## Usage

Run the tool:

```bash
python youtube_rag.py
```

You'll be prompted to enter:
1. **YouTube Channel URL**: The full URL of the channel (e.g., `https://www.youtube.com/@channelname`)
2. **Number of videos**: How many videos to scrape from newest to oldest

The tool will then:
- Scrape the channel
- Save transcripts to the `transcripts/` directory
- Create a Gemini File Search store
- Upload and index all transcripts
- Open an interactive chat interface

### Example Questions to Ask

- "What are the main topics covered in these videos?"
- "Summarize the video about [specific topic]"
- "What did the creator say about [topic]?"
- "Which video discusses [specific subject]?"
- "Give me a list of all videos about [theme]"

## Chat Commands

- Type your question to query the video transcripts
- Type `quit`, `exit`, or `q` to end the chat session
- Press `Ctrl+C` to force quit at any time

## Features & Benefits

### Gemini File Search Benefits
- **Free storage and query-time embedding**: You only pay for indexing ($0.15 per 1M tokens)
- **Automatic chunking**: Optimal splitting strategy handled automatically
- **Smart retrieval**: Uses Google's latest embedding model with vector search
- **Citations included**: Responses reference specific source documents
- **Large capacity**: Each file up to 100MB, 10 stores per project, 1GB total on free tier

### Apify YouTube Scraper Benefits
- **Comprehensive data**: Extracts titles, descriptions, metadata, and subtitles
- **Multiple formats**: Supports SRT, WEBVTT, XML, and plain text
- **Auto-generated & manual**: Gets both types of subtitles when available
- **Channel scraping**: Efficiently scrapes from newest to oldest videos

## Project Structure

```
gemini-api-rag/
├── youtube_rag.py         # Main application script
├── requirements.txt       # Python dependencies
├── .env.example          # Environment variables template
├── .env                  # Your API keys (git-ignored)
├── .gitignore           # Git ignore rules
├── README.md            # This file
└── transcripts/         # Directory for saved transcripts (created automatically)
```

## Limitations & Notes

- **Transcripts required**: Videos without subtitles/transcripts will be skipped
- **API costs**:
  - Apify: Free tier available, check [pricing](https://apify.com/pricing)
  - Gemini: $0.15 per 1M tokens for indexing (storage and queries are free)
- **Rate limits**: Both APIs have rate limits - the tool includes basic error handling
- **Language support**: Works best with videos that have English transcripts
- **Video count**: Recommended to start with 10-20 videos for testing

## Troubleshooting

### No transcripts found
- Ensure the videos have subtitles/closed captions enabled
- Check that the channel URL is correct
- Try with a different channel that you know has subtitles

### API errors
- Verify your API keys are correct in the `.env` file
- Check your API quotas and limits
- Ensure you have internet connectivity

### Installation issues
- Make sure you have Python 3.8 or higher: `python3 --version`
- Try installing dependencies with: `pip install --upgrade -r requirements.txt`
- Use a virtual environment to avoid conflicts

## Advanced Usage

### Using Different Gemini Models

You can modify the model used in `youtube_rag.py` at line 250:

```python
model = "models/gemini-2.0-flash-001"  # Fast and efficient
# or
model = "models/gemini-1.5-pro-002"    # More capable, slower
```

### Customizing Scraper Options

Edit the `scrape_youtube_channel` method to add more Apify options:

```python
run_input = {
    "startUrls": [{"url": channel_url}],
    "maxResults": max_videos,
    "searchType": "channel",
    "subtitles": True,
    "language": "en",  # Specific language
    # Add more options from Apify documentation
}
```

## API Documentation

- [Gemini API File Search Docs](https://ai.google.dev/gemini-api/docs/file-search)
- [Apify YouTube Scraper](https://apify.com/streamers/youtube-scraper)
- [Google Gemini API Docs](https://ai.google.dev/docs)
- [Apify API Documentation](https://docs.apify.com/api/v2)

## License

MIT License - feel free to use and modify as needed!

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Support

If you encounter issues:
1. Check the Troubleshooting section
2. Review the API documentation
3. Open an issue on GitHub with details about your problem

---

Built with Gemini API File Search and Apify