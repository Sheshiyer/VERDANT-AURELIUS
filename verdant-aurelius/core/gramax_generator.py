"""
Gramax Document Generation Pipeline
Transforms brand data into structured documentation with Git synchronization.
"""

import os
import json
import yaml
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import subprocess
import shutil
import logging
from jinja2 import Environment, FileSystemLoader, Template

@dataclass
class DocumentSection:
    """Represents a documentation section"""
    title: str
    content: str
    order: int
    subsections: List['DocumentSection'] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    template_used: Optional[str] = None

@dataclass
class GramaxDocument:
    """Complete Gramax document structure"""
    title: str
    description: str
    sections: List[DocumentSection]
    frontmatter: Dict[str, Any] = field(default_factory=dict)
    navigation: Dict[str, Any] = field(default_factory=dict)
    generated_at: str = field(default_factory=lambda: datetime.now().isoformat())

@dataclass
class GitSyncResult:
    """Result of Git synchronization"""
    success: bool
    commit_hash: Optional[str] = None
    branch_name: Optional[str] = None
    files_changed: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

class MarkdownTransformer:
    """Transforms JSON data to structured Markdown for Gramax"""
    
    def __init__(self, template_dir: Optional[str] = None):
        self.logger = logging.getLogger(__name__)
        
        # Setup Jinja2 environment
        if template_dir and Path(template_dir).exists():
            self.jinja_env = Environment(loader=FileSystemLoader(template_dir))
        else:
            # Use built-in templates
            self.jinja_env = Environment(loader=FileSystemLoader('.'))
        
        # Gramax constraints
        self.max_sidebar_depth = 4
        self.supported_callouts = [
            'note', 'tip', 'warning', 'danger', 'info', 'success'
        ]
        
        # Built-in templates
        self.builtin_templates = {
            'persona': self._get_persona_template(),
            'product': self._get_product_template(),
            'campaign': self._get_campaign_template(),
            'email': self._get_email_template(),
            'brand': self._get_brand_template()
        }
    
    def transform_brand_data(self, brand_data: Dict[str, Any]) -> GramaxDocument:
        """Transform complete brand data to Gramax document"""
        
        try:
            # Create main document
            doc = GramaxDocument(
                title=brand_data.get('name', 'Brand Documentation'),
                description=brand_data.get('description', 'Generated brand documentation'),
                sections=[],
                frontmatter={
                    'title': brand_data.get('name', 'Brand Documentation'),
                    'description': brand_data.get('description', ''),
                    'generated_by': 'Verdant Aurelius',
                    'version': '1.0',
                    'last_updated': datetime.now().isoformat()
                }
            )
            
            # Transform each section
            sections_config = [
                ('foundation', 'Foundation', 1),
                ('market_understanding', 'Market Understanding', 2),
                ('product_detailing', 'Product Detailing', 3),
                ('compelling_copy', 'Compelling Copy', 4),
                ('email_strategy', 'Email Strategy', 5),
                ('campaign_messaging', 'Campaign Messaging', 6),
                ('continual_interest', 'Continual Interest', 7)
            ]
            
            for section_key, section_title, order in sections_config:
                if section_key in brand_data:
                    section = self._transform_section(
                        section_key, 
                        section_title, 
                        brand_data[section_key], 
                        order
                    )
                    doc.sections.append(section)
            
            # Generate navigation
            doc.navigation = self._generate_navigation(doc.sections)
            
            return doc
            
        except Exception as e:
            self.logger.error(f"Error transforming brand data: {e}")
            raise
    
    def transform_to_markdown_files(self, document: GramaxDocument, output_dir: str) -> List[str]:
        """Transform document to individual markdown files"""
        
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        created_files = []
        
        try:
            # Create main index file
            index_content = self._create_index_content(document)
            index_file = output_path / "README.md"
            
            with open(index_file, 'w', encoding='utf-8') as f:
                f.write(index_content)
            created_files.append(str(index_file))
            
            # Create section files
            for section in document.sections:
                section_files = self._create_section_files(section, output_path)
                created_files.extend(section_files)
            
            # Create navigation file
            nav_file = output_path / ".gramax" / "catalog.yaml"
            nav_file.parent.mkdir(exist_ok=True)
            
            with open(nav_file, 'w', encoding='utf-8') as f:
                yaml.dump(document.navigation, f, default_flow_style=False)
            created_files.append(str(nav_file))
            
            return created_files
            
        except Exception as e:
            self.logger.error(f"Error creating markdown files: {e}")
            raise
    
    def _transform_section(self, key: str, title: str, data: Any, order: int) -> DocumentSection:
        """Transform a data section to DocumentSection"""
        
        # Determine template to use
        template_name = self._get_template_for_section(key)
        
        # Generate content
        if template_name in self.builtin_templates:
            template = Template(self.builtin_templates[template_name])
            content = template.render(data=data, section_key=key)
        else:
            # Fallback to JSON representation
            content = self._json_to_markdown(data)
        
        section = DocumentSection(
            title=title,
            content=content,
            order=order,
            template_used=template_name,
            metadata={
                'section_key': key,
                'data_type': type(data).__name__,
                'generated_at': datetime.now().isoformat()
            }
        )
        
        # Handle subsections for complex data
        if isinstance(data, dict):
            subsections = self._create_subsections(data, key)
            section.subsections = subsections
        
        return section
    
    def _create_subsections(self, data: Dict[str, Any], parent_key: str) -> List[DocumentSection]:
        """Create subsections from nested data"""
        
        subsections = []
        order = 1
        
        for key, value in data.items():
            if isinstance(value, (dict, list)) and key not in ['metadata', '_internal']:
                subsection = DocumentSection(
                    title=self._format_title(key),
                    content=self._format_subsection_content(key, value),
                    order=order,
                    metadata={
                        'parent_section': parent_key,
                        'data_key': key
                    }
                )
                subsections.append(subsection)
                order += 1
        
        return subsections
    
    def _create_index_content(self, document: GramaxDocument) -> str:
        """Create main index content"""
        
        template = Template("""---
{{ frontmatter | to_yaml }}
---

# {{ title }}

{{ description }}

## Table of Contents

{% for section in sections %}
- [{{ section.title }}](./{{ section.title | slugify }}/README.md)
{% endfor %}

## Generated Information

- **Generated At**: {{ generated_at }}
- **Generator**: Verdant Aurelius
- **Sections**: {{ sections | length }}

---

*This documentation was automatically generated from brand data. For questions or updates, please refer to the source brand configuration.*
""")
        
        # Add custom filters
        def slugify(text):
            return text.lower().replace(' ', '-').replace('_', '-')
        
        def to_yaml(data):
            return yaml.dump(data, default_flow_style=False).strip()
        
        template.globals['slugify'] = slugify
        template.globals['to_yaml'] = to_yaml
        
        return template.render(
            frontmatter=document.frontmatter,
            title=document.title,
            description=document.description,
            sections=document.sections,
            generated_at=document.generated_at
        )
    
    def _create_section_files(self, section: DocumentSection, base_path: Path) -> List[str]:
        """Create files for a section and its subsections"""
        
        created_files = []
        
        # Create section directory
        section_dir = base_path / self._slugify(section.title)
        section_dir.mkdir(exist_ok=True)
        
        # Create main section file
        section_file = section_dir / "README.md"
        
        frontmatter = {
            'title': section.title,
            'order': section.order,
            'generated_at': datetime.now().isoformat()
        }
        frontmatter.update(section.metadata)
        
        content = f"""---
{yaml.dump(frontmatter, default_flow_style=False)}---

# {section.title}

{section.content}

"""
        
        # Add subsection links
        if section.subsections:
            content += "\n## Subsections\n\n"
            for subsection in section.subsections:
                subsection_link = f"{self._slugify(subsection.title)}.md"
                content += f"- [{subsection.title}](./{subsection_link})\n"
        
        with open(section_file, 'w', encoding='utf-8') as f:
            f.write(content)
        created_files.append(str(section_file))
        
        # Create subsection files
        for subsection in section.subsections:
            subsection_file = section_dir / f"{self._slugify(subsection.title)}.md"
            
            subsection_frontmatter = {
                'title': subsection.title,
                'parent': section.title,
                'order': subsection.order
            }
            subsection_frontmatter.update(subsection.metadata)
            
            subsection_content = f"""---
{yaml.dump(subsection_frontmatter, default_flow_style=False)}---

# {subsection.title}

{subsection.content}
"""
            
            with open(subsection_file, 'w', encoding='utf-8') as f:
                f.write(subsection_content)
            created_files.append(str(subsection_file))
        
        return created_files
    
    def _generate_navigation(self, sections: List[DocumentSection]) -> Dict[str, Any]:
        """Generate Gramax navigation structure"""
        
        navigation = {
            'catalog': {
                'title': 'Brand Documentation',
                'description': 'Generated brand documentation',
                'structure': []
            },
            'search': {
                'enabled': True,
                'mode': 'full-text'
            },
            'git': {
                'sync': True,
                'branch': 'main',
                'auto_pull': True,
                'pull_interval': 300
            },
            'styling': {
                'theme': 'light-minimal',
                'sidebar': 'tree',
                'breadcrumbs': True
            }
        }
        
        # Build structure
        for section in sorted(sections, key=lambda s: s.order):
            section_nav = {
                'title': section.title,
                'path': self._slugify(section.title),
                'order': section.order
            }
            
            if section.subsections:
                section_nav['children'] = []
                for subsection in sorted(section.subsections, key=lambda s: s.order):
                    subsection_nav = {
                        'title': subsection.title,
                        'path': f"{self._slugify(section.title)}/{self._slugify(subsection.title)}.md",
                        'order': subsection.order
                    }
                    section_nav['children'].append(subsection_nav)
            
            navigation['catalog']['structure'].append(section_nav)
        
        return navigation
    
    def _get_template_for_section(self, section_key: str) -> str:
        """Get appropriate template for section"""
        
        template_mapping = {
            'foundation': 'brand',
            'market_understanding': 'persona',
            'product_detailing': 'product',
            'compelling_copy': 'campaign',
            'email_strategy': 'email',
            'campaign_messaging': 'campaign',
            'continual_interest': 'campaign'
        }
        
        return template_mapping.get(section_key, 'default')
    
    def _format_title(self, key: str) -> str:
        """Format key as title"""
        return key.replace('_', ' ').title()
    
    def _slugify(self, text: str) -> str:
        """Convert text to URL-friendly slug"""
        return text.lower().replace(' ', '-').replace('_', '-')
    
    def _format_subsection_content(self, key: str, value: Any) -> str:
        """Format content for subsections"""
        
        if isinstance(value, dict):
            return self._dict_to_markdown(value)
        elif isinstance(value, list):
            return self._list_to_markdown(value)
        else:
            return str(value)
    
    def _dict_to_markdown(self, data: Dict[str, Any]) -> str:
        """Convert dictionary to markdown"""
        
        content = []
        
        for key, value in data.items():
            if key.startswith('_'):  # Skip internal keys
                continue
                
            title = self._format_title(key)
            
            if isinstance(value, dict):
                content.append(f"## {title}\n")
                content.append(self._dict_to_markdown(value))
            elif isinstance(value, list):
                content.append(f"## {title}\n")
                content.append(self._list_to_markdown(value))
            else:
                content.append(f"**{title}**: {value}\n")
        
        return '\n'.join(content)
    
    def _list_to_markdown(self, data: List[Any]) -> str:
        """Convert list to markdown"""
        
        content = []
        
        for i, item in enumerate(data, 1):
            if isinstance(item, dict):
                content.append(f"{i}. **Item {i}**")
                for key, value in item.items():
                    if not key.startswith('_'):
                        content.append(f"   - **{self._format_title(key)}**: {value}")
            else:
                content.append(f"{i}. {item}")
        
        return '\n'.join(content)
    
    def _json_to_markdown(self, data: Any) -> str:
        """Fallback JSON to markdown conversion"""
        
        if isinstance(data, dict):
            return self._dict_to_markdown(data)
        elif isinstance(data, list):
            return self._list_to_markdown(data)
        else:
            return f"```\n{str(data)}\n```"
    
    # === BUILT-IN TEMPLATES ===
    
    def _get_persona_template(self) -> str:
        return """
## Persona Overview

{% if data.personas %}
{% for persona in data.personas %}
### {{ persona.name }}

**Demographics:**
- Age: {{ persona.demographics.age_range }}
- Income: {{ persona.demographics.income }}
- Education: {{ persona.demographics.education }}

**Key Challenges:**
{% for challenge in persona.challenges %}
- {{ challenge }}
{% endfor %}

**Emotional Drivers:**
{% for driver in persona.emotional_drivers %}
- **{{ driver.driver.title() }}**: {{ driver.description }}
{% endfor %}

{% if persona.quote %}
> "{{ persona.quote }}"
{% endif %}

---
{% endfor %}
{% endif %}
"""
    
    def _get_product_template(self) -> str:
        return """
## Product Details

{% if data.name %}
**Product Name:** {{ data.name }}
{% endif %}

{% if data.description %}
**Description:** {{ data.description }}
{% endif %}

{% if data.positioning %}
### Positioning
{{ data.positioning }}
{% endif %}

{% if data.benefits %}
### Key Benefits
{% for benefit in data.benefits %}
- {{ benefit }}
{% endfor %}
{% endif %}

{% if data.features %}
### Features
{% for feature in data.features %}
- **{{ feature.name }}**: {{ feature.description }}
{% endfor %}
{% endif %}
"""
    
    def _get_campaign_template(self) -> str:
        return """
## Campaign Information

{% if data.name %}
**Campaign:** {{ data.name }}
{% endif %}

{% if data.objective %}
**Objective:** {{ data.objective }}
{% endif %}

{% if data.messages %}
### Key Messages
{% for message in data.messages %}
- {{ message }}
{% endfor %}
{% endif %}

{% if data.channels %}
### Channels
{% for channel in data.channels %}
- {{ channel }}
{% endfor %}
{% endif %}
"""
    
    def _get_email_template(self) -> str:
        return """
## Email Strategy

{% if data.sequences %}
{% for sequence in data.sequences %}
### {{ sequence.name }}

**Objective:** {{ sequence.objective }}

**Timeline:** {{ sequence.timeline }}

#### Emails in Sequence:
{% for email in sequence.emails %}
- **{{ email.subject }}** (Day {{ email.day }})
  - {{ email.description }}
{% endfor %}

---
{% endfor %}
{% endif %}
"""
    
    def _get_brand_template(self) -> str:
        return """
## Brand Foundation

{% if data.name %}
**Brand Name:** {{ data.name }}
{% endif %}

{% if data.mission %}
**Mission:** {{ data.mission }}
{% endif %}

{% if data.vision %}
**Vision:** {{ data.vision }}
{% endif %}

{% if data.values %}
### Core Values
{% for value in data.values %}
- {{ value }}
{% endfor %}
{% endif %}

{% if data.voice %}
### Brand Voice
{{ data.voice }}
{% endif %}
"""


