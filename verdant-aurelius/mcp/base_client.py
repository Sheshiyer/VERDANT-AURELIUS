"""
Base MCP Client - Foundation for The Seven MCPs Available
========================================================

Provides common functionality and standardized interfaces for all MCP integrations
within the Verdant Aurelius Content Manufacturing Pipeline.

The Seven MCPs Available:
1. Exa Search → Market research, competitor validation, trend data
2. File Search → Template discovery, output retrieval, config parsing  
3. Git Operations → Stage commits, approval history, context tracking
4. JSON Schema Validator → Output validation against guardrails
5. Markdown Parser → JSON→markdown for Gramax, respecting UI limits
6. OpenRouter API → LLM orchestration across models
7. YAML Parser → Load variable-mapping, manifest, guardrails configs
"""

import asyncio
import logging
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Callable, TypeVar, Generic
from dataclasses import dataclass, field
from enum import Enum

from pydantic import BaseModel, Field, validator
import httpx
import json


class MCPStatus(str, Enum):
    """MCP client connection status"""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"
    RATE_LIMITED = "rate_limited"


class MCPError(Exception):
    """Base exception for MCP client errors"""
    
    def __init__(self, message: str, error_code: Optional[str] = None, retry_after: Optional[int] = None):
        super().__init__(message)
        self.error_code = error_code
        self.retry_after = retry_after


class RateLimitError(MCPError):
    """Raised when rate limits are exceeded"""
    pass


class ConnectionError(MCPError):
    """Raised when connection fails"""
    pass


class ValidationError(MCPError):
    """Raised when input validation fails"""
    pass


@dataclass
class MCPConfig:
    """Base configuration for MCP clients"""
    name: str
    base_url: Optional[str] = None
    api_key: Optional[str] = None
    timeout: int = 30
    max_retries: int = 3
    retry_delay: float = 1.0
    rate_limit_per_minute: int = 60
    enable_caching: bool = True
    cache_ttl: int = 300  # 5 minutes
    debug: bool = False


class MCPRequest(BaseModel):
    """Standardized MCP request format"""
    method: str
    params: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    request_id: str = Field(default_factory=lambda: f"req_{datetime.now().timestamp()}")
    timestamp: datetime = Field(default_factory=datetime.now)


class MCPResponse(BaseModel):
    """Standardized MCP response format"""
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    error_code: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    request_id: Optional[str] = None
    response_time: Optional[float] = None
    timestamp: datetime = Field(default_factory=datetime.now)


T = TypeVar('T')


