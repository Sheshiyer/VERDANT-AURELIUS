"""
Git Sync for Verdant Aurelius Content Pipeline

This module handles automated Git operations, branching strategies, and Gramax
integration for the Seven Transmutations content manufacturing pipeline.
"""

import json
import os
import shutil
from typing import Dict, Any, List, Optional, Union, Tuple
from datetime import datetime
from enum import Enum
from pathlib import Path
from pydantic import BaseModel, Field
import subprocess
import tempfile

from ..mcp.git_operations_client import GitOperationsClient
from ..mcp.markdown_parser_client import MarkdownParserClient
from .validation_gates import ValidationResult


class BranchStrategy(str, Enum):
    """Git branching strategies"""
    STAGE_BASED = "stage_based"      # One branch per stage
    FEATURE_BASED = "feature_based"  # One branch per feature
    TIMESTAMP_BASED = "timestamp_based"  # Timestamped branches
    SINGLE_BRANCH = "single_branch"  # All commits to main


class CommitType(str, Enum):
    """Types of commits"""
    STAGE_COMPLETION = "stage_completion"
    VALIDATION_UPDATE = "validation_update"
    CONTENT_REVISION = "content_revision"
    TEMPLATE_UPDATE = "template_update"
    CONFIG_CHANGE = "config_change"