class GitSynchronizer:
    """Handles Git operations for Gramax synchronization"""
    
    def __init__(self, repo_path: str):
        self.repo_path = Path(repo_path)
        self.logger = logging.getLogger(__name__)
    
    def initialize_repository(self) -> GitSyncResult:
        """Initialize Git repository if it doesn't exist"""
        
        result = GitSyncResult(success=False)
        
        try:
            if not (self.repo_path / '.git').exists():
                # Initialize repository
                subprocess.run(['git', 'init'], cwd=self.repo_path, check=True)
                
                # Create initial commit
                subprocess.run(['git', 'add', '.'], cwd=self.repo_path, check=True)
                subprocess.run([
                    'git', 'commit', '-m', 'Initial commit: Verdant Aurelius documentation'
                ], cwd=self.repo_path, check=True)
                
                result.warnings.append("Repository initialized")
            
            result.success = True
            return result
            
        except subprocess.CalledProcessError as e:
            result.errors.append(f"Git initialization failed: {e}")
            return result
        except Exception as e:
            result.errors.append(f"Repository initialization error: {e}")
            return result
    
    def commit_changes(self, message: str, branch: Optional[str] = None) -> GitSyncResult:
        """Commit changes to repository"""
        
        result = GitSyncResult(success=False)
        
        try:
            # Switch to branch if specified
            if branch:
                self._create_or_switch_branch(branch)
                result.branch_name = branch
            
            # Check for changes
            status_result = subprocess.run(
                ['git', 'status', '--porcelain'], 
                cwd=self.repo_path, 
                capture_output=True, 
                text=True
            )
            
            if not status_result.stdout.strip():
                result.warnings.append("No changes to commit")
                result.success = True
                return result
            
            # Add all changes
            subprocess.run(['git', 'add', '.'], cwd=self.repo_path, check=True)
            
            # Commit changes
            commit_result = subprocess.run([
                'git', 'commit', '-m', message
            ], cwd=self.repo_path, capture_output=True, text=True, check=True)
            
            # Get commit hash
            hash_result = subprocess.run([
                'git', 'rev-parse', 'HEAD'
            ], cwd=self.repo_path, capture_output=True, text=True, check=True)
            
            result.commit_hash = hash_result.stdout.strip()
            
            # Get changed files
            files_result = subprocess.run([
                'git', 'diff-tree', '--no-commit-id', '--name-only', '-r', 'HEAD'
            ], cwd=self.repo_path, capture_output=True, text=True, check=True)
            
            result.files_changed = files_result.stdout.strip().split('\n')
            result.success = True
            
            return result
            
        except subprocess.CalledProcessError as e:
            result.errors.append(f"Git commit failed: {e}")
            return result
        except Exception as e:
            result.errors.append(f"Commit error: {e}")
            return result
    
    def create_merge_request_branch(self, branch_name: str, base_branch: str = 'main') -> GitSyncResult:
        """Create a new branch for merge request"""
        
        result = GitSyncResult(success=False)
        
        try:
            # Ensure we're on base branch
            subprocess.run(['git', 'checkout', base_branch], cwd=self.repo_path, check=True)
            
            # Create and switch to new branch
            subprocess.run(['git', 'checkout', '-b', branch_name], cwd=self.repo_path, check=True)
            
            result.branch_name = branch_name
            result.success = True
            
            return result
            
        except subprocess.CalledProcessError as e:
            result.errors.append(f"Branch creation failed: {e}")
            return result
        except Exception as e:
            result.errors.append(f"Branch creation error: {e}")
            return result
    
    def _create_or_switch_branch(self, branch_name: str):
        """Create or switch to branch"""
        
        try:
            # Try to switch to existing branch
            subprocess.run(['git', 'checkout', branch_name], cwd=self.repo_path, check=True)
        except subprocess.CalledProcessError:
            # Branch doesn't exist, create it
            subprocess.run(['git', 'checkout', '-b', branch_name], cwd=self.repo_path, check=True)
    
    def get_repository_status(self) -> Dict[str, Any]:
        """Get current repository status"""
        
        status = {
            'initialized': False,
            'current_branch': None,
            'has_changes': False,
            'last_commit': None,
            'total_commits': 0
        }
        
        try:
            if (self.repo_path / '.git').exists():
                status['initialized'] = True
                
                # Get current branch
                branch_result = subprocess.run([
                    'git', 'branch', '--show-current'
                ], cwd=self.repo_path, capture_output=True, text=True)
                status['current_branch'] = branch_result.stdout.strip()
                
                # Check for changes
                changes_result = subprocess.run([
                    'git', 'status', '--porcelain'
                ], cwd=self.repo_path, capture_output=True, text=True)
                status['has_changes'] = bool(changes_result.stdout.strip())
                
                # Get last commit
                commit_result = subprocess.run([
                    'git', 'log', '-1', '--format=%H %s'
                ], cwd=self.repo_path, capture_output=True, text=True)
                if commit_result.stdout.strip():
                    status['last_commit'] = commit_result.stdout.strip()
                
                # Get total commits
                count_result = subprocess.run([
                    'git', 'rev-list', '--count', 'HEAD'
                ], cwd=self.repo_path, capture_output=True, text=True)
                if count_result.stdout.strip():
                    status['total_commits'] = int(count_result.stdout.strip())
        
        except Exception as e:
            self.logger.error(f"Error getting repository status: {e}")
        
        return status