class BaseMCPClient(ABC, Generic[T]):
    """
    Base class for all MCP clients in the Verdant Aurelius pipeline
    
    Provides:
    - Connection management
    - Rate limiting
    - Retry logic
    - Caching
    - Logging
    - Error handling
    - Request/response standardization
    """
    
    def __init__(self, config: MCPConfig, logger: Optional[logging.Logger] = None):
        self.config = config
        self.logger = logger or self._setup_logger()
        
        # Connection state
        self.status = MCPStatus.DISCONNECTED
        self.last_error: Optional[Exception] = None
        self.connected_at: Optional[datetime] = None
        
        # Rate limiting
        self._request_times: List[datetime] = []
        self._rate_limit_reset: Optional[datetime] = None
        
        # Caching
        self._cache: Dict[str, Any] = {}
        self._cache_timestamps: Dict[str, datetime] = {}
        
        # HTTP client
        self._http_client: Optional[httpx.AsyncClient] = None
        
        # Metrics
        self.request_count = 0
        self.error_count = 0
        self.cache_hits = 0
        self.cache_misses = 0
    
    def _setup_logger(self) -> logging.Logger:
        """Setup logging for the MCP client"""
        logger = logging.getLogger(f"verdant_aurelius.mcp.{self.config.name}")
        logger.setLevel(logging.DEBUG if self.config.debug else logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                f'%(asctime)s - {self.config.name} - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    async def __aenter__(self):
        """Async context manager entry"""
        await self.connect()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.disconnect()
    
    async def connect(self) -> bool:
        """
        Establish connection to the MCP service
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            self.status = MCPStatus.CONNECTING
            self.logger.info(f"Connecting to {self.config.name} MCP...")
            
            # Initialize HTTP client
            self._http_client = httpx.AsyncClient(
                timeout=self.config.timeout,
                headers=self._get_default_headers()
            )
            
            # Perform connection-specific initialization
            success = await self._initialize_connection()
            
            if success:
                self.status = MCPStatus.CONNECTED
                self.connected_at = datetime.now()
                self.logger.info(f"Successfully connected to {self.config.name} MCP")
                return True
            else:
                self.status = MCPStatus.ERROR
                self.logger.error(f"Failed to connect to {self.config.name} MCP")
                return False
                
        except Exception as e:
            self.status = MCPStatus.ERROR
            self.last_error = e
            self.logger.error(f"Connection error for {self.config.name} MCP: {str(e)}")
            return False
    
    async def disconnect(self):
        """Disconnect from the MCP service"""
        try:
            if self._http_client:
                await self._http_client.aclose()
                self._http_client = None
            
            await self._cleanup_connection()
            
            self.status = MCPStatus.DISCONNECTED
            self.connected_at = None
            self.logger.info(f"Disconnected from {self.config.name} MCP")
            
        except Exception as e:
            self.logger.error(f"Error during disconnect from {self.config.name} MCP: {str(e)}")
    
    async def request(
        self,
        method: str,
        params: Optional[Dict[str, Any]] = None,
        use_cache: bool = True,
        bypass_rate_limit: bool = False
    ) -> MCPResponse:
        """
        Make a standardized request to the MCP service
        
        Args:
            method: The method/endpoint to call
            params: Parameters for the request
            use_cache: Whether to use cached responses
            bypass_rate_limit: Skip rate limiting (for urgent requests)
            
        Returns:
            MCPResponse: Standardized response object
        """
        if self.status != MCPStatus.CONNECTED:
            raise ConnectionError(f"{self.config.name} MCP is not connected")
        
        params = params or {}
        request = MCPRequest(method=method, params=params)
        
        # Check cache first
        if use_cache and self.config.enable_caching:
            cached_response = self._get_cached_response(request)
            if cached_response:
                self.cache_hits += 1
                return cached_response
        
        self.cache_misses += 1
        
        # Rate limiting
        if not bypass_rate_limit:
            await self._enforce_rate_limit()
        
        # Execute request with retries
        response = await self._execute_request_with_retries(request)
        
        # Cache successful responses
        if response.success and use_cache and self.config.enable_caching:
            self._cache_response(request, response)
        
        self.request_count += 1
        if not response.success:
            self.error_count += 1
        
        return response
    
    async def _execute_request_with_retries(self, request: MCPRequest) -> MCPResponse:
        """Execute request with retry logic"""
        
        last_exception = None
        
        for attempt in range(self.config.max_retries + 1):
            try:
                start_time = datetime.now()
                
                # Execute the actual request
                response = await self._execute_request(request)
                
                # Calculate response time
                response_time = (datetime.now() - start_time).total_seconds()
                response.response_time = response_time
                response.request_id = request.request_id
                
                return response
                
            except RateLimitError as e:
                if attempt == self.config.max_retries:
                    return MCPResponse(
                        success=False,
                        error=f"Rate limit exceeded after {attempt + 1} attempts",
                        error_code="RATE_LIMIT_EXCEEDED",
                        request_id=request.request_id
                    )
                
                # Wait for rate limit reset
                wait_time = e.retry_after or self.config.retry_delay * (2 ** attempt)
                self.logger.warning(f"Rate limited, waiting {wait_time}s before retry {attempt + 1}")
                await asyncio.sleep(wait_time)
                
            except Exception as e:
                last_exception = e
                
                if attempt == self.config.max_retries:
                    break
                
                wait_time = self.config.retry_delay * (2 ** attempt)
                self.logger.warning(f"Request failed (attempt {attempt + 1}), retrying in {wait_time}s: {str(e)}")
                await asyncio.sleep(wait_time)
        
        # All retries failed
        error_message = f"Request failed after {self.config.max_retries + 1} attempts"
        if last_exception:
            error_message += f": {str(last_exception)}"
        
        return MCPResponse(
            success=False,
            error=error_message,
            error_code="REQUEST_FAILED",
            request_id=request.request_id
        )
    
    async def _enforce_rate_limit(self):
        """Enforce rate limiting"""
        
        now = datetime.now()
        
        # Clean old request times
        cutoff = now - timedelta(minutes=1)
        self._request_times = [t for t in self._request_times if t > cutoff]
        
        # Check if we're at the limit
        if len(self._request_times) >= self.config.rate_limit_per_minute:
            # Calculate wait time
            oldest_request = min(self._request_times)
            wait_time = 60 - (now - oldest_request).total_seconds()
            
            if wait_time > 0:
                self.logger.info(f"Rate limit reached, waiting {wait_time:.1f}s")
                await asyncio.sleep(wait_time)
        
        # Record this request
        self._request_times.append(now)
    
    def _get_cached_response(self, request: MCPRequest) -> Optional[MCPResponse]:
        """Get cached response if available and not expired"""
        
        cache_key = self._get_cache_key(request)
        
        if cache_key in self._cache:
            cached_at = self._cache_timestamps.get(cache_key)
            if cached_at and (datetime.now() - cached_at).total_seconds() < self.config.cache_ttl:
                return self._cache[cache_key]
            else:
                # Remove expired cache entry
                del self._cache[cache_key]
                if cache_key in self._cache_timestamps:
                    del self._cache_timestamps[cache_key]
        
        return None
    
    def _cache_response(self, request: MCPRequest, response: MCPResponse):
        """Cache a response"""
        
        cache_key = self._get_cache_key(request)
        self._cache[cache_key] = response
        self._cache_timestamps[cache_key] = datetime.now()
        
        # Limit cache size (simple LRU)
        if len(self._cache) > 1000:
            oldest_key = min(self._cache_timestamps.keys(), key=lambda k: self._cache_timestamps[k])
            del self._cache[oldest_key]
            del self._cache_timestamps[oldest_key]
    
    def _get_cache_key(self, request: MCPRequest) -> str:
        """Generate cache key for request"""
        
        # Create a deterministic key from method and params
        params_str = json.dumps(request.params, sort_keys=True)
        return f"{request.method}:{hash(params_str)}"
    
    def _get_default_headers(self) -> Dict[str, str]:
        """Get default HTTP headers"""
        
        headers = {
            "User-Agent": f"VerdantAurelius-MCP/{self.config.name}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        
        if self.config.api_key:
            headers["Authorization"] = f"Bearer {self.config.api_key}"
        
        return headers
    
    def get_status(self) -> Dict[str, Any]:
        """Get current client status and metrics"""
        
        return {
            "name": self.config.name,
            "status": self.status.value,
            "connected_at": self.connected_at.isoformat() if self.connected_at else None,
            "last_error": str(self.last_error) if self.last_error else None,
            "metrics": {
                "request_count": self.request_count,
                "error_count": self.error_count,
                "error_rate": self.error_count / max(self.request_count, 1),
                "cache_hits": self.cache_hits,
                "cache_misses": self.cache_misses,
                "cache_hit_rate": self.cache_hits / max(self.cache_hits + self.cache_misses, 1)
            },
            "rate_limiting": {
                "requests_in_last_minute": len(self._request_times),
                "limit": self.config.rate_limit_per_minute
            }
        }
    
    def clear_cache(self):
        """Clear the response cache"""
        
        self._cache.clear()
        self._cache_timestamps.clear()
        self.logger.info(f"Cache cleared for {self.config.name} MCP")
    
    # Abstract methods that must be implemented by subclasses
    
    @abstractmethod
    async def _initialize_connection(self) -> bool:
        """
        Initialize connection to the specific MCP service
        
        Returns:
            bool: True if initialization successful
        """
        pass
    
    @abstractmethod
    async def _cleanup_connection(self):
        """Cleanup connection-specific resources"""
        pass
    
    @abstractmethod
    async def _execute_request(self, request: MCPRequest) -> MCPResponse:
        """
        Execute the actual request to the MCP service
        
        Args:
            request: The request to execute
            
        Returns:
            MCPResponse: The response from the service
        """
        pass
    
    # Utility methods for subclasses
    
    def _validate_params(self, params: Dict[str, Any], required_fields: List[str]) -> None:
        """Validate that required parameters are present"""
        
        missing_fields = [field for field in required_fields if field not in params]
        if missing_fields:
            raise ValidationError(f"Missing required parameters: {missing_fields}")
    
    def _create_success_response(
        self,
        data: Any,
        metadata: Optional[Dict[str, Any]] = None
    ) -> MCPResponse:
        """Create a successful response"""
        
        return MCPResponse(
            success=True,
            data=data,
            metadata=metadata or {}
        )
    
    def _create_error_response(
        self,
        error: str,
        error_code: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> MCPResponse:
        """Create an error response"""
        
        return MCPResponse(
            success=False,
            error=error,
            error_code=error_code,
            metadata=metadata or {}
        )


# Utility functions for MCP management

def create_mcp_config(
    name: str,
    **kwargs
) -> MCPConfig:
    """Factory function to create MCP configuration"""
    
    return MCPConfig(name=name, **kwargs)


async def test_mcp_connection(client: BaseMCPClient) -> Dict[str, Any]:
    """Test MCP client connection and return status"""
    
    try:
        async with client:
            # Try a simple request if the client supports it
            if hasattr(client, 'health_check'):
                await client.health_check()
            
            return {
                "success": True,
                "status": client.get_status(),
                "message": f"{client.config.name} MCP connection successful"
            }
    
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "message": f"{client.config.name} MCP connection failed"
        }