class SyncStatus(str, Enum):
    """Sync status with Gramax"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class GitCommitMetadata(BaseModel):
    """Metadata for Git commits"""
    stage_number: int
    stage_name: str
    commit_type: CommitType
    validation_result: Optional[ValidationResult] = None
    user_feedback: Optional[str] = None
    generation_metadata: Dict[str, Any] = {}
    timestamp: str
    author: str = "Verdant Aurelius Pipeline"


class BranchInfo(BaseModel):
    """Information about a Git branch"""
    name: str
    stage_number: int
    created_at: str
    last_commit: Optional[str] = None
    merge_request_url: Optional[str] = None
    status: str = "active"


class GramaxSyncConfig(BaseModel):
    """Configuration for Gramax synchronization"""
    enabled: bool = True
    catalog_name: str
    base_url: Optional[str] = None
    auto_sync: bool = True
    sync_interval: int = 300  # seconds
    webhook_url: Optional[str] = None


class MarkdownStructure(BaseModel):
    """Structure for markdown files"""
    file_path: str
    content: str
    frontmatter: Dict[str, Any] = {}
    metadata: Dict[str, Any] = {}


class GitSync:
    """
    Automated Git synchronization for the Seven Transmutations pipeline
    
    Handles branching, commits, merge requests, and Gramax integration
    for seamless content management and collaboration.
    """
    
    def __init__(self, repo_path: Optional[Path] = None, 
                 gramax_config: Optional[GramaxSyncConfig] = None):
        """Initialize Git sync"""
        if repo_path is None:
            repo_path = Path.cwd()
        
        self.repo_path = Path(repo_path)
        self.gramax_config = gramax_config or GramaxSyncConfig(
            catalog_name="Verdant Aurelius Codex"
        )
        
        # Initialize MCP clients
        self.git_client = GitOperationsClient()
        self.markdown_client = MarkdownParserClient()
        
        # Initialize repository if needed
        self._ensure_repository()
        
        # Load or create branch tracking
        self.branches: Dict[int, BranchInfo] = self._load_branch_tracking()
        
        # Set up Gramax structure
        self._setup_gramax_structure()
    
    def _ensure_repository(self):
        """Ensure Git repository exists and is properly configured"""
        try:
            # Check if we're in a Git repository
            result = subprocess.run(
                ["git", "rev-parse", "--git-dir"],
                cwd=self.repo_path,
                capture_output=True,
                text=True
            )
            
            if result.returncode != 0:
                # Initialize repository
                self._initialize_repository()
            else:
                # Configure existing repository
                self._configure_repository()
                
        except Exception as e:
            print(f"Warning: Could not ensure Git repository: {e}")
    
    def _initialize_repository(self):
        """Initialize a new Git repository"""
        try:
            # Initialize Git repo
            subprocess.run(["git", "init"], cwd=self.repo_path, check=True)
            
            # Configure user (if not already configured)
            self._configure_git_user()
            
            # Create initial commit
            self._create_initial_commit()
            
            print(f"Initialized Git repository at {self.repo_path}")
            
        except subprocess.CalledProcessError as e:
            print(f"Error initializing Git repository: {e}")
    
    def _configure_repository(self):
        """Configure existing Git repository"""
        try:
            # Ensure user is configured
            self._configure_git_user()
            
            # Set up Git hooks if needed
            self._setup_git_hooks()
            
        except Exception as e:
            print(f"Warning: Could not configure Git repository: {e}")
    
    def _configure_git_user(self):
        """Configure Git user if not already set"""
        try:
            # Check if user is configured
            result = subprocess.run(
                ["git", "config", "user.name"],
                cwd=self.repo_path,
                capture_output=True,
                text=True
            )
            
            if result.returncode != 0 or not result.stdout.strip():
                # Set default user
                subprocess.run([
                    "git", "config", "user.name", "Verdant Aurelius Pipeline"
                ], cwd=self.repo_path, check=True)
                
                subprocess.run([
                    "git", "config", "user.email", "pipeline@verdant-aurelius.ai"
                ], cwd=self.repo_path, check=True)
                
        except subprocess.CalledProcessError as e:
            print(f"Warning: Could not configure Git user: {e}")
    
    def _create_initial_commit(self):
        """Create initial commit with basic structure"""
        try:
            # Create basic directory structure
            directories = [
                "00-foundation",
                "01-market-understanding", 
                "02-product-detailing",
                "03-compelling-copy",
                "04-email-strategy",
                "05-campaign-messaging",
                "06-continual-interest",
                "_meta",
                "docs/system-prompts",
                ".gramax"
            ]
            
            for directory in directories:
                dir_path = self.repo_path / directory
                dir_path.mkdir(parents=True, exist_ok=True)
                
                # Create .gitkeep file
                gitkeep_path = dir_path / ".gitkeep"
                gitkeep_path.touch()
            
            # Create README
            readme_content = self._generate_initial_readme()
            readme_path = self.repo_path / "README.md"
            readme_path.write_text(readme_content)
            
            # Create Gramax catalog config
            self._create_gramax_catalog_config()
            
            # Add and commit
            subprocess.run(["git", "add", "."], cwd=self.repo_path, check=True)
            subprocess.run([
                "git", "commit", "-m", "Initial commit: Verdant Aurelius pipeline structure"
            ], cwd=self.repo_path, check=True)
            
        except subprocess.CalledProcessError as e:
            print(f"Error creating initial commit: {e}")
    
    def _setup_git_hooks(self):
        """Set up Git hooks for automation"""
        hooks_dir = self.repo_path / ".git" / "hooks"
        
        # Pre-commit hook for validation
        pre_commit_content = """#!/bin/bash
