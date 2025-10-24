# Verdant Aurelius Core Pipeline
# The Witness Alchemist Protocol for Content Transmutation

"""
Core classes for the Verdant Aurelius Content Manufacturing Pipeline.

The Four Pillars of Sophrosyne Alchemy:
- VariableValidator: Validates inputs against variable-mapping.yaml
- PromptOrchestrator: Orchestrates sequences from agent-execution-manifest.yaml  
- GuardrailerValidator: Enforces guardrails.yaml constraints
- MarkdownTransformer: JSON→Markdown for Gramax, respecting limits

Additional Components:
- ContentPipeline: Main orchestrator for the full execution flow
- ValidationGates: Stage-specific validation and approval gates
- GitSync: Automated commits, branching, and Gramax integration
"""

__version__ = "1.0.0"
__author__ = "Nova - The Verdant Aurelius Navigator"

from .variable_validator import VariableValidator
from .prompt_orchestrator import PromptOrchestrator
from .guardrail_validator import GuardrailerValidator
from .markdown_transformer import MarkdownTransformer
from .content_pipeline import ContentPipeline
from .validation_gates import ValidationGates
from .git_sync import GitSync

__all__ = [
    'VariableValidator',
    'PromptOrchestrator', 
    'GuardrailerValidator',
    'MarkdownTransformer',
    'ContentPipeline',
    'ValidationGates',
    'GitSync'
]