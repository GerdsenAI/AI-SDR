#!/usr/bin/env python3
"""
Enhanced LLM Interface - Robust Local LLM integration
Improved error handling, retry logic, and universal model compatibility
"""
import requests
import json
import logging
import time
from typing import List, Dict, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum


class ProviderType(Enum):
    """LLM Provider types"""
    OLLAMA = "ollama"
    VLLM = "vllm"
    LMSTUDIO = "lmstudio"
    OPENAI_COMPATIBLE = "openai"
    AUTO = "auto"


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
    provider: str = ""


class ConnectionError(Exception):
    """LLM connection error"""
    pass


class ModelNotFoundError(Exception):
    """Model not found error"""
    pass


class LLMProvider:
    """Base class for LLM providers with retry logic"""

    def __init__(self, api_base: str, api_key: str = ""):
        self.api_base = api_base.rstrip('/')
        self.api_key = api_key
        self.timeout = 30
        self.max_retries = 3
        self.retry_delay = 1  # seconds

    def _request_with_retry(self, method: str, url: str, **kwargs) -> requests.Response:
        """
        Make HTTP request with retry logic

        Args:
            method: HTTP method (get, post)
            url: URL to request
            **kwargs: Additional arguments for requests

        Returns:
            Response object

        Raises:
            ConnectionError: If all retries fail
        """
        last_error = None

        for attempt in range(self.max_retries):
            try:
                # Set timeout if not provided
                if 'timeout' not in kwargs:
                    kwargs['timeout'] = self.timeout

                # Make request
                if method.lower() == 'get':
                    response = requests.get(url, **kwargs)
                elif method.lower() == 'post':
                    response = requests.post(url, **kwargs)
                else:
                    raise ValueError(f"Unsupported method: {method}")

                response.raise_for_status()
                return response

            except requests.exceptions.Timeout as e:
                last_error = f"Timeout after {self.timeout}s (attempt {attempt + 1}/{self.max_retries})"
                logging.warning(last_error)

            except requests.exceptions.ConnectionError as e:
                last_error = f"Connection failed: {str(e)} (attempt {attempt + 1}/{self.max_retries})"
                logging.warning(last_error)

            except requests.exceptions.HTTPError as e:
                # Don't retry 4xx errors (client errors)
                if 400 <= e.response.status_code < 500:
                    raise ConnectionError(f"HTTP {e.response.status_code}: {e.response.text}")
                last_error = f"HTTP error: {e} (attempt {attempt + 1}/{self.max_retries})"
                logging.warning(last_error)

            except Exception as e:
                last_error = f"Unexpected error: {str(e)} (attempt {attempt + 1}/{self.max_retries})"
                logging.warning(last_error)

            # Wait before retry (except on last attempt)
            if attempt < self.max_retries - 1:
                time.sleep(self.retry_delay * (attempt + 1))  # Exponential backoff

        # All retries failed
        raise ConnectionError(f"Failed after {self.max_retries} attempts. Last error: {last_error}")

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
    """Ollama LLM provider with enhanced error handling"""

    def __init__(self, api_base: str = "http://localhost:11434"):
        super().__init__(api_base)

    def list_models(self) -> List[LLMModel]:
        """List Ollama models with error handling"""
        try:
            response = self._request_with_retry('get', f"{self.api_base}/api/tags")
            data = response.json()

            models = []
            for model_data in data.get('models', []):
                try:
                    models.append(LLMModel(
                        name=model_data.get('name', 'unknown'),
                        size=str(model_data.get('size', '')),
                        modified=model_data.get('modified_at', ''),
                        digest=model_data.get('digest', ''),
                        family=model_data.get('details', {}).get('family', ''),
                        parameter_size=model_data.get('details', {}).get('parameter_size', ''),
                        quantization=model_data.get('details', {}).get('quantization_level', ''),
                        provider='ollama'
                    ))
                except Exception as e:
                    logging.warning(f"Failed to parse model data: {e}")
                    continue

            return models

        except ConnectionError as e:
            logging.error(f"Connection error listing Ollama models: {e}")
            raise

        except Exception as e:
            logging.error(f"Unexpected error listing Ollama models: {e}")
            return []

    def chat(self, messages: List[Dict], model: str,
             temperature: float = 0.7,
             max_tokens: int = 2048,
             stream: bool = False) -> str:
        """
        Chat with Ollama with enhanced error handling

        Returns:
            Response text or error message
        """
        try:
            # Validate messages
            if not messages:
                return "Error: No messages provided"

            if not model:
                return "Error: No model specified"

            # Prepare request
            request_data = {
                "model": model,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": max(0.0, min(2.0, temperature)),  # Clamp temperature
                    "num_predict": max(1, min(4096, max_tokens))  # Clamp tokens
                }
            }

            # Make request with longer timeout for generation
            response = self._request_with_retry(
                'post',
                f"{self.api_base}/api/chat",
                json=request_data,
                timeout=120  # 2 minutes for generation
            )

            data = response.json()

            # Extract response
            if 'message' in data and 'content' in data['message']:
                return data['message']['content']
            elif 'response' in data:  # Fallback for older Ollama versions
                return data['response']
            else:
                logging.error(f"Unexpected response format: {data}")
                return "Error: Unexpected response format from Ollama"

        except ConnectionError as e:
            error_msg = f"Connection error: {str(e)}"
            logging.error(error_msg)
            return error_msg

        except Exception as e:
            error_msg = f"Error generating response: {str(e)}"
            logging.error(error_msg)
            return error_msg

    def test_connection(self) -> Tuple[bool, str]:
        """Test connection to Ollama"""
        try:
            response = self._request_with_retry('get', f"{self.api_base}/api/tags")
            data = response.json()
            models = data.get('models', [])
            return True, f"Connected to Ollama ({len(models)} models available)"

        except ConnectionError as e:
            return False, f"Connection failed: {str(e)}"

        except Exception as e:
            return False, f"Error: {str(e)}"


