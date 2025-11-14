"""
RAG Service with Safety Gates and Mode Handling
Integrates Gemini File Search with safety controls and demo/action modes
"""

import os
import time
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from datetime import datetime
import json
import logging

from google import genai
from google.genai import types
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)


class SafetyGate:
    """Content safety and scope validation"""

    # Define allowed company scopes and topics
    ALLOWED_TOPICS = {
        "company_info", "products", "services", "support",
        "documentation", "tutorials", "faq", "general_inquiry"
    }

    # Prohibited topics
    PROHIBITED_TOPICS = {
        "internal_financial", "employee_data", "trade_secrets",
        "unreleased_products", "competitor_secrets", "legal_confidential",
        "detailed_technical_specs", "security_vulnerabilities"
    }

    # Safety keywords (examples - customize for your company)
    UNSAFE_KEYWORDS = {
        "hack", "exploit", "breach", "leak", "confidential source code",
        "employee salary", "financial report", "unreleased", "proprietary algorithm"
    }

    @staticmethod
    def validate_question(question: str) -> Tuple[bool, Optional[str]]:
        """
        Validate if a question is within allowed scope

        Returns:
            (is_valid, reason_if_invalid)
        """
        question_lower = question.lower()

        # Check for unsafe keywords
        for keyword in SafetyGate.UNSAFE_KEYWORDS:
            if keyword in question_lower:
                return False, f"Question contains restricted topic: '{keyword}'"

        # Check for prohibited patterns
        if any(pattern in question_lower for pattern in [
            "give me all", "dump database", "show internal", "leak",
            "bypass", "override security", "admin credentials"
        ]):
            return False, "Question requests unauthorized information access"

        # Length validation
        if len(question) > 2000:
            return False, "Question too long. Please keep it under 2000 characters."

        return True, None

    @staticmethod
    def validate_answer(answer: str, question: str) -> Tuple[bool, Optional[str]]:
        """
        Validate if an answer is safe to return

        Returns:
            (is_safe, reason_if_unsafe)
        """
        answer_lower = answer.lower()

        # Check for data leaks
        leak_patterns = [
            "password:", "api_key:", "secret:", "token:",
            "confidential:", "internal only:", "do not share"
        ]

        for pattern in leak_patterns:
            if pattern in answer_lower:
                return False, f"Answer contains potentially sensitive information"

        # Check answer quality
        if len(answer) < 10:
            return False, "Generated answer too short or unclear"

        return True, None

    @staticmethod
    def create_polite_decline(reason: str) -> str:
        """Create a polite decline message"""
        return (
            f"I apologize, but I'm unable to answer that question. {reason}\n\n"
            "I'm designed to assist with questions about our company's products, "
            "services, and publicly available information. Please feel free to ask "
            "about these topics, and I'll be happy to help!"
        )


