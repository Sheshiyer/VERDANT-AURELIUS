"""
MarkdownTransformer - The Fourth Pillar of Sophrosyne Alchemy
JSON→Markdown for Gramax, respecting UI limits and structure constraints.
"""

from typing import Dict, List, Any, Optional, Union
from pathlib import Path
import json
import yaml
from datetime import datetime
from pydantic import BaseModel
import re


class MarkdownSection(BaseModel):
    """A section of markdown content."""
    title: str
    content: str
    level: int = 1  # Header level (1-6)
    metadata: Dict[str, Any] = {}


class GramaxFrontmatter(BaseModel):
    """Frontmatter for Gramax compatibility."""
    title: str
    description: Optional[str] = None
    tags: List[str] = []
    stage: Optional[int] = None
    created_at: str
    updated_at: str
    author: str = "Nova - Verdant Aurelius"
    version: str = "1.0.0"
    sidebar_position: Optional[int] = None
    hide_table_of_contents: bool = False


class TransformationResult(BaseModel):
    """Result of JSON to Markdown transformation."""
    success: bool
    markdown_content: str = ""
    frontmatter: Dict[str, Any] = {}
    metadata: Dict[str, Any] = {}
    errors: List[str] = []
    warnings: List[str] = []
    file_path: Optional[str] = None