class OpenAICompatibleProvider(LLMProvider):
    """
    OpenAI-compatible API provider with universal compatibility
    Works with vLLM, LM Studio, LocalAI, text-generation-webui, and others
    """

    def __init__(self, api_base: str, api_key: str = "not-needed"):
        super().__init__(api_base, api_key)

    def list_models(self) -> List[LLMModel]:
        """List models via OpenAI-compatible /v1/models endpoint"""
        try:
            headers = self._get_headers()
            response = self._request_with_retry(
                'get',
                f"{self.api_base}/v1/models",
                headers=headers
            )

            data = response.json()

            models = []
            for model_data in data.get('data', []):
                try:
                    model_id = model_data.get('id', 'unknown')
                    models.append(LLMModel(
                        name=model_id,
                        modified=str(model_data.get('created', '')),
                        provider='openai-compatible'
                    ))
                except Exception as e:
                    logging.warning(f"Failed to parse model: {e}")
                    continue

            # If no models found via API, try to infer from base URL
            if not models:
                logging.info("No models found via API, will use model name from user input")

            return models

        except ConnectionError as e:
            logging.error(f"Connection error listing models: {e}")
            raise

        except Exception as e:
            logging.error(f"Error listing models: {e}")
            return []

    def _get_headers(self) -> Dict[str, str]:
        """Get headers with authentication if needed"""
        headers = {'Content-Type': 'application/json'}
        if self.api_key and self.api_key != "not-needed":
            headers['Authorization'] = f'Bearer {self.api_key}'
        return headers

    def chat(self, messages: List[Dict], model: str,
             temperature: float = 0.7,
             max_tokens: int = 2048,
             stream: bool = False) -> str:
        """Chat with OpenAI-compatible endpoint"""
        try:
            if not messages:
                return "Error: No messages provided"

            if not model:
                return "Error: No model specified"

            headers = self._get_headers()

            request_data = {
                "model": model,
                "messages": messages,
                "temperature": max(0.0, min(2.0, temperature)),
                "max_tokens": max(1, min(8192, max_tokens)),
                "stream": False
            }

            response = self._request_with_retry(
                'post',
                f"{self.api_base}/v1/chat/completions",
                headers=headers,
                json=request_data,
                timeout=120
            )

            data = response.json()

            # Extract response
            if 'choices' in data and len(data['choices']) > 0:
                choice = data['choices'][0]
                if 'message' in choice and 'content' in choice['message']:
                    return choice['message']['content']
                elif 'text' in choice:  # Fallback for completion endpoint
                    return choice['text']

            logging.error(f"Unexpected response format: {data}")
            return "Error: Unexpected response format"

        except ConnectionError as e:
            error_msg = f"Connection error: {str(e)}"
            logging.error(error_msg)
            return error_msg

        except Exception as e:
            error_msg = f"Error: {str(e)}"
            logging.error(error_msg)
            return error_msg

    def test_connection(self) -> Tuple[bool, str]:
        """Test connection"""
        try:
            headers = self._get_headers()
            response = self._request_with_retry(
                'get',
                f"{self.api_base}/v1/models",
                headers=headers,
                timeout=10
            )

            data = response.json()
            models = data.get('data', [])
            return True, f"Connected ({len(models)} models available)"

        except ConnectionError as e:
            return False, f"Connection failed: {str(e)}"

        except Exception as e:
            return False, f"Error: {str(e)}"