# Verdant Aurelius pre-commit validation
echo "Running Verdant Aurelius validation..."
# Add validation logic here
exit 0
"""
        
        pre_commit_path = hooks_dir / "pre-commit"
        pre_commit_path.write_text(pre_commit_content)
        pre_commit_path.chmod(0o755)
    
    def _load_branch_tracking(self) -> Dict[int, BranchInfo]:
        """Load branch tracking information"""
        tracking_file = self.repo_path / "_meta" / "branch_tracking.json"
        
        if tracking_file.exists():
            try:
                with open(tracking_file, 'r') as f:
                    data = json.load(f)
                    return {
                        int(k): BranchInfo(**v) for k, v in data.items()
                    }
            except Exception as e:
                print(f"Warning: Could not load branch tracking: {e}")
        
        return {}
    
    def _save_branch_tracking(self):
        """Save branch tracking information"""
        tracking_file = self.repo_path / "_meta" / "branch_tracking.json"
        tracking_file.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            data = {
                str(k): v.dict() for k, v in self.branches.items()
            }
            with open(tracking_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Warning: Could not save branch tracking: {e}")
    
    def _setup_gramax_structure(self):
        """Set up Gramax-compatible directory structure"""
        if not self.gramax_config.enabled:
            return
        
        # Create Gramax configuration
        self._create_gramax_catalog_config()
        
        # Create navigation structure
        self._create_navigation_structure()
    
    def commit_stage(self, stage_number: int, content: Dict[str, Any], 
                    validation_result: ValidationResult,
                    user_feedback: Optional[str] = None,
                    branch_strategy: BranchStrategy = BranchStrategy.STAGE_BASED) -> str:
        """
        Commit stage content to Git repository
        
        Args:
            stage_number: Stage number (0-6)
            content: Generated content
            validation_result: Validation results
            user_feedback: Optional user feedback
            branch_strategy: Branching strategy to use
        
        Returns:
            Commit hash
        """
        try:
            # Create or switch to appropriate branch
            branch_name = self._get_or_create_branch(stage_number, branch_strategy)
            
            # Convert content to markdown files
            markdown_files = self._convert_to_markdown(stage_number, content, validation_result)
            
            # Write files to repository
            self._write_markdown_files(markdown_files)
            
            # Create commit metadata
            commit_metadata = GitCommitMetadata(
                stage_number=stage_number,
                stage_name=self._get_stage_name(stage_number),
                commit_type=CommitType.STAGE_COMPLETION,
                validation_result=validation_result,
                user_feedback=user_feedback,
                generation_metadata={
                    "content_keys": list(content.keys()),
                    "validation_score": validation_result.overall_score,
                    "issues_count": len(validation_result.issues)
                },
                timestamp=datetime.utcnow().isoformat()
            )
            
            # Save metadata
            self._save_commit_metadata(stage_number, commit_metadata)
            
            # Stage changes
            subprocess.run(["git", "add", "."], cwd=self.repo_path, check=True)
            
            # Create commit
            commit_message = self._generate_commit_message(commit_metadata)
            subprocess.run([
                "git", "commit", "-m", commit_message
            ], cwd=self.repo_path, check=True)
            
            # Get commit hash
            result = subprocess.run([
                "git", "rev-parse", "HEAD"
            ], cwd=self.repo_path, capture_output=True, text=True, check=True)
            
            commit_hash = result.stdout.strip()
            
            # Update branch tracking
            if stage_number in self.branches:
                self.branches[stage_number].last_commit = commit_hash
            
            self._save_branch_tracking()
            
            # Trigger Gramax sync if enabled
            if self.gramax_config.enabled and self.gramax_config.auto_sync:
                self._trigger_gramax_sync()
            
            print(f"✅ Committed stage {stage_number} to branch '{branch_name}' ({commit_hash[:8]})")
            
            return commit_hash
            
        except Exception as e:
            print(f"❌ Error committing stage {stage_number}: {e}")
            raise
    
    def _get_or_create_branch(self, stage_number: int, 
                             strategy: BranchStrategy) -> str:
        """Get or create branch for stage"""
        if strategy == BranchStrategy.SINGLE_BRANCH:
            return "main"
        
        # Generate branch name
        if strategy == BranchStrategy.STAGE_BASED:
            branch_name = f"stage-{stage_number:02d}-{self._get_stage_name(stage_number)}"
        elif strategy == BranchStrategy.TIMESTAMP_BASED:
            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            branch_name = f"stage-{stage_number:02d}-{timestamp}"
        else:  # FEATURE_BASED
            branch_name = f"feature-stage-{stage_number:02d}"
        
        try:
            # Check if branch exists
            result = subprocess.run([
                "git", "show-ref", "--verify", f"refs/heads/{branch_name}"
            ], cwd=self.repo_path, capture_output=True)
            
            if result.returncode == 0:
                # Branch exists, switch to it
                subprocess.run([
                    "git", "checkout", branch_name
                ], cwd=self.repo_path, check=True)
            else:
                # Create new branch
                subprocess.run([
                    "git", "checkout", "-b", branch_name
                ], cwd=self.repo_path, check=True)
                
                # Track branch
                self.branches[stage_number] = BranchInfo(
                    name=branch_name,
                    stage_number=stage_number,
                    created_at=datetime.utcnow().isoformat()
                )
            
            return branch_name
            
        except subprocess.CalledProcessError as e:
            print(f"Error managing branch: {e}")
            return "main"  # Fallback to main branch
    
    def _convert_to_markdown(self, stage_number: int, content: Dict[str, Any], 
                           validation_result: ValidationResult) -> List[MarkdownStructure]:
        """Convert JSON content to markdown files"""
        markdown_files = []
        stage_name = self._get_stage_name(stage_number)
        stage_dir = f"{stage_number:02d}-{stage_name}"
        
        # Main content files
        for key, value in content.items():
            if isinstance(value, (dict, list)):
                # Convert complex structures to markdown
                markdown_content = self._json_to_markdown(value, key)
                
                # Create frontmatter
                frontmatter = {
                    "title": self._format_title(key),
                    "stage": stage_number,
                    "stage_name": stage_name,
                    "generated_at": datetime.utcnow().isoformat(),
                    "validation_score": validation_result.overall_score,
                    "status": "completed" if validation_result.is_valid else "needs_review"
                }
                
                # Add frontmatter to content
                full_content = self._add_frontmatter(markdown_content, frontmatter)
                
                markdown_files.append(MarkdownStructure(
                    file_path=f"{stage_dir}/{self._sanitize_filename(key)}.md",
                    content=full_content,
                    frontmatter=frontmatter,
                    metadata={"source_key": key}
                ))
        
        # Validation report
        validation_content = self._create_validation_report(validation_result)
        validation_frontmatter = {
            "title": f"Validation Report - Stage {stage_number}",
            "type": "validation_report",
            "stage": stage_number,
            "overall_score": validation_result.overall_score,
            "is_valid": validation_result.is_valid,
            "generated_at": validation_result.validation_timestamp
        }
        
        markdown_files.append(MarkdownStructure(
            file_path=f"{stage_dir}/_validation_report.md",
            content=self._add_frontmatter(validation_content, validation_frontmatter),
            frontmatter=validation_frontmatter,
            metadata={"type": "validation"}
        ))
        
        return markdown_files
    
    def _json_to_markdown(self, data: Union[Dict, List], title: str) -> str:
        """Convert JSON data to readable markdown"""
        if isinstance(data, dict):
            return self._dict_to_markdown(data, title)
        elif isinstance(data, list):
            return self._list_to_markdown(data, title)
        else:
            return f"# {self._format_title(title)}\n\n{str(data)}"
    
    def _dict_to_markdown(self, data: Dict[str, Any], title: str) -> str:
        """Convert dictionary to markdown"""
        lines = [f"# {self._format_title(title)}", ""]
        
        for key, value in data.items():
            section_title = self._format_title(key)
            lines.append(f"## {section_title}")
            lines.append("")
            
            if isinstance(value, dict):
                for subkey, subvalue in value.items():
                    lines.append(f"### {self._format_title(subkey)}")
                    lines.append("")
                    if isinstance(subvalue, (list, dict)):
                        lines.append(f"```json")
                        lines.append(json.dumps(subvalue, indent=2))
                        lines.append("```")
                    else:
                        lines.append(str(subvalue))
                    lines.append("")
            elif isinstance(value, list):
                for i, item in enumerate(value, 1):
                    if isinstance(item, dict) and "name" in item:
                        lines.append(f"### {item['name']}")
                    else:
                        lines.append(f"### Item {i}")
                    lines.append("")
                    
                    if isinstance(item, dict):
                        for itemkey, itemvalue in item.items():
                            if itemkey != "name":  # Skip name as it's used as header
                                lines.append(f"**{self._format_title(itemkey)}**: {itemvalue}")
                                lines.append("")
                    else:
                        lines.append(str(item))
                        lines.append("")
            else:
                lines.append(str(value))
                lines.append("")
        
        return "\n".join(lines)
    
    def _list_to_markdown(self, data: List[Any], title: str) -> str:
        """Convert list to markdown"""
        lines = [f"# {self._format_title(title)}", ""]
        
        for i, item in enumerate(data, 1):
            if isinstance(item, dict) and "name" in item:
                lines.append(f"## {item['name']}")
            else:
                lines.append(f"## Item {i}")
            lines.append("")
            
            if isinstance(item, dict):
                for key, value in item.items():
                    if key != "name":  # Skip name as it's used as header
                        lines.append(f"**{self._format_title(key)}**: {value}")
                        lines.append("")
            else:
                lines.append(str(item))
                lines.append("")
        
        return "\n".join(lines)
    
    def _create_validation_report(self, validation_result: ValidationResult) -> str:
        """Create markdown validation report"""
        lines = [
            f"# Validation Report - Stage {validation_result.stage_number}",
            "",
            f"**Overall Score**: {validation_result.overall_score:.1f}/100",
            f"**Status**: {'✅ Valid' if validation_result.is_valid else '❌ Needs Review'}",
            f"**Timestamp**: {validation_result.validation_timestamp}",
            "",
            "## Summary",
            "",
            f"- **Passed Checks**: {len(validation_result.passed_checks)}",
            f"- **Failed Checks**: {len(validation_result.failed_checks)}",
            f"- **Total Issues**: {len(validation_result.issues)}",
            ""
        ]
        
        if validation_result.issues:
            lines.extend([
                "## Issues Found",
                ""
            ])
            
            # Group issues by severity
            issues_by_severity = {}
            for issue in validation_result.issues:
                severity = issue.severity.value
                if severity not in issues_by_severity:
                    issues_by_severity[severity] = []
                issues_by_severity[severity].append(issue)
            
            # Display issues by severity
            severity_order = ["critical", "high", "medium", "low", "info"]
            for severity in severity_order:
                if severity in issues_by_severity:
                    lines.append(f"### {severity.title()} Issues")
                    lines.append("")
                    
                    for issue in issues_by_severity[severity]:
                        lines.append(f"- **{issue.category.value}**: {issue.message}")
                        if issue.suggestion:
                            lines.append(f"  - *Suggestion*: {issue.suggestion}")
                        lines.append("")
        
        if validation_result.passed_checks:
            lines.extend([
                "## Passed Checks",
                ""
            ])
            for check in validation_result.passed_checks:
                lines.append(f"- ✅ {check}")
            lines.append("")
        
        if validation_result.failed_checks:
            lines.extend([
                "## Failed Checks", 
                ""
            ])
            for check in validation_result.failed_checks:
                lines.append(f"- ❌ {check}")
            lines.append("")
        
        return "\n".join(lines)
    
    def _write_markdown_files(self, markdown_files: List[MarkdownStructure]):
        """Write markdown files to repository"""
        for md_file in markdown_files:
            file_path = self.repo_path / md_file.file_path
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(md_file.content, encoding='utf-8')
    
    def _save_commit_metadata(self, stage_number: int, metadata: GitCommitMetadata):
        """Save commit metadata"""
        metadata_dir = self.repo_path / "_meta" / "commits"
        metadata_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        metadata_file = metadata_dir / f"stage_{stage_number:02d}_{timestamp}.json"
        
        with open(metadata_file, 'w') as f:
            json.dump(metadata.dict(), f, indent=2, default=str)
    
    def _generate_commit_message(self, metadata: GitCommitMetadata) -> str:
        """Generate commit message"""
        stage_name = metadata.stage_name
        score = metadata.validation_result.overall_score if metadata.validation_result else 0
        
        message = f"feat(stage-{metadata.stage_number:02d}): {stage_name} completion"
        
        if metadata.validation_result:
            if metadata.validation_result.is_valid:
                message += f" ✅ (score: {score:.1f})"
            else:
                message += f" ⚠️ (score: {score:.1f}, needs review)"
        
        if metadata.user_feedback:
            message += f"\n\nUser feedback: {metadata.user_feedback}"
        
        return message
    
    def _trigger_gramax_sync(self):
        """Trigger Gramax synchronization"""
        if not self.gramax_config.enabled:
            return
        
        try:
            # If webhook URL is configured, trigger it
            if self.gramax_config.webhook_url:
                import requests
                requests.post(self.gramax_config.webhook_url, json={
                    "event": "content_updated",
                    "catalog": self.gramax_config.catalog_name,
                    "timestamp": datetime.utcnow().isoformat()
                })
            
            print("🔄 Triggered Gramax sync")
            
        except Exception as e:
            print(f"Warning: Could not trigger Gramax sync: {e}")
    
    def _create_gramax_catalog_config(self):
        """Create Gramax catalog configuration"""
        gramax_dir = self.repo_path / ".gramax"
        gramax_dir.mkdir(exist_ok=True)
        
        catalog_config = {
            "title": self.gramax_config.catalog_name,
            "description": "AI-generated crowdfunding intelligence and strategy documentation",
            "version": "1.0.0",
            "structure": [
                {
                    "title": "Foundation",
                    "path": "00-foundation",
                    "description": "Brand DNA, market analysis, and strategic foundation"
                },
                {
                    "title": "Market Understanding", 
                    "path": "01-market-understanding",
                    "description": "Buyer personas, competitor analysis, and market insights"
                },
                {
                    "title": "Product Detailing",
                    "path": "02-product-detailing", 
                    "description": "Feature-benefit mapping, positioning, and value propositions"
                },
                {
                    "title": "Compelling Copy",
                    "path": "03-compelling-copy",
                    "description": "Brand voice, narrative frameworks, and copy templates"
                },
                {
                    "title": "Email Strategy",
                    "path": "04-email-strategy",
                    "description": "Email sequences, automation flows, and personalization"
                },
                {
                    "title": "Campaign Messaging",
                    "path": "05-campaign-messaging",
                    "description": "Ad copy, social content, video scripts, and press materials"
                },
                {
                    "title": "Continual Interest",
                    "path": "06-continual-interest",
                    "description": "Retention strategies, community engagement, and loyalty programs"
                }
            ],
            "settings": {
                "theme": "professional",
                "sidebar": "tree",
                "search": True,
                "breadcrumbs": True,
                "git_sync": True,
                "auto_refresh": True
            }
        }
        
        config_file = gramax_dir / "catalog.yaml"
        with open(config_file, 'w') as f:
            import yaml
            yaml.dump(catalog_config, f, default_flow_style=False, indent=2)
    
    def _create_navigation_structure(self):
        """Create navigation structure for Gramax"""
        # Create index files for each stage
        stages = [
            (0, "foundation", "Strategic Foundation"),
            (1, "market-understanding", "Market Understanding"),
            (2, "product-detailing", "Product Detailing"),
            (3, "compelling-copy", "Compelling Copy"),
            (4, "email-strategy", "Email Strategy"),
            (5, "campaign-messaging", "Campaign Messaging"),
            (6, "continual-interest", "Continual Interest")
        ]
        
        for stage_num, stage_slug, stage_title in stages:
            stage_dir = self.repo_path / f"{stage_num:02d}-{stage_slug}"
            stage_dir.mkdir(exist_ok=True)
            
            index_content = f"""---
