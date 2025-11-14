"""
Podcast Generation Service
Converts Q&A into engaging podcast-style audio content
"""

import os
import logging
from typing import Optional, Dict, Any, List
from pathlib import Path
from datetime import datetime
import json
import hashlib

try:
    from google.cloud import texttospeech
    TTS_AVAILABLE = True
except ImportError:
    TTS_AVAILABLE = False
    logging.warning("Google Text-to-Speech not available. Install google-cloud-texttospeech.")

logger = logging.getLogger(__name__)


class PodcastGenerator:
    """Generate podcast-style audio from Q&A content"""

    def __init__(self, output_dir: str = "./data/podcasts"):
        """
        Initialize podcast generator

        Args:
            output_dir: Directory to save generated podcast files
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.client = None
        if TTS_AVAILABLE:
            try:
                # Initialize Google Cloud TTS client
                # Requires GOOGLE_APPLICATION_CREDENTIALS env var
                self.client = texttospeech.TextToSpeechClient()
                logger.info("Google TTS client initialized")
            except Exception as e:
                logger.warning(f"Could not initialize TTS client: {e}")

        # Voice configurations for different speakers
        self.voices = {
            "host": {
                "language_code": "en-US",
                "name": "en-US-Neural2-J",  # Male voice
                "ssml_gender": texttospeech.SsmlVoiceGender.MALE if TTS_AVAILABLE else None
            },
            "expert": {
                "language_code": "en-US",
                "name": "en-US-Neural2-F",  # Female voice
                "ssml_gender": texttospeech.SsmlVoiceGender.FEMALE if TTS_AVAILABLE else None
            }
        }

    def _create_podcast_script(
        self,
        question: str,
        answer: str,
        style: str = "conversational"
    ) -> List[Dict[str, str]]:
        """
        Create a podcast script with multiple speakers

        Args:
            question: User's question
            answer: AI's answer
            style: 'conversational', 'interview', or 'presentation'

        Returns:
            List of dialogue segments with speaker and text
        """
        script = []

        if style == "conversational":
            # Two-person conversation style
            script.append({
                "speaker": "host",
                "text": f"Welcome back! We have an interesting question today: {question}"
            })

            # Break answer into conversational chunks
            sentences = answer.split('. ')
            for i, sentence in enumerate(sentences):
                if not sentence.strip():
                    continue

                speaker = "expert" if i % 2 == 0 else "host"
                script.append({
                    "speaker": speaker,
                    "text": sentence.strip() + ('.' if not sentence.endswith('.') else '')
                })

            script.append({
                "speaker": "host",
                "text": "Great insights! Thanks for tuning in."
            })

        elif style == "interview":
            # Interview style
            script.append({
                "speaker": "host",
                "text": f"Today's question is: {question}"
            })
            script.append({
                "speaker": "host",
                "text": "Let's hear from our expert."
            })
            script.append({
                "speaker": "expert",
                "text": answer
            })
            script.append({
                "speaker": "host",
                "text": "Thank you for that detailed explanation!"
            })

        else:  # presentation
            # Single speaker presentation
            script.append({
                "speaker": "expert",
                "text": f"Today's topic: {question}"
            })
            script.append({
                "speaker": "expert",
                "text": answer
            })
            script.append({
                "speaker": "expert",
                "text": "Thank you for listening!"
            })

        return script

    def generate_podcast(
        self,
        question: str,
        answer: str,
        style: str = "conversational",
        filename: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Generate a podcast audio file from Q&A

        Args:
            question: User's question
            answer: AI's answer
            style: Podcast style ('conversational', 'interview', 'presentation')
            filename: Optional custom filename

        Returns:
            {
                "audio_file": Path to audio file,
                "duration_seconds": Estimated duration,
                "script": Podcast script,
                "metadata": Additional metadata
            }
        """
        if not self.client:
            logger.warning("TTS client not available, generating mock podcast")
            return self._generate_mock_podcast(question, answer, style, filename)

        try:
            # Create podcast script
            script = self._create_podcast_script(question, answer, style)

            # Generate audio segments
            audio_segments = []
            total_duration = 0

            for segment in script:
                speaker = segment["speaker"]
                text = segment["text"]

                # Configure voice
                voice = texttospeech.VoiceSelectionParams(
                    language_code=self.voices[speaker]["language_code"],
                    name=self.voices[speaker]["name"],
                    ssml_gender=self.voices[speaker]["ssml_gender"]
                )

                # Configure audio
                audio_config = texttospeech.AudioConfig(
                    audio_encoding=texttospeech.AudioEncoding.MP3,
                    speaking_rate=1.0,  # Normal speed
                    pitch=0.0
                )

                # Synthesize speech
                synthesis_input = texttospeech.SynthesisInput(text=text)
                response = self.client.synthesize_speech(
                    input=synthesis_input,
                    voice=voice,
                    audio_config=audio_config
                )

                audio_segments.append(response.audio_content)

                # Estimate duration (rough: 150 words per minute)
                word_count = len(text.split())
                duration = (word_count / 150) * 60
                total_duration += duration

            # Combine audio segments (simple concatenation)
            combined_audio = b''.join(audio_segments)

            # Generate filename if not provided
            if not filename:
                # Create hash-based filename
                content_hash = hashlib.md5(
                    f"{question}{answer}".encode()
                ).hexdigest()[:8]
                timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
                filename = f"podcast_{timestamp}_{content_hash}.mp3"

            # Save to file
            output_path = self.output_dir / filename
            with open(output_path, "wb") as f:
                f.write(combined_audio)

            logger.info(f"Podcast generated: {output_path}")

            return {
                "audio_file": str(output_path),
                "duration_seconds": int(total_duration),
                "script": script,
                "metadata": {
                    "question": question,
                    "style": style,
                    "created_at": datetime.utcnow().isoformat(),
                    "file_size_bytes": len(combined_audio)
                }
            }

        except Exception as e:
            logger.error(f"Podcast generation failed: {str(e)}")
            return None

    def _generate_mock_podcast(
        self,
        question: str,
        answer: str,
        style: str,
        filename: Optional[str]
    ) -> Dict[str, Any]:
        """Generate mock podcast metadata when TTS is unavailable"""
        script = self._create_podcast_script(question, answer, style)

        # Estimate duration based on text length
        total_words = sum(len(seg["text"].split()) for seg in script)
        duration = int((total_words / 150) * 60)  # 150 words per minute

        if not filename:
            content_hash = hashlib.md5(
                f"{question}{answer}".encode()
            ).hexdigest()[:8]
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            filename = f"podcast_{timestamp}_{content_hash}.mp3"

        output_path = self.output_dir / filename

        # Save script as JSON (mock)
        script_path = output_path.with_suffix('.json')
        with open(script_path, 'w') as f:
            json.dump({
                "question": question,
                "answer": answer,
                "script": script,
                "style": style
            }, f, indent=2)

        return {
            "audio_file": str(output_path),
            "duration_seconds": duration,
            "script": script,
            "metadata": {
                "question": question,
                "style": style,
                "created_at": datetime.utcnow().isoformat(),
                "mock": True,
                "script_file": str(script_path)
            }
        }

    def generate_suggested_podcasts(
        self,
        qa_pairs: List[Dict[str, str]],
        style: str = "conversational"
    ) -> List[Dict[str, Any]]:
        """
        Generate podcasts for a list of suggested Q&A pairs

        Args:
            qa_pairs: List of {"question": str, "answer": str} dicts
            style: Podcast style

        Returns:
            List of podcast metadata dicts
        """
        results = []

        for qa in qa_pairs:
            result = self.generate_podcast(
                question=qa["question"],
                answer=qa["answer"],
                style=style
            )
            if result:
                results.append(result)

        logger.info(f"Generated {len(results)} suggested podcasts")
        return results


