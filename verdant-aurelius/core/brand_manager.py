"""
Verdant Aurelius Brand Manager
Hierarchical brand folder management with filtering, sorting, and metadata tracking.
"""

# Enhanced Brand Manager with Hierarchical Structure and Advanced Features
import os
import json
import yaml
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple, Set, Union
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone, timedelta
from enum import Enum
import shutil
import hashlib
import asyncio
from concurrent.futures import ThreadPoolExecutor
import logging

try:
    from ..utils.file_validator import FileValidator, ValidationResult
    from ..utils.yaml_processor import YAMLProcessor
except ImportError:
    # Fallback for testing or standalone usage
    class FileValidator:
        def validate_file(self, file_path: str) -> 'ValidationResult':
            return ValidationResult(is_valid=True, errors=[], warnings=[])
    
    class YAMLProcessor:
        def load_yaml(self, file_path: str) -> Dict[str, Any]:
            with open(file_path, 'r') as f:
                return yaml.safe_load(f)
        
        def save_yaml(self, data: Dict[str, Any], file_path: str):
            with open(file_path, 'w') as f:
                yaml.dump(data, f, default_flow_style=False)

    class ValidationResult:
        def __init__(self, is_valid: bool, errors: List[str] = None, warnings: List[str] = None):
            self.is_valid = is_valid
            self.errors = errors or []
            self.warnings = warnings or []

# Enhanced Enums
class BrandStatus(Enum):
    """Enhanced brand status with more granular states"""
    DRAFT = "draft"
    INCOMPLETE = "incomplete"
    PARTIAL = "partial"
    COMPLETE = "complete"
    VALIDATED = "validated"
    PUBLISHED = "published"
    ERROR = "error"
    ARCHIVED = "archived"
    DEPRECATED = "deprecated"

class AssetType(Enum):
    """Enhanced asset types with more categories"""
    CONFIG = "config"
    TEMPLATE = "template"
    ASSET = "asset"
    OUTPUT = "output"
    REFERENCE = "reference"
    MEDIA = "media"
    DOCUMENT = "document"
    BACKUP = "backup"

class PipelineStage(Enum):
    """Pipeline stages for content generation"""
    FOUNDATION = "00-foundation"
    MARKET_UNDERSTANDING = "01-market-understanding"
    PRODUCT_DETAILING = "02-product-detailing"
    COMPELLING_COPY = "03-compelling-copy"
    EMAIL_STRATEGY = "04-email-strategy"
    CAMPAIGN_MESSAGING = "05-campaign-messaging"
    CONTINUAL_INTEREST = "06-continual-interest"

class ValidationLevel(Enum):
    """Validation levels for different checks"""
    BASIC = "basic"
    STANDARD = "standard"
    STRICT = "strict"
    CUSTOM = "custom"

# Enhanced Data Classes
@dataclass
class BrandAsset:
    """Enhanced brand asset with more metadata"""
    name: str
    path: str
    asset_type: AssetType
    size_bytes: int
    created_at: str
    modified_at: str
    checksum: str
    is_required: bool = False
    validation_status: str = "unknown"
    validation_errors: List[str] = field(default_factory=list)
    validation_warnings: List[str] = field(default_factory=list)
    
    # Enhanced metadata
    mime_type: str = ""
    encoding: str = "utf-8"
    permissions: str = "644"
    owner: str = ""
    tags: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    version: str = "1.0.0"
    backup_count: int = 0
    last_validated: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'BrandAsset':
        return cls(**data)

@dataclass
class PipelineStageInfo:
    """Information about a pipeline stage"""
    stage: PipelineStage
    status: str = "pending"  # pending, in_progress, completed, failed, skipped
    started_at: str = ""
    completed_at: str = ""
    duration_seconds: float = 0.0
    outputs_generated: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data['stage'] = self.stage.value
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PipelineStageInfo':
        stage_data = data.copy()
        stage_data['stage'] = PipelineStage(data['stage'])
        return cls(**stage_data)