title: {stage_title}
stage: {stage_num}
description: Stage {stage_num} of the Seven Transmutations
---

# {stage_title}

This section contains the generated content for Stage {stage_num} of the Verdant Aurelius Seven Transmutations pipeline.

## Overview

{self._get_stage_description(stage_num)}

## Generated Content

Content will appear here as it's generated by the pipeline.
"""
            
            index_file = stage_dir / "index.md"
            if not index_file.exists():
                index_file.write_text(index_content)
    
    def _generate_initial_readme(self) -> str:
        """Generate initial README content"""
        return """# Verdant Aurelius Codex

This repository contains the AI-generated crowdfunding intelligence and strategy documentation produced by the Verdant Aurelius Seven Transmutations pipeline.

## Structure

The content is organized into seven stages, each building upon the previous:

- **00-foundation**: Brand DNA, market analysis, and strategic foundation
- **01-market-understanding**: Buyer personas, competitor analysis, and market insights  
- **02-product-detailing**: Feature-benefit mapping, positioning, and value propositions
- **03-compelling-copy**: Brand voice, narrative frameworks, and copy templates
- **04-email-strategy**: Email sequences, automation flows, and personalization
- **05-campaign-messaging**: Ad copy, social content, video scripts, and press materials
- **06-continual-interest**: Retention strategies, community engagement, and loyalty programs

