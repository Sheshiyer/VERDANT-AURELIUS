"""
Markdown Parser MCP Client - JSON to Markdown Transformation
===========================================================

Provides Markdown parsing and generation for the Verdant Aurelius Content Manufacturing Pipeline.

Capabilities:
- JSON to Markdown conversion with Gramax compatibility
- Markdown parsing and validation
- Template-based content generation
- Frontmatter management
- Structure validation and optimization
- Content formatting and styling
"""

import re
import json
import yaml
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass
from enum import Enum
import asyncio

from pydantic import BaseModel, Field, validator
import markdown
from markdown.extensions import codehilite, tables, toc, fenced_code
from markdown.preprocessors import Preprocessor
from markdown.postprocessors import Postprocessor

from .base_client import BaseMCPClient, MCPConfig, MCPRequest, MCPResponse, MCPError


class MarkdownFormat(str, Enum):
    """Supported Markdown formats"""
    STANDARD = "standard"
    GITHUB = "github"
    GRAMAX = "gramax"
    COMMONMARK = "commonmark"


class ContentType(str, Enum):
    """Content types for Markdown generation"""
    ARTICLE = "article"
    GUIDE = "guide"
    REFERENCE = "reference"
    TUTORIAL = "tutorial"
    FAQ = "faq"
    GLOSSARY = "glossary"
    INDEX = "index"


class CalloutType(str, Enum):
    """Supported callout types for Gramax"""
    NOTE = "note"
    TIP = "tip"
    WARNING = "warning"
    DANGER = "danger"
    INFO = "info"
    SUCCESS = "success"
    QUOTE = "quote"


@dataclass
class MarkdownConfig:
    """Configuration for Markdown processing"""
    format: MarkdownFormat = MarkdownFormat.GRAMAX
    max_depth: int = 4
    enable_toc: bool = True
    enable_code_highlighting: bool = True
    enable_tables: bool = True
    enable_callouts: bool = True
    line_length: int = 80
    indent_size: int = 2


class FrontmatterData(BaseModel):
    """Frontmatter data structure"""
    title: str
    description: Optional[str] = None
    author: Optional[str] = None
    created: Optional[datetime] = None
    updated: Optional[datetime] = None
    tags: List[str] = Field(default_factory=list)
    category: Optional[str] = None
    order: Optional[int] = None
    draft: bool = False
    template: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class MarkdownSection(BaseModel):
    """Markdown section structure"""
    level: int = Field(ge=1, le=6)
    title: str
    content: str = ""
    subsections: List['MarkdownSection'] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class MarkdownElement(BaseModel):
    """Individual Markdown element"""
    element_type: str  # heading, paragraph, list, code, table, callout, etc.
    content: str
    level: Optional[int] = None
    attributes: Dict[str, Any] = Field(default_factory=dict)
    children: List['MarkdownElement'] = Field(default_factory=list)


class MarkdownDocument(BaseModel):
    """Complete Markdown document"""
    frontmatter: Optional[FrontmatterData] = None
    sections: List[MarkdownSection] = Field(default_factory=list)
    elements: List[MarkdownElement] = Field(default_factory=list)
    toc: List[Dict[str, Any]] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    word_count: int = 0
    estimated_reading_time: int = 0  # minutes


class ConversionResult(BaseModel):
    """Result of JSON to Markdown conversion"""
    markdown_content: str
    document: MarkdownDocument
    warnings: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)
    statistics: Dict[str, Any] = Field(default_factory=dict)
    gramax_compatible: bool = True


class TemplateVariable(BaseModel):
    """Template variable definition"""
    name: str
    description: str
    required: bool = True
    default_value: Optional[Any] = None
    variable_type: str = "string"
    validation_pattern: Optional[str] = None


class MarkdownTemplate(BaseModel):
    """Markdown template definition"""
    template_id: str
    name: str
    description: str
    content_type: ContentType
    template_content: str
    variables: List[TemplateVariable] = Field(default_factory=list)
    frontmatter_template: Optional[Dict[str, Any]] = None
    gramax_compatible: bool = True
    version: str = "1.0.0"