class InteractivePodcast:
    """Handle interactive podcast features with user participation"""

    def __init__(self, podcast_generator: PodcastGenerator):
        self.generator = podcast_generator
        self.active_sessions: Dict[str, Dict[str, Any]] = {}

    def start_session(
        self,
        session_id: str,
        initial_question: str,
        initial_answer: str
    ) -> Dict[str, Any]:
        """
        Start an interactive podcast session

        Args:
            session_id: Unique session identifier
            initial_question: Starting question
            initial_answer: Initial answer

        Returns:
            Session metadata
        """
        # Generate initial podcast
        podcast = self.generator.generate_podcast(
            question=initial_question,
            answer=initial_answer,
            style="conversational"
        )

        # Create session
        self.active_sessions[session_id] = {
            "started_at": datetime.utcnow(),
            "conversation_history": [
                {"role": "user", "content": initial_question},
                {"role": "assistant", "content": initial_answer}
            ],
            "podcasts": [podcast] if podcast else [],
            "is_active": True
        }

        return {
            "session_id": session_id,
            "initial_podcast": podcast,
            "status": "active"
        }

    def add_follow_up(
        self,
        session_id: str,
        question: str,
        answer: str
    ) -> Optional[Dict[str, Any]]:
        """
        Add a follow-up question to the podcast session

        Args:
            session_id: Session ID
            question: Follow-up question
            answer: Answer to follow-up

        Returns:
            New podcast segment or None
        """
        if session_id not in self.active_sessions:
            logger.error(f"Session {session_id} not found")
            return None

        session = self.active_sessions[session_id]

        # Add to conversation history
        session["conversation_history"].extend([
            {"role": "user", "content": question},
            {"role": "assistant", "content": answer}
        ])

        # Generate podcast for follow-up
        podcast = self.generator.generate_podcast(
            question=f"Follow-up: {question}",
            answer=answer,
            style="conversational"
        )

        if podcast:
            session["podcasts"].append(podcast)

        return podcast

    def end_session(self, session_id: str) -> bool:
        """End an interactive podcast session"""
        if session_id in self.active_sessions:
            self.active_sessions[session_id]["is_active"] = False
            self.active_sessions[session_id]["ended_at"] = datetime.utcnow()
            return True
        return False

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session data"""
        return self.active_sessions.get(session_id)
