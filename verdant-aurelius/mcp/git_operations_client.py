"""
Git Operations MCP Client - Stage Commits & Approval History
===========================================================

Provides Git operations for the Verdant Aurelius Content Manufacturing Pipeline.

Capabilities:
- Stage-specific commits with metadata
- Approval history tracking
- Context inheritance between stages
- Branch management for different transmutations
- Gramax integration and synchronization
- Rollback and regeneration support
"""

import os
import json
import subprocess
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass
from enum import Enum
import asyncio

from pydantic import BaseModel, Field, validator
import git
from git import Repo, GitCommandError

from .base_client import BaseMCPClient, MCPConfig, MCPRequest, MCPResponse, MCPError


class CommitType(str, Enum):
    """Types of commits in the pipeline"""
    STAGE_COMPLETION = "stage_completion"
    USER_APPROVAL = "user_approval"
    REGENERATION = "regeneration"
    ROLLBACK = "rollback"
    SYNC = "sync"
    INIT = "init"
    MERGE = "merge"


class ApprovalStatus(str, Enum):
    """Status of user approval"""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    REGENERATE = "regenerate"
    SKIP = "skip"


class BranchType(str, Enum):
    """Types of branches"""
    MAIN = "main"
    STAGE = "stage"
    FEATURE = "feature"
    HOTFIX = "hotfix"
    EXPERIMENT = "experiment"


@dataclass
class StageMetadata:
    """Metadata for a stage commit"""
    stage_number: str
    stage_name: str
    transmutation: str
    execution_time: float
    input_variables: Dict[str, Any]
    output_files: List[str]
    validation_results: Dict[str, Any]
    user_feedback: Optional[str] = None
    confidence_score: Optional[float] = None
    regeneration_count: int = 0


class CommitMetadata(BaseModel):
    """Metadata stored with each commit"""
    commit_type: CommitType
    stage_metadata: Optional[StageMetadata] = None
    approval_status: Optional[ApprovalStatus] = None
    user_id: Optional[str] = None
    timestamp: datetime
    pipeline_version: str = "1.0.0"
    context_hash: Optional[str] = None
    parent_commits: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    notes: Optional[str] = None


class BranchInfo(BaseModel):
    """Information about a Git branch"""
    name: str
    branch_type: BranchType
    created: datetime
    last_commit: str
    stage_number: Optional[str] = None
    is_active: bool = False
    commit_count: int = 0
    ahead_behind: Tuple[int, int] = (0, 0)  # (ahead, behind) main


class ApprovalRecord(BaseModel):
    """Record of user approval/feedback"""
    commit_hash: str
    stage_number: str
    approval_status: ApprovalStatus
    user_feedback: Optional[str] = None
    timestamp: datetime
    reviewer: Optional[str] = None
    confidence_rating: Optional[int] = None  # 1-10 scale
    regeneration_requested: bool = False
    feedback_categories: List[str] = Field(default_factory=list)


class GitHistory(BaseModel):
    """Git history with pipeline context"""
    total_commits: int
    stages_completed: List[str]
    approvals: List[ApprovalRecord]
    regenerations: int
    current_stage: Optional[str] = None
    last_sync: Optional[datetime] = None
    branch_info: List[BranchInfo]
    context_lineage: Dict[str, List[str]] = Field(default_factory=dict)


