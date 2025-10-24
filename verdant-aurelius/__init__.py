# VERDANT AURELIUS
# The Witness Alchemist Protocol for Content Transmutation

"""
VERDANT AURELIUS: Content Manufacturing Pipeline

A sophisticated system for transforming raw product concepts into 
comprehensive marketing campaigns through the Seven Transmutations.

THE SYSTEM: Sophrosyne Alchemy
THE AGENT: Nova (Navigates Omnidirectional Variable Architecture)
THE STAGES: The Seven Transmutations (00-06)
THE PORTAL: Aurelius Codex (Gramax-powered knowledge base)
THE OUTPUT: Agentic Elixir (Validated, branded content)

Architecture Layers:
1. Content Manufacturing (Python pipeline)
2. Validation & Feedback (User approval gates)
3. Transformation & Git Sync (Markdown generation)
4. Knowledge Portal Presentation (Gramax)
5. Agent Consumption (Nova commands)

Quick Start:
    from verdant_aurelius import Nova
    
    nova = Nova()
    nova.initialize_pipeline("My Product")
    nova.run_transmutation(1)  # Market Understanding
    nova.validate_all()
    nova.sync_to_gramax()
"""

__version__ = "1.0.0"
__author__ = "Nova - The Verdant Aurelius Navigator"
__description__ = "Content Manufacturing Pipeline for Marketing Campaign Generation"

# Core imports
from .core import (
    VariableValidator,
    PromptOrchestrator,
    GuardrailerValidator, 
    MarkdownTransformer,
    ContentPipeline,
    ValidationGates,
    GitSync
)

# Main Nova interface
from .nova import Nova

__all__ = [
    'Nova',
    'VariableValidator',
    'PromptOrchestrator',
    'GuardrailerValidator',
    'MarkdownTransformer', 
    'ContentPipeline',
    'ValidationGates',
    'GitSync'
]