"""
File Search MCP Client - Template Discovery & Output Retrieval
=============================================================

Provides file system search capabilities for the Verdant Aurelius
Content Manufacturing Pipeline.

Capabilities:
- Template discovery and management
- Output file retrieval and organization
- Configuration file parsing
- Project structure navigation
- Content versioning and history
- File metadata extraction
"""

import os
import json
import yaml
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass
from enum import Enum
import fnmatch
import hashlib
import mimetypes

from pydantic import BaseModel, Field, validator
import aiofiles

from .base_client import BaseMCPClient, MCPConfig, MCPRequest, MCPResponse, MCPError


class FileType(str, Enum):
    """Types of files to search for"""
    TEMPLATE = "template"
    CONFIG = "config"
    OUTPUT = "output"
    MARKDOWN = "markdown"
    JSON = "json"
    YAML = "yaml"
    PYTHON = "python"
    TEXT = "text"
    ALL = "all"


class SearchScope(str, Enum):
    """Scope of file search"""
    PROJECT = "project"          # Entire project directory
    TEMPLATES = "templates"      # Template directories only
    OUTPUTS = "outputs"          # Output directories only
    CONFIGS = "configs"          # Configuration directories only
    STAGE = "stage"              # Specific stage directory
    CUSTOM = "custom"            # Custom directory path


@dataclass
class SearchFilters:
    """Filters for file search operations"""
    file_types: List[FileType] = None
    extensions: List[str] = None
    name_patterns: List[str] = None
    content_patterns: List[str] = None
    modified_after: Optional[datetime] = None
    modified_before: Optional[datetime] = None
    size_min: Optional[int] = None  # bytes
    size_max: Optional[int] = None  # bytes
    exclude_patterns: List[str] = None


class FileMetadata(BaseModel):
    """Metadata for a discovered file"""
    path: str
    name: str
    extension: str
    size: int
    created: datetime
    modified: datetime
    file_type: FileType
    mime_type: Optional[str] = None
    checksum: Optional[str] = None
    encoding: Optional[str] = None
    line_count: Optional[int] = None
    is_template: bool = False
    template_variables: List[str] = Field(default_factory=list)
    stage_association: Optional[str] = None


class FileContent(BaseModel):
    """Content of a file with metadata"""
    metadata: FileMetadata
    content: str
    parsed_content: Optional[Dict[str, Any]] = None  # For JSON/YAML files
    content_preview: str = ""  # First 500 chars
    content_hash: str = ""


class TemplateInfo(BaseModel):
    """Information about a template file"""
    metadata: FileMetadata
    template_type: str  # "jinja2", "mustache", "custom"
    variables: List[str]
    required_variables: List[str]
    optional_variables: List[str]
    default_values: Dict[str, Any] = Field(default_factory=dict)
    usage_examples: List[str] = Field(default_factory=list)
    stage_compatibility: List[str] = Field(default_factory=list)


class SearchResult(BaseModel):
    """Result of a file search operation"""
    query: str
    scope: SearchScope
    total_files: int
    matched_files: int
    search_time: float
    files: List[FileMetadata]
    templates: List[TemplateInfo] = Field(default_factory=list)
    configs: List[FileContent] = Field(default_factory=list)
    outputs: List[FileContent] = Field(default_factory=list)


class ProjectStructure(BaseModel):
    """Project directory structure"""
    root_path: str
    total_files: int
    total_directories: int
    structure: Dict[str, Any]  # Nested directory structure
    file_types_summary: Dict[FileType, int]
    templates_found: int
    configs_found: int
    outputs_found: int
    last_scanned: datetime