class MarkdownTransformer:
    """
    JSON→Markdown for Gramax, respecting UI limits and structure constraints.
    
    The Fourth Pillar of Sophrosyne Alchemy transforms validated JSON outputs
    into beautifully formatted Markdown that integrates seamlessly with Gramax.
    """
    
    def __init__(self, gramax_config_path: Optional[Path] = None):
        """
        Initialize the MarkdownTransformer.
        
        Args:
            gramax_config_path: Path to Gramax configuration file
        """
        self.gramax_config_path = gramax_config_path or Path("config/gramax-config.yaml")
        self.gramax_constraints = self._load_gramax_constraints()
        self.supported_callouts = [
            "note", "tip", "info", "warning", "danger", "success", "question"
        ]
        self.max_sidebar_depth = 4
        self.max_content_length = 10000
    
    def _load_gramax_constraints(self) -> Dict[str, Any]:
        """Load Gramax-specific constraints and configuration."""
        default_constraints = {
            "max_sidebar_depth": 4,
            "max_content_length": 10000,
            "supported_callouts": ["note", "tip", "info", "warning", "danger", "success", "question"],
            "auto_toc": True,
            "code_highlighting": True,
            "mermaid_diagrams": True
        }
        
        try:
            if self.gramax_config_path.exists():
                with open(self.gramax_config_path, 'r') as f:
                    config = yaml.safe_load(f)
                return {**default_constraints, **config.get('constraints', {})}
        except Exception:
            pass
        
        return default_constraints
    
    def to_markdown(self, json_output: Dict[str, Any], stage_num: int, 
                   output_path: Optional[Path] = None) -> TransformationResult:
        """
        Transform JSON output to Gramax-compatible Markdown.
        
        Args:
            json_output: JSON data to transform
            stage_num: Transmutation stage number
            output_path: Optional output file path
            
        Returns:
            TransformationResult with markdown content and metadata
        """
        result = TransformationResult(success=True)
        
        try:
            # Generate frontmatter
            frontmatter = self._generate_frontmatter(json_output, stage_num)
            result.frontmatter = frontmatter.dict()
            
            # Transform content based on stage type
            sections = self._transform_by_stage(json_output, stage_num)
            
            # Validate Gramax constraints
            constraint_violations = self._validate_gramax_constraints(sections)
            if constraint_violations:
                result.warnings.extend(constraint_violations)
            
            # Generate markdown content
            markdown_content = self._generate_markdown(frontmatter, sections)
            result.markdown_content = markdown_content
            
            # Set output path
            if output_path:
                result.file_path = str(output_path)
            else:
                result.file_path = f"output/markdown/stage_{stage_num:02d}_{frontmatter.title.lower().replace(' ', '_')}.md"
            
            # Add metadata
            result.metadata = {
                "word_count": len(markdown_content.split()),
                "character_count": len(markdown_content),
                "section_count": len(sections),
                "max_depth": max((s.level for s in sections), default=1),
                "generated_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            result.success = False
            result.errors.append(f"Transformation failed: {str(e)}")
        
        return result
    
    def _generate_frontmatter(self, json_output: Dict[str, Any], stage_num: int) -> GramaxFrontmatter:
        """Generate Gramax frontmatter from JSON output."""
        now = datetime.now().isoformat()
        
        # Extract title from JSON or generate from stage
        title = json_output.get('title') or json_output.get('name') or f"Transmutation {stage_num:02d}"
        
        # Extract description
        description = (json_output.get('description') or 
                      json_output.get('summary') or 
                      f"Content generated from Transmutation Stage {stage_num}")
        
        # Extract or generate tags
        tags = json_output.get('tags', [])
        if not tags:
            stage_names = {
                0: ["foundation", "setup"],
                1: ["market", "personas", "research"],
                2: ["product", "positioning", "benefits"],
                3: ["copy", "messaging", "voice"],
                4: ["email", "sequences", "automation"],
                5: ["campaign", "ads", "video", "press"],
                6: ["retention", "community", "engagement"]
            }
            tags = stage_names.get(stage_num, ["content"])
        
        return GramaxFrontmatter(
            title=title,
            description=description,
            tags=tags,
            stage=stage_num,
            created_at=now,
            updated_at=now,
            sidebar_position=stage_num + 1
        )
    
    def _transform_by_stage(self, json_output: Dict[str, Any], stage_num: int) -> List[MarkdownSection]:
        """Transform JSON based on specific stage requirements."""
        if stage_num == 0:
            return self._transform_foundation_stage(json_output)
        elif stage_num == 1:
            return self._transform_market_understanding(json_output)
        elif stage_num == 2:
            return self._transform_product_detailing(json_output)
        elif stage_num == 3:
            return self._transform_compelling_copy(json_output)
        elif stage_num == 4:
            return self._transform_email_strategy(json_output)
        elif stage_num == 5:
            return self._transform_campaign_messaging(json_output)
        elif stage_num == 6:
            return self._transform_continual_interest(json_output)
        else:
            return self._transform_generic(json_output)
    
    def _transform_foundation_stage(self, json_output: Dict[str, Any]) -> List[MarkdownSection]:
        """Transform Stage 00: Foundation."""
        sections = []
        
        # Project Overview
        if 'project_overview' in json_output:
            overview = json_output['project_overview']
            content = f"""
{overview.get('description', '')}

**Product Name:** {overview.get('product_name', 'N/A')}
**Target Demographic:** {overview.get('target_demographic', 'N/A')}
**Main Challenge:** {overview.get('main_challenge', 'N/A')}
"""
            sections.append(MarkdownSection(
                title="Project Overview",
                content=content.strip(),
                level=2
            ))
        
        # Brand Requirements
        if 'brand_requirements' in json_output:
            brand = json_output['brand_requirements']
            content = self._format_brand_requirements(brand)
            sections.append(MarkdownSection(
                title="Brand Requirements",
                content=content,
                level=2
            ))
        
        return sections
    
    def _transform_market_understanding(self, json_output: Dict[str, Any]) -> List[MarkdownSection]:
        """Transform Stage 01: Market Understanding."""
        sections = []
        
        # Buyer Personas
        if 'personas' in json_output:
            for i, persona in enumerate(json_output['personas']):
                content = self._format_persona(persona)
                sections.append(MarkdownSection(
                    title=f"Persona: {persona.get('name', f'Persona {i+1}')}",
                    content=content,
                    level=2
                ))
        
        # Competitor Analysis
        if 'competitors' in json_output:
            content = self._format_competitors(json_output['competitors'])
            sections.append(MarkdownSection(
                title="Competitor Analysis",
                content=content,
                level=2
            ))
        
        return sections
    
    def _transform_product_detailing(self, json_output: Dict[str, Any]) -> List[MarkdownSection]:
        """Transform Stage 02: Product Detailing."""
        sections = []
        
        # Product Positioning
        if 'positioning' in json_output:
            content = self._format_positioning(json_output['positioning'])
            sections.append(MarkdownSection(
                title="Product Positioning",
                content=content,
                level=2
            ))
        
        # Unique Selling Propositions
        if 'usps' in json_output:
            content = self._format_usps(json_output['usps'])
            sections.append(MarkdownSection(
                title="Unique Selling Propositions",
                content=content,
                level=2
            ))
        
        return sections
    
    def _transform_compelling_copy(self, json_output: Dict[str, Any]) -> List[MarkdownSection]:
        """Transform Stage 03: Compelling Copy."""
        sections = []
        
        # Brand Voice
        if 'brand_voice' in json_output:
            content = self._format_brand_voice(json_output['brand_voice'])
            sections.append(MarkdownSection(
                title="Brand Voice",
                content=content,
                level=2
            ))
        
        # Copy Frameworks
        if 'copy_frameworks' in json_output:
            content = self._format_copy_frameworks(json_output['copy_frameworks'])
            sections.append(MarkdownSection(
                title="Copy Frameworks",
                content=content,
                level=2
            ))
        
        return sections
    
    def _transform_email_strategy(self, json_output: Dict[str, Any]) -> List[MarkdownSection]:
        """Transform Stage 04: Email Strategy."""
        sections = []
        
        # Email Sequences
        if 'email_sequences' in json_output:
            for sequence_name, sequence_data in json_output['email_sequences'].items():
                content = self._format_email_sequence(sequence_data)
                sections.append(MarkdownSection(
                    title=f"Email Sequence: {sequence_name.replace('_', ' ').title()}",
                    content=content,
                    level=2
                ))
        
        return sections
    
    def _transform_campaign_messaging(self, json_output: Dict[str, Any]) -> List[MarkdownSection]:
        """Transform Stage 05: Campaign Messaging."""
        sections = []
        
        # Ad Copy
        if 'ad_copy' in json_output:
            content = self._format_ad_copy(json_output['ad_copy'])
            sections.append(MarkdownSection(
                title="Advertisement Copy",
                content=content,
                level=2
            ))
        
        # Video Scripts
        if 'video_scripts' in json_output:
            content = self._format_video_scripts(json_output['video_scripts'])
            sections.append(MarkdownSection(
                title="Video Scripts",
                content=content,
                level=2
            ))
        
        return sections
    
    def _transform_continual_interest(self, json_output: Dict[str, Any]) -> List[MarkdownSection]:
        """Transform Stage 06: Continual Interest."""
        sections = []
        
        # Retention Strategies
        if 'retention_strategies' in json_output:
            content = self._format_retention_strategies(json_output['retention_strategies'])
            sections.append(MarkdownSection(
                title="Retention Strategies",
                content=content,
                level=2
            ))
        
        return sections
    
    def _transform_generic(self, json_output: Dict[str, Any]) -> List[MarkdownSection]:
        """Generic transformation for unknown stage types."""
        sections = []
        
        for key, value in json_output.items():
            if isinstance(value, (dict, list)):
                content = self._format_complex_data(value)
            else:
                content = str(value)
            
            sections.append(MarkdownSection(
                title=key.replace('_', ' ').title(),
                content=content,
                level=2
            ))
        
        return sections
    
    def _format_persona(self, persona: Dict[str, Any]) -> str:
        """Format persona data as markdown."""
        content = []
        
        if 'demographics' in persona:
            demo = persona['demographics']
            content.append("### Demographics")
            content.append(f"- **Age:** {demo.get('age', 'N/A')}")
            content.append(f"- **Location:** {demo.get('location', 'N/A')}")
            content.append(f"- **Income:** {demo.get('income', 'N/A')}")
            content.append(f"- **Occupation:** {demo.get('occupation', 'N/A')}")
            content.append("")
        
        if 'psychographics' in persona:
            psycho = persona['psychographics']
            content.append("### Psychographics")
            content.append(f"**Values:** {', '.join(psycho.get('values', []))}")
            content.append(f"**Interests:** {', '.join(psycho.get('interests', []))}")
            content.append(f"**Lifestyle:** {psycho.get('lifestyle', 'N/A')}")
            content.append("")
        
        if 'challenges' in persona:
            content.append("### Challenges")
            for challenge in persona['challenges']:
                content.append(f"- {challenge}")
            content.append("")
        
        if 'goals' in persona:
            content.append("### Goals")
            for goal in persona['goals']:
                content.append(f"- {goal}")
            content.append("")
        
        return "\n".join(content)
    
    def _format_competitors(self, competitors: List[Dict[str, Any]]) -> str:
        """Format competitor analysis as markdown."""
        content = []
        
        for competitor in competitors:
            content.append(f"### {competitor.get('name', 'Unknown Competitor')}")
            content.append(f"**Strengths:** {', '.join(competitor.get('strengths', []))}")
            content.append(f"**Weaknesses:** {', '.join(competitor.get('weaknesses', []))}")
            content.append(f"**Market Position:** {competitor.get('market_position', 'N/A')}")
            content.append("")
        
        return "\n".join(content)
    
    def _format_brand_requirements(self, brand: Dict[str, Any]) -> str:
        """Format brand requirements as markdown."""
        content = []
        
        if 'voice' in brand:
            content.append("### Brand Voice")
            content.append(f"**Tone:** {brand['voice'].get('tone', 'N/A')}")
            content.append(f"**Personality:** {brand['voice'].get('personality', 'N/A')}")
            content.append("")
        
        if 'guidelines' in brand:
            content.append("### Guidelines")
            for guideline in brand['guidelines']:
                content.append(f"- {guideline}")
            content.append("")
        
        return "\n".join(content)
    
    def _format_complex_data(self, data: Union[Dict, List]) -> str:
        """Format complex data structures as markdown."""
        if isinstance(data, dict):
            content = []
            for key, value in data.items():
                content.append(f"**{key.replace('_', ' ').title()}:** {value}")
            return "\n".join(content)
        elif isinstance(data, list):
            return "\n".join(f"- {item}" for item in data)
        else:
            return str(data)
    
    def _format_positioning(self, positioning: Dict[str, Any]) -> str:
        """Format product positioning as markdown."""
        content = []
        
        if 'statement' in positioning:
            content.append(f"> {positioning['statement']}")
            content.append("")
        
        if 'key_benefits' in positioning:
            content.append("### Key Benefits")
            for benefit in positioning['key_benefits']:
                content.append(f"- {benefit}")
            content.append("")
        
        return "\n".join(content)
    
    def _format_usps(self, usps: List[str]) -> str:
        """Format USPs as markdown."""
        content = ["### Our Unique Advantages", ""]
        for i, usp in enumerate(usps, 1):
            content.append(f"{i}. **{usp}**")
        return "\n".join(content)
    
    def _format_brand_voice(self, voice: Dict[str, Any]) -> str:
        """Format brand voice as markdown."""
        content = []
        
        if 'characteristics' in voice:
            content.append("### Voice Characteristics")
            for char in voice['characteristics']:
                content.append(f"- {char}")
            content.append("")
        
        if 'examples' in voice:
            content.append("### Examples")
            for example in voice['examples']:
                content.append(f"> {example}")
            content.append("")
        
        return "\n".join(content)
    
    def _format_copy_frameworks(self, frameworks: Dict[str, Any]) -> str:
        """Format copy frameworks as markdown."""
        content = []
        
        for framework_name, framework_data in frameworks.items():
            content.append(f"### {framework_name.replace('_', ' ').title()}")
            if isinstance(framework_data, dict):
                for key, value in framework_data.items():
                    content.append(f"**{key.replace('_', ' ').title()}:** {value}")
            else:
                content.append(str(framework_data))
            content.append("")
        
        return "\n".join(content)
    
    def _format_email_sequence(self, sequence: Dict[str, Any]) -> str:
        """Format email sequence as markdown."""
        content = []
        
        if 'emails' in sequence:
            for i, email in enumerate(sequence['emails'], 1):
                content.append(f"#### Email {i}: {email.get('subject', 'No Subject')}")
                content.append(f"**Send Time:** {email.get('send_time', 'N/A')}")
                content.append(f"**Content:**")
                content.append(f"{email.get('content', 'No content')}")
                content.append("")
        
        return "\n".join(content)
    
    def _format_ad_copy(self, ad_copy: Dict[str, Any]) -> str:
        """Format ad copy as markdown."""
        content = []
        
        for platform, ads in ad_copy.items():
            content.append(f"### {platform.title()} Ads")
            if isinstance(ads, list):
                for i, ad in enumerate(ads, 1):
                    content.append(f"#### Ad Variant {i}")
                    content.append(f"**Headline:** {ad.get('headline', 'N/A')}")
                    content.append(f"**Body:** {ad.get('body', 'N/A')}")
                    content.append(f"**CTA:** {ad.get('cta', 'N/A')}")
                    content.append("")
        
        return "\n".join(content)
    
    def _format_video_scripts(self, scripts: Dict[str, Any]) -> str:
        """Format video scripts as markdown."""
        content = []
        
        for script_name, script_data in scripts.items():
            content.append(f"### {script_name.replace('_', ' ').title()}")
            content.append(f"**Duration:** {script_data.get('duration', 'N/A')}")
            content.append(f"**Script:**")
            content.append(f"{script_data.get('script', 'No script content')}")
            content.append("")
        
        return "\n".join(content)
    
    def _format_retention_strategies(self, strategies: List[Dict[str, Any]]) -> str:
        """Format retention strategies as markdown."""
        content = []
        
        for strategy in strategies:
            content.append(f"### {strategy.get('name', 'Strategy')}")
            content.append(f"**Description:** {strategy.get('description', 'N/A')}")
            content.append(f"**Implementation:** {strategy.get('implementation', 'N/A')}")
            content.append("")
        
        return "\n".join(content)
    
    def _validate_gramax_constraints(self, sections: List[MarkdownSection]) -> List[str]:
        """Validate sections against Gramax constraints."""
        warnings = []
        
        # Check maximum depth
        max_depth = max((s.level for s in sections), default=1)
        if max_depth > self.max_sidebar_depth:
            warnings.append(f"Content depth ({max_depth}) exceeds Gramax limit ({self.max_sidebar_depth})")
        
        # Check total content length
        total_content = "\n".join(s.content for s in sections)
        if len(total_content) > self.max_content_length:
            warnings.append(f"Content length ({len(total_content)}) exceeds Gramax limit ({self.max_content_length})")
        
        return warnings
    
    def _generate_markdown(self, frontmatter: GramaxFrontmatter, sections: List[MarkdownSection]) -> str:
        """Generate final markdown content with frontmatter."""
        content = []
        
        # Add YAML frontmatter
        content.append("---")
        frontmatter_dict = frontmatter.dict(exclude_none=True)
        for key, value in frontmatter_dict.items():
            if isinstance(value, list):
                content.append(f"{key}:")
                for item in value:
                    content.append(f"  - {item}")
            else:
                content.append(f"{key}: {value}")
        content.append("---")
        content.append("")
        
        # Add sections
        for section in sections:
            header = "#" * section.level + " " + section.title
            content.append(header)
            content.append("")
            content.append(section.content)
            content.append("")
        
        return "\n".join(content)
    
    def save_markdown(self, result: TransformationResult, output_path: Optional[Path] = None) -> Path:
        """Save markdown content to file."""
        if output_path is None:
            output_path = Path(result.file_path) if result.file_path else Path("output.md")
        
        # Ensure directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write markdown content
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(result.markdown_content)
        
        return output_path