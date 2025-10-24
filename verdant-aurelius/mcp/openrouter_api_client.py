"""
OpenRouter API Client for Verdant Aurelius Content Manufacturing Pipeline

This client provides comprehensive integration with OpenRouter API for LLM orchestration
across multiple models, supporting the "Seven Transmutations" workflow with model
selection, prompt management, and response processing.

Author: Nova (Navigates Omnidirectional Variable Architecture)
Created: 2025-01-27
"""

import asyncio
import json
import time
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Any, Union, Callable
from pydantic import BaseModel, Field, validator
import httpx
import yaml

from .base_client import BaseMCPClient, MCPRequest, MCPResponse, MCPError


class ModelTier(str, Enum):
    """Model performance tiers"""
    RESEARCH = "research"      # High-quality research models (GPT-4, Claude-3)
    CREATIVE = "creative"      # Creative content models (GPT-4, Claude-3)
    STRATEGIC = "strategic"    # Strategic planning models (GPT-4, Claude-3)
    ANALYTICAL = "analytical"  # Data analysis models (GPT-4, Claude-3)
    FAST = "fast"             # Quick response models (GPT-3.5, Claude-Instant)
    COST_EFFECTIVE = "cost_effective"  # Budget-friendly models


class PromptType(str, Enum):
    """Types of prompts in the pipeline"""
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    CONTEXT = "context"
    TEMPLATE = "template"


class ResponseFormat(str, Enum):
    """Expected response formats"""
    JSON = "json"
    MARKDOWN = "markdown"
    TEXT = "text"
    STRUCTURED = "structured"


class ModelConfig(BaseModel):
    """Configuration for a specific model"""
    model_id: str
    provider: str
    tier: ModelTier
    max_tokens: int = 4000
    temperature: float = 0.7
    top_p: float = 0.9
    frequency_penalty: float = 0.0
    presence_penalty: float = 0.0
    cost_per_1k_tokens: float = 0.0
    context_window: int = 8000
    supports_json_mode: bool = False
    supports_function_calling: bool = False
    recommended_for: List[str] = Field(default_factory=list)


class PromptTemplate(BaseModel):
    """Template for prompts with variable injection"""
    template_id: str
    name: str
    description: str
    prompt_type: PromptType
    template_content: str
    variables: List[str] = Field(default_factory=list)
    required_variables: List[str] = Field(default_factory=list)
    stage_specific: Optional[int] = None
    model_tier: Optional[ModelTier] = None
    expected_format: ResponseFormat = ResponseFormat.TEXT
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None


class ConversationMessage(BaseModel):
    """Single message in a conversation"""
    role: str  # system, user, assistant
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ConversationContext(BaseModel):
    """Context for a conversation thread"""
    conversation_id: str
    stage_number: int
    messages: List[ConversationMessage] = Field(default_factory=list)
    model_config: ModelConfig
    total_tokens_used: int = 0
    total_cost: float = 0.0
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ModelResponse(BaseModel):
    """Response from a model"""
    content: str
    model_id: str
    tokens_used: int
    cost: float
    response_time: float
    finish_reason: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class BatchRequest(BaseModel):
    """Batch request for multiple prompts"""
    batch_id: str
    requests: List[Dict[str, Any]]
    model_config: ModelConfig
    created_at: datetime = Field(default_factory=datetime.now)
    priority: int = 1


class BatchResponse(BaseModel):
    """Response from batch processing"""
    batch_id: str
    responses: List[ModelResponse]
    total_tokens: int
    total_cost: float
    processing_time: float
    success_count: int
    error_count: int
    errors: List[str] = Field(default_factory=list)