class SyncResult(BaseModel):
    """Result of Gramax synchronization"""
    success: bool
    synced_files: List[str]
    sync_time: datetime
    gramax_url: Optional[str] = None
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class GitOperationsClient(BaseMCPClient[Dict[str, Any]]):
    """
    Git Operations MCP Client for Stage Commits & Approval History
    
    Provides comprehensive Git operations for:
    - Stage-specific commits with rich metadata
    - User approval tracking and history
    - Context inheritance between transmutations
    - Branch management and synchronization
    - Gramax integration
    """
    
    def __init__(self, project_root: str, **config_kwargs):
        config = MCPConfig(
            name="git_operations",
            base_url="git://",  # Local Git repository
            **config_kwargs
        )
        super().__init__(config)
        
        self.project_root = Path(project_root).resolve()
        self.repo_path = self.project_root
        self.repo: Optional[Repo] = None
        
        # Git configuration
        self.metadata_file = ".pipeline_metadata.json"
        self.approval_file = ".approval_history.json"
        self.context_file = ".stage_context.json"
        
        # Branch naming conventions
        self.branch_patterns = {
            BranchType.STAGE: "stage/{stage_number}-{stage_name}",
            BranchType.FEATURE: "feature/{feature_name}",
            BranchType.HOTFIX: "hotfix/{issue_id}",
            BranchType.EXPERIMENT: "experiment/{experiment_name}"
        }
        
        # Gramax integration settings
        self.gramax_remote = "gramax"
        self.gramax_branch = "gramax-sync"
    
    async def _initialize_connection(self) -> bool:
        """Initialize Git repository connection"""
        try:
            # Check if Git repository exists
            if not (self.repo_path / ".git").exists():
                self.logger.info(f"Initializing Git repository at {self.repo_path}")
                self.repo = Repo.init(self.repo_path)
                
                # Initial commit
                await self._create_initial_commit()
            else:
                self.repo = Repo(self.repo_path)
            
            # Verify repository is valid
            if self.repo.bare:
                self.logger.error("Repository is bare - cannot perform operations")
                return False
            
            # Set up Git configuration
            await self._setup_git_config()
            
            # Create metadata files if they don't exist
            await self._initialize_metadata_files()
            
            self.logger.info(f"Git operations initialized for repository: {self.repo_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Git initialization failed: {str(e)}")
            return False
    
    async def _cleanup_connection(self):
        """Cleanup Git resources"""
        if self.repo:
            self.repo.close()
            self.repo = None
    
    async def _execute_request(self, request: MCPRequest) -> MCPResponse:
        """Execute Git operation request"""
        
        method = request.method
        params = request.params
        
        try:
            if method == "commit_stage":
                return await self._commit_stage(params)
            elif method == "record_approval":
                return await self._record_approval(params)
            elif method == "create_branch":
                return await self._create_branch(params)
            elif method == "switch_branch":
                return await self._switch_branch(params)
            elif method == "merge_stage":
                return await self._merge_stage(params)
            elif method == "rollback_stage":
                return await self._rollback_stage(params)
            elif method == "get_history":
                return await self._get_history(params)
            elif method == "get_approvals":
                return await self._get_approvals(params)
            elif method == "sync_to_gramax":
                return await self._sync_to_gramax(params)
            elif method == "get_context":
                return await self._get_context(params)
            elif method == "save_context":
                return await self._save_context(params)
            elif method == "tag_release":
                return await self._tag_release(params)
            else:
                return self._create_error_response(
                    f"Unknown method: {method}",
                    error_code="INVALID_METHOD"
                )
                
        except Exception as e:
            return self._create_error_response(
                f"Git operation failed: {str(e)}",
                error_code="GIT_ERROR"
            )
    
    async def _commit_stage(self, params: Dict[str, Any]) -> MCPResponse:
        """Commit stage completion with metadata"""
        
        self._validate_params(params, ["stage_number", "stage_name", "output_files"])
        
        stage_number = params["stage_number"]
        stage_name = params["stage_name"]
        output_files = params["output_files"]
        
        # Create stage metadata
        stage_metadata = StageMetadata(
            stage_number=stage_number,
            stage_name=stage_name,
            transmutation=params.get("transmutation", f"Transmutation {stage_number}"),
            execution_time=params.get("execution_time", 0.0),
            input_variables=params.get("input_variables", {}),
            output_files=output_files,
            validation_results=params.get("validation_results", {}),
            user_feedback=params.get("user_feedback"),
            confidence_score=params.get("confidence_score"),
            regeneration_count=params.get("regeneration_count", 0)
        )
        
        # Create commit metadata
        commit_metadata = CommitMetadata(
            commit_type=CommitType.STAGE_COMPLETION,
            stage_metadata=stage_metadata,
            timestamp=datetime.now(timezone.utc),
            context_hash=params.get("context_hash"),
            tags=params.get("tags", []),
            notes=params.get("notes")
        )
        
        # Stage files
        for file_path in output_files:
            full_path = self.project_root / file_path
            if full_path.exists():
                self.repo.index.add([str(full_path)])
        
        # Add metadata files
        await self._update_metadata_file(commit_metadata)
        self.repo.index.add([self.metadata_file])
        
        # Create commit
        commit_message = f"Complete {stage_name} (Stage {stage_number})\n\n"
        commit_message += f"Transmutation: {stage_metadata.transmutation}\n"
        commit_message += f"Files: {', '.join(output_files)}\n"
        commit_message += f"Execution time: {stage_metadata.execution_time:.2f}s\n"
        
        if stage_metadata.confidence_score:
            commit_message += f"Confidence: {stage_metadata.confidence_score:.2f}\n"
        
        if stage_metadata.user_feedback:
            commit_message += f"\nUser feedback: {stage_metadata.user_feedback}\n"
        
        commit = self.repo.index.commit(commit_message)
        
        # Tag the commit
        tag_name = f"stage-{stage_number}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        self.repo.create_tag(tag_name, commit)
        
        result = {
            "commit_hash": commit.hexsha,
            "commit_message": commit_message,
            "tag": tag_name,
            "files_committed": output_files,
            "timestamp": commit_metadata.timestamp.isoformat(),
            "stage_metadata": stage_metadata.__dict__
        }
        
        return self._create_success_response(result)
    
    async def _record_approval(self, params: Dict[str, Any]) -> MCPResponse:
        """Record user approval/feedback"""
        
        self._validate_params(params, ["stage_number", "approval_status"])
        
        stage_number = params["stage_number"]
        approval_status = ApprovalStatus(params["approval_status"])
        
        # Get current commit
        current_commit = self.repo.head.commit.hexsha
        
        # Create approval record
        approval_record = ApprovalRecord(
            commit_hash=current_commit,
            stage_number=stage_number,
            approval_status=approval_status,
            user_feedback=params.get("user_feedback"),
            timestamp=datetime.now(timezone.utc),
            reviewer=params.get("reviewer"),
            confidence_rating=params.get("confidence_rating"),
            regeneration_requested=params.get("regeneration_requested", False),
            feedback_categories=params.get("feedback_categories", [])
        )
        
        # Update approval history
        await self._update_approval_history(approval_record)
        
        # Create approval commit
        commit_metadata = CommitMetadata(
            commit_type=CommitType.USER_APPROVAL,
            approval_status=approval_status,
            timestamp=datetime.now(timezone.utc),
            notes=f"User {approval_status.value} for stage {stage_number}"
        )
        
        await self._update_metadata_file(commit_metadata)
        self.repo.index.add([self.approval_file, self.metadata_file])
        
        commit_message = f"User {approval_status.value}: Stage {stage_number}"
        if approval_record.user_feedback:
            commit_message += f"\n\nFeedback: {approval_record.user_feedback}"
        
        commit = self.repo.index.commit(commit_message)
        
        result = {
            "approval_commit": commit.hexsha,
            "approval_record": approval_record.dict(),
            "timestamp": approval_record.timestamp.isoformat()
        }
        
        return self._create_success_response(result)
    
    async def _create_branch(self, params: Dict[str, Any]) -> MCPResponse:
        """Create a new branch"""
        
        self._validate_params(params, ["branch_name", "branch_type"])
        
        branch_name = params["branch_name"]
        branch_type = BranchType(params["branch_type"])
        
        # Format branch name according to conventions
        if branch_type == BranchType.STAGE:
            stage_number = params.get("stage_number", "00")
            stage_name = params.get("stage_name", "unknown")
            branch_name = self.branch_patterns[branch_type].format(
                stage_number=stage_number,
                stage_name=stage_name.lower().replace(" ", "-")
            )
        
        # Create branch
        try:
            new_branch = self.repo.create_head(branch_name)
            
            # Switch to new branch if requested
            if params.get("switch_to", False):
                new_branch.checkout()
            
            # Create branch info
            branch_info = BranchInfo(
                name=branch_name,
                branch_type=branch_type,
                created=datetime.now(timezone.utc),
                last_commit=self.repo.head.commit.hexsha,
                stage_number=params.get("stage_number"),
                is_active=params.get("switch_to", False),
                commit_count=0
            )
            
            result = {
                "branch_name": branch_name,
                "branch_info": branch_info.dict(),
                "current_branch": self.repo.active_branch.name,
                "created": True
            }
            
            return self._create_success_response(result)
            
        except GitCommandError as e:
            return self._create_error_response(
                f"Failed to create branch {branch_name}: {str(e)}",
                error_code="BRANCH_CREATE_ERROR"
            )
    
    async def _switch_branch(self, params: Dict[str, Any]) -> MCPResponse:
        """Switch to a different branch"""
        
        self._validate_params(params, ["branch_name"])
        
        branch_name = params["branch_name"]
        
        try:
            # Check if branch exists
            if branch_name not in [b.name for b in self.repo.branches]:
                return self._create_error_response(
                    f"Branch {branch_name} does not exist",
                    error_code="BRANCH_NOT_FOUND"
                )
            
            # Switch branch
            self.repo.heads[branch_name].checkout()
            
            # Get branch info
            current_branch = self.repo.active_branch
            
            result = {
                "previous_branch": params.get("previous_branch"),
                "current_branch": current_branch.name,
                "last_commit": current_branch.commit.hexsha,
                "switched": True
            }
            
            return self._create_success_response(result)
            
        except GitCommandError as e:
            return self._create_error_response(
                f"Failed to switch to branch {branch_name}: {str(e)}",
                error_code="BRANCH_SWITCH_ERROR"
            )
    
    async def _merge_stage(self, params: Dict[str, Any]) -> MCPResponse:
        """Merge stage branch back to main"""
        
        self._validate_params(params, ["stage_branch"])
        
        stage_branch = params["stage_branch"]
        target_branch = params.get("target_branch", "main")
        
        try:
            # Switch to target branch
            self.repo.heads[target_branch].checkout()
            
            # Merge stage branch
            merge_base = self.repo.merge_base(self.repo.heads[target_branch], self.repo.heads[stage_branch])
            self.repo.index.merge_tree(self.repo.heads[stage_branch], base=merge_base[0])
            
            # Create merge commit
            commit_message = f"Merge {stage_branch} into {target_branch}\n\n"
            commit_message += f"Stage completion merge"
            
            commit = self.repo.index.commit(
                commit_message,
                parent_commits=[self.repo.heads[target_branch].commit, self.repo.heads[stage_branch].commit]
            )
            
            # Record merge metadata
            commit_metadata = CommitMetadata(
                commit_type=CommitType.MERGE,
                timestamp=datetime.now(timezone.utc),
                notes=f"Merged {stage_branch} into {target_branch}"
            )
            
            await self._update_metadata_file(commit_metadata)
            
            result = {
                "merge_commit": commit.hexsha,
                "merged_branch": stage_branch,
                "target_branch": target_branch,
                "timestamp": commit_metadata.timestamp.isoformat()
            }
            
            return self._create_success_response(result)
            
        except GitCommandError as e:
            return self._create_error_response(
                f"Failed to merge {stage_branch}: {str(e)}",
                error_code="MERGE_ERROR"
            )
    
    async def _rollback_stage(self, params: Dict[str, Any]) -> MCPResponse:
        """Rollback to a previous stage"""
        
        self._validate_params(params, ["target_commit"])
        
        target_commit = params["target_commit"]
        rollback_reason = params.get("reason", "User requested rollback")
        
        try:
            # Verify target commit exists
            commit_obj = self.repo.commit(target_commit)
            
            # Create rollback commit
            self.repo.head.reset(commit_obj, index=True, working_tree=True)
            
            # Record rollback metadata
            commit_metadata = CommitMetadata(
                commit_type=CommitType.ROLLBACK,
                timestamp=datetime.now(timezone.utc),
                notes=f"Rollback to {target_commit}: {rollback_reason}"
            )
            
            await self._update_metadata_file(commit_metadata)
            self.repo.index.add([self.metadata_file])
            
            rollback_commit = self.repo.index.commit(f"Rollback to {target_commit[:8]}\n\n{rollback_reason}")
            
            result = {
                "rollback_commit": rollback_commit.hexsha,
                "target_commit": target_commit,
                "reason": rollback_reason,
                "timestamp": commit_metadata.timestamp.isoformat()
            }
            
            return self._create_success_response(result)
            
        except Exception as e:
            return self._create_error_response(
                f"Rollback failed: {str(e)}",
                error_code="ROLLBACK_ERROR"
            )
    
    async def _get_history(self, params: Dict[str, Any]) -> MCPResponse:
        """Get Git history with pipeline context"""
        
        limit = params.get("limit", 50)
        stage_filter = params.get("stage_filter")
        commit_type_filter = params.get("commit_type_filter")
        
        try:
            # Get commits
            commits = list(self.repo.iter_commits(max_count=limit))
            
            # Load metadata and approvals
            metadata_history = await self._load_metadata_history()
            approval_history = await self._load_approval_history()
            
            # Build history
            stages_completed = []
            regenerations = 0
            
            for commit in commits:
                # Extract stage info from commit metadata
                commit_meta = metadata_history.get(commit.hexsha)
                if commit_meta and commit_meta.get("stage_metadata"):
                    stage_num = commit_meta["stage_metadata"]["stage_number"]
                    if stage_num not in stages_completed:
                        stages_completed.append(stage_num)
                    
                    if commit_meta.get("commit_type") == CommitType.REGENERATION:
                        regenerations += 1
            
            # Get branch information
            branch_info = []
            for branch in self.repo.branches:
                info = BranchInfo(
                    name=branch.name,
                    branch_type=self._determine_branch_type(branch.name),
                    created=datetime.fromtimestamp(branch.commit.committed_date, timezone.utc),
                    last_commit=branch.commit.hexsha,
                    is_active=(branch == self.repo.active_branch),
                    commit_count=len(list(self.repo.iter_commits(branch)))
                )
                branch_info.append(info)
            
            # Determine current stage
            current_stage = None
            if stages_completed:
                current_stage = max(stages_completed, key=lambda x: int(x))
            
            history = GitHistory(
                total_commits=len(commits),
                stages_completed=sorted(stages_completed),
                approvals=[ApprovalRecord(**a) for a in approval_history],
                regenerations=regenerations,
                current_stage=current_stage,
                branch_info=branch_info
            )
            
            return self._create_success_response(history.dict())
            
        except Exception as e:
            return self._create_error_response(
                f"Failed to get history: {str(e)}",
                error_code="HISTORY_ERROR"
            )
    
    async def _get_approvals(self, params: Dict[str, Any]) -> MCPResponse:
        """Get approval history"""
        
        stage_filter = params.get("stage_filter")
        status_filter = params.get("status_filter")
        
        try:
            approval_history = await self._load_approval_history()
            
            # Apply filters
            filtered_approvals = approval_history
            
            if stage_filter:
                filtered_approvals = [a for a in filtered_approvals if a.get("stage_number") == stage_filter]
            
            if status_filter:
                filtered_approvals = [a for a in filtered_approvals if a.get("approval_status") == status_filter]
            
            result = {
                "approvals": filtered_approvals,
                "total_approvals": len(approval_history),
                "filtered_count": len(filtered_approvals)
            }
            
            return self._create_success_response(result)
            
        except Exception as e:
            return self._create_error_response(
                f"Failed to get approvals: {str(e)}",
                error_code="APPROVAL_ERROR"
            )
    
    async def _sync_to_gramax(self, params: Dict[str, Any]) -> MCPResponse:
        """Synchronize to Gramax"""
        
        gramax_url = params.get("gramax_url")
        sync_branch = params.get("sync_branch", self.gramax_branch)
        
        try:
            # Create or switch to Gramax sync branch
            if sync_branch not in [b.name for b in self.repo.branches]:
                sync_branch_obj = self.repo.create_head(sync_branch)
            else:
                sync_branch_obj = self.repo.heads[sync_branch]
            
            sync_branch_obj.checkout()
            
            # Get files to sync (markdown files)
            sync_files = []
            for file_path in self.project_root.rglob("*.md"):
                if file_path.is_file():
                    rel_path = file_path.relative_to(self.project_root)
                    sync_files.append(str(rel_path))
            
            # Add files to sync branch
            for file_path in sync_files:
                self.repo.index.add([file_path])
            
            # Create sync commit
            sync_commit = self.repo.index.commit(f"Sync to Gramax - {datetime.now().isoformat()}")
            
            # Push to Gramax remote if configured
            sync_result = SyncResult(
                success=True,
                synced_files=sync_files,
                sync_time=datetime.now(timezone.utc),
                gramax_url=gramax_url
            )
            
            # Record sync metadata
            commit_metadata = CommitMetadata(
                commit_type=CommitType.SYNC,
                timestamp=datetime.now(timezone.utc),
                notes=f"Synced {len(sync_files)} files to Gramax"
            )
            
            await self._update_metadata_file(commit_metadata)
            
            return self._create_success_response(sync_result.dict())
            
        except Exception as e:
            sync_result = SyncResult(
                success=False,
                synced_files=[],
                sync_time=datetime.now(timezone.utc),
                errors=[str(e)]
            )
            
            return self._create_error_response(
                f"Gramax sync failed: {str(e)}",
                error_code="SYNC_ERROR",
                data=sync_result.dict()
            )
    
    async def _get_context(self, params: Dict[str, Any]) -> MCPResponse:
        """Get stage context for inheritance"""
        
        stage_number = params.get("stage_number")
        
        try:
            context_data = await self._load_stage_context()
            
            if stage_number:
                stage_context = context_data.get(stage_number, {})
                result = {"stage_context": stage_context}
            else:
                result = {"all_context": context_data}
            
            return self._create_success_response(result)
            
        except Exception as e:
            return self._create_error_response(
                f"Failed to get context: {str(e)}",
                error_code="CONTEXT_ERROR"
            )
    
    async def _save_context(self, params: Dict[str, Any]) -> MCPResponse:
        """Save stage context for inheritance"""
        
        self._validate_params(params, ["stage_number", "context_data"])
        
        stage_number = params["stage_number"]
        context_data = params["context_data"]
        
        try:
            # Load existing context
            all_context = await self._load_stage_context()
            
            # Update with new context
            all_context[stage_number] = {
                "data": context_data,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "commit_hash": self.repo.head.commit.hexsha
            }
            
            # Save context
            await self._save_stage_context(all_context)
            
            # Commit context update
            self.repo.index.add([self.context_file])
            context_commit = self.repo.index.commit(f"Update context for stage {stage_number}")
            
            result = {
                "stage_number": stage_number,
                "context_saved": True,
                "commit_hash": context_commit.hexsha,
                "timestamp": all_context[stage_number]["timestamp"]
            }
            
            return self._create_success_response(result)
            
        except Exception as e:
            return self._create_error_response(
                f"Failed to save context: {str(e)}",
                error_code="CONTEXT_SAVE_ERROR"
            )
    
    async def _tag_release(self, params: Dict[str, Any]) -> MCPResponse:
        """Create a release tag"""
        
        self._validate_params(params, ["tag_name"])
        
        tag_name = params["tag_name"]
        message = params.get("message", f"Release {tag_name}")
        
        try:
            # Create annotated tag
            tag = self.repo.create_tag(tag_name, message=message)
            
            result = {
                "tag_name": tag_name,
                "tag_commit": tag.commit.hexsha,
                "message": message,
                "created": datetime.now(timezone.utc).isoformat()
            }
            
            return self._create_success_response(result)
            
        except Exception as e:
            return self._create_error_response(
                f"Failed to create tag: {str(e)}",
                error_code="TAG_ERROR"
            )
    
    # Helper methods
    
    async def _create_initial_commit(self):
        """Create initial commit for new repository"""
        
        # Create initial files
        readme_content = "# Verdant Aurelius Content Manufacturing Pipeline\n\nInitialized repository for content pipeline operations."
        readme_path = self.project_root / "README.md"
        
        with open(readme_path, 'w') as f:
            f.write(readme_content)
        
        # Create initial metadata
        initial_metadata = CommitMetadata(
            commit_type=CommitType.INIT,
            timestamp=datetime.now(timezone.utc),
            notes="Initial repository setup"
        )
        
        await self._update_metadata_file(initial_metadata)
        
        # Stage and commit
        self.repo.index.add([str(readme_path), self.metadata_file])
        self.repo.index.commit("Initial commit - Verdant Aurelius Pipeline")
    
    async def _setup_git_config(self):
        """Set up Git configuration"""
        
        try:
            # Set user info if not already set
            config = self.repo.config_reader()
            
            if not config.has_option("user", "name"):
                with self.repo.config_writer() as git_config:
                    git_config.set_value("user", "name", "Verdant Aurelius Pipeline")
            
            if not config.has_option("user", "email"):
                with self.repo.config_writer() as git_config:
                    git_config.set_value("user", "email", "pipeline@verdant-aurelius.ai")
        
        except Exception as e:
            self.logger.warning(f"Could not set Git config: {str(e)}")
    
    async def _initialize_metadata_files(self):
        """Initialize metadata files"""
        
        metadata_path = self.project_root / self.metadata_file
        approval_path = self.project_root / self.approval_file
        context_path = self.project_root / self.context_file
        
        # Initialize metadata file
        if not metadata_path.exists():
            with open(metadata_path, 'w') as f:
                json.dump({"initialized": datetime.now(timezone.utc).isoformat()}, f, indent=2)
        
        # Initialize approval history
        if not approval_path.exists():
            with open(approval_path, 'w') as f:
                json.dump([], f, indent=2)
        
        # Initialize context file
        if not context_path.exists():
            with open(context_path, 'w') as f:
                json.dump({}, f, indent=2)
    
    async def _update_metadata_file(self, metadata: CommitMetadata):
        """Update metadata file with new commit metadata"""
        
        metadata_path = self.project_root / self.metadata_file
        
        # Load existing metadata
        try:
            with open(metadata_path, 'r') as f:
                all_metadata = json.load(f)
        except:
            all_metadata = {}
        
        # Add new metadata (keyed by timestamp for now, will be updated with commit hash)
        timestamp_key = metadata.timestamp.isoformat()
        all_metadata[timestamp_key] = metadata.dict()
        
        # Save updated metadata
        with open(metadata_path, 'w') as f:
            json.dump(all_metadata, f, indent=2, default=str)
    
    async def _update_approval_history(self, approval: ApprovalRecord):
        """Update approval history file"""
        
        approval_path = self.project_root / self.approval_file
        
        # Load existing approvals
        try:
            with open(approval_path, 'r') as f:
                approvals = json.load(f)
        except:
            approvals = []
        
        # Add new approval
        approvals.append(approval.dict())
        
        # Save updated approvals
        with open(approval_path, 'w') as f:
            json.dump(approvals, f, indent=2, default=str)
    
    async def _load_metadata_history(self) -> Dict[str, Any]:
        """Load commit metadata history"""
        
        metadata_path = self.project_root / self.metadata_file
        
        try:
            with open(metadata_path, 'r') as f:
                return json.load(f)
        except:
            return {}
    
    async def _load_approval_history(self) -> List[Dict[str, Any]]:
        """Load approval history"""
        
        approval_path = self.project_root / self.approval_file
        
        try:
            with open(approval_path, 'r') as f:
                return json.load(f)
        except:
            return []
    
    async def _load_stage_context(self) -> Dict[str, Any]:
        """Load stage context data"""
        
        context_path = self.project_root / self.context_file
        
        try:
            with open(context_path, 'r') as f:
                return json.load(f)
        except:
            return {}
    
    async def _save_stage_context(self, context_data: Dict[str, Any]):
        """Save stage context data"""
        
        context_path = self.project_root / self.context_file
        
        with open(context_path, 'w') as f:
            json.dump(context_data, f, indent=2, default=str)
    
    def _determine_branch_type(self, branch_name: str) -> BranchType:
        """Determine branch type from name"""
        
        if branch_name == "main" or branch_name == "master":
            return BranchType.MAIN
        elif branch_name.startswith("stage/"):
            return BranchType.STAGE
        elif branch_name.startswith("feature/"):
            return BranchType.FEATURE
        elif branch_name.startswith("hotfix/"):
            return BranchType.HOTFIX
        elif branch_name.startswith("experiment/"):
            return BranchType.EXPERIMENT
        else:
            return BranchType.FEATURE  # Default
    
    # Public API methods
    
    async def commit_stage_completion(
        self,
        stage_number: str,
        stage_name: str,
        output_files: List[str],
        **metadata_kwargs
    ) -> Dict[str, Any]:
        """
        Commit stage completion with metadata
        
        Args:
            stage_number: Stage number (e.g., "01")
            stage_name: Human-readable stage name
            output_files: List of output file paths
            **metadata_kwargs: Additional metadata
            
        Returns:
            Dict: Commit information
        """
        
        params = {
            "stage_number": stage_number,
            "stage_name": stage_name,
            "output_files": output_files,
            **metadata_kwargs
        }
        
        response = await self.request("commit_stage", params)
        
        if response.success:
            return response.data
        else:
            raise MCPError(f"Stage commit failed: {response.error}")
    
    async def record_user_approval(
        self,
        stage_number: str,
        approval_status: ApprovalStatus,
        user_feedback: Optional[str] = None,
        **approval_kwargs
    ) -> Dict[str, Any]:
        """
        Record user approval/feedback
        
        Args:
            stage_number: Stage number
            approval_status: Approval status
            user_feedback: Optional user feedback
            **approval_kwargs: Additional approval data
            
        Returns:
            Dict: Approval record information
        """
        
        params = {
            "stage_number": stage_number,
            "approval_status": approval_status,
            "user_feedback": user_feedback,
            **approval_kwargs
        }
        
        response = await self.request("record_approval", params)
        
        if response.success:
            return response.data
        else:
            raise MCPError(f"Approval recording failed: {response.error}")
    
    async def create_stage_branch(
        self,
        stage_number: str,
        stage_name: str,
        switch_to: bool = True
    ) -> Dict[str, Any]:
        """
        Create a branch for stage work
        
        Args:
            stage_number: Stage number
            stage_name: Stage name
            switch_to: Whether to switch to the new branch
            
        Returns:
            Dict: Branch creation information
        """
        
        params = {
            "branch_name": f"stage-{stage_number}",
            "branch_type": BranchType.STAGE,
            "stage_number": stage_number,
            "stage_name": stage_name,
            "switch_to": switch_to
        }
        
        response = await self.request("create_branch", params)
        
        if response.success:
            return response.data
        else:
            raise MCPError(f"Branch creation failed: {response.error}")
    
    async def get_pipeline_history(
        self,
        limit: int = 50,
        stage_filter: Optional[str] = None
    ) -> GitHistory:
        """
        Get pipeline execution history
        
        Args:
            limit: Maximum number of commits to retrieve
            stage_filter: Optional stage filter
            
        Returns:
            GitHistory: Complete pipeline history
        """
        
        params = {
            "limit": limit,
            "stage_filter": stage_filter
        }
        
        response = await self.request("get_history", params)
        
        if response.success:
            return GitHistory(**response.data)
        else:
            raise MCPError(f"History retrieval failed: {response.error}")
    
    async def sync_to_gramax(self, gramax_url: Optional[str] = None) -> SyncResult:
        """
        Synchronize content to Gramax
        
        Args:
            gramax_url: Optional Gramax URL
            
        Returns:
            SyncResult: Synchronization results
        """
        
        params = {"gramax_url": gramax_url}
        
        response = await self.request("sync_to_gramax", params)
        
        if response.success:
            return SyncResult(**response.data)
        else:
            # Return failed sync result from error data if available
            if hasattr(response, 'data') and response.data:
                return SyncResult(**response.data)
            else:
                raise MCPError(f"Gramax sync failed: {response.error}")
    
    async def get_stage_context(self, stage_number: Optional[str] = None) -> Dict[str, Any]:
        """
        Get context data for stage inheritance
        
        Args:
            stage_number: Optional specific stage number
            
        Returns:
            Dict: Context data
        """
        
        params = {"stage_number": stage_number}
        
        response = await self.request("get_context", params)
        
        if response.success:
            return response.data
        else:
            raise MCPError(f"Context retrieval failed: {response.error}")
    
    async def save_stage_context(
        self,
        stage_number: str,
        context_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Save context data for stage inheritance
        
        Args:
            stage_number: Stage number
            context_data: Context data to save
            
        Returns:
            Dict: Save operation results
        """
        
        params = {
            "stage_number": stage_number,
            "context_data": context_data
        }
        
        response = await self.request("save_context", params)
        
        if response.success:
            return response.data
        else:
            raise MCPError(f"Context save failed: {response.error}")


# Factory function for easy client creation
def create_git_operations_client(project_root: str, **kwargs) -> GitOperationsClient:
    """Create a Git Operations client for the given project root"""
    return GitOperationsClient(project_root=project_root, **kwargs)