"""
Exa Search MCP Client - Market Research & Competitor Intelligence
===============================================================

Provides market research, competitor validation, and trend data for the
Verdant Aurelius Content Manufacturing Pipeline.

Capabilities:
- Market research and trend analysis
- Competitor discovery and analysis
- Product positioning research
- Audience insights and demographics
- Content gap analysis
- Industry trend monitoring
"""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass
from enum import Enum

from pydantic import BaseModel, Field, validator
import httpx

from .base_client import BaseMCPClient, MCPConfig, MCPRequest, MCPResponse, MCPError


class SearchType(str, Enum):
    """Types of Exa searches available"""
    NEURAL = "neural"  # Semantic search
    KEYWORD = "keyword"  # Traditional keyword search
    AUTO = "auto"  # Automatic selection


class ContentType(str, Enum):
    """Content types to search for"""
    ALL = "all"
    ARTICLE = "article"
    BLOG = "blog"
    NEWS = "news"
    RESEARCH = "research"
    SOCIAL = "social"
    COMPANY = "company"
    PRODUCT = "product"


@dataclass
class SearchFilters:
    """Filters for Exa search requests"""
    start_published_date: Optional[str] = None  # YYYY-MM-DD
    end_published_date: Optional[str] = None    # YYYY-MM-DD
    include_domains: Optional[List[str]] = None
    exclude_domains: Optional[List[str]] = None
    category: Optional[str] = None
    language: str = "en"


class SearchResult(BaseModel):
    """Individual search result from Exa"""
    id: str
    url: str
    title: str
    snippet: str
    published_date: Optional[str] = None
    author: Optional[str] = None
    score: float
    highlights: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class MarketInsight(BaseModel):
    """Market research insight extracted from search results"""
    topic: str
    insight: str
    confidence: float
    sources: List[str]
    trend_direction: Optional[str] = None  # "up", "down", "stable"
    market_size_indicator: Optional[str] = None
    competitive_intensity: Optional[str] = None


class CompetitorProfile(BaseModel):
    """Competitor profile from research"""
    name: str
    url: str
    description: str
    strengths: List[str]
    weaknesses: List[str]
    positioning: str
    target_audience: str
    pricing_model: Optional[str] = None
    market_share_indicator: Optional[str] = None
    recent_activities: List[str] = Field(default_factory=list)


class TrendAnalysis(BaseModel):
    """Trend analysis from search data"""
    trend_name: str
    description: str
    momentum: str  # "emerging", "growing", "mature", "declining"
    time_horizon: str  # "short", "medium", "long"
    relevance_score: float
    key_drivers: List[str]
    implications: List[str]
    supporting_evidence: List[str]


class ExaSearchResponse(BaseModel):
    """Response from Exa search with processed insights"""
    query: str
    search_type: SearchType
    results: List[SearchResult]
    total_results: int
    search_time: float
    market_insights: List[MarketInsight] = Field(default_factory=list)
    competitor_profiles: List[CompetitorProfile] = Field(default_factory=list)
    trend_analysis: List[TrendAnalysis] = Field(default_factory=list)
    confidence_score: float = 0.0