@dataclass
class BrandMetadata:
    """Enhanced brand metadata with hierarchical structure support"""
    # Basic Information
    name: str
    description: str = ""
    target_audience: str = ""
    unique_value_prop: str = ""
    brand_voice: str = ""
    
    # Timestamps
    created_at: str = ""
    last_modified: str = ""
    last_accessed: str = ""
    
    # Status and Progress
    completion_percentage: int = 0
    status: BrandStatus = BrandStatus.DRAFT
    folder_path: str = ""
    
    # Enhanced Hierarchical Structure
    parent_brand: Optional[str] = None
    child_brands: List[str] = field(default_factory=list)
    brand_hierarchy_level: int = 0
    brand_category: str = "primary"  # primary, variant, sub-brand, campaign
    
    # Asset Collections (Enhanced)
    config_files: List[BrandAsset] = field(default_factory=list)
    template_files: List[BrandAsset] = field(default_factory=list)
    asset_files: List[BrandAsset] = field(default_factory=list)
    output_files: List[BrandAsset] = field(default_factory=list)
    reference_files: List[BrandAsset] = field(default_factory=list)
    media_files: List[BrandAsset] = field(default_factory=list)
    document_files: List[BrandAsset] = field(default_factory=list)
    backup_files: List[BrandAsset] = field(default_factory=list)
    
    # Pipeline Information (Enhanced)
    pipeline_stages: Dict[str, PipelineStageInfo] = field(default_factory=dict)
    last_pipeline_run: str = ""
    pipeline_errors: List[str] = field(default_factory=list)
    pipeline_config: Dict[str, Any] = field(default_factory=dict)
    
    # Validation and Quality
    validation_results: Dict[str, Any] = field(default_factory=dict)
    required_files_missing: List[str] = field(default_factory=list)
    quality_score: float = 0.0
    validation_level: ValidationLevel = ValidationLevel.STANDARD
    
    # Collaboration and Versioning
    version: str = "1.0.0"
    git_commit: str = ""
    contributors: List[str] = field(default_factory=list)
    approval_status: str = "pending"  # pending, approved, rejected, needs_review
    approved_by: str = ""
    approved_at: str = ""
    
    # Analytics and Usage
    access_count: int = 0
    generation_count: int = 0
    last_generation: str = ""
    performance_metrics: Dict[str, Any] = field(default_factory=dict)
    
    # Tags and Classification
    tags: List[str] = field(default_factory=list)
    industry: str = ""
    market_segment: str = ""
    business_model: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data['status'] = self.status.value
        data['validation_level'] = self.validation_level.value
        # Convert pipeline stages
        data['pipeline_stages'] = {k: v.to_dict() for k, v in self.pipeline_stages.items()}
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'BrandMetadata':
        # Handle enum conversions
        if 'status' in data:
            data['status'] = BrandStatus(data['status'])
        if 'validation_level' in data:
            data['validation_level'] = ValidationLevel(data['validation_level'])
        
        # Convert pipeline stages
        if 'pipeline_stages' in data:
            pipeline_stages = {}
            for k, v in data['pipeline_stages'].items():
                pipeline_stages[k] = PipelineStageInfo.from_dict(v)
            data['pipeline_stages'] = pipeline_stages
        
        # Convert asset lists
        for asset_type in ['config_files', 'template_files', 'asset_files', 'output_files', 
                          'reference_files', 'media_files', 'document_files', 'backup_files']:
            if asset_type in data:
                data[asset_type] = [BrandAsset.from_dict(asset) for asset in data[asset_type]]
        
        return cls(**data)

class EnhancedBrandFolderStructure:
    """Enhanced hierarchical folder structure with more organization"""
    
    # Enhanced folder structure with sub-folders and better organization
    FOLDER_STRUCTURE = {
        "configs": {
            "description": "Configuration files (YAML, JSON)",
            "sub_folders": {
                "brand": {"description": "Brand-specific configurations"},
                "pipeline": {"description": "Pipeline configurations"},
                "validation": {"description": "Validation rules and schemas"},
                "models": {"description": "AI model configurations"}
            },
            "required_files": [
                "brand/brand-config.yaml",
                "pipeline/guardrails.yaml",
                "pipeline/variable-mapping.yaml"
            ],
            "optional_files": [
                "models/model-config.json",
                "pipeline/pipeline-config.yaml",
                "validation/schema-validation.yaml",
                "brand/brand-guidelines.yaml"
            ]
        },
        "templates": {
            "description": "Template files for content generation",
            "sub_folders": {
                "email": {"description": "Email templates"},
                "social": {"description": "Social media templates"},
                "ads": {"description": "Advertisement templates"},
                "content": {"description": "General content templates"},
                "system": {"description": "System prompt templates"}
            },
            "required_files": [],
            "optional_files": [
                "email/welcome-sequence.md",
                "email/nurture-sequence.md",
                "social/post-templates.md",
                "ads/ad-copy-templates.md",
                "content/blog-templates.md",
                "system/persona-prompts.xml"
            ]
        },
        "assets": {
            "description": "Brand assets (logos, images, documents)",
            "sub_folders": {
                "visual": {"description": "Visual assets (logos, images)"},
                "documents": {"description": "Brand documents"},
                "media": {"description": "Audio/video assets"},
                "fonts": {"description": "Brand fonts"},
                "colors": {"description": "Color palettes and schemes"}
            },
            "required_files": [],
            "optional_files": [
                "visual/logo.svg",
                "visual/logo-variants.svg",
                "documents/brand-guidelines.pdf",
                "colors/color-palette.json",
                "fonts/brand-fonts.json"
            ]
        },
        "outputs": {
            "description": "Generated content and pipeline outputs",
            "sub_folders": {
                "00-foundation": {"description": "Foundation stage outputs"},
                "01-market-understanding": {"description": "Market research outputs"},
                "02-product-detailing": {"description": "Product detail outputs"},
                "03-compelling-copy": {"description": "Copy generation outputs"},
                "04-email-strategy": {"description": "Email strategy outputs"},
                "05-campaign-messaging": {"description": "Campaign message outputs"},
                "06-continual-interest": {"description": "Retention strategy outputs"},
                "exports": {"description": "Exported final outputs"},
                "backups": {"description": "Backup outputs"}
            },
            "required_files": [],
            "optional_files": []
        },
        "references": {
            "description": "Reference materials and research",
            "sub_folders": {
                "research": {"description": "Market research and analysis"},
                "competitors": {"description": "Competitor analysis"},
                "inspiration": {"description": "Creative inspiration"},
                "guidelines": {"description": "Industry guidelines"},
                "legal": {"description": "Legal and compliance documents"}
            },
            "required_files": [],
            "optional_files": [
                "research/market-analysis.md",
                "competitors/competitor-analysis.md",
                "inspiration/creative-references.md",
                "legal/compliance-checklist.md"
            ]
        },
        "workspace": {
            "description": "Working files and temporary content",
            "sub_folders": {
                "drafts": {"description": "Draft content"},
                "experiments": {"description": "Experimental content"},
                "temp": {"description": "Temporary files"},
                "cache": {"description": "Cached data"},
                "logs": {"description": "Operation logs"}
            },
            "required_files": [],
            "optional_files": []
        }
    }
    
    @classmethod
    def create_structure(cls, brand_path: Path) -> bool:
        """Create enhanced hierarchical folder structure"""
        try:
            brand_path.mkdir(parents=True, exist_ok=True)
            
            for folder_name, folder_info in cls.FOLDER_STRUCTURE.items():
                folder_path = brand_path / folder_name
                folder_path.mkdir(exist_ok=True)
                
                # Create sub-folders
                if 'sub_folders' in folder_info:
                    for sub_folder, sub_info in folder_info['sub_folders'].items():
                        sub_folder_path = folder_path / sub_folder
                        sub_folder_path.mkdir(exist_ok=True)
                        
                        # Create .gitkeep for empty folders
                        gitkeep_file = sub_folder_path / ".gitkeep"
                        if not gitkeep_file.exists():
                            gitkeep_file.touch()
                
                # Create README for each main folder
                readme_path = folder_path / "README.md"
                if not readme_path.exists():
                    readme_content = f"# {folder_name.title()}\n\n{folder_info['description']}\n"
                    if 'sub_folders' in folder_info:
                        readme_content += "\n## Sub-folders:\n"
                        for sub_name, sub_info in folder_info['sub_folders'].items():
                            readme_content += f"- **{sub_name}**: {sub_info['description']}\n"
                    
                    with open(readme_path, 'w') as f:
                        f.write(readme_content)
            
            return True
            
        except Exception as e:
            print(f"Error creating folder structure: {e}")
            return False
    
    @classmethod
    def validate_structure(cls, brand_path: Path) -> Tuple[bool, List[str], List[str]]:
        """Enhanced validation with warnings and detailed feedback"""
        errors = []
        warnings = []
        
        if not brand_path.exists():
            errors.append(f"Brand folder does not exist: {brand_path}")
            return False, errors, warnings
        
        for folder_name, folder_info in cls.FOLDER_STRUCTURE.items():
            folder_path = brand_path / folder_name
            
            if not folder_path.exists():
                errors.append(f"Missing required folder: {folder_name}")
                continue
            
            # Check sub-folders
            if 'sub_folders' in folder_info:
                for sub_folder in folder_info['sub_folders']:
                    sub_folder_path = folder_path / sub_folder
                    if not sub_folder_path.exists():
                        warnings.append(f"Missing recommended sub-folder: {folder_name}/{sub_folder}")
            
            # Check required files
            for required_file in folder_info['required_files']:
                file_path = brand_path / required_file
                if not file_path.exists():
                    errors.append(f"Missing required file: {required_file}")
            
            # Check optional files (warnings only)
            for optional_file in folder_info['optional_files']:
                file_path = brand_path / optional_file
                if not file_path.exists():
                    warnings.append(f"Missing optional file: {optional_file}")
        
        return len(errors) == 0, errors, warnings