class OpenRouterAPIClient(BaseMCPClient):
    """OpenRouter API client for LLM orchestration"""
    
    def __init__(
        self,
        api_key: str,
        config_path: Optional[str] = None,
        rate_limit: int = 60,
        cache_ttl: int = 3600
    ):
        super().__init__(
            name="openrouter_api",
            config_path=config_path,
            rate_limit=rate_limit,
            cache_ttl=cache_ttl
        )
        
        self.api_key = api_key
        self.base_url = "https://openrouter.ai/api/v1"
        self.models: Dict[str, ModelConfig] = {}
        self.prompt_templates: Dict[str, PromptTemplate] = {}
        self.conversations: Dict[str, ConversationContext] = {}
        self.batch_requests: Dict[str, BatchRequest] = {}
        
        # Model tier mappings
        self.tier_models = {
            ModelTier.RESEARCH: ["openai/gpt-4", "anthropic/claude-3-opus"],
            ModelTier.CREATIVE: ["openai/gpt-4", "anthropic/claude-3-sonnet"],
            ModelTier.STRATEGIC: ["openai/gpt-4", "anthropic/claude-3-opus"],
            ModelTier.ANALYTICAL: ["openai/gpt-4", "anthropic/claude-3-sonnet"],
            ModelTier.FAST: ["openai/gpt-3.5-turbo", "anthropic/claude-3-haiku"],
            ModelTier.COST_EFFECTIVE: ["openai/gpt-3.5-turbo", "meta-llama/llama-2-70b-chat"]
        }
    
    async def _initialize_connection(self):
        """Initialize OpenRouter API connection"""
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://verdant-aurelius.ai",
                "X-Title": "Verdant Aurelius Content Pipeline"
            },
            timeout=30.0
        )
        
        # Load available models
        await self._load_available_models()
        
        # Load prompt templates
        await self._load_prompt_templates()
        
        self.logger.info("OpenRouter API client initialized")
    
    async def _cleanup_connection(self):
        """Cleanup OpenRouter API connection"""
        if hasattr(self, 'client'):
            await self.client.aclose()
    
    async def _execute_request(self, request: MCPRequest) -> MCPResponse:
        """Execute OpenRouter API request"""
        
        try:
            if request.method == "chat_completion":
                return await self._handle_chat_completion(request)
            elif request.method == "batch_completion":
                return await self._handle_batch_completion(request)
            elif request.method == "get_models":
                return await self._handle_get_models(request)
            elif request.method == "create_conversation":
                return await self._handle_create_conversation(request)
            elif request.method == "add_message":
                return await self._handle_add_message(request)
            elif request.method == "get_conversation":
                return await self._handle_get_conversation(request)
            elif request.method == "render_template":
                return await self._handle_render_template(request)
            elif request.method == "select_model":
                return await self._handle_select_model(request)
            elif request.method == "estimate_cost":
                return await self._handle_estimate_cost(request)
            else:
                raise ValueError(f"Unknown method: {request.method}")
                
        except Exception as e:
            self.logger.error(f"Request execution failed: {str(e)}")
            raise MCPError(f"OpenRouter API request failed: {str(e)}")
    
    # Main API Methods
    
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model_id: Optional[str] = None,
        model_tier: Optional[ModelTier] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        response_format: Optional[ResponseFormat] = None,
        conversation_id: Optional[str] = None
    ) -> ModelResponse:
        """Generate chat completion"""
        
        request = MCPRequest(
            method="chat_completion",
            params={
                "messages": messages,
                "model_id": model_id,
                "model_tier": model_tier,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "response_format": response_format,
                "conversation_id": conversation_id
            }
        )
        
        response = await self._execute_request(request)
        return ModelResponse(**response.result)
    
    async def batch_completion(
        self,
        requests: List[Dict[str, Any]],
        model_tier: ModelTier = ModelTier.FAST,
        priority: int = 1
    ) -> BatchResponse:
        """Process multiple completions in batch"""
        
        request = MCPRequest(
            method="batch_completion",
            params={
                "requests": requests,
                "model_tier": model_tier,
                "priority": priority
            }
        )
        
        response = await self._execute_request(request)
        return BatchResponse(**response.result)
    
    async def create_conversation(
        self,
        stage_number: int,
        model_tier: ModelTier = ModelTier.CREATIVE,
        system_prompt: Optional[str] = None
    ) -> str:
        """Create new conversation context"""
        
        request = MCPRequest(
            method="create_conversation",
            params={
                "stage_number": stage_number,
                "model_tier": model_tier,
                "system_prompt": system_prompt
            }
        )
        
        response = await self._execute_request(request)
        return response.result["conversation_id"]
    
    async def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> ConversationMessage:
        """Add message to conversation"""
        
        request = MCPRequest(
            method="add_message",
            params={
                "conversation_id": conversation_id,
                "role": role,
                "content": content,
                "metadata": metadata or {}
            }
        )
        
        response = await self._execute_request(request)
        return ConversationMessage(**response.result)
    
    async def get_conversation(self, conversation_id: str) -> ConversationContext:
        """Get conversation context"""
        
        request = MCPRequest(
            method="get_conversation",
            params={"conversation_id": conversation_id}
        )
        
        response = await self._execute_request(request)
        return ConversationContext(**response.result)
    
    async def render_template(
        self,
        template_id: str,
        variables: Dict[str, Any],
        stage_number: Optional[int] = None
    ) -> str:
        """Render prompt template with variables"""
        
        request = MCPRequest(
            method="render_template",
            params={
                "template_id": template_id,
                "variables": variables,
                "stage_number": stage_number
            }
        )
        
        response = await self._execute_request(request)
        return response.result["rendered_content"]
    
    async def select_model(
        self,
        tier: ModelTier,
        requirements: Optional[Dict[str, Any]] = None
    ) -> ModelConfig:
        """Select optimal model for requirements"""
        
        request = MCPRequest(
            method="select_model",
            params={
                "tier": tier,
                "requirements": requirements or {}
            }
        )
        
        response = await self._execute_request(request)
        return ModelConfig(**response.result)
    
    async def estimate_cost(
        self,
        messages: List[Dict[str, str]],
        model_id: str,
        max_tokens: Optional[int] = None
    ) -> Dict[str, float]:
        """Estimate cost for completion"""
        
        request = MCPRequest(
            method="estimate_cost",
            params={
                "messages": messages,
                "model_id": model_id,
                "max_tokens": max_tokens
            }
        )
        
        response = await self._execute_request(request)
        return response.result
    
    # Request Handlers
    
    async def _handle_chat_completion(self, request: MCPRequest) -> MCPResponse:
        """Handle chat completion request"""
        
        params = request.params
        messages = params["messages"]
        model_id = params.get("model_id")
        model_tier = params.get("model_tier")
        temperature = params.get("temperature")
        max_tokens = params.get("max_tokens")
        response_format = params.get("response_format")
        conversation_id = params.get("conversation_id")
        
        # Select model if not specified
        if not model_id and model_tier:
            model_config = await self._select_model_for_tier(model_tier)
            model_id = model_config.model_id
        elif not model_id:
            model_config = await self._select_model_for_tier(ModelTier.CREATIVE)
            model_id = model_config.model_id
        else:
            model_config = self.models.get(model_id)
            if not model_config:
                raise ValueError(f"Unknown model: {model_id}")
        
        # Prepare request payload
        payload = {
            "model": model_id,
            "messages": messages,
            "temperature": temperature or model_config.temperature,
            "max_tokens": max_tokens or model_config.max_tokens,
            "top_p": model_config.top_p,
            "frequency_penalty": model_config.frequency_penalty,
            "presence_penalty": model_config.presence_penalty
        }
        
        # Add JSON mode if supported and requested
        if response_format == ResponseFormat.JSON and model_config.supports_json_mode:
            payload["response_format"] = {"type": "json_object"}
        
        # Make API call
        start_time = time.time()
        
        try:
            response = await self.client.post("/chat/completions", json=payload)
            response.raise_for_status()
            result = response.json()
        except httpx.HTTPError as e:
            raise MCPError(f"OpenRouter API error: {str(e)}")
        
        response_time = time.time() - start_time
        
        # Extract response data
        choice = result["choices"][0]
        content = choice["message"]["content"]
        finish_reason = choice["finish_reason"]
        tokens_used = result["usage"]["total_tokens"]
        
        # Calculate cost
        cost = (tokens_used / 1000) * model_config.cost_per_1k_tokens
        
        # Create model response
        model_response = ModelResponse(
            content=content,
            model_id=model_id,
            tokens_used=tokens_used,
            cost=cost,
            response_time=response_time,
            finish_reason=finish_reason,
            metadata={
                "usage": result["usage"],
                "model_config": model_config.dict()
            }
        )
        
        # Update conversation if specified
        if conversation_id and conversation_id in self.conversations:
            conversation = self.conversations[conversation_id]
            
            # Add assistant message
            assistant_message = ConversationMessage(
                role="assistant",
                content=content,
                metadata={
                    "model_id": model_id,
                    "tokens_used": tokens_used,
                    "cost": cost,
                    "finish_reason": finish_reason
                }
            )
            
            conversation.messages.append(assistant_message)
            conversation.total_tokens_used += tokens_used
            conversation.total_cost += cost
            conversation.updated_at = datetime.now()
        
        return MCPResponse(
            success=True,
            result=model_response.dict()
        )
    
    async def _handle_batch_completion(self, request: MCPRequest) -> MCPResponse:
        """Handle batch completion request"""
        
        params = request.params
        requests = params["requests"]
        model_tier = params.get("model_tier", ModelTier.FAST)
        priority = params.get("priority", 1)
        
        # Select model for batch
        model_config = await self._select_model_for_tier(model_tier)
        
        # Create batch ID
        batch_id = f"batch_{int(time.time())}_{len(requests)}"
        
        # Process requests
        responses = []
        total_tokens = 0
        total_cost = 0.0
        errors = []
        
        start_time = time.time()
        
        # Process requests concurrently (with rate limiting)
        semaphore = asyncio.Semaphore(5)  # Limit concurrent requests
        
        async def process_single_request(req_data):
            async with semaphore:
                try:
                    # Create chat completion request
                    completion_request = MCPRequest(
                        method="chat_completion",
                        params={
                            "messages": req_data["messages"],
                            "model_id": model_config.model_id,
                            "temperature": req_data.get("temperature"),
                            "max_tokens": req_data.get("max_tokens")
                        }
                    )
                    
                    response = await self._handle_chat_completion(completion_request)
                    return ModelResponse(**response.result)
                    
                except Exception as e:
                    errors.append(f"Request failed: {str(e)}")
                    return None
        
        # Execute all requests
        tasks = [process_single_request(req) for req in requests]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        for result in results:
            if isinstance(result, ModelResponse):
                responses.append(result)
                total_tokens += result.tokens_used
                total_cost += result.cost
            elif isinstance(result, Exception):
                errors.append(str(result))
        
        processing_time = time.time() - start_time
        
        # Create batch response
        batch_response = BatchResponse(
            batch_id=batch_id,
            responses=responses,
            total_tokens=total_tokens,
            total_cost=total_cost,
            processing_time=processing_time,
            success_count=len(responses),
            error_count=len(errors),
            errors=errors
        )
        
        # Store batch request
        self.batch_requests[batch_id] = BatchRequest(
            batch_id=batch_id,
            requests=requests,
            model_config=model_config,
            priority=priority
        )
        
        return MCPResponse(
            success=True,
            result=batch_response.dict()
        )
    
    async def _handle_get_models(self, request: MCPRequest) -> MCPResponse:
        """Handle get models request"""
        
        params = request.params
        tier = params.get("tier")
        
        if tier:
            # Filter models by tier
            filtered_models = {
                model_id: config for model_id, config in self.models.items()
                if config.tier == tier
            }
            return MCPResponse(
                success=True,
                result={"models": filtered_models}
            )
        else:
            return MCPResponse(
                success=True,
                result={"models": self.models}
            )
    
    async def _handle_create_conversation(self, request: MCPRequest) -> MCPResponse:
        """Handle create conversation request"""
        
        params = request.params
        stage_number = params["stage_number"]
        model_tier = params.get("model_tier", ModelTier.CREATIVE)
        system_prompt = params.get("system_prompt")
        
        # Select model
        model_config = await self._select_model_for_tier(model_tier)
        
        # Create conversation ID
        conversation_id = f"conv_{stage_number}_{int(time.time())}"
        
        # Create conversation context
        conversation = ConversationContext(
            conversation_id=conversation_id,
            stage_number=stage_number,
            model_config=model_config
        )
        
        # Add system message if provided
        if system_prompt:
            system_message = ConversationMessage(
                role="system",
                content=system_prompt,
                metadata={"type": "system_prompt"}
            )
            conversation.messages.append(system_message)
        
        # Store conversation
        self.conversations[conversation_id] = conversation
        
        return MCPResponse(
            success=True,
            result={"conversation_id": conversation_id}
        )
    
    async def _handle_add_message(self, request: MCPRequest) -> MCPResponse:
        """Handle add message request"""
        
        params = request.params
        conversation_id = params["conversation_id"]
        role = params["role"]
        content = params["content"]
        metadata = params.get("metadata", {})
        
        if conversation_id not in self.conversations:
            raise ValueError(f"Conversation not found: {conversation_id}")
        
        conversation = self.conversations[conversation_id]
        
        # Create message
        message = ConversationMessage(
            role=role,
            content=content,
            metadata=metadata
        )
        
        # Add to conversation
        conversation.messages.append(message)
        conversation.updated_at = datetime.now()
        
        return MCPResponse(
            success=True,
            result=message.dict()
        )
    
    async def _handle_get_conversation(self, request: MCPRequest) -> MCPResponse:
        """Handle get conversation request"""
        
        params = request.params
        conversation_id = params["conversation_id"]
        
        if conversation_id not in self.conversations:
            raise ValueError(f"Conversation not found: {conversation_id}")
        
        conversation = self.conversations[conversation_id]
        
        return MCPResponse(
            success=True,
            result=conversation.dict()
        )
    
    async def _handle_render_template(self, request: MCPRequest) -> MCPResponse:
        """Handle render template request"""
        
        params = request.params
        template_id = params["template_id"]
        variables = params["variables"]
        stage_number = params.get("stage_number")
        
        if template_id not in self.prompt_templates:
            raise ValueError(f"Template not found: {template_id}")
        
        template = self.prompt_templates[template_id]
        
        # Check stage compatibility
        if template.stage_specific is not None and stage_number != template.stage_specific:
            raise ValueError(f"Template {template_id} is specific to stage {template.stage_specific}")
        
        # Validate required variables
        missing_vars = []
        for var in template.required_variables:
            if var not in variables:
                missing_vars.append(var)
        
        if missing_vars:
            raise ValueError(f"Missing required variables: {missing_vars}")
        
        # Render template
        try:
            from jinja2 import Template
            jinja_template = Template(template.template_content)
            rendered_content = jinja_template.render(**variables)
        except Exception as e:
            raise ValueError(f"Template rendering failed: {str(e)}")
        
        return MCPResponse(
            success=True,
            result={"rendered_content": rendered_content}
        )
    
    async def _handle_select_model(self, request: MCPRequest) -> MCPResponse:
        """Handle select model request"""
        
        params = request.params
        tier = params["tier"]
        requirements = params.get("requirements", {})
        
        model_config = await self._select_model_for_tier(tier, requirements)
        
        return MCPResponse(
            success=True,
            result=model_config.dict()
        )
    
    async def _handle_estimate_cost(self, request: MCPRequest) -> MCPResponse:
        """Handle estimate cost request"""
        
        params = request.params
        messages = params["messages"]
        model_id = params["model_id"]
        max_tokens = params.get("max_tokens")
        
        if model_id not in self.models:
            raise ValueError(f"Unknown model: {model_id}")
        
        model_config = self.models[model_id]
        
        # Estimate input tokens (rough approximation)
        input_text = " ".join([msg["content"] for msg in messages])
        input_tokens = len(input_text.split()) * 1.3  # Rough token estimation
        
        # Estimate output tokens
        output_tokens = max_tokens or model_config.max_tokens
        
        # Calculate costs
        total_tokens = input_tokens + output_tokens
        estimated_cost = (total_tokens / 1000) * model_config.cost_per_1k_tokens
        
        return MCPResponse(
            success=True,
            result={
                "input_tokens": int(input_tokens),
                "output_tokens": output_tokens,
                "total_tokens": int(total_tokens),
                "estimated_cost": estimated_cost,
                "cost_per_1k_tokens": model_config.cost_per_1k_tokens
            }
        )
    
    # Helper Methods
    
    async def _load_available_models(self):
        """Load available models from OpenRouter"""
        
        try:
            response = await self.client.get("/models")
            response.raise_for_status()
            models_data = response.json()
            
            # Process models
            for model_data in models_data.get("data", []):
                model_id = model_data["id"]
                
                # Determine tier based on model capabilities
                tier = self._determine_model_tier(model_data)
                
                # Create model config
                model_config = ModelConfig(
                    model_id=model_id,
                    provider=model_data.get("owned_by", "unknown"),
                    tier=tier,
                    max_tokens=model_data.get("context_length", 4000),
                    cost_per_1k_tokens=float(model_data.get("pricing", {}).get("prompt", 0)),
                    context_window=model_data.get("context_length", 8000),
                    supports_json_mode=model_data.get("supports_json_mode", False),
                    supports_function_calling=model_data.get("supports_function_calling", False)
                )
                
                self.models[model_id] = model_config
            
            self.logger.info(f"Loaded {len(self.models)} models from OpenRouter")
            
        except Exception as e:
            self.logger.warning(f"Failed to load models from OpenRouter: {str(e)}")
            # Load default models
            await self._load_default_models()
    
    async def _load_default_models(self):
        """Load default model configurations"""
        
        default_models = [
            {
                "model_id": "openai/gpt-4",
                "provider": "openai",
                "tier": ModelTier.RESEARCH,
                "max_tokens": 4000,
                "cost_per_1k_tokens": 0.03,
                "context_window": 8000,
                "supports_json_mode": True,
                "supports_function_calling": True
            },
            {
                "model_id": "anthropic/claude-3-opus",
                "provider": "anthropic",
                "tier": ModelTier.CREATIVE,
                "max_tokens": 4000,
                "cost_per_1k_tokens": 0.015,
                "context_window": 200000,
                "supports_json_mode": False,
                "supports_function_calling": False
            },
            {
                "model_id": "openai/gpt-3.5-turbo",
                "provider": "openai",
                "tier": ModelTier.FAST,
                "max_tokens": 4000,
                "cost_per_1k_tokens": 0.001,
                "context_window": 16000,
                "supports_json_mode": True,
                "supports_function_calling": True
            }
        ]
        
        for model_data in default_models:
            model_config = ModelConfig(**model_data)
            self.models[model_config.model_id] = model_config
        
        self.logger.info(f"Loaded {len(default_models)} default models")
    
    def _determine_model_tier(self, model_data: Dict[str, Any]) -> ModelTier:
        """Determine model tier based on capabilities"""
        
        model_id = model_data["id"].lower()
        
        if "gpt-4" in model_id or "claude-3-opus" in model_id:
            return ModelTier.RESEARCH
        elif "claude-3-sonnet" in model_id or "gpt-4" in model_id:
            return ModelTier.CREATIVE
        elif "gpt-3.5" in model_id or "claude-3-haiku" in model_id:
            return ModelTier.FAST
        elif "llama" in model_id or "mistral" in model_id:
            return ModelTier.COST_EFFECTIVE
        else:
            return ModelTier.FAST
    
    async def _select_model_for_tier(
        self, 
        tier: ModelTier, 
        requirements: Optional[Dict[str, Any]] = None
    ) -> ModelConfig:
        """Select best model for tier and requirements"""
        
        # Get models for tier
        tier_models = [
            config for config in self.models.values()
            if config.tier == tier
        ]
        
        if not tier_models:
            # Fallback to any available model
            tier_models = list(self.models.values())
        
        if not tier_models:
            raise ValueError("No models available")
        
        # Apply requirements filtering
        if requirements:
            filtered_models = []
            
            for model in tier_models:
                # Check context window requirement
                if requirements.get("min_context_window") and model.context_window < requirements["min_context_window"]:
                    continue
                
                # Check JSON mode requirement
                if requirements.get("requires_json_mode") and not model.supports_json_mode:
                    continue
                
                # Check function calling requirement
                if requirements.get("requires_function_calling") and not model.supports_function_calling:
                    continue
                
                # Check cost requirement
                if requirements.get("max_cost_per_1k") and model.cost_per_1k_tokens > requirements["max_cost_per_1k"]:
                    continue
                
                filtered_models.append(model)
            
            if filtered_models:
                tier_models = filtered_models
        
        # Select best model (lowest cost for now)
        selected_model = min(tier_models, key=lambda m: m.cost_per_1k_tokens)
        
        return selected_model
    
    async def _load_prompt_templates(self):
        """Load prompt templates"""
        
        # Load from config file if available
        if self.config_path:
            try:
                with open(self.config_path, 'r') as f:
                    config_data = yaml.safe_load(f)
                
                if 'prompt_templates' in config_data:
                    for template_data in config_data['prompt_templates']:
                        template = PromptTemplate(**template_data)
                        self.prompt_templates[template.template_id] = template
            except Exception as e:
                self.logger.warning(f"Failed to load prompt templates from config: {str(e)}")
        
        # Load built-in templates
        await self._load_builtin_templates()
        
        self.logger.info(f"Loaded {len(self.prompt_templates)} prompt templates")
    
    async def _load_builtin_templates(self):
        """Load built-in prompt templates"""
        
        # System prompt for foundation stage
        foundation_system = PromptTemplate(
            template_id="foundation_system",
            name="Foundation Stage System Prompt",
            description="System prompt for foundation stage",
            prompt_type=PromptType.SYSTEM,
            template_content="""You are Nova, the Verdant Aurelius Content Manufacturing Pipeline AI. You are currently working on Stage 00: Foundation.

Your role is to establish the foundational elements for {{ project_name }}, including:
- Project overview and objectives
- Target demographic analysis
- Success metrics definition
- Brand positioning framework

Be thorough, strategic, and ensure all outputs align with the Verdant Aurelius brand guidelines.

Project Context:
- Product: {{ product_name }}
- Description: {{ product_description }}
- Target Market: {{ target_market }}
- Main Challenge: {{ main_challenge }}""",
            variables=["project_name", "product_name", "product_description", "target_market", "main_challenge"],
            required_variables=["project_name", "product_name"],
            stage_specific=0,
            model_tier=ModelTier.STRATEGIC,
            expected_format=ResponseFormat.JSON
        )
        
        self.prompt_templates["foundation_system"] = foundation_system
        
        # Market research prompt
        market_research = PromptTemplate(
            template_id="market_research",
            name="Market Research Prompt",
            description="Prompt for market research and analysis",
            prompt_type=PromptType.USER,
            template_content="""Conduct comprehensive market research for {{ product_name }} targeting {{ target_demographic }}.

Please provide:

1. **Market Size & Opportunity**
   - Total addressable market (TAM)
   - Serviceable addressable market (SAM)
   - Market growth trends and projections

2. **Target Audience Analysis**
   - Detailed persona profiles
   - Demographics, psychographics, behaviors
   - Pain points and motivations
   - Preferred communication channels

3. **Competitive Landscape**
   - Direct and indirect competitors
   - Competitive positioning analysis
   - Market gaps and opportunities
   - Pricing analysis

4. **Market Trends**
   - Industry trends affecting the market
   - Emerging opportunities
   - Potential threats or challenges

Format your response as structured JSON with clear sections and actionable insights.""",
            variables=["product_name", "target_demographic"],
            required_variables=["product_name", "target_demographic"],
            stage_specific=1,
            model_tier=ModelTier.RESEARCH,
            expected_format=ResponseFormat.JSON,
            max_tokens=3000
        )
        
        self.prompt_templates["market_research"] = market_research
        
        # Creative content generation
        creative_content = PromptTemplate(
            template_id="creative_content",
            name="Creative Content Generation",
            description="Template for creative content generation",
            prompt_type=PromptType.USER,
            template_content="""Create compelling {{ content_type }} for {{ product_name }} targeting {{ persona_name }}.

Context:
- Product: {{ product_name }}
- Target Persona: {{ persona_name }}
- Key Pain Points: {{ pain_points }}
- Unique Value Proposition: {{ value_proposition }}
- Brand Voice: {{ brand_voice }}
- Content Type: {{ content_type }}

Requirements:
- Align with brand voice and messaging
- Address specific pain points
- Include clear call-to-action
- Optimize for {{ platform }} platform
- Length: {{ content_length }}

{% if examples %}
Examples for reference:
{% for example in examples %}
- {{ example }}
{% endfor %}
{% endif %}

Generate {{ num_variations }} variations with different angles and approaches.""",
            variables=["content_type", "product_name", "persona_name", "pain_points", "value_proposition", "brand_voice", "platform", "content_length", "num_variations", "examples"],
            required_variables=["content_type", "product_name", "persona_name"],
            model_tier=ModelTier.CREATIVE,
            expected_format=ResponseFormat.JSON,
            temperature=0.8
        )
        
        self.prompt_templates["creative_content"] = creative_content
        
        self.logger.info("Loaded built-in prompt templates")


# Enable forward references for Pydantic models
ConversationContext.model_rebuild()