class GramaxPipeline:
    """Complete Gramax document generation and synchronization pipeline"""
    
    def __init__(self, output_dir: str, template_dir: Optional[str] = None):
        self.output_dir = Path(output_dir)
        self.template_dir = template_dir
        self.logger = logging.getLogger(__name__)
        
        # Initialize components
        self.transformer = MarkdownTransformer(template_dir)
        self.git_sync = GitSynchronizer(str(self.output_dir))
        
        # Ensure output directory exists
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_documentation(
        self, 
        brand_data: Dict[str, Any], 
        commit_message: Optional[str] = None,
        create_branch: bool = False,
        branch_name: Optional[str] = None
    ) -> Tuple[GramaxDocument, GitSyncResult]:
        """Complete pipeline: transform data and sync to Git"""
        
        try:
            # Transform brand data to Gramax document
            document = self.transformer.transform_brand_data(brand_data)
            
            # Generate markdown files
            created_files = self.transformer.transform_to_markdown_files(
                document, 
                str(self.output_dir)
            )
            
            # Initialize Git repository if needed
            init_result = self.git_sync.initialize_repository()
            if not init_result.success:
                self.logger.warning(f"Git initialization issues: {init_result.errors}")
            
            # Create branch if requested
            if create_branch and branch_name:
                branch_result = self.git_sync.create_merge_request_branch(branch_name)
                if not branch_result.success:
                    self.logger.warning(f"Branch creation issues: {branch_result.errors}")
            
            # Commit changes
            if not commit_message:
                commit_message = f"Update documentation: {document.title} ({datetime.now().strftime('%Y-%m-%d %H:%M')})"
            
            sync_result = self.git_sync.commit_changes(commit_message, branch_name)
            sync_result.files_changed = [str(Path(f).relative_to(self.output_dir)) for f in created_files]
            
            return document, sync_result
            
        except Exception as e:
            self.logger.error(f"Documentation generation failed: {e}")
            sync_result = GitSyncResult(success=False)
            sync_result.errors.append(f"Pipeline error: {str(e)}")
            return None, sync_result
    
    def get_pipeline_status(self) -> Dict[str, Any]:
        """Get current pipeline status"""
        
        return {
            'output_directory': str(self.output_dir),
            'template_directory': self.template_dir,
            'git_status': self.git_sync.get_repository_status(),
            'transformer_ready': self.transformer is not None,
            'pipeline_ready': self.output_dir.exists()
        }