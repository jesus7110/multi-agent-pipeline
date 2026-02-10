"""LLM API client wrapper for Google Gemini."""

import json
from typing import Any, Dict, List, Optional, Type
from pydantic import BaseModel
from tenacity import retry, stop_after_attempt, wait_exponential

from google import genai
from google.genai import types

from src.config.settings import get_settings
from src.utils.logging import get_logger
from src.utils.exceptions import LLMAPIError

logger = get_logger(__name__)


class LLMClient:
    """Unified LLM client using Google Gemini."""
    
    def __init__(
        self,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 8192
    ):
        """
        Initialize LLM client.
        
        Args:
            model: Model name (defaults to settings)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
        """
        self.settings = get_settings()
        self.model_name = model or self.settings.llm_model
        self.temperature = temperature
        self.max_tokens = max_tokens
        
        # Configure Gemini client
        self.client = genai.Client(api_key=self.settings.gemini_api_key)
        
        logger.info(f"Initialized Gemini LLM client with model {self.model_name}")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> str:
        """
        Generate text completion.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            **kwargs: Additional parameters
        
        Returns:
            Generated text
        """
        try:
            # Build config
            config = types.GenerateContentConfig(
                temperature=kwargs.get("temperature", self.temperature),
                max_output_tokens=kwargs.get("max_tokens", self.max_tokens),
                system_instruction=system_prompt if system_prompt else None
            )
            
            # Generate response
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=config
            )
            
            return response.text
        
        except Exception as e:
            logger.error(f"Gemini generation failed: {e}")
            raise LLMAPIError(f"Failed to generate text: {str(e)}")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def generate_structured(
        self,
        prompt: str,
        schema: Type[BaseModel],
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate structured output conforming to a Pydantic schema.
        
        Args:
            prompt: User prompt
            schema: Pydantic model class defining the output structure
            system_prompt: Optional system prompt
            **kwargs: Additional parameters
        
        Returns:
            Parsed dictionary conforming to schema
        """
        try:
            # Get schema as JSON
            schema_str = json.dumps(schema.model_json_schema(), indent=2)
            
            # Enhanced prompt with schema
            enhanced_prompt = f"""{prompt}

Respond with ONLY valid JSON matching this exact schema:
{schema_str}

Do not include any explanation, just the JSON object."""
            
            # Build config with JSON mode
            config = types.GenerateContentConfig(
                temperature=kwargs.get("temperature", self.temperature),
                max_output_tokens=kwargs.get("max_tokens", self.max_tokens),
                system_instruction=system_prompt if system_prompt else None,
                response_mime_type="application/json"
            )
            
            # Generate response
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=enhanced_prompt,
                config=config
            )
            
            response_text = response.text
            
            # Parse JSON
            json_data = json.loads(response_text)
            
            # Validate against schema
            validated = schema(**json_data)
            return validated.model_dump()
        
        except Exception as e:
            logger.error(f"Structured generation failed: {e}")
            raise LLMAPIError(f"Failed to generate structured output: {str(e)}")
    
    def chat(
        self,
        messages: List[Dict[str, str]],
        **kwargs
    ) -> str:
        """
        Chat completion with message history.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            **kwargs: Additional parameters
        
        Returns:
            Generated response
        """
        try:
            # Extract system instruction if present
            system_instruction = None
            chat_messages = []
            
            for msg in messages:
                if msg["role"] == "system":
                    system_instruction = msg["content"]
                elif msg["role"] == "user":
                    chat_messages.append(types.Content(
                        role="user",
                        parts=[types.Part(text=msg["content"])]
                    ))
                elif msg["role"] == "assistant":
                    chat_messages.append(types.Content(
                        role="model",
                        parts=[types.Part(text=msg["content"])]
                    ))
            
            # Build config
            config = types.GenerateContentConfig(
                temperature=kwargs.get("temperature", self.temperature),
                max_output_tokens=kwargs.get("max_tokens", self.max_tokens),
                system_instruction=system_instruction if system_instruction else None
            )
            
            # Generate response
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=chat_messages,
                config=config
            )
            
            return response.text
        
        except Exception as e:
            logger.error(f"Chat completion failed: {e}")
            raise LLMAPIError(f"Failed to complete chat: {str(e)}")