class MarkdownParserClient(BaseMCPClient[Dict[str, Any]]):
    """
    Markdown Parser MCP Client for JSON to Markdown Transformation
    
    Provides comprehensive Markdown processing for:
    - JSON to Markdown conversion with Gramax compatibility
    - Template-based content generation
    - Markdown parsing and validation
    - Frontmatter management
    - Content structure optimization
    """
    
    def __init__(self, config_path: Optional[str] = None, **config_kwargs):
        config = MCPConfig(
            name="markdown_parser",
            base_url="markdown://",  # Local markdown service
            **config_kwargs
        )
        super().__init__(config)
        
        self.config_path = Path(config_path) if config_path else None
        self.markdown_config = MarkdownConfig()
        
        # Template storage
        self.templates: Dict[str, MarkdownTemplate] = {}
        
        # Markdown processor
        self.markdown_processor = None
        
        # Gramax-specific configurations
        self.gramax_config = {
            "max_sidebar_depth": 4,
            "supported_callouts": [e.value for e in CalloutType],
            "max_content_length": 50000,  # characters
            "max_sections": 20,
            "supported_elements": [
                "heading", "paragraph", "list", "code", "table", 
                "callout", "link", "image", "blockquote"
            ]
        }
        
        # Content transformation rules
        self.transformation_rules = {
            "00-foundation": self._transform_foundation_content,
            "01-market-understanding": self._transform_market_content,
            "02-product-detailing": self._transform_product_content,
            "03-compelling-copy": self._transform_copy_content,
            "04-email-strategy": self._transform_email_content,
            "05-campaign-messaging": self._transform_campaign_content,
            "06-continual-interest": self._transform_retention_content
        }
    
    async def _initialize_connection(self) -> bool:
        """Initialize Markdown Parser"""
        try:
            # Initialize Markdown processor
            self.markdown_processor = markdown.Markdown(
                extensions=[
                    'codehilite',
                    'tables',
                    'toc',
                    'fenced_code',
                    'attr_list',
                    'def_list',
                    'footnotes',
                    'md_in_html'
                ],
                extension_configs={
                    'codehilite': {
                        'css_class': 'highlight',
                        'use_pygments': True
                    },
                    'toc': {
                        'permalink': True,
                        'baselevel': 1,
                        'toc_depth': self.markdown_config.max_depth
                    }
                }
            )
            
            # Load configuration if provided
            if self.config_path and self.config_path.exists():
                await self._load_configuration()
            
            # Load built-in templates
            await self._load_builtin_templates()
            
            self.logger.info("Markdown Parser initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Markdown Parser initialization failed: {str(e)}")
            return False
    
    async def _cleanup_connection(self):
        """Cleanup parser resources"""
        self.templates.clear()
        self.markdown_processor = None
    
    async def _execute_request(self, request: MCPRequest) -> MCPResponse:
        """Execute markdown processing request"""
        
        method = request.method
        params = request.params
        
        try:
            if method == "json_to_markdown":
                return await self._json_to_markdown(params)
            elif method == "markdown_to_json":
                return await self._markdown_to_json(params)
            elif method == "parse_markdown":
                return await self._parse_markdown(params)
            elif method == "validate_markdown":
                return await self._validate_markdown(params)
            elif method == "generate_from_template":
                return await self._generate_from_template(params)
            elif method == "add_template":
                return await self._add_template(params)
            elif method == "get_templates":
                return await self._get_templates(params)
            elif method == "optimize_for_gramax":
                return await self._optimize_for_gramax(params)
            elif method == "generate_toc":
                return await self._generate_toc(params)
            elif method == "format_content":
                return await self._format_content(params)
            else:
                return self._create_error_response(
                    f"Unknown method: {method}",
                    error_code="INVALID_METHOD"
                )
                
        except Exception as e:
            return self._create_error_response(
                f"Markdown processing failed: {str(e)}",
                error_code="PROCESSING_ERROR"
            )
    
    async def _json_to_markdown(self, params: Dict[str, Any]) -> MCPResponse:
        """Convert JSON data to Markdown"""
        
        self._validate_params(params, ["data"])
        
        data = params["data"]
        stage_number = params.get("stage_number", "00")
        content_type = params.get("content_type", ContentType.ARTICLE)
        template_id = params.get("template_id")
        gramax_compatible = params.get("gramax_compatible", True)
        
        try:
            # Use template if specified
            if template_id and template_id in self.templates:
                result = await self._generate_from_template({
                    "template_id": template_id,
                    "variables": data,
                    "gramax_compatible": gramax_compatible
                })
                return result
            
            # Use stage-specific transformation
            if stage_number in self.transformation_rules:
                transformer = self.transformation_rules[stage_number]
                result = await transformer(data, content_type, gramax_compatible)
            else:
                result = await self._generic_json_to_markdown(data, content_type, gramax_compatible)
            
            return self._create_success_response(result.dict())
            
        except Exception as e:
            return self._create_error_response(
                f"JSON to Markdown conversion failed: {str(e)}",
                error_code="CONVERSION_ERROR"
            )
    
    async def _markdown_to_json(self, params: Dict[str, Any]) -> MCPResponse:
        """Convert Markdown to JSON structure"""
        
        self._validate_params(params, ["markdown_content"])
        
        markdown_content = params["markdown_content"]
        include_metadata = params.get("include_metadata", True)
        
        try:
            # Parse the markdown
            document = await self._parse_markdown_content(markdown_content)
            
            # Convert to JSON structure
            json_data = {
                "content": {
                    "sections": [section.dict() for section in document.sections],
                    "elements": [element.dict() for element in document.elements]
                },
                "statistics": {
                    "word_count": document.word_count,
                    "reading_time": document.estimated_reading_time,
                    "section_count": len(document.sections)
                }
            }
            
            if include_metadata and document.frontmatter:
                json_data["metadata"] = document.frontmatter.dict()
            
            if document.toc:
                json_data["table_of_contents"] = document.toc
            
            return self._create_success_response(json_data)
            
        except Exception as e:
            return self._create_error_response(
                f"Markdown to JSON conversion failed: {str(e)}",
                error_code="PARSING_ERROR"
            )
    
    async def _parse_markdown(self, params: Dict[str, Any]) -> MCPResponse:
        """Parse Markdown content into structured format"""
        
        self._validate_params(params, ["markdown_content"])
        
        markdown_content = params["markdown_content"]
        
        try:
            document = await self._parse_markdown_content(markdown_content)
            return self._create_success_response(document.dict())
            
        except Exception as e:
            return self._create_error_response(
                f"Markdown parsing failed: {str(e)}",
                error_code="PARSING_ERROR"
            )
    
    async def _validate_markdown(self, params: Dict[str, Any]) -> MCPResponse:
        """Validate Markdown content"""
        
        self._validate_params(params, ["markdown_content"])
        
        markdown_content = params["markdown_content"]
        gramax_validation = params.get("gramax_validation", True)
        
        try:
            validation_result = await self._validate_markdown_content(
                markdown_content, 
                gramax_validation
            )
            
            return self._create_success_response(validation_result)
            
        except Exception as e:
            return self._create_error_response(
                f"Markdown validation failed: {str(e)}",
                error_code="VALIDATION_ERROR"
            )
    
    async def _generate_from_template(self, params: Dict[str, Any]) -> MCPResponse:
        """Generate Markdown from template"""
        
        self._validate_params(params, ["template_id", "variables"])
        
        template_id = params["template_id"]
        variables = params["variables"]
        gramax_compatible = params.get("gramax_compatible", True)
        
        if template_id not in self.templates:
            return self._create_error_response(
                f"Template not found: {template_id}",
                error_code="TEMPLATE_NOT_FOUND"
            )
        
        try:
            template = self.templates[template_id]
            result = await self._apply_template(template, variables, gramax_compatible)
            
            return self._create_success_response(result.dict())
            
        except Exception as e:
            return self._create_error_response(
                f"Template generation failed: {str(e)}",
                error_code="TEMPLATE_ERROR"
            )
    
    async def _add_template(self, params: Dict[str, Any]) -> MCPResponse:
        """Add a new Markdown template"""
        
        self._validate_params(params, ["template_definition"])
        
        template_data = params["template_definition"]
        
        try:
            template = MarkdownTemplate(**template_data)
            
            # Validate template content
            validation_result = await self._validate_template(template)
            
            if not validation_result["valid"]:
                return self._create_error_response(
                    f"Invalid template: {validation_result['errors']}",
                    error_code="INVALID_TEMPLATE"
                )
            
            # Store template
            self.templates[template.template_id] = template
            
            result = {
                "template_id": template.template_id,
                "added": True,
                "message": f"Template {template.name} added successfully"
            }
            
            return self._create_success_response(result)
            
        except Exception as e:
            return self._create_error_response(
                f"Failed to add template: {str(e)}",
                error_code="TEMPLATE_ADD_ERROR"
            )
    
    async def _get_templates(self, params: Dict[str, Any]) -> MCPResponse:
        """Get available templates"""
        
        content_type_filter = params.get("content_type_filter")
        gramax_only = params.get("gramax_only", False)
        
        templates = list(self.templates.values())
        
        if content_type_filter:
            templates = [t for t in templates if t.content_type == content_type_filter]
        
        if gramax_only:
            templates = [t for t in templates if t.gramax_compatible]
        
        result = {
            "templates": [t.dict() for t in templates],
            "total_templates": len(templates)
        }
        
        return self._create_success_response(result)
    
    async def _optimize_for_gramax(self, params: Dict[str, Any]) -> MCPResponse:
        """Optimize Markdown content for Gramax"""
        
        self._validate_params(params, ["markdown_content"])
        
        markdown_content = params["markdown_content"]
        
        try:
            optimized_content = await self._optimize_gramax_content(markdown_content)
            
            result = {
                "original_content": markdown_content,
                "optimized_content": optimized_content["content"],
                "changes_made": optimized_content["changes"],
                "warnings": optimized_content["warnings"],
                "gramax_compatible": optimized_content["compatible"]
            }
            
            return self._create_success_response(result)
            
        except Exception as e:
            return self._create_error_response(
                f"Gramax optimization failed: {str(e)}",
                error_code="OPTIMIZATION_ERROR"
            )
    
    async def _generate_toc(self, params: Dict[str, Any]) -> MCPResponse:
        """Generate table of contents"""
        
        self._validate_params(params, ["markdown_content"])
        
        markdown_content = params["markdown_content"]
        max_depth = params.get("max_depth", self.markdown_config.max_depth)
        include_links = params.get("include_links", True)
        
        try:
            toc = await self._extract_toc(markdown_content, max_depth, include_links)
            
            result = {
                "table_of_contents": toc,
                "total_headings": len(toc),
                "max_depth_found": max([item["level"] for item in toc]) if toc else 0
            }
            
            return self._create_success_response(result)
            
        except Exception as e:
            return self._create_error_response(
                f"TOC generation failed: {str(e)}",
                error_code="TOC_ERROR"
            )
    
    async def _format_content(self, params: Dict[str, Any]) -> MCPResponse:
        """Format Markdown content"""
        
        self._validate_params(params, ["markdown_content"])
        
        markdown_content = params["markdown_content"]
        format_type = params.get("format", MarkdownFormat.GRAMAX)
        line_length = params.get("line_length", self.markdown_config.line_length)
        
        try:
            formatted_content = await self._format_markdown_content(
                markdown_content, 
                format_type, 
                line_length
            )
            
            result = {
                "original_content": markdown_content,
                "formatted_content": formatted_content,
                "format_applied": format_type
            }
            
            return self._create_success_response(result)
            
        except Exception as e:
            return self._create_error_response(
                f"Content formatting failed: {str(e)}",
                error_code="FORMATTING_ERROR"
            )
    
    # Stage-specific transformation methods
    
    async def _transform_foundation_content(
        self, 
        data: Dict[str, Any], 
        content_type: ContentType, 
        gramax_compatible: bool
    ) -> ConversionResult:
        """Transform foundation stage data to Markdown"""
        
        sections = []
        warnings = []
        
        # Project Overview
        if "project_overview" in data:
            overview = data["project_overview"]
            sections.append(MarkdownSection(
                level=1,
                title="Project Foundation",
                content=self._format_overview_content(overview)
            ))
        
        # Target Demographics
        if "target_demographics" in data:
            demographics = data["target_demographics"]
            sections.append(MarkdownSection(
                level=2,
                title="Target Demographics",
                content=self._format_demographics_content(demographics)
            ))
        
        # Success Metrics
        if "success_metrics" in data:
            metrics = data["success_metrics"]
            sections.append(MarkdownSection(
                level=2,
                title="Success Metrics",
                content=self._format_metrics_content(metrics)
            ))
        
        # Generate frontmatter
        frontmatter = FrontmatterData(
            title="Project Foundation",
            description="Foundation stage output for content manufacturing pipeline",
            category="foundation",
            tags=["foundation", "project-setup", "demographics"],
            created=datetime.now(timezone.utc)
        )
        
        # Create document
        document = MarkdownDocument(
            frontmatter=frontmatter,
            sections=sections,
            word_count=self._count_words(sections),
            estimated_reading_time=self._estimate_reading_time(sections)
        )
        
        # Generate final markdown
        markdown_content = await self._render_document(document, gramax_compatible)
        
        return ConversionResult(
            markdown_content=markdown_content,
            document=document,
            warnings=warnings,
            gramax_compatible=gramax_compatible,
            statistics={"sections": len(sections), "word_count": document.word_count}
        )
    
    async def _transform_market_content(
        self, 
        data: Dict[str, Any], 
        content_type: ContentType, 
        gramax_compatible: bool
    ) -> ConversionResult:
        """Transform market understanding stage data to Markdown"""
        
        sections = []
        warnings = []
        
        # Market Analysis
        if "market_analysis" in data:
            analysis = data["market_analysis"]
            sections.append(MarkdownSection(
                level=1,
                title="Market Understanding",
                content=self._format_market_analysis(analysis)
            ))
        
        # Personas
        if "personas" in data:
            personas = data["personas"]
            persona_section = MarkdownSection(
                level=2,
                title="Target Personas",
                content=""
            )
            
            for i, persona in enumerate(personas):
                persona_subsection = MarkdownSection(
                    level=3,
                    title=f"Persona {i+1}: {persona.get('name', 'Unnamed')}",
                    content=self._format_persona_content(persona)
                )
                persona_section.subsections.append(persona_subsection)
            
            sections.append(persona_section)
        
        # Competitors
        if "competitors" in data:
            competitors = data["competitors"]
            sections.append(MarkdownSection(
                level=2,
                title="Competitive Landscape",
                content=self._format_competitor_analysis(competitors)
            ))
        
        # Generate frontmatter
        frontmatter = FrontmatterData(
            title="Market Understanding",
            description="Market research and persona analysis",
            category="market-research",
            tags=["market-analysis", "personas", "competitors"],
            created=datetime.now(timezone.utc)
        )
        
        # Create document
        document = MarkdownDocument(
            frontmatter=frontmatter,
            sections=sections,
            word_count=self._count_words(sections),
            estimated_reading_time=self._estimate_reading_time(sections)
        )
        
        # Generate final markdown
        markdown_content = await self._render_document(document, gramax_compatible)
        
        return ConversionResult(
            markdown_content=markdown_content,
            document=document,
            warnings=warnings,
            gramax_compatible=gramax_compatible,
            statistics={"sections": len(sections), "word_count": document.word_count}
        )
    
    async def _transform_product_content(
        self, 
        data: Dict[str, Any], 
        content_type: ContentType, 
        gramax_compatible: bool
    ) -> ConversionResult:
        """Transform product detailing stage data to Markdown"""
        
        sections = []
        warnings = []
        
        # Product Positioning
        if "positioning" in data:
            positioning = data["positioning"]
            sections.append(MarkdownSection(
                level=1,
                title="Product Positioning",
                content=self._format_positioning_content(positioning)
            ))
        
        # Unique Selling Propositions
        if "usps" in data:
            usps = data["usps"]
            sections.append(MarkdownSection(
                level=2,
                title="Unique Selling Propositions",
                content=self._format_usps_content(usps)
            ))
        
        # Benefits & Features
        if "benefits" in data:
            benefits = data["benefits"]
            sections.append(MarkdownSection(
                level=2,
                title="Key Benefits",
                content=self._format_benefits_content(benefits)
            ))
        
        # Generate frontmatter
        frontmatter = FrontmatterData(
            title="Product Detailing",
            description="Product positioning and unique value propositions",
            category="product-strategy",
            tags=["positioning", "usps", "benefits"],
            created=datetime.now(timezone.utc)
        )
        
        # Create document
        document = MarkdownDocument(
            frontmatter=frontmatter,
            sections=sections,
            word_count=self._count_words(sections),
            estimated_reading_time=self._estimate_reading_time(sections)
        )
        
        # Generate final markdown
        markdown_content = await self._render_document(document, gramax_compatible)
        
        return ConversionResult(
            markdown_content=markdown_content,
            document=document,
            warnings=warnings,
            gramax_compatible=gramax_compatible,
            statistics={"sections": len(sections), "word_count": document.word_count}
        )
    
    async def _transform_copy_content(
        self, 
        data: Dict[str, Any], 
        content_type: ContentType, 
        gramax_compatible: bool
    ) -> ConversionResult:
        """Transform compelling copy stage data to Markdown"""
        
        sections = []
        warnings = []
        
        # Brand Voice
        if "brand_voice" in data:
            voice = data["brand_voice"]
            sections.append(MarkdownSection(
                level=1,
                title="Brand Voice & Messaging",
                content=self._format_brand_voice_content(voice)
            ))
        
        # Copy Frameworks
        if "copy_frameworks" in data:
            frameworks = data["copy_frameworks"]
            sections.append(MarkdownSection(
                level=2,
                title="Copy Frameworks",
                content=self._format_copy_frameworks(frameworks)
            ))
        
        # Messaging Hierarchy
        if "messaging_hierarchy" in data:
            hierarchy = data["messaging_hierarchy"]
            sections.append(MarkdownSection(
                level=2,
                title="Messaging Hierarchy",
                content=self._format_messaging_hierarchy(hierarchy)
            ))
        
        # Generate frontmatter
        frontmatter = FrontmatterData(
            title="Compelling Copy",
            description="Brand voice and messaging frameworks",
            category="copywriting",
            tags=["brand-voice", "messaging", "copy-frameworks"],
            created=datetime.now(timezone.utc)
        )
        
        # Create document
        document = MarkdownDocument(
            frontmatter=frontmatter,
            sections=sections,
            word_count=self._count_words(sections),
            estimated_reading_time=self._estimate_reading_time(sections)
        )
        
        # Generate final markdown
        markdown_content = await self._render_document(document, gramax_compatible)
        
        return ConversionResult(
            markdown_content=markdown_content,
            document=document,
            warnings=warnings,
            gramax_compatible=gramax_compatible,
            statistics={"sections": len(sections), "word_count": document.word_count}
        )
    
    async def _transform_email_content(
        self, 
        data: Dict[str, Any], 
        content_type: ContentType, 
        gramax_compatible: bool
    ) -> ConversionResult:
        """Transform email strategy stage data to Markdown"""
        
        sections = []
        warnings = []
        
        # Email Strategy Overview
        if "email_strategy" in data:
            strategy = data["email_strategy"]
            sections.append(MarkdownSection(
                level=1,
                title="Email Marketing Strategy",
                content=self._format_email_strategy(strategy)
            ))
        
        # Email Sequences
        if "email_sequences" in data:
            sequences = data["email_sequences"]
            sequences_section = MarkdownSection(
                level=2,
                title="Email Sequences",
                content=""
            )
            
            for sequence_name, sequence_data in sequences.items():
                sequence_subsection = MarkdownSection(
                    level=3,
                    title=sequence_name.replace('_', ' ').title(),
                    content=self._format_email_sequence(sequence_data)
                )
                sequences_section.subsections.append(sequence_subsection)
            
            sections.append(sequences_section)
        
        # Automation Rules
        if "automation_rules" in data:
            automation = data["automation_rules"]
            sections.append(MarkdownSection(
                level=2,
                title="Automation Rules",
                content=self._format_automation_rules(automation)
            ))
        
        # Generate frontmatter
        frontmatter = FrontmatterData(
            title="Email Strategy",
            description="Email marketing sequences and automation",
            category="email-marketing",
            tags=["email-sequences", "automation", "nurturing"],
            created=datetime.now(timezone.utc)
        )
        
        # Create document
        document = MarkdownDocument(
            frontmatter=frontmatter,
            sections=sections,
            word_count=self._count_words(sections),
            estimated_reading_time=self._estimate_reading_time(sections)
        )
        
        # Generate final markdown
        markdown_content = await self._render_document(document, gramax_compatible)
        
        return ConversionResult(
            markdown_content=markdown_content,
            document=document,
            warnings=warnings,
            gramax_compatible=gramax_compatible,
            statistics={"sections": len(sections), "word_count": document.word_count}
        )
    
    async def _transform_campaign_content(
        self, 
        data: Dict[str, Any], 
        content_type: ContentType, 
        gramax_compatible: bool
    ) -> ConversionResult:
        """Transform campaign messaging stage data to Markdown"""
        
        sections = []
        warnings = []
        
        # Campaign Overview
        if "campaign_overview" in data:
            overview = data["campaign_overview"]
            sections.append(MarkdownSection(
                level=1,
                title="Campaign Messaging",
                content=self._format_campaign_overview(overview)
            ))
        
        # Ad Copy
        if "ad_copy" in data:
            ad_copy = data["ad_copy"]
            sections.append(MarkdownSection(
                level=2,
                title="Advertisement Copy",
                content=self._format_ad_copy(ad_copy)
            ))
        
        # Video Scripts
        if "video_scripts" in data:
            scripts = data["video_scripts"]
            sections.append(MarkdownSection(
                level=2,
                title="Video Scripts",
                content=self._format_video_scripts(scripts)
            ))
        
        # Social Media Content
        if "social_content" in data:
            social = data["social_content"]
            sections.append(MarkdownSection(
                level=2,
                title="Social Media Content",
                content=self._format_social_content(social)
            ))
        
        # Generate frontmatter
        frontmatter = FrontmatterData(
            title="Campaign Messaging",
            description="Multi-channel campaign content and messaging",
            category="campaign-marketing",
            tags=["ad-copy", "video-scripts", "social-media"],
            created=datetime.now(timezone.utc)
        )
        
        # Create document
        document = MarkdownDocument(
            frontmatter=frontmatter,
            sections=sections,
            word_count=self._count_words(sections),
            estimated_reading_time=self._estimate_reading_time(sections)
        )
        
        # Generate final markdown
        markdown_content = await self._render_document(document, gramax_compatible)
        
        return ConversionResult(
            markdown_content=markdown_content,
            document=document,
            warnings=warnings,
            gramax_compatible=gramax_compatible,
            statistics={"sections": len(sections), "word_count": document.word_count}
        )
    
    async def _transform_retention_content(
        self, 
        data: Dict[str, Any], 
        content_type: ContentType, 
        gramax_compatible: bool
    ) -> ConversionResult:
        """Transform continual interest stage data to Markdown"""
        
        sections = []
        warnings = []
        
        # Retention Strategy
        if "retention_strategy" in data:
            strategy = data["retention_strategy"]
            sections.append(MarkdownSection(
                level=1,
                title="Continual Interest & Retention",
                content=self._format_retention_strategy(strategy)
            ))
        
        # Community Building
        if "community_building" in data:
            community = data["community_building"]
            sections.append(MarkdownSection(
                level=2,
                title="Community Building",
                content=self._format_community_content(community)
            ))
        
        # User-Generated Content
        if "ugc_strategy" in data:
            ugc = data["ugc_strategy"]
            sections.append(MarkdownSection(
                level=2,
                title="User-Generated Content Strategy",
                content=self._format_ugc_strategy(ugc)
            ))
        
        # Loyalty Programs
        if "loyalty_programs" in data:
            loyalty = data["loyalty_programs"]
            sections.append(MarkdownSection(
                level=2,
                title="Loyalty Programs",
                content=self._format_loyalty_programs(loyalty)
            ))
        
        # Generate frontmatter
        frontmatter = FrontmatterData(
            title="Continual Interest",
            description="Customer retention and community engagement strategies",
            category="retention-marketing",
            tags=["retention", "community", "loyalty", "ugc"],
            created=datetime.now(timezone.utc)
        )
        
        # Create document
        document = MarkdownDocument(
            frontmatter=frontmatter,
            sections=sections,
            word_count=self._count_words(sections),
            estimated_reading_time=self._estimate_reading_time(sections)
        )
        
        # Generate final markdown
        markdown_content = await self._render_document(document, gramax_compatible)
        
        return ConversionResult(
            markdown_content=markdown_content,
            document=document,
            warnings=warnings,
            gramax_compatible=gramax_compatible,
            statistics={"sections": len(sections), "word_count": document.word_count}
        )
    
    async def _generic_json_to_markdown(
        self, 
        data: Dict[str, Any], 
        content_type: ContentType, 
        gramax_compatible: bool
    ) -> ConversionResult:
        """Generic JSON to Markdown conversion"""
        
        sections = []
        warnings = []
        
        # Convert each top-level key to a section
        for key, value in data.items():
            if isinstance(value, dict):
                section_content = self._format_dict_content(value)
            elif isinstance(value, list):
                section_content = self._format_list_content(value)
            else:
                section_content = str(value)
            
            sections.append(MarkdownSection(
                level=1,
                title=key.replace('_', ' ').title(),
                content=section_content
            ))
        
        # Generate basic frontmatter
        frontmatter = FrontmatterData(
            title="Generated Content",
            description="Auto-generated content from JSON data",
            created=datetime.now(timezone.utc)
        )
        
        # Create document
        document = MarkdownDocument(
            frontmatter=frontmatter,
            sections=sections,
            word_count=self._count_words(sections),
            estimated_reading_time=self._estimate_reading_time(sections)
        )
        
        # Generate final markdown
        markdown_content = await self._render_document(document, gramax_compatible)
        
        return ConversionResult(
            markdown_content=markdown_content,
            document=document,
            warnings=warnings,
            gramax_compatible=gramax_compatible,
            statistics={"sections": len(sections), "word_count": document.word_count}
        )
    
    # Content formatting methods
    
    def _format_overview_content(self, overview: Dict[str, Any]) -> str:
        """Format project overview content"""
        content = []
        
        if "description" in overview:
            content.append(overview["description"])
        
        if "objectives" in overview:
            content.append("\n## Objectives\n")
            for obj in overview["objectives"]:
                content.append(f"- {obj}")
        
        if "timeline" in overview:
            content.append(f"\n## Timeline\n{overview['timeline']}")
        
        return "\n".join(content)
    
    def _format_demographics_content(self, demographics: Dict[str, Any]) -> str:
        """Format demographics content"""
        content = []
        
        for demo_key, demo_data in demographics.items():
            content.append(f"### {demo_key.replace('_', ' ').title()}")
            
            if isinstance(demo_data, dict):
                for key, value in demo_data.items():
                    content.append(f"- **{key.replace('_', ' ').title()}**: {value}")
            else:
                content.append(f"{demo_data}")
            
            content.append("")  # Empty line
        
        return "\n".join(content)
    
    def _format_metrics_content(self, metrics: Dict[str, Any]) -> str:
        """Format success metrics content"""
        content = []
        
        if "kpis" in metrics:
            content.append("### Key Performance Indicators")
            for kpi in metrics["kpis"]:
                content.append(f"- {kpi}")
            content.append("")
        
        if "targets" in metrics:
            content.append("### Targets")
            for target_key, target_value in metrics["targets"].items():
                content.append(f"- **{target_key.replace('_', ' ').title()}**: {target_value}")
        
        return "\n".join(content)
    
    def _format_market_analysis(self, analysis: Dict[str, Any]) -> str:
        """Format market analysis content"""
        content = []
        
        if "market_size" in analysis:
            content.append(f"**Market Size**: {analysis['market_size']}")
        
        if "trends" in analysis:
            content.append("\n### Market Trends")
            for trend in analysis["trends"]:
                content.append(f"- {trend}")
        
        if "opportunities" in analysis:
            content.append("\n### Opportunities")
            for opp in analysis["opportunities"]:
                content.append(f"- {opp}")
        
        return "\n".join(content)
    
    def _format_persona_content(self, persona: Dict[str, Any]) -> str:
        """Format persona content"""
        content = []
        
        if "description" in persona:
            content.append(persona["description"])
        
        if "demographics" in persona:
            content.append("\n**Demographics:**")
            for key, value in persona["demographics"].items():
                content.append(f"- {key.replace('_', ' ').title()}: {value}")
        
        if "pain_points" in persona:
            content.append("\n**Pain Points:**")
            for pain in persona["pain_points"]:
                content.append(f"- {pain}")
        
        if "goals" in persona:
            content.append("\n**Goals:**")
            for goal in persona["goals"]:
                content.append(f"- {goal}")
        
        return "\n".join(content)
    
    def _format_competitor_analysis(self, competitors: List[Dict[str, Any]]) -> str:
        """Format competitor analysis content"""
        content = []
        
        for competitor in competitors:
            content.append(f"### {competitor.get('name', 'Competitor')}")
            
            if "strengths" in competitor:
                content.append("**Strengths:**")
                for strength in competitor["strengths"]:
                    content.append(f"- {strength}")
            
            if "weaknesses" in competitor:
                content.append("\n**Weaknesses:**")
                for weakness in competitor["weaknesses"]:
                    content.append(f"- {weakness}")
            
            content.append("")  # Empty line
        
        return "\n".join(content)
    
    def _format_positioning_content(self, positioning: Dict[str, Any]) -> str:
        """Format positioning content"""
        content = []
        
        if "statement" in positioning:
            content.append(f"**Positioning Statement**: {positioning['statement']}")
        
        if "differentiation" in positioning:
            content.append("\n### Differentiation")
            for diff in positioning["differentiation"]:
                content.append(f"- {diff}")
        
        return "\n".join(content)
    
    def _format_usps_content(self, usps: List[str]) -> str:
        """Format USPs content"""
        content = []
        
        for i, usp in enumerate(usps, 1):
            content.append(f"{i}. {usp}")
        
        return "\n".join(content)
    
    def _format_benefits_content(self, benefits: Dict[str, Any]) -> str:
        """Format benefits content"""
        content = []
        
        for benefit_key, benefit_data in benefits.items():
            content.append(f"### {benefit_key.replace('_', ' ').title()}")
            
            if isinstance(benefit_data, dict):
                if "description" in benefit_data:
                    content.append(benefit_data["description"])
                if "proof_points" in benefit_data:
                    content.append("\n**Proof Points:**")
                    for point in benefit_data["proof_points"]:
                        content.append(f"- {point}")
            else:
                content.append(str(benefit_data))
            
            content.append("")  # Empty line
        
        return "\n".join(content)
    
    def _format_brand_voice_content(self, voice: Dict[str, Any]) -> str:
        """Format brand voice content"""
        content = []
        
        if "tone" in voice:
            content.append(f"**Brand Tone**: {voice['tone']}")
        
        if "personality" in voice:
            content.append(f"\n**Brand Personality**: {voice['personality']}")
        
        if "guidelines" in voice:
            content.append("\n### Voice Guidelines")
            for guideline in voice["guidelines"]:
                content.append(f"- {guideline}")
        
        return "\n".join(content)
    
    def _format_copy_frameworks(self, frameworks: Dict[str, Any]) -> str:
        """Format copy frameworks content"""
        content = []
        
        for framework_name, framework_data in frameworks.items():
            content.append(f"### {framework_name.replace('_', ' ').title()}")
            
            if isinstance(framework_data, dict):
                if "structure" in framework_data:
                    content.append("**Structure:**")
                    for step in framework_data["structure"]:
                        content.append(f"- {step}")
                
                if "example" in framework_data:
                    content.append(f"\n**Example**: {framework_data['example']}")
            else:
                content.append(str(framework_data))
            
            content.append("")  # Empty line
        
        return "\n".join(content)
    
    def _format_messaging_hierarchy(self, hierarchy: Dict[str, Any]) -> str:
        """Format messaging hierarchy content"""
        content = []
        
        if "primary_message" in hierarchy:
            content.append(f"**Primary Message**: {hierarchy['primary_message']}")
        
        if "supporting_messages" in hierarchy:
            content.append("\n### Supporting Messages")
            for msg in hierarchy["supporting_messages"]:
                content.append(f"- {msg}")
        
        return "\n".join(content)
    
    def _format_email_strategy(self, strategy: Dict[str, Any]) -> str:
        """Format email strategy content"""
        content = []
        
        if "overview" in strategy:
            content.append(strategy["overview"])
        
        if "objectives" in strategy:
            content.append("\n### Objectives")
            for obj in strategy["objectives"]:
                content.append(f"- {obj}")
        
        return "\n".join(content)
    
    def _format_email_sequence(self, sequence: Dict[str, Any]) -> str:
        """Format email sequence content"""
        content = []
        
        if "description" in sequence:
            content.append(sequence["description"])
        
        if "emails" in sequence:
            content.append("\n#### Email Sequence:")
            for i, email in enumerate(sequence["emails"], 1):
                content.append(f"\n**Email {i}**: {email.get('subject', 'No Subject')}")
                if "content" in email:
                    content.append(f"Content: {email['content'][:200]}...")
                if "timing" in email:
                    content.append(f"Timing: {email['timing']}")
        
        return "\n".join(content)
    
    def _format_automation_rules(self, automation: Dict[str, Any]) -> str:
        """Format automation rules content"""
        content = []
        
        for rule_name, rule_data in automation.items():
            content.append(f"### {rule_name.replace('_', ' ').title()}")
            
            if "trigger" in rule_data:
                content.append(f"**Trigger**: {rule_data['trigger']}")
            
            if "action" in rule_data:
                content.append(f"**Action**: {rule_data['action']}")
            
            content.append("")  # Empty line
        
        return "\n".join(content)
    
    def _format_campaign_overview(self, overview: Dict[str, Any]) -> str:
        """Format campaign overview content"""
        content = []
        
        if "strategy" in overview:
            content.append(f"**Campaign Strategy**: {overview['strategy']}")
        
        if "channels" in overview:
            content.append("\n### Channels")
            for channel in overview["channels"]:
                content.append(f"- {channel}")
        
        return "\n".join(content)
    
    def _format_ad_copy(self, ad_copy: Dict[str, Any]) -> str:
        """Format ad copy content"""
        content = []
        
        for platform, copy_data in ad_copy.items():
            content.append(f"### {platform.title()}")
            
            if isinstance(copy_data, list):
                for i, copy_variant in enumerate(copy_data, 1):
                    content.append(f"\n**Variant {i}:**")
                    if isinstance(copy_variant, dict):
                        for key, value in copy_variant.items():
                            content.append(f"- {key.title()}: {value}")
                    else:
                        content.append(f"- {copy_variant}")
            else:
                content.append(str(copy_data))
            
            content.append("")  # Empty line
        
        return "\n".join(content)
    
    def _format_video_scripts(self, scripts: Dict[str, Any]) -> str:
        """Format video scripts content"""
        content = []
        
        for script_name, script_data in scripts.items():
            content.append(f"### {script_name.replace('_', ' ').title()}")
            
            if "hook" in script_data:
                content.append(f"**Hook**: {script_data['hook']}")
            
            if "body" in script_data:
                content.append(f"\n**Body**: {script_data['body']}")
            
            if "cta" in script_data:
                content.append(f"\n**Call to Action**: {script_data['cta']}")
            
            content.append("")  # Empty line
        
        return "\n".join(content)
    
    def _format_social_content(self, social: Dict[str, Any]) -> str:
        """Format social media content"""
        content = []
        
        for platform, platform_content in social.items():
            content.append(f"### {platform.title()}")
            
            if isinstance(platform_content, list):
                for i, post in enumerate(platform_content, 1):
                    content.append(f"\n**Post {i}**: {post}")
            else:
                content.append(str(platform_content))
            
            content.append("")  # Empty line
        
        return "\n".join(content)
    
    def _format_retention_strategy(self, strategy: Dict[str, Any]) -> str:
        """Format retention strategy content"""
        content = []
        
        if "overview" in strategy:
            content.append(strategy["overview"])
        
        if "tactics" in strategy:
            content.append("\n### Retention Tactics")
            for tactic in strategy["tactics"]:
                content.append(f"- {tactic}")
        
        return "\n".join(content)
    
    def _format_community_content(self, community: Dict[str, Any]) -> str:
        """Format community building content"""
        content = []
        
        if "strategy" in community:
            content.append(f"**Community Strategy**: {community['strategy']}")
        
        if "initiatives" in community:
            content.append("\n### Community Initiatives")
            for initiative in community["initiatives"]:
                content.append(f"- {initiative}")
        
        return "\n".join(content)
    
    def _format_ugc_strategy(self, ugc: Dict[str, Any]) -> str:
        """Format UGC strategy content"""
        content = []
        
        if "approach" in ugc:
            content.append(f"**UGC Approach**: {ugc['approach']}")
        
        if "prompts" in ugc:
            content.append("\n### Content Prompts")
            for prompt in ugc["prompts"]:
                content.append(f"- {prompt}")
        
        return "\n".join(content)
    
    def _format_loyalty_programs(self, loyalty: Dict[str, Any]) -> str:
        """Format loyalty programs content"""
        content = []
        
        for program_name, program_data in loyalty.items():
            content.append(f"### {program_name.replace('_', ' ').title()}")
            
            if "description" in program_data:
                content.append(program_data["description"])
            
            if "benefits" in program_data:
                content.append("\n**Benefits:**")
                for benefit in program_data["benefits"]:
                    content.append(f"- {benefit}")
            
            content.append("")  # Empty line
        
        return "\n".join(content)
    
    def _format_dict_content(self, data: Dict[str, Any]) -> str:
        """Format dictionary content"""
        content = []
        
        for key, value in data.items():
            if isinstance(value, (dict, list)):
                content.append(f"**{key.replace('_', ' ').title()}**:")
                if isinstance(value, dict):
                    for sub_key, sub_value in value.items():
                        content.append(f"- {sub_key.replace('_', ' ').title()}: {sub_value}")
                else:
                    for item in value:
                        content.append(f"- {item}")
            else:
                content.append(f"**{key.replace('_', ' ').title()}**: {value}")
        
        return "\n".join(content)
    
    def _format_list_content(self, data: List[Any]) -> str:
        """Format list content"""
        content = []
        
        for item in data:
            if isinstance(item, dict):
                content.append("---")
                for key, value in item.items():
                    content.append(f"**{key.replace('_', ' ').title()}**: {value}")
            else:
                content.append(f"- {item}")
        
        return "\n".join(content)
    
    # Core processing methods
    
    async def _parse_markdown_content(self, markdown_content: str) -> MarkdownDocument:
        """Parse Markdown content into structured document"""
        
        # Extract frontmatter
        frontmatter = None
        content = markdown_content
        
        if markdown_content.startswith('---'):
            parts = markdown_content.split('---', 2)
            if len(parts) >= 3:
                try:
                    frontmatter_data = yaml.safe_load(parts[1])
                    frontmatter = FrontmatterData(**frontmatter_data)
                    content = parts[2].strip()
                except Exception as e:
                    self.logger.warning(f"Failed to parse frontmatter: {str(e)}")
        
        # Parse content with markdown processor
        html_output = self.markdown_processor.convert(content)
        
        # Extract sections and elements
        sections = await self._extract_sections(content)
        elements = await self._extract_elements(content)
        toc = await self._extract_toc(content)
        
        # Calculate statistics
        word_count = self._count_words_from_text(content)
        reading_time = self._estimate_reading_time_from_text(content)
        
        document = MarkdownDocument(
            frontmatter=frontmatter,
            sections=sections,
            elements=elements,
            toc=toc,
            word_count=word_count,
            estimated_reading_time=reading_time
        )
        
        return document
    
    async def _extract_sections(self, content: str) -> List[MarkdownSection]:
        """Extract sections from Markdown content"""
        
        sections = []
        lines = content.split('\n')
        current_section = None
        current_content = []
        
        for line in lines:
            # Check if line is a heading
            heading_match = re.match(r'^(#{1,6})\s+(.+)$', line)
            
            if heading_match:
                # Save previous section
                if current_section:
                    current_section.content = '\n'.join(current_content).strip()
                    sections.append(current_section)
                
                # Start new section
                level = len(heading_match.group(1))
                title = heading_match.group(2)
                
                current_section = MarkdownSection(
                    level=level,
                    title=title,
                    content=""
                )
                current_content = []
            else:
                # Add to current section content
                if current_section:
                    current_content.append(line)
        
        # Save last section
        if current_section:
            current_section.content = '\n'.join(current_content).strip()
            sections.append(current_section)
        
        return sections
    
    async def _extract_elements(self, content: str) -> List[MarkdownElement]:
        """Extract elements from Markdown content"""
        
        elements = []
        lines = content.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Heading
            if line.startswith('#'):
                level = len(line) - len(line.lstrip('#'))
                title = line.lstrip('#').strip()
                elements.append(MarkdownElement(
                    element_type="heading",
                    content=title,
                    level=level
                ))
            
            # List item
            elif line.startswith(('- ', '* ', '+ ')) or re.match(r'^\d+\.\s', line):
                elements.append(MarkdownElement(
                    element_type="list_item",
                    content=line
                ))
            
            # Code block
            elif line.startswith('```'):
                elements.append(MarkdownElement(
                    element_type="code_block",
                    content=line
                ))
            
            # Blockquote
            elif line.startswith('>'):
                elements.append(MarkdownElement(
                    element_type="blockquote",
                    content=line[1:].strip()
                ))
            
            # Regular paragraph
            else:
                elements.append(MarkdownElement(
                    element_type="paragraph",
                    content=line
                ))
        
        return elements
    
    async def _extract_toc(
        self, 
        content: str, 
        max_depth: int = None, 
        include_links: bool = True
    ) -> List[Dict[str, Any]]:
        """Extract table of contents from Markdown content"""
        
        if max_depth is None:
            max_depth = self.markdown_config.max_depth
        
        toc = []
        lines = content.split('\n')
        
        for line in lines:
            heading_match = re.match(r'^(#{1,6})\s+(.+)$', line)
            
            if heading_match:
                level = len(heading_match.group(1))
                title = heading_match.group(2)
                
                if level <= max_depth:
                    toc_item = {
                        "level": level,
                        "title": title,
                        "anchor": self._generate_anchor(title) if include_links else None
                    }
                    toc.append(toc_item)
        
        return toc
    
    async def _render_document(self, document: MarkdownDocument, gramax_compatible: bool) -> str:
        """Render document to final Markdown content"""
        
        content_parts = []
        
        # Add frontmatter
        if document.frontmatter:
            frontmatter_yaml = yaml.dump(document.frontmatter.dict(exclude_none=True), default_flow_style=False)
            content_parts.append(f"---\n{frontmatter_yaml}---\n")
        
        # Add sections
        for section in document.sections:
            content_parts.append(self._render_section(section))
        
        # Join all parts
        markdown_content = "\n".join(content_parts)
        
        # Optimize for Gramax if requested
        if gramax_compatible:
            optimization_result = await self._optimize_gramax_content(markdown_content)
            markdown_content = optimization_result["content"]
        
        return markdown_content
    
    def _render_section(self, section: MarkdownSection) -> str:
        """Render a single section to Markdown"""
        
        content_parts = []
        
        # Add section heading
        heading_prefix = "#" * section.level
        content_parts.append(f"{heading_prefix} {section.title}")
        
        # Add section content
        if section.content:
            content_parts.append(section.content)
        
        # Add subsections
        for subsection in section.subsections:
            content_parts.append(self._render_section(subsection))
        
        return "\n\n".join(content_parts)
    
    async def _optimize_gramax_content(self, content: str) -> Dict[str, Any]:
        """Optimize content for Gramax compatibility"""
        
        optimized_content = content
        changes = []
        warnings = []
        
        # Check and fix heading depth
        lines = content.split('\n')
        optimized_lines = []
        
        for line in lines:
            heading_match = re.match(r'^(#{1,6})\s+(.+)$', line)
            
            if heading_match:
                level = len(heading_match.group(1))
                title = heading_match.group(2)
                
                if level > self.gramax_config["max_sidebar_depth"]:
                    # Reduce heading level
                    new_level = self.gramax_config["max_sidebar_depth"]
                    new_line = f"{'#' * new_level} {title}"
                    optimized_lines.append(new_line)
                    changes.append(f"Reduced heading level from {level} to {new_level}: {title}")
                else:
                    optimized_lines.append(line)
            else:
                optimized_lines.append(line)
        
        optimized_content = '\n'.join(optimized_lines)
        
        # Check content length
        if len(optimized_content) > self.gramax_config["max_content_length"]:
            warnings.append(f"Content length ({len(optimized_content)}) exceeds Gramax limit ({self.gramax_config['max_content_length']})")
        
        # Validate callouts
        callout_pattern = r':::(\w+)'
        callouts = re.findall(callout_pattern, optimized_content)
        
        for callout in callouts:
            if callout not in self.gramax_config["supported_callouts"]:
                warnings.append(f"Unsupported callout type: {callout}")
        
        return {
            "content": optimized_content,
            "changes": changes,
            "warnings": warnings,
            "compatible": len(warnings) == 0
        }
    
    async def _validate_markdown_content(
        self, 
        content: str, 
        gramax_validation: bool = True
    ) -> Dict[str, Any]:
        """Validate Markdown content"""
        
        validation_result = {
            "valid": True,
            "errors": [],
            "warnings": [],
            "statistics": {}
        }
        
        try:
            # Parse content
            document = await self._parse_markdown_content(content)
            
            # Basic validation
            if not document.sections and not document.elements:
                validation_result["errors"].append("No content found")
                validation_result["valid"] = False
            
            # Gramax-specific validation
            if gramax_validation:
                gramax_result = await self._optimize_gramax_content(content)
                validation_result["warnings"].extend(gramax_result["warnings"])
                
                if not gramax_result["compatible"]:
                    validation_result["valid"] = False
            
            # Statistics
            validation_result["statistics"] = {
                "word_count": document.word_count,
                "section_count": len(document.sections),
                "heading_count": len([e for e in document.elements if e.element_type == "heading"]),
                "estimated_reading_time": document.estimated_reading_time
            }
            
        except Exception as e:
            validation_result["errors"].append(f"Validation failed: {str(e)}")
            validation_result["valid"] = False
        
        return validation_result
    
    async def _apply_template(
        self, 
        template: MarkdownTemplate, 
        variables: Dict[str, Any], 
        gramax_compatible: bool
    ) -> ConversionResult:
        """Apply template with variables"""
        
        # Validate required variables
        missing_vars = []
        for var in template.variables:
            if var.required and var.name not in variables:
                missing_vars.append(var.name)
        
        if missing_vars:
            raise ValueError(f"Missing required variables: {missing_vars}")
        
        # Prepare template variables
        template_vars = {}
        for var in template.variables:
            if var.name in variables:
                template_vars[var.name] = variables[var.name]
            elif var.default_value is not None:
                template_vars[var.name] = var.default_value
        
        # Render template content
        try:
            from jinja2 import Template
            jinja_template = Template(template.template_content)
            rendered_content = jinja_template.render(**template_vars)
        except Exception as e:
            raise ValueError(f"Template rendering failed: {str(e)}")
        
        # Generate frontmatter if template has frontmatter template
        frontmatter = None
        if template.frontmatter_template:
            try:
                frontmatter_template = Template(yaml.dump(template.frontmatter_template))
                frontmatter_yaml = frontmatter_template.render(**template_vars)
                frontmatter_data = yaml.safe_load(frontmatter_yaml)
                frontmatter = FrontmatterData(**frontmatter_data)
            except Exception as e:
                self.logger.warning(f"Failed to render frontmatter template: {str(e)}")
        
        # Parse rendered content
        document = await self._parse_markdown_content(rendered_content)
        if frontmatter:
            document.frontmatter = frontmatter
        
        # Generate final markdown
        markdown_content = await self._render_document(document, gramax_compatible)
        
        return ConversionResult(
            markdown_content=markdown_content,
            document=document,
            warnings=[],
            gramax_compatible=gramax_compatible and template.gramax_compatible,
            statistics={"template_used": template.template_id, "variables_applied": len(template_vars)}
        )
    
    async def _validate_template(self, template: MarkdownTemplate) -> Dict[str, Any]:
        """Validate template definition"""
        
        validation_result = {
            "valid": True,
            "errors": [],
            "warnings": []
        }
        
        # Check template content
        if not template.template_content.strip():
            validation_result["errors"].append("Template content is empty")
            validation_result["valid"] = False
        
        # Validate Jinja2 syntax
        try:
            from jinja2 import Template
            Template(template.template_content)
        except Exception as e:
            validation_result["errors"].append(f"Invalid Jinja2 syntax: {str(e)}")
            validation_result["valid"] = False
        
        # Check variable definitions
        for var in template.variables:
            if var.validation_pattern:
                try:
                    re.compile(var.validation_pattern)
                except re.error as e:
                    validation_result["errors"].append(f"Invalid regex pattern for variable {var.name}: {str(e)}")
                    validation_result["valid"] = False
        
        return validation_result
    
    async def _format_markdown_content(
        self, 
        content: str, 
        format_type: MarkdownFormat, 
        line_length: int
    ) -> str:
        """Format Markdown content according to specified format"""
        
        lines = content.split('\n')
        formatted_lines = []
        
        for line in lines:
            # Skip empty lines and code blocks
            if not line.strip() or line.strip().startswith('```'):
                formatted_lines.append(line)
                continue
            
            # Format based on type
            if format_type == MarkdownFormat.GRAMAX:
                # Gramax-specific formatting
                formatted_line = self._format_gramax_line(line, line_length)
            elif format_type == MarkdownFormat.GITHUB:
                # GitHub-specific formatting
                formatted_line = self._format_github_line(line, line_length)
            else:
                # Standard formatting
                formatted_line = self._format_standard_line(line, line_length)
            
            formatted_lines.append(formatted_line)
        
        return '\n'.join(formatted_lines)
    
    def _format_gramax_line(self, line: str, line_length: int) -> str:
        """Format line for Gramax"""
        # Gramax-specific formatting rules
        return line  # Placeholder - implement specific rules
    
    def _format_github_line(self, line: str, line_length: int) -> str:
        """Format line for GitHub"""
        # GitHub-specific formatting rules
        return line  # Placeholder - implement specific rules
    
    def _format_standard_line(self, line: str, line_length: int) -> str:
        """Format line with standard rules"""
        # Standard formatting rules
        return line  # Placeholder - implement specific rules
    
    # Utility methods
    
    def _count_words(self, sections: List[MarkdownSection]) -> int:
        """Count words in sections"""
        total_words = 0
        
        for section in sections:
            total_words += self._count_words_from_text(section.content)
            total_words += self._count_words(section.subsections)
        
        return total_words
    
    def _count_words_from_text(self, text: str) -> int:
        """Count words in text"""
        # Remove markdown formatting
        clean_text = re.sub(r'[#*_`\[\]()]', '', text)
        words = clean_text.split()
        return len(words)
    
    def _estimate_reading_time(self, sections: List[MarkdownSection]) -> int:
        """Estimate reading time in minutes"""
        word_count = self._count_words(sections)
        return max(1, word_count // 200)  # Assume 200 words per minute
    
    def _estimate_reading_time_from_text(self, text: str) -> int:
        """Estimate reading time from text"""
        word_count = self._count_words_from_text(text)
        return max(1, word_count // 200)
    
    def _generate_anchor(self, title: str) -> str:
        """Generate anchor link from title"""
        # Convert to lowercase and replace spaces with hyphens
        anchor = title.lower().replace(' ', '-')
        # Remove special characters
        anchor = re.sub(r'[^a-z0-9\-]', '', anchor)
        return anchor
    
    async def _load_configuration(self):
        """Load configuration from file"""
        try:
            with open(self.config_path, 'r') as f:
                config_data = yaml.safe_load(f)
            
            if 'markdown_config' in config_data:
                self.markdown_config = MarkdownConfig(**config_data['markdown_config'])
            
            if 'gramax_config' in config_data:
                self.gramax_config.update(config_data['gramax_config'])
                
        except Exception as e:
            self.logger.warning(f"Failed to load configuration: {str(e)}")
    
    async def _load_builtin_templates(self):
        """Load built-in templates"""
        
        # Foundation template
        foundation_template = MarkdownTemplate(
            template_id="foundation",
            name="Foundation Stage Template",
            description="Template for foundation stage output",
            content_type=ContentType.GUIDE,
            template_content="""# {{ project_name }} - Foundation

## Project Overview
{{ project_overview }}

## Target Demographics
{% for demo in target_demographics %}
### {{ demo.name }}
{{ demo.description }}

**Key Characteristics:**
{% for char in demo.characteristics %}
- {{ char }}
{% endfor %}
{% endfor %}

## Success Metrics
{% for metric in success_metrics %}
- **{{ metric.name }}**: {{ metric.target }}
{% endfor %}
""",
            variables=[
                TemplateVariable(name="project_name", description="Project name", required=True),
                TemplateVariable(name="project_overview", description="Project overview", required=True),
                TemplateVariable(name="target_demographics", description="Target demographics", required=True),
                TemplateVariable(name="success_metrics", description="Success metrics", required=True)
            ],
            frontmatter_template={
                "title": "{{ project_name }} - Foundation",
                "description": "Foundation stage for {{ project_name }}",
                "category": "foundation",
                "tags": ["foundation", "project-setup"]
            }
        )
        
        self.templates["foundation"] = foundation_template
        
        # Market Understanding template
        market_template = MarkdownTemplate(
            template_id="market_understanding",
            name="Market Understanding Template",
            description="Template for market research stage",
            content_type=ContentType.REFERENCE,
            template_content="""# Market Understanding - {{ project_name }}

## Market Analysis
{{ market_analysis }}

## Target Personas
{% for persona in personas %}
### {{ persona.name }}
{{ persona.description }}

**Demographics:**
{% for key, value in persona.demographics.items() %}
- {{ key }}: {{ value }}
{% endfor %}

**Pain Points:**
{% for pain in persona.pain_points %}
- {{ pain }}
{% endfor %}

**Goals:**
{% for goal in persona.goals %}
- {{ goal }}
{% endfor %}
{% endfor %}

## Competitive Landscape
{% for competitor in competitors %}
### {{ competitor.name }}
{{ competitor.description }}

**Strengths:**
{% for strength in competitor.strengths %}
- {{ strength }}
{% endfor %}

**Weaknesses:**
{% for weakness in competitor.weaknesses %}
- {{ weakness }}
{% endfor %}
{% endfor %}
""",
            variables=[
                TemplateVariable(name="project_name", description="Project name", required=True),
                TemplateVariable(name="market_analysis", description="Market analysis", required=True),
                TemplateVariable(name="personas", description="Target personas", required=True),
                TemplateVariable(name="competitors", description="Competitor analysis", required=True)
            ],
            frontmatter_template={
                "title": "Market Understanding - {{ project_name }}",
                "description": "Market research and analysis for {{ project_name }}",
                "category": "market-research",
                "tags": ["market-analysis", "personas", "competitors"]
            }
        )
        
        self.templates["market_understanding"] = market_template
        
        self.logger.info(f"Loaded {len(self.templates)} built-in templates")


# Enable forward references for Pydantic models
MarkdownSection.model_rebuild()
MarkdownElement.model_rebuild()