## Usage

This documentation is designed to be consumed by:

1. **Human strategists** - For review, approval, and strategic guidance
2. **AI agents** - For context and constraint adherence in content generation
3. **Gramax portal** - For searchable, navigable knowledge management

## Validation

Each stage includes validation reports showing quality scores, compliance checks, and improvement suggestions.

## Generated by Verdant Aurelius Pipeline

This content is automatically generated and maintained by the Verdant Aurelius AI content manufacturing pipeline.
"""
    
    # Helper methods
    def _get_stage_name(self, stage_number: int) -> str:
        """Get stage name from number"""
        stage_names = {
            0: "foundation",
            1: "market-understanding", 
            2: "product-detailing",
            3: "compelling-copy",
            4: "email-strategy",
            5: "campaign-messaging",
            6: "continual-interest"
        }
        return stage_names.get(stage_number, f"stage-{stage_number}")
    
    def _get_stage_description(self, stage_number: int) -> str:
        """Get stage description"""
        descriptions = {
            0: "Establishes the strategic foundation with brand DNA, market analysis, and crowdfunding readiness assessment.",
            1: "Develops deep understanding of target customers through detailed personas and competitive landscape analysis.",
            2: "Transforms product features into compelling benefits with clear positioning and value propositions.",
            3: "Creates brand voice, narrative frameworks, and copy templates that resonate with target personas.",
            4: "Designs email sequences and automation flows for customer journey optimization.",
            5: "Develops campaign messaging across all channels including ads, social media, and press materials.",
            6: "Establishes retention strategies and community engagement for long-term customer relationships."
        }
        return descriptions.get(stage_number, "Stage description not available.")
    
    def _format_title(self, text: str) -> str:
        """Format text as title"""
        return text.replace("_", " ").replace("-", " ").title()
    
    def _sanitize_filename(self, filename: str) -> str:
        """Sanitize filename for filesystem"""
        import re
        # Replace spaces and special chars with hyphens
        sanitized = re.sub(r'[^\w\-_.]', '-', filename.lower())
        # Remove multiple consecutive hyphens
        sanitized = re.sub(r'-+', '-', sanitized)
        # Remove leading/trailing hyphens
        return sanitized.strip('-')
    
    def _add_frontmatter(self, content: str, frontmatter: Dict[str, Any]) -> str:
        """Add YAML frontmatter to markdown content"""
        import yaml
        
        frontmatter_yaml = yaml.dump(frontmatter, default_flow_style=False)
        return f"---\n{frontmatter_yaml}---\n\n{content}"


# Git sync singleton
git_sync = GitSync()


def commit_stage_content(stage_number: int, content: Dict[str, Any], 
                        validation_result, user_feedback: Optional[str] = None) -> str:
    """Convenience function to commit stage content"""
    return git_sync.commit_stage(stage_number, content, validation_result, user_feedback)