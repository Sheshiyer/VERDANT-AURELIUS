#!/usr/bin/env python3
"""
Setup script for Verdant Aurelius Content Manufacturing Pipeline
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README for long description
readme_path = Path(__file__).parent / "README.md"
long_description = readme_path.read_text() if readme_path.exists() else ""

setup(
    name="verdant-aurelius",
    version="1.0.0",
    description="Content Manufacturing Pipeline for Crowdfunding Success",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Verdant Aurelius",
    author_email="contact@verdantaurelius.com",
    url="https://github.com/verdant-aurelius/content-pipeline",
    packages=find_packages(),
    include_package_data=True,
    python_requires=">=3.8",
    install_requires=[
        "click>=8.0.0",
        "rich>=13.0.0",
        "pydantic>=2.0.0",
        "jinja2>=3.0.0",
        "pyyaml>=6.0.0",
        "aiohttp>=3.8.0",
        "asyncio-mqtt>=0.11.0",
        "gitpython>=3.1.0",
        "jsonschema>=4.0.0",
        "markdown>=3.4.0",
        "python-frontmatter>=1.0.0",
        "toml>=0.10.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-asyncio>=0.21.0",
            "black>=22.0.0",
            "flake8>=5.0.0",
            "mypy>=1.0.0",
            "pre-commit>=2.20.0",
        ],
        "docs": [
            "sphinx>=5.0.0",
            "sphinx-rtd-theme>=1.0.0",
            "myst-parser>=0.18.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "verdant-aurelius=main:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Text Processing :: Markup",
        "Topic :: Internet :: WWW/HTTP :: Dynamic Content",
        "Topic :: Office/Business :: Financial :: Investment",
    ],
    keywords=[
        "content-pipeline",
        "crowdfunding", 
        "marketing",
        "automation",
        "ai-assisted",
        "jinja2",
        "markdown",
        "gramax",
        "git-workflow"
    ],
    project_urls={
        "Bug Reports": "https://github.com/verdant-aurelius/content-pipeline/issues",
        "Source": "https://github.com/verdant-aurelius/content-pipeline",
        "Documentation": "https://docs.verdantaurelius.com",
    },
)