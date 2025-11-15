#!/usr/bin/env python3
"""
LLM Interface - Local LLM integration (Ollama, vLLM, LM Studio)
Provides natural language interface for SDR control and education
"""
import requests
import json
import logging
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass


@dataclass
class LLMModel:
    """LLM Model information"""
    name: str
    size: str = ""
    modified: str = ""
    digest: str = ""
    family: str = ""
    parameter_size: str = ""
    quantization: str = ""


class LLMProvider:
    """Base class for LLM providers"""

    def __init__(self, api_base: str, api_key: str = ""):
        self.api_base = api_base.rstrip('/')
        self.api_key = api_key
        self.timeout = 30

    def list_models(self) -> List[LLMModel]:
        """List available models"""
        raise NotImplementedError

    def chat(self, messages: List[Dict], model: str, **kwargs) -> str:
        """Send chat completion request"""
        raise NotImplementedError

    def test_connection(self) -> Tuple[bool, str]:
        """Test connection to provider"""
        raise NotImplementedError


class OllamaProvider(LLMProvider):
    """Ollama LLM provider (http://localhost:11434)"""

    def __init__(self, api_base: str = "http://localhost:11434"):
        super().__init__(api_base)

    def list_models(self) -> List[LLMModel]:
        """List Ollama models"""
        try:
            response = requests.get(
                f"{self.api_base}/api/tags",
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()

            models = []
            for model_data in data.get('models', []):
                models.append(LLMModel(
                    name=model_data.get('name', ''),
                    size=model_data.get('size', ''),
                    modified=model_data.get('modified_at', ''),
                    digest=model_data.get('digest', ''),
                    family=model_data.get('details', {}).get('family', ''),
                    parameter_size=model_data.get('details', {}).get('parameter_size', ''),
                    quantization=model_data.get('details', {}).get('quantization_level', '')
                ))

            return models

        except Exception as e:
            logging.error(f"Failed to list Ollama models: {e}")
            return []

    def chat(self, messages: List[Dict], model: str,
             temperature: float = 0.7,
             max_tokens: int = 2048,
             stream: bool = False) -> str:
        """
        Chat with Ollama

        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Model name
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            stream: Stream response (not implemented)

        Returns:
            Response text
        """
        try:
            response = requests.post(
                f"{self.api_base}/api/chat",
                json={
                    "model": model,
                    "messages": messages,
                    "stream": False,
                    "options": {
                        "temperature": temperature,
                        "num_predict": max_tokens
                    }
                },
                timeout=60  # Longer timeout for generation
            )
            response.raise_for_status()
            data = response.json()

            return data.get('message', {}).get('content', '')

        except Exception as e:
            logging.error(f"Ollama chat error: {e}")
            return f"Error: {str(e)}"

    def test_connection(self) -> Tuple[bool, str]:
        """Test connection to Ollama"""
        try:
            response = requests.get(f"{self.api_base}/api/tags", timeout=5)
            response.raise_for_status()
            models = response.json().get('models', [])
            return True, f"Connected to Ollama ({len(models)} models available)"
        except Exception as e:
            return False, f"Connection failed: {str(e)}"


class OpenAICompatibleProvider(LLMProvider):
    """
    OpenAI-compatible API provider
    Works with vLLM, LM Studio, LocalAI, and other OpenAI-compatible endpoints
    """

    def __init__(self, api_base: str, api_key: str = "not-needed"):
        super().__init__(api_base, api_key)

    def list_models(self) -> List[LLMModel]:
        """List models via OpenAI-compatible /v1/models endpoint"""
        try:
            headers = {}
            if self.api_key:
                headers['Authorization'] = f'Bearer {self.api_key}'

            response = requests.get(
                f"{self.api_base}/v1/models",
                headers=headers,
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()

            models = []
            for model_data in data.get('data', []):
                models.append(LLMModel(
                    name=model_data.get('id', ''),
                    modified=model_data.get('created', '')
                ))

            return models

        except Exception as e:
            logging.error(f"Failed to list models: {e}")
            return []

    def chat(self, messages: List[Dict], model: str,
             temperature: float = 0.7,
             max_tokens: int = 2048,
             stream: bool = False) -> str:
        """Chat with OpenAI-compatible endpoint"""
        try:
            headers = {'Content-Type': 'application/json'}
            if self.api_key:
                headers['Authorization'] = f'Bearer {self.api_key}'

            response = requests.post(
                f"{self.api_base}/v1/chat/completions",
                headers=headers,
                json={
                    "model": model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "stream": stream
                },
                timeout=60
            )
            response.raise_for_status()
            data = response.json()

            return data['choices'][0]['message']['content']

        except Exception as e:
            logging.error(f"Chat error: {e}")
            return f"Error: {str(e)}"

    def test_connection(self) -> Tuple[bool, str]:
        """Test connection"""
        try:
            headers = {}
            if self.api_key:
                headers['Authorization'] = f'Bearer {self.api_key}'

            response = requests.get(
                f"{self.api_base}/v1/models",
                headers=headers,
                timeout=5
            )
            response.raise_for_status()
            models = response.json().get('data', [])
            return True, f"Connected ({len(models)} models available)"
        except Exception as e:
            return False, f"Connection failed: {str(e)}"


class LLMInterface:
    """
    High-level LLM interface
    Manages connection to local LLM providers
    """

    def __init__(self, provider_type: str = "ollama",
                 api_base: str = "http://localhost:11434",
                 api_key: str = ""):
        """
        Initialize LLM interface

        Args:
            provider_type: 'ollama', 'vllm', 'lmstudio', or 'openai-compatible'
            api_base: API base URL (IP:Port)
            api_key: API key (if required)
        """
        self.provider_type = provider_type
        self.api_base = api_base
        self.api_key = api_key
        self.provider: Optional[LLMProvider] = None
        self.current_model: str = ""
        self.conversation_history: List[Dict] = []

        # Initialize provider
        self.connect()

    def connect(self) -> Tuple[bool, str]:
        """Connect to LLM provider"""
        try:
            if self.provider_type.lower() == 'ollama':
                self.provider = OllamaProvider(self.api_base)
            else:
                # vLLM, LM Studio, and others use OpenAI-compatible API
                self.provider = OpenAICompatibleProvider(self.api_base, self.api_key)

            # Test connection
            success, message = self.provider.test_connection()
            if success:
                logging.info(f"LLM connected: {message}")
            return success, message

        except Exception as e:
            logging.error(f"Failed to connect to LLM: {e}")
            return False, str(e)

    def list_models(self) -> List[LLMModel]:
        """List available models"""
        if not self.provider:
            return []
        return self.provider.list_models()

    def set_model(self, model_name: str) -> None:
        """Set current model"""
        self.current_model = model_name
        logging.info(f"LLM model set to: {model_name}")

    def chat(self, user_message: str,
             system_prompt: Optional[str] = None,
             temperature: float = 0.7,
             max_tokens: int = 2048,
             use_history: bool = True) -> str:
        """
        Chat with LLM

        Args:
            user_message: User's message
            system_prompt: System prompt (optional)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            use_history: Use conversation history

        Returns:
            LLM response
        """
        if not self.provider or not self.current_model:
            return "Error: LLM not connected or model not selected"

        # Build messages
        messages = []

        # Add system prompt if provided
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        # Add conversation history if enabled
        if use_history and self.conversation_history:
            messages.extend(self.conversation_history)

        # Add user message
        messages.append({"role": "user", "content": user_message})

        # Get response
        response = self.provider.chat(
            messages,
            self.current_model,
            temperature=temperature,
            max_tokens=max_tokens
        )

        # Update history
        if use_history:
            self.conversation_history.append({"role": "user", "content": user_message})
            self.conversation_history.append({"role": "assistant", "content": response})

            # Keep history manageable (last 10 exchanges = 20 messages)
            if len(self.conversation_history) > 20:
                self.conversation_history = self.conversation_history[-20:]

        return response

    def clear_history(self) -> None:
        """Clear conversation history"""
        self.conversation_history.clear()

    def get_sdr_system_prompt(self) -> str:
        """Get system prompt for SDR assistance"""
        return """You are an AI assistant for a Software Defined Radio (SDR) application. Your role is to:

1. Help users understand radio concepts, frequencies, and protocols
2. Explain signal characteristics and modulation types
3. Provide information about frequency bands and their uses
4. Assist with antenna design and optimization
5. Decode and interpret radio transmissions when asked
6. Suggest optimal SDR settings for different use cases

You have access to real-time signal data and can analyze:
- Signal strength (RSSI, SNR)
- Frequency spectrum
- Modulation types
- Signal classifications

Provide clear, concise explanations suitable for both beginners and advanced users. When discussing technical concepts, explain them simply first, then add details if needed.

Always prioritize legal and ethical use of radio spectrum. Remind users about:
- Licensed vs. unlicensed frequencies
- Transmit restrictions (receive-only for most SDR dongles)
- Privacy and legal considerations

Be helpful, educational, and encouraging!"""

    def ask_about_signal(self, frequency_mhz: float,
                        signal_strength_dbm: float,
                        signal_type: str = "unknown") -> str:
        """
        Ask LLM about a signal

        Args:
            frequency_mhz: Signal frequency in MHz
            signal_strength_dbm: Signal strength in dBm
            signal_type: Detected signal type

        Returns:
            LLM explanation
        """
        prompt = f"""I'm receiving a signal with the following characteristics:
- Frequency: {frequency_mhz:.3f} MHz
- Signal Strength: {signal_strength_dbm:.1f} dBm
- Detected Type: {signal_type}

What can you tell me about this signal? What band is it in? What might it be used for?"""

        return self.chat(prompt, system_prompt=self.get_sdr_system_prompt())

    def explain_frequency_band(self, frequency_mhz: float) -> str:
        """Ask LLM to explain a frequency band"""
        prompt = f"Explain what the {frequency_mhz:.1f} MHz frequency band is typically used for. What kind of signals might I receive there?"

        return self.chat(prompt, system_prompt=self.get_sdr_system_prompt())

    def suggest_antenna(self, frequency_mhz: float) -> str:
        """Ask LLM for antenna recommendations"""
        prompt = f"I want to receive signals around {frequency_mhz:.1f} MHz. What type of antenna would you recommend, and what should its approximate dimensions be?"

        return self.chat(prompt, system_prompt=self.get_sdr_system_prompt())
