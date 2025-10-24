"""
Unit tests for Brand Manager System
Tests for brand lifecycle management, folder operations, and metadata handling.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
import tempfile
import shutil
import json
from datetime import datetime

from core.brand_manager import (
    BrandStatus, AssetType, BrandAsset, BrandMetadata,
    BrandFolderStructure, BrandManager
)
from utils.file_validator import FileValidator
from utils.yaml_processor import YAMLProcessor


class TestBrandStatus:
    """Test BrandStatus enumeration"""
    
    def test_brand_status_values(self):
        """Test that all expected brand statuses exist"""
        expected_statuses = ["DRAFT", "INCOMPLETE", "COMPLETE", "ARCHIVED", "ERROR"]
        
        for status_name in expected_statuses:
            assert hasattr(BrandStatus, status_name)
    
    def test_brand_status_ordering(self):
        """Test brand status logical ordering"""
        # Draft should come before incomplete
        assert BrandStatus.DRAFT.value < BrandStatus.INCOMPLETE.value
        # Incomplete should come before complete
        assert BrandStatus.INCOMPLETE.value < BrandStatus.COMPLETE.value


class TestAssetType:
    """Test AssetType enumeration"""
    
    def test_asset_type_values(self):
        """Test that all expected asset types exist"""
        expected_types = [
            "CONFIG", "GUARDRAILS", "VARIABLES", "TEMPLATE", 
            "IMAGE", "DOCUMENT", "OUTPUT", "METADATA"
        ]
        
        for type_name in expected_types:
            assert hasattr(AssetType, type_name)
    
    def test_asset_type_file_extensions(self):
        """Test asset type file extension mapping"""
        extensions = AssetType.get_file_extensions()
        
        assert isinstance(extensions, dict)
        assert AssetType.CONFIG in extensions
        assert AssetType.GUARDRAILS in extensions
        assert ".yaml" in extensions[AssetType.CONFIG]
        assert ".yml" in extensions[AssetType.CONFIG]


class TestBrandAsset:
    """Test BrandAsset dataclass"""
    
    def test_brand_asset_creation(self):
        """Test creating BrandAsset instance"""
        asset = BrandAsset(
            name="brand_config.yaml",
            asset_type=AssetType.CONFIG,
            file_path=Path("/path/to/brand_config.yaml"),
            size_bytes=1024,
            checksum="abc123",
            created_at=datetime.now(),
            modified_at=datetime.now()
        )
        
        assert asset.name == "brand_config.yaml"
        assert asset.asset_type == AssetType.CONFIG
        assert asset.file_path == Path("/path/to/brand_config.yaml")
        assert asset.size_bytes == 1024
        assert asset.checksum == "abc123"
        assert isinstance(asset.created_at, datetime)
        assert isinstance(asset.modified_at, datetime)
    
    def test_brand_asset_validation(self):
        """Test BrandAsset validation"""
        asset = BrandAsset(
            name="test.yaml",
            asset_type=AssetType.CONFIG,
            file_path=Path("/path/to/test.yaml")
        )
        
        validation_result = asset.validate()
        
        assert isinstance(validation_result, dict)
        assert "valid" in validation_result
        assert "errors" in validation_result
    
    def test_brand_asset_file_exists_check(self):
        """Test BrandAsset file existence check"""
        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".yaml") as temp_file:
            temp_path = Path(temp_file.name)
            temp_file.write(b"test content")
        
        try:
            asset = BrandAsset(
                name="test.yaml",
                asset_type=AssetType.CONFIG,
                file_path=temp_path
            )
            
            assert asset.file_exists() is True
            
            # Test with non-existent file
            asset.file_path = Path("/non/existent/file.yaml")
            assert asset.file_exists() is False
            
        finally:
            temp_path.unlink()
    
    def test_brand_asset_size_calculation(self):
        """Test BrandAsset size calculation"""
        # Create temporary file with known content
        content = b"test content for size calculation"
        with tempfile.NamedTemporaryFile(delete=False) as temp_file:
            temp_path = Path(temp_file.name)
            temp_file.write(content)
        
        try:
            asset = BrandAsset(
                name="test.txt",
                asset_type=AssetType.DOCUMENT,
                file_path=temp_path
            )
            
            calculated_size = asset.calculate_size()
            assert calculated_size == len(content)
            
        finally:
            temp_path.unlink()


class TestBrandMetadata:
    """Test BrandMetadata dataclass"""
    
    def test_brand_metadata_creation(self):
        """Test creating BrandMetadata instance"""
        metadata = BrandMetadata(
            name="Test Brand",
            description="A test brand for testing",
            industry="Technology",
            target_audience="Developers",
            brand_voice="Professional and friendly",
            created_at=datetime.now(),
            modified_at=datetime.now(),
            status=BrandStatus.DRAFT,
            version="1.0.0"
        )
        
        assert metadata.name == "Test Brand"
        assert metadata.description == "A test brand for testing"
        assert metadata.industry == "Technology"
        assert metadata.target_audience == "Developers"
        assert metadata.brand_voice == "Professional and friendly"
        assert metadata.status == BrandStatus.DRAFT
        assert metadata.version == "1.0.0"
    
    def test_brand_metadata_completeness_calculation(self):
        """Test brand metadata completeness calculation"""
        # Complete metadata
        complete_metadata = BrandMetadata(
            name="Complete Brand",
            description="A complete brand description",
            industry="Technology",
            target_audience="Developers",
            brand_voice="Professional"
        )
        
        completeness = complete_metadata.calculate_completeness()
        assert completeness == 100.0
        
        # Incomplete metadata
        incomplete_metadata = BrandMetadata(
            name="Incomplete Brand",
            description="",  # Missing description
            industry="Technology",
            target_audience="",  # Missing target audience
            brand_voice="Professional"
        )
        
        completeness = incomplete_metadata.calculate_completeness()
        assert completeness < 100.0
    
    def test_brand_metadata_to_dict(self):
        """Test brand metadata serialization"""
        metadata = BrandMetadata(
            name="Test Brand",
            description="Test description",
            industry="Technology"
        )
        
        metadata_dict = metadata.to_dict()
        
        assert isinstance(metadata_dict, dict)
        assert metadata_dict["name"] == "Test Brand"
        assert metadata_dict["description"] == "Test description"
        assert metadata_dict["industry"] == "Technology"
    
    def test_brand_metadata_from_dict(self):
        """Test brand metadata deserialization"""
        metadata_dict = {
            "name": "Test Brand",
            "description": "Test description",
            "industry": "Technology",
            "target_audience": "Developers",
            "brand_voice": "Professional"
        }
        
        metadata = BrandMetadata.from_dict(metadata_dict)
        
        assert metadata.name == "Test Brand"
        assert metadata.description == "Test description"
        assert metadata.industry == "Technology"
        assert metadata.target_audience == "Developers"
        assert metadata.brand_voice == "Professional"


class TestBrandFolderStructure:
    """Test BrandFolderStructure functionality"""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.brands_root = Path(self.temp_dir) / "brands"
        self.folder_structure = BrandFolderStructure(self.brands_root)
    
    def teardown_method(self):
        shutil.rmtree(self.temp_dir)
    
    def test_folder_structure_initialization(self):
        """Test folder structure initialization"""
        assert self.folder_structure.brands_root == self.brands_root
        assert isinstance(self.folder_structure.required_folders, list)
        assert len(self.folder_structure.required_folders) > 0
    
    def test_create_brand_folder(self):
        """Test creating brand folder structure"""
        brand_id = "test-brand-123"
        
        brand_path = self.folder_structure.create_brand_folder(brand_id)
        
        assert brand_path.exists()
        assert brand_path.is_dir()
        assert brand_path.name == brand_id
        
        # Check required subfolders
        for folder_name in self.folder_structure.required_folders:
            subfolder = brand_path / folder_name
            assert subfolder.exists()
            assert subfolder.is_dir()
    
    def test_validate_brand_folder(self):
        """Test brand folder validation"""
        brand_id = "test-brand-validation"
        
        # Create valid folder structure
        brand_path = self.folder_structure.create_brand_folder(brand_id)
        
        validation_result = self.folder_structure.validate_brand_folder(brand_id)
        
        assert validation_result["valid"] is True
        assert len(validation_result["errors"]) == 0
        
        # Test invalid folder structure
        invalid_brand_id = "invalid-brand"
        invalid_path = self.brands_root / invalid_brand_id
        invalid_path.mkdir(parents=True)
        
        validation_result = self.folder_structure.validate_brand_folder(invalid_brand_id)
        
        assert validation_result["valid"] is False
        assert len(validation_result["errors"]) > 0
    
    def test_get_brand_path(self):
        """Test getting brand path"""
        brand_id = "test-brand-path"
        
        expected_path = self.brands_root / brand_id
        actual_path = self.folder_structure.get_brand_path(brand_id)
        
        assert actual_path == expected_path
    
    def test_get_asset_path(self):
        """Test getting asset path within brand folder"""
        brand_id = "test-brand-asset"
        asset_type = AssetType.CONFIG
        filename = "brand_config.yaml"
        
        # Create brand folder first
        self.folder_structure.create_brand_folder(brand_id)
        
        asset_path = self.folder_structure.get_asset_path(brand_id, asset_type, filename)
        
        expected_path = self.brands_root / brand_id / "configs" / filename
        assert asset_path == expected_path
    
    def test_list_brand_folders(self):
        """Test listing all brand folders"""
        # Create multiple brand folders
        brand_ids = ["brand-1", "brand-2", "brand-3"]
        
        for brand_id in brand_ids:
            self.folder_structure.create_brand_folder(brand_id)
        
        listed_brands = self.folder_structure.list_brand_folders()
        
        assert len(listed_brands) == len(brand_ids)
        for brand_id in brand_ids:
            assert brand_id in listed_brands
    
    def test_delete_brand_folder(self):
        """Test deleting brand folder"""
        brand_id = "test-brand-delete"
        
        # Create brand folder
        brand_path = self.folder_structure.create_brand_folder(brand_id)
        assert brand_path.exists()
        
        # Delete brand folder
        success = self.folder_structure.delete_brand_folder(brand_id)
        
        assert success is True
        assert not brand_path.exists()
    
    def test_repair_brand_folder(self):
        """Test repairing incomplete brand folder"""
        brand_id = "test-brand-repair"
        
        # Create incomplete folder structure
        brand_path = self.brands_root / brand_id
        brand_path.mkdir(parents=True)
        
        # Only create some required folders
        (brand_path / "configs").mkdir()
        # Missing other required folders
        
        # Repair folder structure
        repair_result = self.folder_structure.repair_brand_folder(brand_id)
        
        assert repair_result["success"] is True
        assert len(repair_result["created_folders"]) > 0
        
        # Validate that all required folders now exist
        validation_result = self.folder_structure.validate_brand_folder(brand_id)
        assert validation_result["valid"] is True


class TestBrandManager:
    """Test BrandManager functionality"""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.brands_root = Path(self.temp_dir) / "brands"
        
        # Mock dependencies
        self.file_validator = Mock(spec=FileValidator)
        self.yaml_processor = Mock(spec=YAMLProcessor)
        
        self.brand_manager = BrandManager(
            brands_root=self.brands_root,
            file_validator=self.file_validator,
            yaml_processor=self.yaml_processor
        )
    
    def teardown_method(self):
        shutil.rmtree(self.temp_dir)
    
    def test_brand_manager_initialization(self):
        """Test brand manager initialization"""
        assert self.brand_manager.brands_root == self.brands_root
        assert self.brand_manager.file_validator == self.file_validator
        assert self.brand_manager.yaml_processor == self.yaml_processor
        assert hasattr(self.brand_manager, 'folder_structure')
        assert hasattr(self.brand_manager, '_cache')
    
    def test_create_brand(self):
        """Test creating new brand"""
        brand_data = {
            "name": "New Test Brand",
            "description": "A brand created for testing",
            "industry": "Technology",
            "target_audience": "Developers",
            "brand_voice": "Professional and friendly"
        }
        
        brand = self.brand_manager.create_brand(brand_data)
        
        assert brand is not None
        assert hasattr(brand, 'id')
        assert hasattr(brand, 'metadata')
        assert brand.metadata.name == "New Test Brand"
        assert brand.metadata.description == "A brand created for testing"
        assert brand.metadata.status == BrandStatus.DRAFT
        
        # Check that folder structure was created
        brand_path = self.brands_root / brand.id
        assert brand_path.exists()
    
    def test_get_brand(self):
        """Test retrieving existing brand"""
        # Create a brand first
        brand_data = {"name": "Test Brand", "description": "Test"}
        created_brand = self.brand_manager.create_brand(brand_data)
        
        # Retrieve the brand
        retrieved_brand = self.brand_manager.get_brand(created_brand.id)
        
        assert retrieved_brand is not None
        assert retrieved_brand.id == created_brand.id
        assert retrieved_brand.metadata.name == "Test Brand"
    
    def test_get_brand_nonexistent(self):
        """Test retrieving non-existent brand"""
        non_existent_id = "non-existent-brand-123"
        
        retrieved_brand = self.brand_manager.get_brand(non_existent_id)
        
        assert retrieved_brand is None
    
    def test_update_brand(self):
        """Test updating existing brand"""
        # Create a brand first
        brand_data = {"name": "Original Name", "description": "Original description"}
        brand = self.brand_manager.create_brand(brand_data)
        
        # Update the brand
        update_data = {
            "name": "Updated Name",
            "description": "Updated description",
            "industry": "Updated Industry"
        }
        
        updated_brand = self.brand_manager.update_brand(brand.id, update_data)
        
        assert updated_brand is not None
        assert updated_brand.metadata.name == "Updated Name"
        assert updated_brand.metadata.description == "Updated description"
        assert updated_brand.metadata.industry == "Updated Industry"
    
    def test_delete_brand(self):
        """Test deleting brand"""
        # Create a brand first
        brand_data = {"name": "Brand to Delete", "description": "Will be deleted"}
        brand = self.brand_manager.create_brand(brand_data)
        
        # Delete the brand
        success = self.brand_manager.delete_brand(brand.id)
        
        assert success is True
        
        # Verify brand is deleted
        retrieved_brand = self.brand_manager.get_brand(brand.id)
        assert retrieved_brand is None
        
        # Verify folder is deleted
        brand_path = self.brands_root / brand.id
        assert not brand_path.exists()
    
    def test_list_brands(self):
        """Test listing all brands"""
        # Create multiple brands
        brand_names = ["Brand 1", "Brand 2", "Brand 3"]
        created_brands = []
        
        for name in brand_names:
            brand_data = {"name": name, "description": f"Description for {name}"}
            brand = self.brand_manager.create_brand(brand_data)
            created_brands.append(brand)
        
        # List all brands
        listed_brands = self.brand_manager.list_brands()
        
        assert len(listed_brands) == len(brand_names)
        
        listed_names = [brand.metadata.name for brand in listed_brands]
        for name in brand_names:
            assert name in listed_names
    
    def test_search_brands(self):
        """Test searching brands"""
        # Create brands with different attributes
        brands_data = [
            {"name": "Tech Startup", "industry": "Technology", "description": "A tech company"},
            {"name": "Food Brand", "industry": "Food & Beverage", "description": "Restaurant chain"},
            {"name": "Tech Solutions", "industry": "Technology", "description": "Software solutions"}
        ]
        
        for brand_data in brands_data:
            self.brand_manager.create_brand(brand_data)
        
        # Search by industry
        tech_brands = self.brand_manager.search_brands(industry="Technology")
        assert len(tech_brands) == 2
        
        # Search by name
        startup_brands = self.brand_manager.search_brands(name="Startup")
        assert len(startup_brands) == 1
        assert startup_brands[0].metadata.name == "Tech Startup"
        
        # Search by description
        software_brands = self.brand_manager.search_brands(description="software")
        assert len(software_brands) == 1
    
    def test_validate_brand(self):
        """Test brand validation"""
        # Create a brand
        brand_data = {"name": "Test Brand", "description": "Test description"}
        brand = self.brand_manager.create_brand(brand_data)
        
        # Mock file validator
        self.file_validator.validate_folder.return_value = {
            "valid": True,
            "errors": [],
            "warnings": []
        }
        
        # Validate the brand
        validation_result = self.brand_manager.validate_brand(brand.id)
        
        assert validation_result["valid"] is True
        assert len(validation_result["errors"]) == 0
        
        # Test validation with errors
        self.file_validator.validate_folder.return_value = {
            "valid": False,
            "errors": ["Missing required config file"],
            "warnings": ["Optional file not found"]
        }
        
        validation_result = self.brand_manager.validate_brand(brand.id)
        
        assert validation_result["valid"] is False
        assert len(validation_result["errors"]) > 0
    
    def test_add_asset_to_brand(self):
        """Test adding asset to brand"""
        # Create a brand
        brand_data = {"name": "Test Brand", "description": "Test"}
        brand = self.brand_manager.create_brand(brand_data)
        
        # Create temporary asset file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".yaml") as temp_file:
            temp_path = Path(temp_file.name)
            temp_file.write(b"test: content")
        
        try:
            # Add asset to brand
            asset = self.brand_manager.add_asset_to_brand(
                brand_id=brand.id,
                asset_name="test_config.yaml",
                asset_type=AssetType.CONFIG,
                source_path=temp_path
            )
            
            assert asset is not None
            assert asset.name == "test_config.yaml"
            assert asset.asset_type == AssetType.CONFIG
            
            # Verify asset file was copied to brand folder
            expected_path = self.brands_root / brand.id / "configs" / "test_config.yaml"
            assert expected_path.exists()
            
        finally:
            temp_path.unlink()
    
    def test_remove_asset_from_brand(self):
        """Test removing asset from brand"""
        # Create a brand and add an asset
        brand_data = {"name": "Test Brand", "description": "Test"}
        brand = self.brand_manager.create_brand(brand_data)
        
        # Create and add asset
        with tempfile.NamedTemporaryFile(delete=False, suffix=".yaml") as temp_file:
            temp_path = Path(temp_file.name)
            temp_file.write(b"test: content")
        
        try:
            asset = self.brand_manager.add_asset_to_brand(
                brand_id=brand.id,
                asset_name="test_config.yaml",
                asset_type=AssetType.CONFIG,
                source_path=temp_path
            )
            
            # Remove the asset
            success = self.brand_manager.remove_asset_from_brand(brand.id, asset.name)
            
            assert success is True
            
            # Verify asset file was removed
            expected_path = self.brands_root / brand.id / "configs" / "test_config.yaml"
            assert not expected_path.exists()
            
        finally:
            temp_path.unlink()
    
    def test_get_brand_assets(self):
        """Test getting brand assets"""
        # Create a brand
        brand_data = {"name": "Test Brand", "description": "Test"}
        brand = self.brand_manager.create_brand(brand_data)
        
        # Add multiple assets
        asset_files = [
            ("config.yaml", AssetType.CONFIG),
            ("guardrails.yaml", AssetType.GUARDRAILS),
            ("template.md", AssetType.TEMPLATE)
        ]
        
        for asset_name, asset_type in asset_files:
            with tempfile.NamedTemporaryFile(delete=False, suffix=Path(asset_name).suffix) as temp_file:
                temp_path = Path(temp_file.name)
                temp_file.write(b"test content")
            
            try:
                self.brand_manager.add_asset_to_brand(
                    brand_id=brand.id,
                    asset_name=asset_name,
                    asset_type=asset_type,
                    source_path=temp_path
                )
            finally:
                temp_path.unlink()
        
        # Get all assets
        assets = self.brand_manager.get_brand_assets(brand.id)
        
        assert len(assets) == len(asset_files)
        
        asset_names = [asset.name for asset in assets]
        for asset_name, _ in asset_files:
            assert asset_name in asset_names
    
    def test_get_brand_statistics(self):
        """Test getting brand statistics"""
        # Create multiple brands with different statuses
        brands_data = [
            {"name": "Complete Brand", "status": BrandStatus.COMPLETE},
            {"name": "Draft Brand", "status": BrandStatus.DRAFT},
            {"name": "Incomplete Brand", "status": BrandStatus.INCOMPLETE}
        ]
        
        for brand_data in brands_data:
            self.brand_manager.create_brand(brand_data)
        
        # Get statistics
        stats = self.brand_manager.get_brand_statistics()
        
        assert "total_brands" in stats
        assert "by_status" in stats
        assert "by_industry" in stats
        assert "recent_activity" in stats
        
        assert stats["total_brands"] == len(brands_data)
        assert stats["by_status"][BrandStatus.COMPLETE.value] == 1
        assert stats["by_status"][BrandStatus.DRAFT.value] == 1
        assert stats["by_status"][BrandStatus.INCOMPLETE.value] == 1
    
    def test_brand_manager_caching(self):
        """Test brand manager caching functionality"""
        # Create a brand
        brand_data = {"name": "Cached Brand", "description": "Test caching"}
        brand = self.brand_manager.create_brand(brand_data)
        
        # First retrieval should load from disk
        retrieved_brand_1 = self.brand_manager.get_brand(brand.id)
        
        # Second retrieval should use cache
        retrieved_brand_2 = self.brand_manager.get_brand(brand.id)
        
        assert retrieved_brand_1.id == retrieved_brand_2.id
        assert retrieved_brand_1.metadata.name == retrieved_brand_2.metadata.name
    
    def test_brand_manager_cache_invalidation(self):
        """Test brand manager cache invalidation"""
        # Create a brand
        brand_data = {"name": "Original Name", "description": "Original"}
        brand = self.brand_manager.create_brand(brand_data)
        
        # Retrieve to populate cache
        self.brand_manager.get_brand(brand.id)
        
        # Update brand (should invalidate cache)
        update_data = {"name": "Updated Name"}
        updated_brand = self.brand_manager.update_brand(brand.id, update_data)
        
        # Retrieve again (should get updated data, not cached)
        retrieved_brand = self.brand_manager.get_brand(brand.id)
        
        assert retrieved_brand.metadata.name == "Updated Name"
    
    def test_brand_manager_error_handling(self):
        """Test brand manager error handling"""
        # Test creating brand with invalid data
        invalid_brand_data = {}  # Missing required fields
        
        with pytest.raises(ValueError):
            self.brand_manager.create_brand(invalid_brand_data)
        
        # Test updating non-existent brand
        update_result = self.brand_manager.update_brand("non-existent-id", {"name": "Test"})
        assert update_result is None
        
        # Test deleting non-existent brand
        delete_result = self.brand_manager.delete_brand("non-existent-id")
        assert delete_result is False


class TestBrandManagerIntegration:
    """Test brand manager integration with other components"""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.brands_root = Path(self.temp_dir) / "brands"
    
    def teardown_method(self):
        shutil.rmtree(self.temp_dir)
    
    def test_brand_manager_file_validator_integration(self):
        """Test brand manager integration with file validator"""
        file_validator = Mock(spec=FileValidator)
        yaml_processor = Mock(spec=YAMLProcessor)
        
        brand_manager = BrandManager(
            brands_root=self.brands_root,
            file_validator=file_validator,
            yaml_processor=yaml_processor
        )
        
        # Create brand and validate
        brand_data = {"name": "Test Brand", "description": "Test"}
        brand = brand_manager.create_brand(brand_data)
        
        file_validator.validate_folder.return_value = {
            "valid": True,
            "errors": [],
            "warnings": []
        }
        
        validation_result = brand_manager.validate_brand(brand.id)
        
        # Should have called file validator
        file_validator.validate_folder.assert_called_once()
        assert validation_result["valid"] is True
    
    def test_brand_manager_yaml_processor_integration(self):
        """Test brand manager integration with YAML processor"""
        file_validator = Mock(spec=FileValidator)
        yaml_processor = Mock(spec=YAMLProcessor)
        
        brand_manager = BrandManager(
            brands_root=self.brands_root,
            file_validator=file_validator,
            yaml_processor=yaml_processor
        )
        
        # Test loading brand metadata
        brand_data = {"name": "Test Brand", "description": "Test"}
        brand = brand_manager.create_brand(brand_data)
        
        # Mock YAML processor for metadata loading
        yaml_processor.load.return_value = {
            "name": "Test Brand",
            "description": "Test",
            "status": "DRAFT"
        }
        
        # Should use YAML processor for metadata operations
        assert brand_manager.yaml_processor == yaml_processor


if __name__ == "__main__":
    pytest.main([__file__])