class FileSearchClient(BaseMCPClient[SearchResult]):
    """
    File Search MCP Client for Template Discovery & Output Retrieval
    
    Provides comprehensive file system operations for:
    - Template discovery and management
    - Output file organization and retrieval
    - Configuration file parsing
    - Project structure analysis
    """
    
    def __init__(self, project_root: str, **config_kwargs):
        config = MCPConfig(
            name="file_search",
            base_url="file://",  # Local file system
            **config_kwargs
        )
        super().__init__(config)
        
        self.project_root = Path(project_root).resolve()
        self.templates_dir = self.project_root / "templates"
        self.outputs_dir = self.project_root / "outputs"
        self.configs_dir = self.project_root / "config"
        
        # File type mappings
        self.file_type_extensions = {
            FileType.TEMPLATE: ['.j2', '.jinja', '.template', '.tmpl'],
            FileType.CONFIG: ['.yaml', '.yml', '.json', '.toml', '.ini'],
            FileType.MARKDOWN: ['.md', '.markdown'],
            FileType.JSON: ['.json'],
            FileType.YAML: ['.yaml', '.yml'],
            FileType.PYTHON: ['.py'],
            FileType.TEXT: ['.txt', '.text']
        }
        
        # Template variable patterns
        self.template_patterns = {
            'jinja2': [r'\{\{\s*(\w+)\s*\}\}', r'\{\%\s*(\w+)\s*\%\}'],
            'mustache': [r'\{\{\s*(\w+)\s*\}\}'],
            'custom': [r'\$\{(\w+)\}', r'\{\{(\w+)\}\}']
        }
    
    async def _initialize_connection(self) -> bool:
        """Initialize file system access"""
        try:
            # Verify project root exists and is accessible
            if not self.project_root.exists():
                self.logger.error(f"Project root does not exist: {self.project_root}")
                return False
            
            if not os.access(self.project_root, os.R_OK):
                self.logger.error(f"No read access to project root: {self.project_root}")
                return False
            
            # Create standard directories if they don't exist
            for directory in [self.templates_dir, self.outputs_dir, self.configs_dir]:
                directory.mkdir(parents=True, exist_ok=True)
            
            self.logger.info(f"File search initialized for project: {self.project_root}")
            return True
            
        except Exception as e:
            self.logger.error(f"File system initialization failed: {str(e)}")
            return False
    
    async def _cleanup_connection(self):
        """Cleanup file system resources"""
        # No specific cleanup needed for file system
        pass
    
    async def _execute_request(self, request: MCPRequest) -> MCPResponse:
        """Execute file search request"""
        
        method = request.method
        params = request.params
        
        try:
            if method == "search":
                return await self._execute_search(params)
            elif method == "find_templates":
                return await self._find_templates(params)
            elif method == "find_outputs":
                return await self._find_outputs(params)
            elif method == "find_configs":
                return await self._find_configs(params)
            elif method == "read_file":
                return await self._read_file(params)
            elif method == "analyze_template":
                return await self._analyze_template(params)
            elif method == "scan_project":
                return await self._scan_project(params)
            elif method == "find_by_content":
                return await self._find_by_content(params)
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
        """Execute general file search"""
        
        query = params.get("query", "*")
        scope = SearchScope(params.get("scope", SearchScope.PROJECT))
        filters = params.get("filters", {})
        
        start_time = datetime.now()
        
        # Determine search directory based on scope
        search_dirs = self._get_search_directories(scope, params.get("custom_path"))
        
        # Build search filters
        search_filters = SearchFilters(**filters) if filters else SearchFilters()
        
        # Execute search
        all_files = []
        for search_dir in search_dirs:
            files = await self._search_directory(search_dir, query, search_filters)
            all_files.extend(files)
        
        # Process results
        templates = []
        configs = []
        outputs = []
        
        for file_meta in all_files:
            if file_meta.is_template:
                template_info = await self._analyze_template_file(file_meta.path)
                if template_info:
                    templates.append(template_info)
            elif file_meta.file_type == FileType.CONFIG:
                config_content = await self._read_file_content(file_meta.path)
                if config_content:
                    configs.append(config_content)
            elif file_meta.file_type == FileType.OUTPUT:
                output_content = await self._read_file_content(file_meta.path)
                if output_content:
                    outputs.append(output_content)
        
        search_time = (datetime.now() - start_time).total_seconds()
        
        result = SearchResult(
            query=query,
            scope=scope,
            total_files=len(all_files),
            matched_files=len(all_files),
            search_time=search_time,
            files=all_files,
            templates=templates,
            configs=configs,
            outputs=outputs
        )
        
        return self._create_success_response(result.dict())
    
    async def _find_templates(self, params: Dict[str, Any]) -> MCPResponse:
        """Find template files"""
        
        template_type = params.get("template_type", "all")  # jinja2, mustache, custom, all
        stage = params.get("stage")  # Optional stage filter
        
        templates = []
        
        # Search in templates directory
        if self.templates_dir.exists():
            for template_file in self.templates_dir.rglob("*"):
                if template_file.is_file() and self._is_template_file(template_file):
                    template_info = await self._analyze_template_file(str(template_file))
                    
                    if template_info:
                        # Filter by template type
                        if template_type != "all" and template_info.template_type != template_type:
                            continue
                        
                        # Filter by stage
                        if stage and stage not in template_info.stage_compatibility:
                            continue
                        
                        templates.append(template_info)
        
        result = {
            "templates": [t.dict() for t in templates],
            "total_found": len(templates),
            "template_types": list(set(t.template_type for t in templates))
        }
        
        return self._create_success_response(result)
    
    async def _find_outputs(self, params: Dict[str, Any]) -> MCPResponse:
        """Find output files"""
        
        stage = params.get("stage")
        file_type = params.get("file_type", FileType.ALL)
        recent_only = params.get("recent_only", False)
        
        outputs = []
        
        # Search in outputs directory
        if self.outputs_dir.exists():
            for output_file in self.outputs_dir.rglob("*"):
                if output_file.is_file():
                    file_meta = await self._get_file_metadata(str(output_file))
                    
                    # Filter by stage (check if stage is in path)
                    if stage and stage not in str(output_file):
                        continue
                    
                    # Filter by file type
                    if file_type != FileType.ALL and file_meta.file_type != file_type:
                        continue
                    
                    # Filter by recency (last 24 hours)
                    if recent_only:
                        age = datetime.now() - file_meta.modified
                        if age.total_seconds() > 86400:  # 24 hours
                            continue
                    
                    # Read content
                    content = await self._read_file_content(str(output_file))
                    if content:
                        outputs.append(content)
        
        result = {
            "outputs": [o.dict() for o in outputs],
            "total_found": len(outputs),
            "stages_found": list(set(self._extract_stage_from_path(o.metadata.path) for o in outputs))
        }
        
        return self._create_success_response(result)
    
    async def _find_configs(self, params: Dict[str, Any]) -> MCPResponse:
        """Find configuration files"""
        
        config_type = params.get("config_type", "all")  # yaml, json, all
        
        configs = []
        
        # Search in config directory
        if self.configs_dir.exists():
            for config_file in self.configs_dir.rglob("*"):
                if config_file.is_file():
                    file_meta = await self._get_file_metadata(str(config_file))
                    
                    if file_meta.file_type == FileType.CONFIG:
                        # Filter by config type
                        if config_type != "all":
                            if config_type == "yaml" and file_meta.extension not in ['.yaml', '.yml']:
                                continue
                            if config_type == "json" and file_meta.extension != '.json':
                                continue
                        
                        # Read and parse content
                        content = await self._read_file_content(str(config_file))
                        if content:
                            configs.append(content)
        
        result = {
            "configs": [c.dict() for c in configs],
            "total_found": len(configs),
            "config_types": list(set(c.metadata.extension for c in configs))
        }
        
        return self._create_success_response(result)
    
    async def _read_file(self, params: Dict[str, Any]) -> MCPResponse:
        """Read a specific file"""
        
        self._validate_params(params, ["file_path"])
        
        file_path = params["file_path"]
        include_metadata = params.get("include_metadata", True)
        parse_content = params.get("parse_content", True)
        
        # Validate file path is within project
        full_path = Path(file_path)
        if not full_path.is_absolute():
            full_path = self.project_root / file_path
        
        if not self._is_path_safe(full_path):
            return self._create_error_response(
                f"File path outside project root: {file_path}",
                error_code="INVALID_PATH"
            )
        
        if not full_path.exists():
            return self._create_error_response(
                f"File not found: {file_path}",
                error_code="FILE_NOT_FOUND"
            )
        
        # Read file content
        content = await self._read_file_content(str(full_path))
        
        if content:
            result = content.dict()
            if not include_metadata:
                result.pop("metadata", None)
            
            return self._create_success_response(result)
        else:
            return self._create_error_response(
                f"Failed to read file: {file_path}",
                error_code="READ_ERROR"
            )
    
    async def _analyze_template(self, params: Dict[str, Any]) -> MCPResponse:
        """Analyze a template file"""
        
        self._validate_params(params, ["template_path"])
        
        template_path = params["template_path"]
        
        # Validate and resolve path
        full_path = Path(template_path)
        if not full_path.is_absolute():
            full_path = self.project_root / template_path
        
        if not self._is_path_safe(full_path) or not full_path.exists():
            return self._create_error_response(
                f"Template not found: {template_path}",
                error_code="TEMPLATE_NOT_FOUND"
            )
        
        # Analyze template
        template_info = await self._analyze_template_file(str(full_path))
        
        if template_info:
            return self._create_success_response(template_info.dict())
        else:
            return self._create_error_response(
                f"Failed to analyze template: {template_path}",
                error_code="ANALYSIS_ERROR"
            )
    
    async def _scan_project(self, params: Dict[str, Any]) -> MCPResponse:
        """Scan entire project structure"""
        
        include_hidden = params.get("include_hidden", False)
        max_depth = params.get("max_depth", 10)
        
        start_time = datetime.now()
        
        # Scan project structure
        structure = await self._build_project_structure(
            self.project_root,
            include_hidden,
            max_depth
        )
        
        scan_time = (datetime.now() - start_time).total_seconds()
        
        result = ProjectStructure(
            root_path=str(self.project_root),
            total_files=structure["stats"]["total_files"],
            total_directories=structure["stats"]["total_directories"],
            structure=structure["tree"],
            file_types_summary=structure["stats"]["file_types"],
            templates_found=structure["stats"]["templates"],
            configs_found=structure["stats"]["configs"],
            outputs_found=structure["stats"]["outputs"],
            last_scanned=datetime.now()
        )
        
        return self._create_success_response(result.dict())
    
    async def _find_by_content(self, params: Dict[str, Any]) -> MCPResponse:
        """Find files by content search"""
        
        self._validate_params(params, ["search_text"])
        
        search_text = params["search_text"]
        file_types = params.get("file_types", [FileType.ALL])
        case_sensitive = params.get("case_sensitive", False)
        regex_mode = params.get("regex_mode", False)
        
        matches = []
        
        # Search through project files
        for file_path in self.project_root.rglob("*"):
            if file_path.is_file():
                try:
                    # Check if file type matches filter
                    file_meta = await self._get_file_metadata(str(file_path))
                    if FileType.ALL not in file_types and file_meta.file_type not in file_types:
                        continue
                    
                    # Read and search file content
                    async with aiofiles.open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = await f.read()
                        
                        # Perform search
                        if regex_mode:
                            import re
                            pattern = re.compile(search_text, 0 if case_sensitive else re.IGNORECASE)
                            if pattern.search(content):
                                matches.append({
                                    "file": file_meta.dict(),
                                    "match_count": len(pattern.findall(content)),
                                    "preview": self._get_content_preview(content, search_text)
                                })
                        else:
                            search_content = content if case_sensitive else content.lower()
                            search_term = search_text if case_sensitive else search_text.lower()
                            
                            if search_term in search_content:
                                matches.append({
                                    "file": file_meta.dict(),
                                    "match_count": search_content.count(search_term),
                                    "preview": self._get_content_preview(content, search_text)
                                })
                
                except Exception as e:
                    # Skip files that can't be read
                    continue
        
        result = {
            "search_text": search_text,
            "matches": matches,
            "total_matches": len(matches),
            "files_searched": sum(1 for _ in self.project_root.rglob("*") if _.is_file())
        }
        
        return self._create_success_response(result)
    
    # Helper methods
    
    def _get_search_directories(self, scope: SearchScope, custom_path: Optional[str] = None) -> List[Path]:
        """Get directories to search based on scope"""
        
        if scope == SearchScope.PROJECT:
            return [self.project_root]
        elif scope == SearchScope.TEMPLATES:
            return [self.templates_dir] if self.templates_dir.exists() else []
        elif scope == SearchScope.OUTPUTS:
            return [self.outputs_dir] if self.outputs_dir.exists() else []
        elif scope == SearchScope.CONFIGS:
            return [self.configs_dir] if self.configs_dir.exists() else []
        elif scope == SearchScope.CUSTOM and custom_path:
            custom_dir = Path(custom_path)
            if not custom_dir.is_absolute():
                custom_dir = self.project_root / custom_path
            return [custom_dir] if custom_dir.exists() else []
        else:
            return [self.project_root]
    
    async def _search_directory(self, directory: Path, query: str, filters: SearchFilters) -> List[FileMetadata]:
        """Search files in a directory"""
        
        files = []
        
        try:
            for file_path in directory.rglob(query):
                if file_path.is_file():
                    # Apply filters
                    if not self._file_matches_filters(file_path, filters):
                        continue
                    
                    # Get file metadata
                    file_meta = await self._get_file_metadata(str(file_path))
                    files.append(file_meta)
        
        except Exception as e:
            self.logger.error(f"Error searching directory {directory}: {str(e)}")
        
        return files
    
    def _file_matches_filters(self, file_path: Path, filters: SearchFilters) -> bool:
        """Check if file matches search filters"""
        
        if not filters:
            return True
        
        # File type filter
        if filters.file_types:
            file_type = self._determine_file_type(file_path)
            if file_type not in filters.file_types and FileType.ALL not in filters.file_types:
                return False
        
        # Extension filter
        if filters.extensions:
            if file_path.suffix.lower() not in [ext.lower() for ext in filters.extensions]:
                return False
        
        # Name pattern filter
        if filters.name_patterns:
            name_match = any(fnmatch.fnmatch(file_path.name, pattern) for pattern in filters.name_patterns)
            if not name_match:
                return False
        
        # Exclude patterns
        if filters.exclude_patterns:
            exclude_match = any(fnmatch.fnmatch(str(file_path), pattern) for pattern in filters.exclude_patterns)
            if exclude_match:
                return False
        
        # Size filters
        try:
            file_size = file_path.stat().st_size
            if filters.size_min and file_size < filters.size_min:
                return False
            if filters.size_max and file_size > filters.size_max:
                return False
        except:
            pass
        
        # Date filters
        try:
            modified_time = datetime.fromtimestamp(file_path.stat().st_mtime)
            if filters.modified_after and modified_time < filters.modified_after:
                return False
            if filters.modified_before and modified_time > filters.modified_before:
                return False
        except:
            pass
        
        return True
    
    async def _get_file_metadata(self, file_path: str) -> FileMetadata:
        """Get metadata for a file"""
        
        path = Path(file_path)
        stat = path.stat()
        
        # Determine file type
        file_type = self._determine_file_type(path)
        
        # Get MIME type
        mime_type, _ = mimetypes.guess_type(str(path))
        
        # Calculate checksum for small files
        checksum = None
        if stat.st_size < 1024 * 1024:  # 1MB limit
            try:
                with open(path, 'rb') as f:
                    checksum = hashlib.md5(f.read()).hexdigest()
            except:
                pass
        
        # Count lines for text files
        line_count = None
        if file_type in [FileType.TEXT, FileType.PYTHON, FileType.MARKDOWN, FileType.YAML, FileType.JSON]:
            try:
                with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                    line_count = sum(1 for _ in f)
            except:
                pass
        
        # Check if it's a template
        is_template = self._is_template_file(path)
        template_variables = []
        if is_template:
            template_variables = await self._extract_template_variables(str(path))
        
        # Determine stage association
        stage_association = self._extract_stage_from_path(str(path))
        
        return FileMetadata(
            path=str(path),
            name=path.name,
            extension=path.suffix,
            size=stat.st_size,
            created=datetime.fromtimestamp(stat.st_ctime),
            modified=datetime.fromtimestamp(stat.st_mtime),
            file_type=file_type,
            mime_type=mime_type,
            checksum=checksum,
            line_count=line_count,
            is_template=is_template,
            template_variables=template_variables,
            stage_association=stage_association
        )
    
    def _determine_file_type(self, path: Path) -> FileType:
        """Determine file type based on extension and location"""
        
        extension = path.suffix.lower()
        
        # Check specific type mappings
        for file_type, extensions in self.file_type_extensions.items():
            if extension in extensions:
                return file_type
        
        # Check by location
        if "template" in str(path).lower():
            return FileType.TEMPLATE
        elif "config" in str(path).lower():
            return FileType.CONFIG
        elif "output" in str(path).lower():
            return FileType.OUTPUT
        
        return FileType.TEXT
    
    def _is_template_file(self, path: Path) -> bool:
        """Check if file is a template"""
        
        # Check by extension
        template_extensions = self.file_type_extensions[FileType.TEMPLATE]
        if path.suffix.lower() in template_extensions:
            return True
        
        # Check by location
        if "template" in str(path).lower():
            return True
        
        # Check by content (simple heuristic)
        try:
            with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read(1000)  # Read first 1000 chars
                # Look for template syntax
                if any(pattern in content for pattern in ['{{', '{%', '${', '<%']):
                    return True
        except:
            pass
        
        return False
    
    async def _extract_template_variables(self, template_path: str) -> List[str]:
        """Extract variables from template file"""
        
        variables = set()
        
        try:
            async with aiofiles.open(template_path, 'r', encoding='utf-8') as f:
                content = await f.read()
                
                # Extract Jinja2 variables
                import re
                jinja_vars = re.findall(r'\{\{\s*(\w+)(?:\.\w+)*\s*\}\}', content)
                variables.update(jinja_vars)
                
                # Extract other template formats
                other_vars = re.findall(r'\$\{(\w+)\}', content)
                variables.update(other_vars)
        
        except Exception as e:
            self.logger.error(f"Error extracting template variables from {template_path}: {str(e)}")
        
        return list(variables)
    
    async def _analyze_template_file(self, template_path: str) -> Optional[TemplateInfo]:
        """Analyze a template file in detail"""
        
        try:
            # Get basic metadata
            file_meta = await self._get_file_metadata(template_path)
            
            # Read template content
            async with aiofiles.open(template_path, 'r', encoding='utf-8') as f:
                content = await f.read()
            
            # Determine template type
            template_type = "jinja2"  # Default
            if ".mustache" in template_path or "{{#" in content:
                template_type = "mustache"
            elif "${" in content:
                template_type = "custom"
            
            # Extract variables
            variables = await self._extract_template_variables(template_path)
            
            # Determine required vs optional variables (simple heuristic)
            required_vars = []
            optional_vars = []
            
            for var in variables:
                # Check if variable has default value or is in conditional block
                if f"|default" in content or f"if {var}" in content:
                    optional_vars.append(var)
                else:
                    required_vars.append(var)
            
            # Extract stage compatibility from path or content
            stage_compatibility = []
            path_lower = template_path.lower()
            for i in range(7):  # 00-06 stages
                stage_num = f"{i:02d}"
                if stage_num in path_lower or f"stage-{i}" in path_lower:
                    stage_compatibility.append(stage_num)
            
            return TemplateInfo(
                metadata=file_meta,
                template_type=template_type,
                variables=variables,
                required_variables=required_vars,
                optional_variables=optional_vars,
                stage_compatibility=stage_compatibility
            )
        
        except Exception as e:
            self.logger.error(f"Error analyzing template {template_path}: {str(e)}")
            return None
    
    async def _read_file_content(self, file_path: str) -> Optional[FileContent]:
        """Read and parse file content"""
        
        try:
            file_meta = await self._get_file_metadata(file_path)
            
            # Read content
            async with aiofiles.open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = await f.read()
            
            # Parse structured content
            parsed_content = None
            if file_meta.extension in ['.json']:
                try:
                    parsed_content = json.loads(content)
                except:
                    pass
            elif file_meta.extension in ['.yaml', '.yml']:
                try:
                    parsed_content = yaml.safe_load(content)
                except:
                    pass
            
            # Create content preview
            content_preview = content[:500] + "..." if len(content) > 500 else content
            
            # Calculate content hash
            content_hash = hashlib.md5(content.encode('utf-8')).hexdigest()
            
            return FileContent(
                metadata=file_meta,
                content=content,
                parsed_content=parsed_content,
                content_preview=content_preview,
                content_hash=content_hash
            )
        
        except Exception as e:
            self.logger.error(f"Error reading file {file_path}: {str(e)}")
            return None
    
    def _extract_stage_from_path(self, file_path: str) -> Optional[str]:
        """Extract stage number from file path"""
        
        import re
        
        # Look for stage patterns in path
        stage_patterns = [
            r'stage[-_]?(\d{2})',
            r'(\d{2})[-_]',
            r'/(\d{2})/',
            r'transmutation[-_]?(\d{2})'
        ]
        
        for pattern in stage_patterns:
            match = re.search(pattern, file_path.lower())
            if match:
                return match.group(1)
        
        return None
    
    async def _build_project_structure(self, root_path: Path, include_hidden: bool, max_depth: int) -> Dict[str, Any]:
        """Build project directory structure"""
        
        stats = {
            "total_files": 0,
            "total_directories": 0,
            "file_types": {ft: 0 for ft in FileType},
            "templates": 0,
            "configs": 0,
            "outputs": 0
        }
        
        def build_tree(path: Path, current_depth: int = 0) -> Dict[str, Any]:
            if current_depth > max_depth:
                return {}
            
            tree = {}
            
            try:
                for item in path.iterdir():
                    # Skip hidden files/directories if not included
                    if not include_hidden and item.name.startswith('.'):
                        continue
                    
                    if item.is_directory():
                        stats["total_directories"] += 1
                        tree[item.name + "/"] = build_tree(item, current_depth + 1)
                    else:
                        stats["total_files"] += 1
                        file_type = self._determine_file_type(item)
                        stats["file_types"][file_type] += 1
                        
                        # Count special file types
                        if self._is_template_file(item):
                            stats["templates"] += 1
                        elif "config" in str(item).lower():
                            stats["configs"] += 1
                        elif "output" in str(item).lower():
                            stats["outputs"] += 1
                        
                        tree[item.name] = {
                            "type": "file",
                            "size": item.stat().st_size,
                            "file_type": file_type.value
                        }
            
            except PermissionError:
                tree["<access_denied>"] = {"type": "error"}
            
            return tree
        
        tree = build_tree(root_path)
        
        return {
            "tree": tree,
            "stats": stats
        }
    
    def _get_content_preview(self, content: str, search_text: str, context_chars: int = 100) -> str:
        """Get content preview around search text"""
        
        search_lower = search_text.lower()
        content_lower = content.lower()
        
        index = content_lower.find(search_lower)
        if index == -1:
            return content[:200] + "..." if len(content) > 200 else content
        
        start = max(0, index - context_chars)
        end = min(len(content), index + len(search_text) + context_chars)
        
        preview = content[start:end]
        if start > 0:
            preview = "..." + preview
        if end < len(content):
            preview = preview + "..."
        
        return preview
    
    def _is_path_safe(self, path: Path) -> bool:
        """Check if path is within project root (security check)"""
        
        try:
            path.resolve().relative_to(self.project_root.resolve())
            return True
        except ValueError:
            return False
    
    # Public API methods
    
    async def search_files(
        self,
        query: str = "*",
        scope: SearchScope = SearchScope.PROJECT,
        filters: Optional[SearchFilters] = None,
        custom_path: Optional[str] = None
    ) -> SearchResult:
        """
        Search for files in the project
        
        Args:
            query: Search pattern (supports wildcards)
            scope: Search scope
            filters: Optional search filters
            custom_path: Custom directory path (for CUSTOM scope)
            
        Returns:
            SearchResult: Search results with metadata
        """
        
        params = {
            "query": query,
            "scope": scope,
            "filters": filters.__dict__ if filters else {},
            "custom_path": custom_path
        }
        
        response = await self.request("search", params)
        
        if response.success:
            return SearchResult(**response.data)
        else:
            raise MCPError(f"File search failed: {response.error}")
    
    async def find_templates(
        self,
        template_type: str = "all",
        stage: Optional[str] = None
    ) -> List[TemplateInfo]:
        """
        Find template files
        
        Args:
            template_type: Type of templates (jinja2, mustache, custom, all)
            stage: Optional stage filter
            
        Returns:
            List[TemplateInfo]: Found templates with analysis
        """
        
        params = {
            "template_type": template_type,
            "stage": stage
        }
        
        response = await self.request("find_templates", params)
        
        if response.success:
            return [TemplateInfo(**t) for t in response.data["templates"]]
        else:
            raise MCPError(f"Template search failed: {response.error}")
    
    async def find_outputs(
        self,
        stage: Optional[str] = None,
        file_type: FileType = FileType.ALL,
        recent_only: bool = False
    ) -> List[FileContent]:
        """
        Find output files
        
        Args:
            stage: Optional stage filter
            file_type: Type of files to find
            recent_only: Only return recent files (last 24h)
            
        Returns:
            List[FileContent]: Found output files with content
        """
        
        params = {
            "stage": stage,
            "file_type": file_type,
            "recent_only": recent_only
        }
        
        response = await self.request("find_outputs", params)
        
        if response.success:
            return [FileContent(**o) for o in response.data["outputs"]]
        else:
            raise MCPError(f"Output search failed: {response.error}")
    
    async def find_configs(self, config_type: str = "all") -> List[FileContent]:
        """
        Find configuration files
        
        Args:
            config_type: Type of configs (yaml, json, all)
            
        Returns:
            List[FileContent]: Found config files with parsed content
        """
        
        params = {"config_type": config_type}
        
        response = await self.request("find_configs", params)
        
        if response.success:
            return [FileContent(**c) for c in response.data["configs"]]
        else:
            raise MCPError(f"Config search failed: {response.error}")
    
    async def read_file(
        self,
        file_path: str,
        include_metadata: bool = True,
        parse_content: bool = True
    ) -> FileContent:
        """
        Read a specific file
        
        Args:
            file_path: Path to file (relative to project root)
            include_metadata: Include file metadata
            parse_content: Parse structured content (JSON/YAML)
            
        Returns:
            FileContent: File content with metadata
        """
        
        params = {
            "file_path": file_path,
            "include_metadata": include_metadata,
            "parse_content": parse_content
        }
        
        response = await self.request("read_file", params)
        
        if response.success:
            return FileContent(**response.data)
        else:
            raise MCPError(f"File read failed: {response.error}")
    
    async def analyze_template(self, template_path: str) -> TemplateInfo:
        """
        Analyze a template file
        
        Args:
            template_path: Path to template file
            
        Returns:
            TemplateInfo: Template analysis results
        """
        
        params = {"template_path": template_path}
        
        response = await self.request("analyze_template", params)
        
        if response.success:
            return TemplateInfo(**response.data)
        else:
            raise MCPError(f"Template analysis failed: {response.error}")
    
    async def scan_project(
        self,
        include_hidden: bool = False,
        max_depth: int = 10
    ) -> ProjectStructure:
        """
        Scan entire project structure
        
        Args:
            include_hidden: Include hidden files/directories
            max_depth: Maximum directory depth to scan
            
        Returns:
            ProjectStructure: Complete project structure
        """
        
        params = {
            "include_hidden": include_hidden,
            "max_depth": max_depth
        }
        
        response = await self.request("scan_project", params)
        
        if response.success:
            return ProjectStructure(**response.data)
        else:
            raise MCPError(f"Project scan failed: {response.error}")
    
    async def find_by_content(
        self,
        search_text: str,
        file_types: List[FileType] = None,
        case_sensitive: bool = False,
        regex_mode: bool = False
    ) -> Dict[str, Any]:
        """
        Find files by content search
        
        Args:
            search_text: Text to search for
            file_types: Types of files to search
            case_sensitive: Case sensitive search
            regex_mode: Use regex patterns
            
        Returns:
            Dict: Search results with matches
        """
        
        params = {
            "search_text": search_text,
            "file_types": file_types or [FileType.ALL],
            "case_sensitive": case_sensitive,
            "regex_mode": regex_mode
        }
        
        response = await self.request("find_by_content", params)
        
        if response.success:
            return response.data
        else:
            raise MCPError(f"Content search failed: {response.error}")


# Factory function for easy client creation
def create_file_search_client(project_root: str, **kwargs) -> FileSearchClient:
    """Create a File Search client for the given project root"""
    return FileSearchClient(project_root=project_root, **kwargs)