class LLMInterface:
    """
    Enhanced LLM interface with automatic provider detection and fallback
    """

    def __init__(self, provider_type: str = "auto",
                 api_base: str = "http://localhost:11434",
                 api_key: str = ""):
        """
        Initialize LLM interface

        Args:
            provider_type: 'auto', 'ollama', 'vllm', 'lmstudio', or 'openai'
            api_base: API base URL (IP:Port)
            api_key: API key (if required)
        """
        self.provider_type = provider_type.lower()
        self.api_base = api_base
        self.api_key = api_key
        self.provider: Optional[LLMProvider] = None
        self.current_model: str = ""
        self.conversation_history: List[Dict] = []
        self.is_connected: bool = False

        # Initialize provider
        self.connect()

    def connect(self) -> Tuple[bool, str]:
        """Connect to LLM provider with auto-detection"""
        try:
            # Auto-detect provider type
            if self.provider_type == "auto":
                self.provider_type = self._detect_provider_type()

            # Create provider instance
            if self.provider_type == "ollama":
                self.provider = OllamaProvider(self.api_base)
            else:
                # Everything else uses OpenAI-compatible API
                self.provider = OpenAICompatibleProvider(self.api_base, self.api_key)

            # Test connection
            success, message = self.provider.test_connection()

            if success:
                self.is_connected = True
                logging.info(f"LLM connected: {message}")
            else:
                self.is_connected = False
                logging.warning(f"LLM connection failed: {message}")

            return success, message

        except Exception as e:
            error_msg = f"Failed to connect to LLM: {str(e)}"
            logging.error(error_msg)
            self.is_connected = False
            return False, error_msg

    def _detect_provider_type(self) -> str:
        """Auto-detect provider type based on API base URL"""
        # Try Ollama first (most common for local setups)
        if "11434" in self.api_base:
            return "ollama"

        # Try OpenAI-compatible endpoint
        try:
            test_provider = OpenAICompatibleProvider(self.api_base, self.api_key)
            success, _ = test_provider.test_connection()
            if success:
                return "openai"
        except:
            pass

        # Default to Ollama
        logging.info("Could not detect provider type, defaulting to Ollama")
        return "ollama"

    def list_models(self) -> List[LLMModel]:
        """List available models with error handling"""
        if not self.provider:
            logging.warning("Provider not initialized")
            return []

        try:
            models = self.provider.list_models()
            return models

        except ConnectionError as e:
            logging.error(f"Connection error listing models: {e}")
            return []

        except Exception as e:
            logging.error(f"Error listing models: {e}")
            return []

    def set_model(self, model_name: str) -> bool:
        """
        Set current model with validation

        Returns:
            True if successful
        """
        if not model_name:
            logging.warning("Empty model name provided")
            return False

        self.current_model = model_name
        logging.info(f"LLM model set to: {model_name}")
        return True

    def chat(self, user_message: str,
             system_prompt: Optional[str] = None,
             temperature: float = 0.7,
             max_tokens: int = 2048,
             use_history: bool = True) -> str:
        """
        Chat with LLM with comprehensive error handling

        Returns:
            LLM response or error message
        """
        # Validation
        if not self.provider:
            return "Error: LLM provider not initialized. Please connect first."

        if not self.is_connected:
            return "Error: Not connected to LLM. Please check your connection settings."

        if not self.current_model:
            return "Error: No model selected. Please select a model first."

        if not user_message or not user_message.strip():
            return "Error: Empty message. Please enter a message."

        try:
            # Build messages
            messages = []

            # Add system prompt if provided
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})

            # Add conversation history if enabled
            if use_history and self.conversation_history:
                messages.extend(self.conversation_history)

            # Add user message
            messages.append({"role": "user", "content": user_message.strip()})

            # Get response
            response = self.provider.chat(
                messages,
                self.current_model,
                temperature=temperature,
                max_tokens=max_tokens
            )

            # Check if response is an error
            if response.startswith("Error:"):
                return response

            # Update history
            if use_history:
                self.conversation_history.append({"role": "user", "content": user_message.strip()})
                self.conversation_history.append({"role": "assistant", "content": response})

                # Keep history manageable (last 10 exchanges = 20 messages)
                if len(self.conversation_history) > 20:
                    self.conversation_history = self.conversation_history[-20:]

            return response

        except Exception as e:
            error_msg = f"Error during chat: {str(e)}"
            logging.error(error_msg)
            return error_msg

    def clear_history(self) -> None:
        """Clear conversation history"""
        self.conversation_history.clear()
        logging.info("Conversation history cleared")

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
        """Ask LLM about a signal with error handling"""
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

    def get_status(self) -> Dict[str, Any]:
        """Get current status of LLM interface"""
        return {
            'connected': self.is_connected,
            'provider_type': self.provider_type,
            'api_base': self.api_base,
            'current_model': self.current_model,
            'history_length': len(self.conversation_history)
        }