class ExaSearchClient(BaseMCPClient[ExaSearchResponse]):
    """
    Exa Search MCP Client for Market Research & Competitor Intelligence
    
    Integrates with Exa's neural search API to provide:
    - Semantic market research
    - Competitor discovery and analysis
    - Trend identification and analysis
    - Audience insight gathering
    """
    
    def __init__(self, api_key: str, **config_kwargs):
        config = MCPConfig(
            name="exa_search",
            base_url="https://api.exa.ai/v1",
            api_key=api_key,
            rate_limit_per_minute=100,  # Exa's typical rate limit
            **config_kwargs
        )
        super().__init__(config)
        
        # Exa-specific settings
        self.default_num_results = 10
        self.max_results_per_query = 100
        self.include_text = True
        self.include_highlights = True
    
    async def _initialize_connection(self) -> bool:
        """Initialize connection to Exa API"""
        try:
            # Test connection with a simple search
            test_response = await self._http_client.post(
                f"{self.config.base_url}/search",
                json={
                    "query": "test connection",
                    "num_results": 1,
                    "type": "auto"
                },
                headers=self._get_default_headers()
            )
            
            return test_response.status_code == 200
            
        except Exception as e:
            self.logger.error(f"Exa API connection test failed: {str(e)}")
            return False
    
    async def _cleanup_connection(self):
        """Cleanup Exa-specific resources"""
        # No specific cleanup needed for Exa
        pass
    
    async def _execute_request(self, request: MCPRequest) -> MCPResponse:
        """Execute request to Exa API"""
        
        method = request.method
        params = request.params
        
        try:
            if method == "search":
                return await self._execute_search(params)
            elif method == "market_research":
                return await self._execute_market_research(params)
            elif method == "competitor_analysis":
                return await self._execute_competitor_analysis(params)
            elif method == "trend_analysis":
                return await self._execute_trend_analysis(params)
            elif method == "content_gap_analysis":
                return await self._execute_content_gap_analysis(params)
            else:
                return self._create_error_response(
                    f"Unknown method: {method}",
                    error_code="INVALID_METHOD"
                )
                
        except Exception as e:
            return self._create_error_response(
                f"Request execution failed: {str(e)}",
                error_code="EXECUTION_ERROR"
            )
    
    async def _execute_search(self, params: Dict[str, Any]) -> MCPResponse:
        """Execute basic Exa search"""
        
        self._validate_params(params, ["query"])
        
        query = params["query"]
        search_type = params.get("type", SearchType.AUTO)
        num_results = min(params.get("num_results", self.default_num_results), self.max_results_per_query)
        filters = params.get("filters", {})
        
        # Build Exa API request
        exa_request = {
            "query": query,
            "type": search_type,
            "num_results": num_results,
            "include_text": self.include_text,
            "include_highlights": self.include_highlights
        }
        
        # Add filters
        if filters:
            if "start_published_date" in filters:
                exa_request["start_published_date"] = filters["start_published_date"]
            if "end_published_date" in filters:
                exa_request["end_published_date"] = filters["end_published_date"]
            if "include_domains" in filters:
                exa_request["include_domains"] = filters["include_domains"]
            if "exclude_domains" in filters:
                exa_request["exclude_domains"] = filters["exclude_domains"]
        
        # Execute search
        response = await self._http_client.post(
            f"{self.config.base_url}/search",
            json=exa_request,
            headers=self._get_default_headers()
        )
        
        if response.status_code != 200:
            return self._create_error_response(
                f"Exa API error: {response.status_code} - {response.text}",
                error_code="API_ERROR"
            )
        
        data = response.json()
        
        # Process results
        results = []
        for result in data.get("results", []):
            search_result = SearchResult(
                id=result.get("id", ""),
                url=result.get("url", ""),
                title=result.get("title", ""),
                snippet=result.get("text", "")[:500],  # Limit snippet length
                published_date=result.get("published_date"),
                author=result.get("author"),
                score=result.get("score", 0.0),
                highlights=result.get("highlights", []),
                metadata=result.get("metadata", {})
            )
            results.append(search_result)
        
        exa_response = ExaSearchResponse(
            query=query,
            search_type=SearchType(search_type),
            results=results,
            total_results=len(results),
            search_time=data.get("search_time", 0.0),
            confidence_score=self._calculate_confidence_score(results)
        )
        
        return self._create_success_response(exa_response.dict())
    
    async def _execute_market_research(self, params: Dict[str, Any]) -> MCPResponse:
        """Execute market research analysis"""
        
        self._validate_params(params, ["product", "target_market"])
        
        product = params["product"]
        target_market = params["target_market"]
        focus_areas = params.get("focus_areas", ["market_size", "trends", "competitors"])
        
        insights = []
        
        # Market size research
        if "market_size" in focus_areas:
            market_size_query = f"{product} market size {target_market} 2024"
            size_response = await self._execute_search({
                "query": market_size_query,
                "type": "neural",
                "num_results": 5,
                "filters": {
                    "start_published_date": "2023-01-01",
                    "category": "research"
                }
            })
            
            if size_response.success:
                size_insights = self._extract_market_insights(
                    size_response.data["results"],
                    "market_size"
                )
                insights.extend(size_insights)
        
        # Trend research
        if "trends" in focus_areas:
            trends_query = f"{product} trends {target_market} emerging technologies"
            trends_response = await self._execute_search({
                "query": trends_query,
                "type": "neural",
                "num_results": 8,
                "filters": {
                    "start_published_date": "2023-06-01"
                }
            })
            
            if trends_response.success:
                trend_insights = self._extract_market_insights(
                    trends_response.data["results"],
                    "trends"
                )
                insights.extend(trend_insights)
        
        # Competitor research
        competitors = []
        if "competitors" in focus_areas:
            competitor_query = f"{product} competitors {target_market} companies"
            comp_response = await self._execute_search({
                "query": competitor_query,
                "type": "neural",
                "num_results": 10,
                "filters": {
                    "content_type": "company"
                }
            })
            
            if comp_response.success:
                competitors = self._extract_competitor_profiles(
                    comp_response.data["results"],
                    product
                )
        
        research_response = ExaSearchResponse(
            query=f"Market research: {product} in {target_market}",
            search_type=SearchType.NEURAL,
            results=[],  # Aggregated results
            total_results=len(insights),
            search_time=0.0,
            market_insights=insights,
            competitor_profiles=competitors,
            confidence_score=self._calculate_research_confidence(insights, competitors)
        )
        
        return self._create_success_response(research_response.dict())
    
    async def _execute_competitor_analysis(self, params: Dict[str, Any]) -> MCPResponse:
        """Execute detailed competitor analysis"""
        
        self._validate_params(params, ["competitors", "analysis_focus"])
        
        competitors = params["competitors"]  # List of competitor names/URLs
        analysis_focus = params["analysis_focus"]  # e.g., ["positioning", "pricing", "features"]
        
        competitor_profiles = []
        
        for competitor in competitors:
            # Search for competitor information
            comp_query = f"{competitor} company profile features pricing positioning"
            comp_response = await self._execute_search({
                "query": comp_query,
                "type": "neural",
                "num_results": 5,
                "filters": {
                    "start_published_date": "2023-01-01"
                }
            })
            
            if comp_response.success:
                profile = self._build_competitor_profile(
                    competitor,
                    comp_response.data["results"],
                    analysis_focus
                )
                competitor_profiles.append(profile)
        
        analysis_response = ExaSearchResponse(
            query=f"Competitor analysis: {', '.join(competitors)}",
            search_type=SearchType.NEURAL,
            results=[],
            total_results=len(competitor_profiles),
            search_time=0.0,
            competitor_profiles=competitor_profiles,
            confidence_score=self._calculate_competitor_confidence(competitor_profiles)
        )
        
        return self._create_success_response(analysis_response.dict())
    
    async def _execute_trend_analysis(self, params: Dict[str, Any]) -> MCPResponse:
        """Execute trend analysis"""
        
        self._validate_params(params, ["industry", "time_horizon"])
        
        industry = params["industry"]
        time_horizon = params["time_horizon"]  # "short", "medium", "long"
        
        # Build trend search queries based on time horizon
        if time_horizon == "short":
            date_filter = "2024-01-01"
            trend_keywords = "emerging trends 2024 latest developments"
        elif time_horizon == "medium":
            date_filter = "2023-01-01"
            trend_keywords = "trends 2024 2025 future outlook"
        else:  # long
            date_filter = "2022-01-01"
            trend_keywords = "future trends 2025 2030 predictions"
        
        trend_query = f"{industry} {trend_keywords}"
        trend_response = await self._execute_search({
            "query": trend_query,
            "type": "neural",
            "num_results": 15,
            "filters": {
                "start_published_date": date_filter
            }
        })
        
        trends = []
        if trend_response.success:
            trends = self._extract_trend_analysis(
                trend_response.data["results"],
                industry,
                time_horizon
            )
        
        trend_analysis_response = ExaSearchResponse(
            query=f"Trend analysis: {industry} ({time_horizon}-term)",
            search_type=SearchType.NEURAL,
            results=[],
            total_results=len(trends),
            search_time=0.0,
            trend_analysis=trends,
            confidence_score=self._calculate_trend_confidence(trends)
        )
        
        return self._create_success_response(trend_analysis_response.dict())
    
    async def _execute_content_gap_analysis(self, params: Dict[str, Any]) -> MCPResponse:
        """Execute content gap analysis"""
        
        self._validate_params(params, ["topic", "target_audience"])
        
        topic = params["topic"]
        target_audience = params["target_audience"]
        content_types = params.get("content_types", ["blog", "article", "guide"])
        
        # Search for existing content
        existing_content_query = f"{topic} {target_audience} {' '.join(content_types)}"
        content_response = await self._execute_search({
            "query": existing_content_query,
            "type": "neural",
            "num_results": 20,
            "filters": {
                "start_published_date": "2023-01-01"
            }
        })
        
        gaps = []
        if content_response.success:
            gaps = self._identify_content_gaps(
                content_response.data["results"],
                topic,
                target_audience,
                content_types
            )
        
        gap_analysis_response = {
            "topic": topic,
            "target_audience": target_audience,
            "content_gaps": gaps,
            "existing_content_count": len(content_response.data["results"]) if content_response.success else 0,
            "gap_opportunities": len(gaps),
            "confidence_score": self._calculate_gap_confidence(gaps)
        }
        
        return self._create_success_response(gap_analysis_response)
    
    # Helper methods for processing search results
    
    def _calculate_confidence_score(self, results: List[SearchResult]) -> float:
        """Calculate confidence score based on search results"""
        
        if not results:
            return 0.0
        
        # Base confidence on number of results and average score
        avg_score = sum(r.score for r in results) / len(results)
        result_count_factor = min(len(results) / 10, 1.0)  # Max factor at 10+ results
        
        return min(avg_score * result_count_factor, 1.0)
    
    def _extract_market_insights(self, results: List[Dict], insight_type: str) -> List[MarketInsight]:
        """Extract market insights from search results"""
        
        insights = []
        
        for result in results:
            # Simple insight extraction (in production, would use NLP)
            insight_text = result.get("snippet", "")
            
            if insight_type == "market_size" and any(keyword in insight_text.lower() for keyword in ["billion", "million", "market size", "revenue"]):
                insight = MarketInsight(
                    topic=f"Market Size - {insight_type}",
                    insight=insight_text[:200],
                    confidence=result.get("score", 0.5),
                    sources=[result.get("url", "")],
                    market_size_indicator="large" if "billion" in insight_text.lower() else "medium"
                )
                insights.append(insight)
            
            elif insight_type == "trends" and any(keyword in insight_text.lower() for keyword in ["trend", "growing", "emerging", "future"]):
                trend_direction = "up" if any(word in insight_text.lower() for word in ["growing", "increasing", "rising"]) else "stable"
                
                insight = MarketInsight(
                    topic=f"Market Trend - {insight_type}",
                    insight=insight_text[:200],
                    confidence=result.get("score", 0.5),
                    sources=[result.get("url", "")],
                    trend_direction=trend_direction
                )
                insights.append(insight)
        
        return insights[:5]  # Limit to top 5 insights
    
    def _extract_competitor_profiles(self, results: List[Dict], product: str) -> List[CompetitorProfile]:
        """Extract competitor profiles from search results"""
        
        competitors = []
        seen_companies = set()
        
        for result in results:
            # Extract company name from title or URL
            title = result.get("title", "")
            url = result.get("url", "")
            snippet = result.get("snippet", "")
            
            # Simple company name extraction
            company_name = title.split(" - ")[0] if " - " in title else title.split(":")[0]
            
            if company_name not in seen_companies and len(company_name) > 2:
                seen_companies.add(company_name)
                
                competitor = CompetitorProfile(
                    name=company_name,
                    url=url,
                    description=snippet[:150],
                    strengths=["Market presence"],  # Would be extracted with NLP
                    weaknesses=["Unknown"],
                    positioning="Competitor in the market",
                    target_audience="Similar to target market"
                )
                competitors.append(competitor)
        
        return competitors[:5]  # Limit to top 5 competitors
    
    def _build_competitor_profile(self, competitor: str, results: List[Dict], focus_areas: List[str]) -> CompetitorProfile:
        """Build detailed competitor profile"""
        
        # Aggregate information from all results
        all_text = " ".join([r.get("snippet", "") for r in results])
        
        return CompetitorProfile(
            name=competitor,
            url=results[0].get("url", "") if results else "",
            description=results[0].get("snippet", "")[:150] if results else "",
            strengths=["Market presence", "Brand recognition"],  # Would extract from text
            weaknesses=["Limited information available"],
            positioning="Established player",
            target_audience="Business market",
            recent_activities=["Product updates", "Market expansion"]  # Would extract from recent content
        )
    
    def _extract_trend_analysis(self, results: List[Dict], industry: str, time_horizon: str) -> List[TrendAnalysis]:
        """Extract trend analysis from search results"""
        
        trends = []
        trend_keywords = set()
        
        for result in results:
            snippet = result.get("snippet", "").lower()
            title = result.get("title", "").lower()
            
            # Simple trend extraction
            if any(keyword in snippet for keyword in ["ai", "artificial intelligence", "machine learning"]):
                if "ai trend" not in trend_keywords:
                    trend_keywords.add("ai trend")
                    trends.append(TrendAnalysis(
                        trend_name="AI Integration",
                        description="Increasing adoption of AI technologies",
                        momentum="growing",
                        time_horizon=time_horizon,
                        relevance_score=0.8,
                        key_drivers=["Technology advancement", "Market demand"],
                        implications=["Automation opportunities", "Competitive advantage"],
                        supporting_evidence=[result.get("url", "")]
                    ))
            
            if any(keyword in snippet for keyword in ["sustainability", "green", "eco-friendly"]):
                if "sustainability trend" not in trend_keywords:
                    trend_keywords.add("sustainability trend")
                    trends.append(TrendAnalysis(
                        trend_name="Sustainability Focus",
                        description="Growing emphasis on sustainable practices",
                        momentum="growing",
                        time_horizon=time_horizon,
                        relevance_score=0.7,
                        key_drivers=["Consumer awareness", "Regulatory pressure"],
                        implications=["Product redesign", "Supply chain changes"],
                        supporting_evidence=[result.get("url", "")]
                    ))
        
        return trends[:3]  # Limit to top 3 trends
    
    def _identify_content_gaps(self, results: List[Dict], topic: str, audience: str, content_types: List[str]) -> List[Dict]:
        """Identify content gaps from existing content analysis"""
        
        # Analyze existing content to find gaps
        existing_topics = set()
        for result in results:
            title = result.get("title", "").lower()
            existing_topics.add(title)
        
        # Identify potential gaps (simplified)
        potential_topics = [
            f"How to get started with {topic}",
            f"{topic} best practices for {audience}",
            f"Common {topic} mistakes to avoid",
            f"{topic} case studies",
            f"Future of {topic}",
            f"{topic} tools and resources",
            f"{topic} ROI and metrics"
        ]
        
        gaps = []
        for potential_topic in potential_topics:
            if not any(potential_topic.lower() in existing.lower() for existing in existing_topics):
                gaps.append({
                    "gap_topic": potential_topic,
                    "content_type": "article",  # Default
                    "opportunity_score": 0.7,
                    "difficulty": "medium",
                    "potential_impact": "high"
                })
        
        return gaps[:5]  # Top 5 gaps
    
    def _calculate_research_confidence(self, insights: List[MarketInsight], competitors: List[CompetitorProfile]) -> float:
        """Calculate confidence for market research"""
        
        insight_confidence = sum(i.confidence for i in insights) / max(len(insights), 1)
        competitor_confidence = 0.8 if competitors else 0.3
        
        return (insight_confidence + competitor_confidence) / 2
    
    def _calculate_competitor_confidence(self, competitors: List[CompetitorProfile]) -> float:
        """Calculate confidence for competitor analysis"""
        
        return min(len(competitors) / 5, 1.0)  # Max confidence with 5+ competitors
    
    def _calculate_trend_confidence(self, trends: List[TrendAnalysis]) -> float:
        """Calculate confidence for trend analysis"""
        
        if not trends:
            return 0.0
        
        avg_relevance = sum(t.relevance_score for t in trends) / len(trends)
        return avg_relevance
    
    def _calculate_gap_confidence(self, gaps: List[Dict]) -> float:
        """Calculate confidence for content gap analysis"""
        
        if not gaps:
            return 0.0
        
        avg_opportunity = sum(g.get("opportunity_score", 0.5) for g in gaps) / len(gaps)
        return avg_opportunity
    
    # Public API methods
    
    async def search(
        self,
        query: str,
        search_type: SearchType = SearchType.AUTO,
        num_results: int = 10,
        filters: Optional[SearchFilters] = None
    ) -> ExaSearchResponse:
        """
        Perform a basic Exa search
        
        Args:
            query: Search query
            search_type: Type of search to perform
            num_results: Number of results to return
            filters: Optional search filters
            
        Returns:
            ExaSearchResponse: Search results with insights
        """
        
        params = {
            "query": query,
            "type": search_type,
            "num_results": num_results
        }
        
        if filters:
            params["filters"] = filters.__dict__
        
        response = await self.request("search", params)
        
        if response.success:
            return ExaSearchResponse(**response.data)
        else:
            raise MCPError(f"Search failed: {response.error}")
    
    async def market_research(
        self,
        product: str,
        target_market: str,
        focus_areas: Optional[List[str]] = None
    ) -> ExaSearchResponse:
        """
        Perform comprehensive market research
        
        Args:
            product: Product or service to research
            target_market: Target market or audience
            focus_areas: Areas to focus on (market_size, trends, competitors)
            
        Returns:
            ExaSearchResponse: Market research insights
        """
        
        params = {
            "product": product,
            "target_market": target_market,
            "focus_areas": focus_areas or ["market_size", "trends", "competitors"]
        }
        
        response = await self.request("market_research", params)
        
        if response.success:
            return ExaSearchResponse(**response.data)
        else:
            raise MCPError(f"Market research failed: {response.error}")
    
    async def analyze_competitors(
        self,
        competitors: List[str],
        analysis_focus: List[str]
    ) -> List[CompetitorProfile]:
        """
        Analyze competitors in detail
        
        Args:
            competitors: List of competitor names or URLs
            analysis_focus: Areas to analyze (positioning, pricing, features)
            
        Returns:
            List[CompetitorProfile]: Detailed competitor profiles
        """
        
        params = {
            "competitors": competitors,
            "analysis_focus": analysis_focus
        }
        
        response = await self.request("competitor_analysis", params)
        
        if response.success:
            return [CompetitorProfile(**comp) for comp in response.data["competitor_profiles"]]
        else:
            raise MCPError(f"Competitor analysis failed: {response.error}")
    
    async def analyze_trends(
        self,
        industry: str,
        time_horizon: str = "medium"
    ) -> List[TrendAnalysis]:
        """
        Analyze industry trends
        
        Args:
            industry: Industry to analyze
            time_horizon: Time horizon (short, medium, long)
            
        Returns:
            List[TrendAnalysis]: Trend analysis results
        """
        
        params = {
            "industry": industry,
            "time_horizon": time_horizon
        }
        
        response = await self.request("trend_analysis", params)
        
        if response.success:
            return [TrendAnalysis(**trend) for trend in response.data["trend_analysis"]]
        else:
            raise MCPError(f"Trend analysis failed: {response.error}")
    
    async def find_content_gaps(
        self,
        topic: str,
        target_audience: str,
        content_types: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Identify content gaps in the market
        
        Args:
            topic: Topic to analyze
            target_audience: Target audience
            content_types: Types of content to analyze
            
        Returns:
            Dict: Content gap analysis results
        """
        
        params = {
            "topic": topic,
            "target_audience": target_audience,
            "content_types": content_types or ["blog", "article", "guide"]
        }
        
        response = await self.request("content_gap_analysis", params)
        
        if response.success:
            return response.data
        else:
            raise MCPError(f"Content gap analysis failed: {response.error}")


# Factory function for easy client creation
def create_exa_client(api_key: str, **kwargs) -> ExaSearchClient:
    """Create an Exa Search client with the given API key"""
    return ExaSearchClient(api_key=api_key, **kwargs)