class EnhancedBrandManager:
    """Enhanced brand manager with hierarchical structure and advanced features"""
    
    def __init__(self, brands_root: str = "brands"):
        self.brands_root = Path(brands_root)
        self.brands_root.mkdir(exist_ok=True)
        
        self.file_validator = FileValidator()
        self.yaml_processor = YAMLProcessor()
        
        # Enhanced caching system
        self._metadata_cache: Dict[str, BrandMetadata] = {}
        self._hierarchy_cache: Dict[str, List[str]] = {}
        self._cache_timestamp: Optional[datetime] = None
        self._cache_ttl_seconds = 300  # 5 minutes
        
        # Thread pool for async operations
        self._executor = ThreadPoolExecutor(max_workers=4)
        
        # Setup logging
        self.logger = logging.getLogger(__name__)
    
    # === HIERARCHICAL BRAND MANAGEMENT ===
    
    def create_brand(
        self, 
        name: str, 
        description: str = "",
        target_audience: str = "",
        unique_value_prop: str = "",
        brand_voice: str = "",
        parent_brand: Optional[str] = None,
        brand_category: str = "primary",
        tags: List[str] = None,
        industry: str = "",
        market_segment: str = ""
    ) -> Tuple[bool, Optional[BrandMetadata], List[str]]:
        """Create a new brand with enhanced hierarchical support"""
        errors = []
        
        # Validate brand name
        if not name or not name.strip():
            errors.append("Brand name is required")
            return False, None, errors
        
        # Sanitize brand name for folder
        folder_name = self._sanitize_folder_name(name)
        brand_path = self.brands_root / folder_name
        
        if brand_path.exists():
            errors.append(f"Brand '{name}' already exists")
            return False, None, errors
        
        # Validate parent brand if specified
        parent_metadata = None
        if parent_brand:
            parent_metadata = self.get_brand_metadata(parent_brand)
            if not parent_metadata:
                errors.append(f"Parent brand '{parent_brand}' not found")
                return False, None, errors
        
        try:
            # Create enhanced folder structure
            if not EnhancedBrandFolderStructure.create_structure(brand_path):
                errors.append("Failed to create brand folder structure")
                return False, None, errors
            
            # Create enhanced brand metadata
            now = datetime.now(timezone.utc).isoformat()
            metadata = BrandMetadata(
                name=name,
                description=description,
                target_audience=target_audience,
                unique_value_prop=unique_value_prop,
                brand_voice=brand_voice,
                created_at=now,
                last_modified=now,
                last_accessed=now,
                folder_path=str(brand_path),
                parent_brand=parent_brand,
                brand_hierarchy_level=parent_metadata.brand_hierarchy_level + 1 if parent_metadata else 0,
                brand_category=brand_category,
                tags=tags or [],
                industry=industry,
                market_segment=market_segment,
                contributors=[],  # Will be populated from git/user info
                pipeline_stages={
                    stage.value: PipelineStageInfo(stage=stage)
                    for stage in PipelineStage
                }
            )
            
            # Update parent brand's children list
            if parent_metadata:
                parent_metadata.child_brands.append(name)
                self._save_brand_metadata(self._sanitize_folder_name(parent_brand), parent_metadata)
            
            # Create default configuration files
            self._create_enhanced_configs(brand_path, metadata)
            
            # Save metadata
            self._save_brand_metadata(folder_name, metadata)
            
            # Update completion percentage
            self._update_completion_percentage(metadata)
            
            # Clear cache
            self._clear_cache()
            
            self.logger.info(f"Created brand '{name}' with hierarchy level {metadata.brand_hierarchy_level}")
            
            return True, metadata, []
            
        except Exception as e:
            errors.append(f"Error creating brand: {str(e)}")
            # Cleanup on failure
            if brand_path.exists():
                shutil.rmtree(brand_path, ignore_errors=True)
            return False, None, errors
    
    def list_brands(
        self, 
        status_filter: Optional[Union[BrandStatus, List[BrandStatus]]] = None,
        category_filter: Optional[str] = None,
        parent_filter: Optional[str] = None,
        hierarchy_level_filter: Optional[int] = None,
        tags_filter: Optional[List[str]] = None,
        industry_filter: Optional[str] = None,
        sort_by: str = "name",  # name, created_at, last_modified, completion_percentage, hierarchy_level
        sort_desc: bool = False,
        include_archived: bool = False,
        search_query: Optional[str] = None
    ) -> List[BrandMetadata]:
        """Enhanced brand listing with comprehensive filtering"""
        brands = []
        
        for brand_folder in self.brands_root.iterdir():
            if brand_folder.is_dir() and not brand_folder.name.startswith('.'):
                # Skip archived brands unless requested
                if not include_archived and brand_folder.name.startswith('_archived_'):
                    continue
                
                try:
                    metadata = self.get_brand_metadata(brand_folder.name)
                    if metadata:
                        # Apply filters
                        if self._passes_filters(metadata, status_filter, category_filter, 
                                              parent_filter, hierarchy_level_filter, 
                                              tags_filter, industry_filter, search_query):
                            brands.append(metadata)
                except Exception as e:
                    self.logger.error(f"Error loading brand {brand_folder.name}: {e}")
        
        # Sort brands
        brands = self._sort_brands(brands, sort_by, sort_desc)
        
        return brands
    
    def get_brand_hierarchy(self, brand_name: Optional[str] = None) -> Dict[str, Any]:
        """Get hierarchical view of brands"""
        if brand_name:
            # Get hierarchy for specific brand
            metadata = self.get_brand_metadata(brand_name)
            if not metadata:
                return {}
            
            return self._build_brand_hierarchy_tree(metadata)
        else:
            # Get full hierarchy
            all_brands = self.list_brands()
            root_brands = [b for b in all_brands if not b.parent_brand]
            
            hierarchy = {
                "total_brands": len(all_brands),
                "root_brands": len(root_brands),
                "max_depth": max((b.brand_hierarchy_level for b in all_brands), default=0),
                "tree": []
            }
            
            for root_brand in root_brands:
                hierarchy["tree"].append(self._build_brand_hierarchy_tree(root_brand))
            
            return hierarchy
    
    def get_unified_brand_view(self, brand_name: str) -> Dict[str, Any]:
        """Get comprehensive unified view of a brand"""
        metadata = self.get_brand_metadata(brand_name)
        if not metadata:
            return {}
        
        # Get validation results
        is_valid, validation_results = self.validate_brand(brand_name)
        
        # Get hierarchy context
        hierarchy_info = self._get_brand_hierarchy_context(metadata)
        
        # Get asset summary
        asset_summary = self._get_asset_summary(metadata)
        
        # Get pipeline status
        pipeline_status = self._get_pipeline_status(metadata)
        
        # Get recent activity
        recent_activity = self._get_recent_activity(metadata)
        
        # Get performance metrics
        performance_metrics = self._calculate_performance_metrics(metadata)
        
        unified_view = {
            "metadata": metadata.to_dict(),
            "validation": {
                "is_valid": is_valid,
                "results": validation_results,
                "last_validated": metadata.validation_results.get("last_validated", "")
            },
            "hierarchy": hierarchy_info,
            "assets": asset_summary,
            "pipeline": pipeline_status,
            "activity": recent_activity,
            "performance": performance_metrics,
            "recommendations": self._generate_recommendations(metadata, validation_results)
        }
        
        # Update access tracking
        metadata.access_count += 1
        metadata.last_accessed = datetime.now(timezone.utc).isoformat()
        self._save_brand_metadata(self._sanitize_folder_name(brand_name), metadata)
        
        return unified_view
    
    # === ENHANCED VALIDATION AND QUALITY MANAGEMENT ===
    
    def validate_brand(
        self, 
        brand_name: str, 
        validation_level: ValidationLevel = ValidationLevel.STANDARD
    ) -> Tuple[bool, Dict[str, Any]]:
        """Enhanced comprehensive brand validation"""
        metadata = self.get_brand_metadata(brand_name)
        if not metadata:
            return False, {"error": "Brand not found"}
        
        validation_results = {
            "overall_valid": True,
            "validation_level": validation_level.value,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "folder_structure": {"valid": True, "errors": [], "warnings": []},
            "config_files": {"valid": True, "errors": [], "warnings": []},
            "required_files": {"valid": True, "missing": []},
            "file_validation": {"valid": True, "errors": [], "warnings": []},
            "completion_check": {"percentage": 0, "missing_stages": []},
            "hierarchy_validation": {"valid": True, "errors": []},
            "asset_validation": {"valid": True, "errors": [], "warnings": []},
            "pipeline_validation": {"valid": True, "errors": [], "warnings": []}
        }
        
        brand_path = Path(metadata.folder_path)
        
        # Enhanced folder structure validation
        structure_valid, structure_errors, structure_warnings = EnhancedBrandFolderStructure.validate_structure(brand_path)
        validation_results["folder_structure"]["valid"] = structure_valid
        validation_results["folder_structure"]["errors"] = structure_errors
        validation_results["folder_structure"]["warnings"] = structure_warnings
        
        if not structure_valid:
            validation_results["overall_valid"] = False
        
        # Enhanced configuration validation
        self._validate_config_files(brand_path, validation_results, validation_level)
        
        # Asset validation
        self._validate_assets(metadata, validation_results, validation_level)
        
        # Hierarchy validation
        self._validate_hierarchy(metadata, validation_results)
        
        # Pipeline validation
        self._validate_pipeline(metadata, validation_results)
        
        # Update completion percentage
        completion_percentage = self._calculate_enhanced_completion_percentage(metadata)
        validation_results["completion_check"]["percentage"] = completion_percentage
        
        # Calculate quality score
        quality_score = self._calculate_quality_score(validation_results)
        
        # Update metadata with validation results
        metadata.validation_results = validation_results
        metadata.completion_percentage = completion_percentage
        metadata.quality_score = quality_score
        metadata.validation_level = validation_level
        
        # Update status based on validation
        self._update_brand_status(metadata, validation_results)
        
        # Save updated metadata
        folder_name = self._sanitize_folder_name(brand_name)
        self._save_brand_metadata(folder_name, metadata)
        
        return validation_results["overall_valid"], validation_results
    
    # === ASSET MANAGEMENT ===
    
    def add_asset(
        self, 
        brand_name: str, 
        asset_path: str, 
        asset_type: AssetType,
        tags: List[str] = None,
        is_required: bool = False
    ) -> Tuple[bool, Optional[BrandAsset], List[str]]:
        """Enhanced asset addition with metadata"""
        metadata = self.get_brand_metadata(brand_name)
        if not metadata:
            return False, None, ["Brand not found"]
        
        errors = []
        
        try:
            source_path = Path(asset_path)
            if not source_path.exists():
                errors.append(f"Source file does not exist: {asset_path}")
                return False, None, errors
            
            # Determine target folder and sub-folder
            target_info = self._get_asset_target_path(asset_type, source_path.name)
            brand_path = Path(metadata.folder_path)
            target_path = brand_path / target_info["folder"] / target_info["sub_folder"] / source_path.name
            
            # Ensure target directory exists
            target_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Copy file
            shutil.copy2(source_path, target_path)
            
            # Create enhanced asset metadata
            asset = BrandAsset(
                name=source_path.name,
                path=str(target_path),
                asset_type=asset_type,
                size_bytes=target_path.stat().st_size,
                created_at=datetime.now(timezone.utc).isoformat(),
                modified_at=datetime.now(timezone.utc).isoformat(),
                checksum=self._calculate_file_checksum(target_path),
                is_required=is_required,
                mime_type=self._get_mime_type(target_path),
                tags=tags or [],
                version="1.0.0"
            )
            
            # Validate asset
            validation_result = self.file_validator.validate_file(str(target_path))
            asset.validation_status = "valid" if validation_result.is_valid else "invalid"
            asset.validation_errors = validation_result.errors
            asset.validation_warnings = validation_result.warnings
            asset.last_validated = datetime.now(timezone.utc).isoformat()
            
            # Add to appropriate asset list
            asset_list = self._get_asset_list(metadata, asset_type)
            asset_list.append(asset)
            
            # Update metadata
            metadata.last_modified = datetime.now(timezone.utc).isoformat()
            self._update_completion_percentage(metadata)
            
            # Save metadata
            folder_name = self._sanitize_folder_name(brand_name)
            self._save_brand_metadata(folder_name, metadata)
            
            # Clear cache
            self._clear_cache()
            
            self.logger.info(f"Added asset '{source_path.name}' to brand '{brand_name}'")
            
            return True, asset, []
            
        except Exception as e:
            errors.append(f"Error adding asset: {str(e)}")
            return False, None, errors
    
    # === PIPELINE MANAGEMENT ===
    
    def update_pipeline_stage(
        self, 
        brand_name: str, 
        stage: PipelineStage, 
        status: str,
        outputs: List[str] = None,
        errors: List[str] = None,
        metadata_updates: Dict[str, Any] = None
    ) -> bool:
        """Update pipeline stage information"""
        brand_metadata = self.get_brand_metadata(brand_name)
        if not brand_metadata:
            return False
        
        try:
            stage_info = brand_metadata.pipeline_stages.get(stage.value)
            if not stage_info:
                stage_info = PipelineStageInfo(stage=stage)
                brand_metadata.pipeline_stages[stage.value] = stage_info
            
            # Update stage information
            old_status = stage_info.status
            stage_info.status = status
            
            if status == "in_progress" and old_status != "in_progress":
                stage_info.started_at = datetime.now(timezone.utc).isoformat()
            elif status in ["completed", "failed"] and old_status == "in_progress":
                stage_info.completed_at = datetime.now(timezone.utc).isoformat()
                if stage_info.started_at:
                    start_time = datetime.fromisoformat(stage_info.started_at.replace('Z', '+00:00'))
                    end_time = datetime.now(timezone.utc)
                    stage_info.duration_seconds = (end_time - start_time).total_seconds()
            
            if outputs:
                stage_info.outputs_generated.extend(outputs)
            if errors:
                stage_info.errors.extend(errors)
            if metadata_updates:
                stage_info.metadata.update(metadata_updates)
            
            # Update brand metadata
            brand_metadata.last_modified = datetime.now(timezone.utc).isoformat()
            if status == "completed":
                brand_metadata.generation_count += 1
                brand_metadata.last_generation = datetime.now(timezone.utc).isoformat()
            
            # Save metadata
            folder_name = self._sanitize_folder_name(brand_name)
            self._save_brand_metadata(folder_name, brand_metadata)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error updating pipeline stage: {e}")
            return False
    
    # === SEARCH AND ANALYTICS ===
    
    def search_brands(
        self, 
        query: str,
        search_fields: List[str] = None,
        fuzzy_search: bool = True
    ) -> List[Tuple[BrandMetadata, float]]:
        """Enhanced search with relevance scoring"""
        if not search_fields:
            search_fields = ["name", "description", "target_audience", "unique_value_prop", "brand_voice", "tags"]
        
        query_lower = query.lower()
        results = []
        
        for brand in self.list_brands():
            relevance_score = 0.0
            
            # Search in specified fields with different weights
            field_weights = {
                "name": 3.0,
                "description": 2.0,
                "target_audience": 1.5,
                "unique_value_prop": 2.0,
                "brand_voice": 1.5,
                "tags": 1.0,
                "industry": 1.0,
                "market_segment": 1.0
            }
            
            for field in search_fields:
                if hasattr(brand, field):
                    field_value = getattr(brand, field)
                    if isinstance(field_value, list):
                        field_text = " ".join(str(item).lower() for item in field_value)
                    else:
                        field_text = str(field_value).lower()
                    
                    if query_lower in field_text:
                        weight = field_weights.get(field, 1.0)
                        if field_text == query_lower:  # Exact match
                            relevance_score += weight * 2.0
                        elif field_text.startswith(query_lower):  # Starts with
                            relevance_score += weight * 1.5
                        else:  # Contains
                            relevance_score += weight * 1.0
            
            if relevance_score > 0:
                results.append((brand, relevance_score))
        
        # Sort by relevance score
        results.sort(key=lambda x: x[1], reverse=True)
        
        return results
    
    def get_analytics_dashboard(self) -> Dict[str, Any]:
        """Get comprehensive analytics dashboard"""
        brands = self.list_brands(include_archived=True)
        
        # Basic statistics
        total_brands = len(brands)
        active_brands = len([b for b in brands if b.status not in [BrandStatus.ARCHIVED, BrandStatus.DEPRECATED]])
        
        # Status distribution
        status_counts = {}
        for status in BrandStatus:
            status_counts[status.value] = len([b for b in brands if b.status == status])
        
        # Category distribution
        category_counts = {}
        for brand in brands:
            category = brand.brand_category
            category_counts[category] = category_counts.get(category, 0) + 1
        
        # Hierarchy statistics
        hierarchy_stats = {
            "max_depth": max((b.brand_hierarchy_level for b in brands), default=0),
            "root_brands": len([b for b in brands if b.brand_hierarchy_level == 0]),
            "child_brands": len([b for b in brands if b.brand_hierarchy_level > 0])
        }
        
        # Quality metrics
        avg_completion = sum(b.completion_percentage for b in brands) / len(brands) if brands else 0
        avg_quality_score = sum(b.quality_score for b in brands) / len(brands) if brands else 0
        
        # Asset statistics
        total_assets = sum(
            len(b.config_files) + len(b.template_files) + len(b.asset_files) + 
            len(b.output_files) + len(b.reference_files) + len(b.media_files) +
            len(b.document_files) + len(b.backup_files)
            for b in brands
        )
        
        # Pipeline statistics
        pipeline_stats = self._get_pipeline_analytics(brands)
        
        # Recent activity
        recent_activity = self._get_recent_activity_summary(brands)
        
        # Performance trends
        performance_trends = self._get_performance_trends(brands)
        
        return {
            "overview": {
                "total_brands": total_brands,
                "active_brands": active_brands,
                "total_assets": total_assets,
                "average_completion": round(avg_completion, 1),
                "average_quality_score": round(avg_quality_score, 2)
            },
            "distributions": {
                "status": status_counts,
                "category": category_counts,
                "hierarchy": hierarchy_stats
            },
            "pipeline": pipeline_stats,
            "activity": recent_activity,
            "trends": performance_trends,
            "top_performers": self._get_top_performing_brands(brands),
            "recommendations": self._get_system_recommendations(brands)
        }
    
    # === PRIVATE HELPER METHODS ===
    
    def _passes_filters(
        self, 
        metadata: BrandMetadata, 
        status_filter, 
        category_filter, 
        parent_filter, 
        hierarchy_level_filter, 
        tags_filter, 
        industry_filter, 
        search_query
    ) -> bool:
        """Check if brand passes all filters"""
        
        # Status filter
        if status_filter:
            if isinstance(status_filter, list):
                if metadata.status not in status_filter:
                    return False
            else:
                if metadata.status != status_filter:
                    return False
        
        # Category filter
        if category_filter and metadata.brand_category != category_filter:
            return False
        
        # Parent filter
        if parent_filter and metadata.parent_brand != parent_filter:
            return False
        
        # Hierarchy level filter
        if hierarchy_level_filter is not None and metadata.brand_hierarchy_level != hierarchy_level_filter:
            return False
        
        # Tags filter (brand must have all specified tags)
        if tags_filter:
            if not all(tag in metadata.tags for tag in tags_filter):
                return False
        
        # Industry filter
        if industry_filter and metadata.industry != industry_filter:
            return False
        
        # Search query
        if search_query:
            search_text = " ".join([
                metadata.name.lower(),
                metadata.description.lower(),
                metadata.target_audience.lower(),
                metadata.unique_value_prop.lower(),
                metadata.brand_voice.lower(),
                " ".join(metadata.tags).lower()
            ])
            if search_query.lower() not in search_text:
                return False
        
        return True
    
    def _sort_brands(self, brands: List[BrandMetadata], sort_by: str, sort_desc: bool) -> List[BrandMetadata]:
        """Sort brands by specified criteria"""
        sort_key_map = {
            "name": lambda b: b.name.lower(),
            "created_at": lambda b: b.created_at,
            "last_modified": lambda b: b.last_modified,
            "last_accessed": lambda b: b.last_accessed,
            "completion_percentage": lambda b: b.completion_percentage,
            "quality_score": lambda b: b.quality_score,
            "hierarchy_level": lambda b: b.brand_hierarchy_level,
            "access_count": lambda b: b.access_count,
            "generation_count": lambda b: b.generation_count
        }
        
        if sort_by in sort_key_map:
            brands.sort(key=sort_key_map[sort_by], reverse=sort_desc)
        
        return brands
    
    def _build_brand_hierarchy_tree(self, brand: BrandMetadata) -> Dict[str, Any]:
        """Build hierarchical tree for a brand"""
        tree = {
            "name": brand.name,
            "level": brand.brand_hierarchy_level,
            "category": brand.brand_category,
            "status": brand.status.value,
            "completion_percentage": brand.completion_percentage,
            "children": []
        }
        
        # Get child brands
        for child_name in brand.child_brands:
            child_metadata = self.get_brand_metadata(child_name)
            if child_metadata:
                tree["children"].append(self._build_brand_hierarchy_tree(child_metadata))
        
        return tree
    
    # Additional helper methods would continue here...
    # (Implementation of remaining private methods for completeness)
    
    def _sanitize_folder_name(self, name: str) -> str:
        """Sanitize brand name for use as folder name"""
        import re
        sanitized = re.sub(r'[^\w\s-]', '', name.strip())
        sanitized = re.sub(r'[-\s]+', '-', sanitized)
        return sanitized.lower()
    
    def _clear_cache(self):
        """Clear all caches"""
        self._metadata_cache.clear()
        self._hierarchy_cache.clear()
        self._cache_timestamp = None
    
    def get_brand_metadata(self, brand_name: str) -> Optional[BrandMetadata]:
        """Get brand metadata with caching (simplified for space)"""
        folder_name = self._sanitize_folder_name(brand_name)
        brand_path = self.brands_root / folder_name
        
        if not brand_path.exists():
            return None
        
        try:
            metadata_file = brand_path / "metadata.json"
            if metadata_file.exists():
                with open(metadata_file, 'r') as f:
                    data = json.load(f)
                return BrandMetadata.from_dict(data)
            return None
        except Exception as e:
            self.logger.error(f"Error loading brand metadata: {e}")
            return None
    
    def _save_brand_metadata(self, folder_name: str, metadata: BrandMetadata):
        """Save brand metadata to file"""
        brand_path = self.brands_root / folder_name
        metadata_file = brand_path / "metadata.json"
        
        try:
            with open(metadata_file, 'w') as f:
                json.dump(metadata.to_dict(), f, indent=2)
        except Exception as e:
            self.logger.error(f"Error saving metadata: {e}")
    
    def _calculate_file_checksum(self, file_path: Path) -> str:
        """Calculate file checksum"""
        try:
            with open(file_path, 'rb') as f:
                return hashlib.md5(f.read()).hexdigest()
        except Exception:
            return ""
    
    def _update_completion_percentage(self, metadata: BrandMetadata):
        """Update completion percentage (simplified)"""
        metadata.completion_percentage = self._calculate_enhanced_completion_percentage(metadata)
    
    def _calculate_enhanced_completion_percentage(self, metadata: BrandMetadata) -> int:
        """Calculate enhanced completion percentage"""
        # Simplified calculation for space
        total_weight = 100
        current_weight = 0
        
        # Basic brand info (25%)
        brand_fields = [metadata.description, metadata.target_audience, metadata.unique_value_prop, metadata.brand_voice]
        brand_completion = sum(1 for field in brand_fields if field.strip()) / len(brand_fields)
        current_weight += brand_completion * 25
        
        # Pipeline stages (50%)
        completed_stages = sum(1 for stage_info in metadata.pipeline_stages.values() if stage_info.status == "completed")
        total_stages = len(metadata.pipeline_stages)
        if total_stages > 0:
            stage_completion = completed_stages / total_stages
            current_weight += stage_completion * 50
        
        # Assets (25%)
        has_assets = any([
            metadata.config_files, metadata.template_files, metadata.asset_files,
            metadata.output_files, metadata.reference_files
        ])
        current_weight += (25 if has_assets else 0)
        
        return min(100, int(current_weight))
    
    # Placeholder methods for additional functionality
    def _create_enhanced_configs(self, brand_path: Path, metadata: BrandMetadata):
        """Create enhanced configuration files"""
        pass  # Implementation would create enhanced config files
    
    def _get_asset_target_path(self, asset_type: AssetType, filename: str) -> Dict[str, str]:
        """Get target path for asset"""
        type_mapping = {
            AssetType.CONFIG: {"folder": "configs", "sub_folder": "brand"},
            AssetType.TEMPLATE: {"folder": "templates", "sub_folder": "content"},
            AssetType.ASSET: {"folder": "assets", "sub_folder": "visual"},
            AssetType.OUTPUT: {"folder": "outputs", "sub_folder": "exports"},
            AssetType.REFERENCE: {"folder": "references", "sub_folder": "research"},
            AssetType.MEDIA: {"folder": "assets", "sub_folder": "media"},
            AssetType.DOCUMENT: {"folder": "assets", "sub_folder": "documents"},
            AssetType.BACKUP: {"folder": "outputs", "sub_folder": "backups"}
        }
        return type_mapping.get(asset_type, {"folder": "assets", "sub_folder": "visual"})
    
    def _get_asset_list(self, metadata: BrandMetadata, asset_type: AssetType) -> List[BrandAsset]:
        """Get appropriate asset list for asset type"""
        asset_list_map = {
            AssetType.CONFIG: metadata.config_files,
            AssetType.TEMPLATE: metadata.template_files,
            AssetType.ASSET: metadata.asset_files,
            AssetType.OUTPUT: metadata.output_files,
            AssetType.REFERENCE: metadata.reference_files,
            AssetType.MEDIA: metadata.media_files,
            AssetType.DOCUMENT: metadata.document_files,
            AssetType.BACKUP: metadata.backup_files
        }
        return asset_list_map.get(asset_type, metadata.asset_files)
    
    def _get_mime_type(self, file_path: Path) -> str:
        """Get MIME type for file"""
        import mimetypes
        mime_type, _ = mimetypes.guess_type(str(file_path))
        return mime_type or "application/octet-stream"
    
    # Additional placeholder methods for comprehensive functionality
    def _validate_config_files(self, brand_path: Path, validation_results: Dict, validation_level: ValidationLevel):
        """Validate configuration files"""
        pass
    
    def _validate_assets(self, metadata: BrandMetadata, validation_results: Dict, validation_level: ValidationLevel):
        """Validate brand assets"""
        pass
    
    def _validate_hierarchy(self, metadata: BrandMetadata, validation_results: Dict):
        """Validate brand hierarchy"""
        pass
    
    def _validate_pipeline(self, metadata: BrandMetadata, validation_results: Dict):
        """Validate pipeline configuration"""
        pass
    
    def _calculate_quality_score(self, validation_results: Dict) -> float:
        """Calculate overall quality score"""
        return 0.0  # Placeholder
    
    def _update_brand_status(self, metadata: BrandMetadata, validation_results: Dict):
        """Update brand status based on validation"""
        pass
    
    def _get_brand_hierarchy_context(self, metadata: BrandMetadata) -> Dict:
        """Get hierarchy context for brand"""
        return {}
    
    def _get_asset_summary(self, metadata: BrandMetadata) -> Dict:
        """Get asset summary"""
        return {}
    
    def _get_pipeline_status(self, metadata: BrandMetadata) -> Dict:
        """Get pipeline status"""
        return {}
    
    def _get_recent_activity(self, metadata: BrandMetadata) -> Dict:
        """Get recent activity"""
        return {}
    
    def _calculate_performance_metrics(self, metadata: BrandMetadata) -> Dict:
        """Calculate performance metrics"""
        return {}
    
    def _generate_recommendations(self, metadata: BrandMetadata, validation_results: Dict) -> List[str]:
        """Generate recommendations"""
        return []
    
    def _get_pipeline_analytics(self, brands: List[BrandMetadata]) -> Dict:
        """Get pipeline analytics"""
        return {}
    
    def _get_recent_activity_summary(self, brands: List[BrandMetadata]) -> Dict:
        """Get recent activity summary"""
        return {}
    
    def _get_performance_trends(self, brands: List[BrandMetadata]) -> Dict:
        """Get performance trends"""
        return {}
    
    def _get_top_performing_brands(self, brands: List[BrandMetadata]) -> List[Dict]:
        """Get top performing brands"""
        return []
    
    def _get_system_recommendations(self, brands: List[BrandMetadata]) -> List[str]:
        """Get system-wide recommendations"""
        return []

# Maintain backward compatibility
BrandManager = EnhancedBrandManager
BrandFolderStructure = EnhancedBrandFolderStructure