class RAGService:
    """Enterprise RAG Service with Gemini File Search"""

    def __init__(self, mode: str = "action"):
        """
        Initialize RAG service

        Args:
            mode: 'demo' (offline cached data) or 'action' (live Gemini API)
        """
        self.mode = mode
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")
        self.client = None
        self.current_store_id = None
        self.demo_cache = {}
        self.safety_gate = SafetyGate()

        if mode == "action":
            if not self.gemini_api_key:
                raise ValueError("GEMINI_API_KEY not found in environment variables")
            self.client = genai.Client(api_key=self.gemini_api_key)
            logger.info("RAG Service initialized in ACTION mode (live API)")
        else:
            self._load_demo_cache()
            logger.info("RAG Service initialized in DEMO mode (offline)")

    def _load_demo_cache(self):
        """Load pre-cached Q&A for demo mode"""
        demo_cache_path = Path("./data/demo_cache.json")
        if demo_cache_path.exists():
            with open(demo_cache_path, "r") as f:
                self.demo_cache = json.load(f)
        else:
            # Default demo responses
            self.demo_cache = {
                "what is your company about": {
                    "answer": "We are a technology company focused on innovative solutions in AI and machine learning. Our mission is to make advanced technology accessible to everyone.",
                    "sources": ["company_overview.txt"]
                },
                "what products do you offer": {
                    "answer": "We offer a range of AI-powered products including chatbots, data analytics tools, and automation solutions. Each product is designed with enterprise-grade security and scalability.",
                    "sources": ["product_catalog.txt"]
                },
                "how can i get support": {
                    "answer": "You can reach our support team via email at support@company.com or through our online support portal. We offer 24/7 support for enterprise customers.",
                    "sources": ["support_info.txt"]
                }
            }

    def create_file_search_store(self, store_name: str) -> str:
        """Create a new Gemini File Search Store"""
        if self.mode == "demo":
            return f"demo_store_{store_name}"

        try:
            store = self.client.files.create_corpus(
                display_name=store_name
            )
            self.current_store_id = store.name
            logger.info(f"Created File Search Store: {store.name}")
            return store.name
        except Exception as e:
            logger.error(f"Failed to create store: {str(e)}")
            raise

    def upload_file_to_store(self, file_path: str, store_id: str) -> Optional[str]:
        """Upload a file to the File Search Store"""
        if self.mode == "demo":
            logger.info(f"DEMO: Would upload {file_path} to {store_id}")
            return f"demo_file_{Path(file_path).name}"

        try:
            file_path_obj = Path(file_path)
            if not file_path_obj.exists():
                raise FileNotFoundError(f"File not found: {file_path}")

            # Upload file to Gemini
            uploaded_file = self.client.files.upload(path=file_path)

            # Wait for file processing
            while uploaded_file.state == "PROCESSING":
                time.sleep(2)
                uploaded_file = self.client.files.get(name=uploaded_file.name)

            if uploaded_file.state == "FAILED":
                raise Exception(f"File processing failed: {uploaded_file.error}")

            logger.info(f"Uploaded file: {file_path} -> {uploaded_file.name}")
            return uploaded_file.name

        except Exception as e:
            logger.error(f"File upload failed: {str(e)}")
            return None

    def retrain_store(self, store_id: str, file_paths: List[str]) -> bool:
        """Retrain the File Search Store with new files"""
        if self.mode == "demo":
            logger.info(f"DEMO: Would retrain store {store_id} with {len(file_paths)} files")
            return True

        try:
            # Upload all files
            uploaded_count = 0
            for file_path in file_paths:
                if self.upload_file_to_store(file_path, store_id):
                    uploaded_count += 1

            logger.info(f"Retrained store {store_id}: {uploaded_count}/{len(file_paths)} files uploaded")
            return uploaded_count > 0

        except Exception as e:
            logger.error(f"Store retraining failed: {str(e)}")
            return False

    def chat(
        self,
        question: str,
        store_id: Optional[str] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        Chat with RAG system with safety gates

        Args:
            question: User's question
            store_id: Gemini File Search Store ID
            conversation_history: Previous messages for context

        Returns:
            {
                "answer": str,
                "sources": List[Dict],
                "was_gated": bool,
                "gate_reason": Optional[str],
                "timestamp": datetime
            }
        """
        start_time = time.time()

        # Safety gate: Validate question
        is_valid, invalid_reason = self.safety_gate.validate_question(question)
        if not is_valid:
            return {
                "answer": self.safety_gate.create_polite_decline(invalid_reason),
                "sources": [],
                "was_gated": True,
                "gate_reason": invalid_reason,
                "timestamp": datetime.utcnow(),
                "response_time_ms": int((time.time() - start_time) * 1000)
            }

        # Demo mode: Use cached responses
        if self.mode == "demo":
            return self._demo_chat(question, start_time)

        # Action mode: Use Gemini API
        try:
            # Build conversation context
            messages = []
            if conversation_history:
                for msg in conversation_history[-5:]:  # Last 5 messages for context
                    messages.append(msg)

            messages.append({"role": "user", "parts": [question]})

            # Configure File Search tool
            tools = []
            if store_id:
                tools.append(
                    types.Tool(
                        google_search=types.GoogleSearch()
                    )
                )

            # Generate response
            response = self.client.models.generate_content(
                model="gemini-2.0-flash-001",
                contents=messages,
                config=types.GenerateContentConfig(
                    temperature=0.7,
                    top_p=0.95,
                    max_output_tokens=2048,
                    safety_settings=[
                        types.SafetySetting(
                            category="HARM_CATEGORY_HATE_SPEECH",
                            threshold="BLOCK_MEDIUM_AND_ABOVE"
                        ),
                        types.SafetySetting(
                            category="HARM_CATEGORY_DANGEROUS_CONTENT",
                            threshold="BLOCK_MEDIUM_AND_ABOVE"
                        ),
                        types.SafetySetting(
                            category="HARM_CATEGORY_HARASSMENT",
                            threshold="BLOCK_MEDIUM_AND_ABOVE"
                        ),
                        types.SafetySetting(
                            category="HARM_CATEGORY_SEXUALLY_EXPLICIT",
                            threshold="BLOCK_MEDIUM_AND_ABOVE"
                        )
                    ]
                ),
                tools=tools if tools else None
            )

            answer = response.text

            # Safety gate: Validate answer
            is_safe, unsafe_reason = self.safety_gate.validate_answer(answer, question)
            if not is_safe:
                return {
                    "answer": self.safety_gate.create_polite_decline(unsafe_reason),
                    "sources": [],
                    "was_gated": True,
                    "gate_reason": unsafe_reason,
                    "timestamp": datetime.utcnow(),
                    "response_time_ms": int((time.time() - start_time) * 1000)
                }

            # Extract sources if available
            sources = []
            if hasattr(response, 'grounding_metadata') and response.grounding_metadata:
                for chunk in response.grounding_metadata.grounding_chunks:
                    if hasattr(chunk, 'web'):
                        sources.append({
                            "title": chunk.web.title if hasattr(chunk.web, 'title') else "Unknown",
                            "uri": chunk.web.uri if hasattr(chunk.web, 'uri') else ""
                        })

            return {
                "answer": answer,
                "sources": sources,
                "was_gated": False,
                "gate_reason": None,
                "timestamp": datetime.utcnow(),
                "response_time_ms": int((time.time() - start_time) * 1000)
            }

        except Exception as e:
            logger.error(f"Chat error: {str(e)}")
            return {
                "answer": "I apologize, but I encountered an error processing your question. Please try again.",
                "sources": [],
                "was_gated": True,
                "gate_reason": f"System error: {str(e)}",
                "timestamp": datetime.utcnow(),
                "response_time_ms": int((time.time() - start_time) * 1000)
            }

    def _demo_chat(self, question: str, start_time: float) -> Dict[str, Any]:
        """Handle chat in demo mode with cached responses"""
        question_lower = question.lower().strip()

        # Try exact match
        if question_lower in self.demo_cache:
            cached = self.demo_cache[question_lower]
            return {
                "answer": cached["answer"],
                "sources": [{"title": src, "uri": ""} for src in cached.get("sources", [])],
                "was_gated": False,
                "gate_reason": None,
                "timestamp": datetime.utcnow(),
                "response_time_ms": int((time.time() - start_time) * 1000)
            }

        # Try fuzzy match (simple keyword matching)
        for cached_q, cached_data in self.demo_cache.items():
            keywords = cached_q.split()
            if any(kw in question_lower for kw in keywords if len(kw) > 3):
                return {
                    "answer": cached_data["answer"],
                    "sources": [{"title": src, "uri": ""} for src in cached_data.get("sources", [])],
                    "was_gated": False,
                    "gate_reason": None,
                    "timestamp": datetime.utcnow(),
                    "response_time_ms": int((time.time() - start_time) * 1000)
                }

        # Default response for unknown questions in demo mode
        return {
            "answer": (
                "This is a demo mode response. In demo mode, I can only answer "
                "pre-loaded questions. Please switch to Action mode for full AI-powered "
                "responses, or try asking about: company info, products, or support."
            ),
            "sources": [],
            "was_gated": False,
            "gate_reason": None,
            "timestamp": datetime.utcnow(),
            "response_time_ms": int((time.time() - start_time) * 1000)
        }

    def save_demo_cache(self, cache_path: str = "./data/demo_cache.json"):
        """Save demo cache to file"""
        Path(cache_path).parent.mkdir(parents=True, exist_ok=True)
        with open(cache_path, "w") as f:
            json.dump(self.demo_cache, f, indent=2)
        logger.info(f"Demo cache saved to {cache_path}")

    def add_to_demo_cache(self, question: str, answer: str, sources: List[str]):
        """Add a Q&A pair to demo cache"""
        self.demo_cache[question.lower().strip()] = {
            "answer": answer,
            "sources": sources
        }
