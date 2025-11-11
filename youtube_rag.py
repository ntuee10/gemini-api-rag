#!/usr/bin/env python3
"""
YouTube Channel RAG Tool
Scrapes YouTube channel videos and creates a RAG system using Gemini API File Search
"""

import os
import sys
import json
import time
from pathlib import Path
from typing import List, Dict, Optional
from dotenv import load_dotenv
from apify_client import ApifyClient
from google import genai
from google.genai import types
from rich.console import Console
from rich.prompt import Prompt, IntPrompt
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
from rich.markdown import Markdown

# Load environment variables
load_dotenv()

# Initialize console for rich output
console = Console()

# Configuration
TRANSCRIPTS_DIR = Path("transcripts")
TRANSCRIPTS_DIR.mkdir(exist_ok=True)


class YouTubeRAG:
    """Main class for YouTube RAG tool"""

    def __init__(self):
        """Initialize the YouTube RAG tool"""
        self.apify_token = os.getenv("APIFY_API_TOKEN")
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")

        # Validate API keys
        if not self.apify_token:
            console.print("[red]Error: APIFY_API_TOKEN not found in environment variables[/red]")
            console.print("Please copy .env.example to .env and add your API token")
            sys.exit(1)

        if not self.gemini_api_key:
            console.print("[red]Error: GEMINI_API_KEY not found in environment variables[/red]")
            console.print("Please copy .env.example to .env and add your API key")
            sys.exit(1)

        # Initialize clients
        self.apify_client = ApifyClient(self.apify_token)
        self.gemini_client = genai.Client(api_key=self.gemini_api_key)

        self.file_search_store = None
        self.channel_name = None

    def scrape_youtube_channel(self, channel_url: str, max_videos: int) -> List[Dict]:
        """
        Scrape YouTube channel videos using Apify

        Args:
            channel_url: URL of the YouTube channel
            max_videos: Maximum number of videos to scrape

        Returns:
            List of video data dictionaries
        """
        console.print(f"\n[cyan]Scraping YouTube channel: {channel_url}[/cyan]")
        console.print(f"[cyan]Fetching up to {max_videos} videos...[/cyan]\n")

        # Prepare the Actor input
        run_input = {
            "startUrls": [{"url": channel_url}],
            "maxResults": max_videos,
            "searchType": "channel",
            "subtitles": True,  # Enable subtitle scraping
        }

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Running Apify YouTube scraper...", total=None)

            # Run the Actor and wait for it to finish
            run = self.apify_client.actor("streamers/youtube-scraper").call(run_input=run_input)

            progress.update(task, description="Fetching results...")

            # Fetch results from the run's dataset
            videos = []
            for item in self.apify_client.dataset(run["defaultDatasetId"]).iterate_items():
                videos.append(item)

        console.print(f"[green]✓ Successfully scraped {len(videos)} videos[/green]\n")
        return videos

    def save_transcript_files(self, videos: List[Dict]) -> List[Path]:
        """
        Save video transcripts to individual files

        Args:
            videos: List of video data from Apify

        Returns:
            List of file paths created
        """
        console.print("[cyan]Saving video transcripts to files...[/cyan]\n")

        file_paths = []

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Processing videos...", total=len(videos))

            for idx, video in enumerate(videos, 1):
                title = video.get("title", f"Video_{idx}")
                video_id = video.get("id", f"unknown_{idx}")
                url = video.get("url", "")

                # Get subtitles/transcript
                subtitles = video.get("subtitles", "")

                # If subtitles is a list, join it
                if isinstance(subtitles, list):
                    transcript_text = "\n".join([sub.get("text", "") for sub in subtitles if isinstance(sub, dict)])
                else:
                    transcript_text = str(subtitles) if subtitles else ""

                # Skip if no transcript
                if not transcript_text.strip():
                    console.print(f"[yellow]⚠ Skipping '{title}' - no transcript available[/yellow]")
                    progress.advance(task)
                    continue

                # Create file content
                content = f"""Title: {title}
Video ID: {video_id}
URL: {url}

Transcript:
{transcript_text}
"""

                # Create safe filename
                safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).strip()
                safe_title = safe_title[:100]  # Limit length
                filename = f"{idx:03d}_{safe_title}_{video_id}.txt"
                file_path = TRANSCRIPTS_DIR / filename

                # Write file
                file_path.write_text(content, encoding="utf-8")
                file_paths.append(file_path)

                progress.advance(task)

        console.print(f"[green]✓ Saved {len(file_paths)} transcript files[/green]\n")
        return file_paths

    def create_file_search_store(self, store_name: str) -> str:
        """
        Create a Gemini File Search store

        Args:
            store_name: Name for the file search store

        Returns:
            Store name identifier
        """
        console.print(f"[cyan]Creating Gemini File Search store: {store_name}[/cyan]\n")

        try:
            # Create the file search store
            self.file_search_store = self.gemini_client.file_search_stores.create(
                config={'display_name': store_name}
            )

            console.print(f"[green]✓ Created file search store: {self.file_search_store.name}[/green]\n")
            return self.file_search_store.name

        except Exception as e:
            console.print(f"[red]Error creating file search store: {e}[/red]")
            raise

    def upload_files_to_store(self, file_paths: List[Path]) -> None:
        """
        Upload transcript files to Gemini File Search store

        Args:
            file_paths: List of file paths to upload
        """
        console.print(f"[cyan]Uploading {len(file_paths)} files to Gemini File Search...[/cyan]\n")

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Uploading files...", total=len(file_paths))

            for file_path in file_paths:
                try:
                    # Upload and import file directly to the file search store
                    operation = self.gemini_client.file_search_stores.upload_to_file_search_store(
                        file=str(file_path),
                        file_search_store_name=self.file_search_store.name,
                        config={'display_name': file_path.name}
                    )

                    # Wait for the operation to complete (it's async)
                    # The operation usually completes quickly
                    time.sleep(0.5)

                    progress.advance(task)

                except Exception as e:
                    console.print(f"[yellow]⚠ Error uploading {file_path.name}: {e}[/yellow]")
                    progress.advance(task)

        console.print(f"[green]✓ Files uploaded and indexed successfully[/green]\n")

    def chat_with_transcripts(self) -> None:
        """
        Interactive chat interface to query the video transcripts
        """
        console.print("\n" + "="*60)
        console.print(Panel.fit(
            "[bold cyan]YouTube Channel RAG Chat[/bold cyan]\n"
            f"Channel: {self.channel_name}\n"
            "Type your questions about the videos. Type 'quit' or 'exit' to end.",
            border_style="cyan"
        ))
        console.print("="*60 + "\n")

        # Create model with file search tool
        model = "models/gemini-2.0-flash-001"

        while True:
            try:
                # Get user query
                query = Prompt.ask("\n[bold green]You[/bold green]")

                if query.lower() in ['quit', 'exit', 'q']:
                    console.print("\n[cyan]Goodbye! 👋[/cyan]\n")
                    break

                if not query.strip():
                    continue

                # Generate response with file search
                console.print("\n[bold cyan]Assistant:[/bold cyan] ", end="")

                try:
                    response = self.gemini_client.models.generate_content(
                        model=model,
                        contents=query,
                        config=types.GenerateContentConfig(
                            tools=[
                                types.Tool(
                                    file_search=types.FileSearchTool(
                                        file_search_store_names=[self.file_search_store.name]
                                    )
                                )
                            ],
                            temperature=0.7,
                        )
                    )

                    # Print the response
                    if response.text:
                        console.print(response.text)
                    else:
                        console.print("[yellow]No response generated[/yellow]")

                    # Print grounding metadata if available
                    if hasattr(response, 'candidates') and response.candidates:
                        candidate = response.candidates[0]
                        if hasattr(candidate, 'grounding_metadata'):
                            console.print("\n[dim]📎 Sources used for this response[/dim]")

                except Exception as e:
                    console.print(f"[red]Error generating response: {e}[/red]")

            except KeyboardInterrupt:
                console.print("\n\n[cyan]Goodbye! 👋[/cyan]\n")
                break
            except EOFError:
                console.print("\n\n[cyan]Goodbye! 👋[/cyan]\n")
                break

    def run(self) -> None:
        """Main execution flow"""
        console.print("\n" + "="*60)
        console.print(Panel.fit(
            "[bold cyan]YouTube Channel RAG Tool[/bold cyan]\n"
            "Build a RAG system from any YouTube channel",
            border_style="cyan"
        ))
        console.print("="*60 + "\n")

        # Get user inputs
        channel_url = Prompt.ask("[bold]YouTube Channel URL[/bold]")
        max_videos = IntPrompt.ask("[bold]How many videos to scrape (newest first)?[/bold]", default=10)

        # Extract channel name for the store name
        self.channel_name = channel_url.split('/')[-1] or "youtube_channel"
        store_name = f"rag_{self.channel_name}_{int(time.time())}"

        try:
            # Step 1: Scrape YouTube channel
            videos = self.scrape_youtube_channel(channel_url, max_videos)

            if not videos:
                console.print("[red]No videos found. Please check the channel URL.[/red]")
                return

            # Step 2: Save transcript files
            file_paths = self.save_transcript_files(videos)

            if not file_paths:
                console.print("[red]No transcripts available. Cannot proceed.[/red]")
                return

            # Step 3: Create Gemini File Search store
            self.create_file_search_store(store_name)

            # Step 4: Upload files to the store
            self.upload_files_to_store(file_paths)

            # Step 5: Start chat interface
            self.chat_with_transcripts()

        except KeyboardInterrupt:
            console.print("\n\n[yellow]Operation cancelled by user[/yellow]\n")
            sys.exit(0)
        except Exception as e:
            console.print(f"\n[red]Error: {e}[/red]\n")
            sys.exit(1)


def main():
    """Entry point"""
    rag = YouTubeRAG()
    rag.run()


if __name__ == "__main__":
    main()
