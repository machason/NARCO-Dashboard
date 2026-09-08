"""
Progress tracking utilities for Narco Dashboard.

This module provides progress tracking functionality for long-running operations
like file processing, uploads, and data ingestion.
"""

import time
from typing import List, Optional
from dataclasses import dataclass, field
from enum import Enum


class ProcessingStatus(Enum):
    """Status of a processing operation."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class ProcessingProgress:
    """
    Tracks progress of a processing operation.
    
    Attributes:
        total: Total number of items to process
        processed: Number of items processed so far
        errors: List of error messages encountered
        status: Current processing status
        start_time: When processing started
        end_time: When processing ended (if completed/failed)
        metadata: Additional metadata about the processing
    """
    total: int = 0
    processed: int = 0
    errors: List[str] = field(default_factory=list)
    status: ProcessingStatus = ProcessingStatus.PENDING
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    metadata: dict = field(default_factory=dict)
    
    def __post_init__(self):
        if self.start_time is None:
            self.start_time = time.time()
    
    def update(self, processed: int = 1, error: Optional[str] = None) -> None:
        """
        Update progress with new processed items and optional error.
        
        Args:
            processed: Number of items processed (default: 1)
            error: Error message if an error occurred
        """
        self.processed += processed
        if error:
            self.errors.append(error)
        
        # Update status based on progress
        if self.processed >= self.total and self.total > 0:
            self.status = ProcessingStatus.COMPLETED
        elif self.errors:
            self.status = ProcessingStatus.FAILED
        else:
            self.status = ProcessingStatus.IN_PROGRESS
    
    def get_percentage(self) -> float:
        """
        Get completion percentage.
        
        Returns:
            Completion percentage (0-100)
        """
        if self.total == 0:
            return 0.0
        return (self.processed / self.total) * 100
    
    def get_elapsed_time(self) -> float:
        """
        Get elapsed time in seconds.
        
        Returns:
            Elapsed time in seconds
        """
        end = self.end_time or time.time()
        return end - (self.start_time or time.time())
    
    def get_eta(self) -> Optional[float]:
        """
        Get estimated time of arrival in seconds.
        
        Returns:
            ETA in seconds, or None if cannot be calculated
        """
        if self.processed == 0 or self.total == 0:
            return None
        
        elapsed = self.get_elapsed_time()
        if elapsed == 0:
            return None
        
        rate = self.processed / elapsed
        remaining = self.total - self.processed
        
        return remaining / rate if rate > 0 else None
    
    def complete(self) -> None:
        """Mark processing as completed."""
        self.status = ProcessingStatus.COMPLETED
        self.end_time = time.time()
    
    def fail(self, error: str) -> None:
        """
        Mark processing as failed.
        
        Args:
            error: Error message
        """
        self.status = ProcessingStatus.FAILED
        self.end_time = time.time()
        if error not in self.errors:
            self.errors.append(error)
    
    def cancel(self) -> None:
        """Mark processing as cancelled."""
        self.status = ProcessingStatus.CANCELLED
        self.end_time = time.time()
    
    def to_dict(self) -> dict:
        """
        Convert progress to dictionary.
        
        Returns:
            Dictionary representation of progress
        """
        return {
            'total': self.total,
            'processed': self.processed,
            'percentage': self.get_percentage(),
            'status': self.status.value,
            'errors': self.errors,
            'elapsed_time': self.get_elapsed_time(),
            'eta': self.get_eta(),
            'metadata': self.metadata,
        }


class ProgressTracker:
    """
    Manages multiple progress tracking operations.
    
    This class can track multiple independent processing operations
    and provide aggregate information.
    """
    
    def __init__(self):
        self._progresses: dict[str, ProcessingProgress] = {}
    
    def create_progress(self, operation_id: str, total: int = 0, metadata: Optional[dict] = None) -> ProcessingProgress:
        """
        Create a new progress tracker for an operation.
        
        Args:
            operation_id: Unique identifier for the operation
            total: Total number of items to process
            metadata: Additional metadata
        
        Returns:
            ProcessingProgress instance
        """
        progress = ProcessingProgress(total=total, metadata=metadata or {})
        self._progresses[operation_id] = progress
        return progress
    
    def get_progress(self, operation_id: str) -> Optional[ProcessingProgress]:
        """
        Get progress for an operation.
        
        Args:
            operation_id: Unique identifier for the operation
        
        Returns:
            ProcessingProgress instance or None if not found
        """
        return self._progresses.get(operation_id)
    
    def update_progress(self, operation_id: str, processed: int = 1, error: Optional[str] = None) -> bool:
        """
        Update progress for an operation.
        
        Args:
            operation_id: Unique identifier for the operation
            processed: Number of items processed
            error: Error message if an error occurred
        
        Returns:
            True if progress was updated, False if operation not found
        """
        progress = self.get_progress(operation_id)
        if progress:
            progress.update(processed, error)
            return True
        return False
    
    def complete_progress(self, operation_id: str) -> bool:
        """
        Mark an operation as completed.
        
        Args:
            operation_id: Unique identifier for the operation
        
        Returns:
            True if progress was completed, False if operation not found
        """
        progress = self.get_progress(operation_id)
        if progress:
            progress.complete()
            return True
        return False
    
    def fail_progress(self, operation_id: str, error: str) -> bool:
        """
        Mark an operation as failed.
        
        Args:
            operation_id: Unique identifier for the operation
            error: Error message
        
        Returns:
            True if progress was failed, False if operation not found
        """
        progress = self.get_progress(operation_id)
        if progress:
            progress.fail(error)
            return True
        return False
    
    def cancel_progress(self, operation_id: str) -> bool:
        """
        Mark an operation as cancelled.
        
        Args:
            operation_id: Unique identifier for the operation
        
        Returns:
            True if progress was cancelled, False if operation not found
        """
        progress = self.get_progress(operation_id)
        if progress:
            progress.cancel()
            return True
        return False
    
    def get_all_progress(self) -> dict[str, dict]:
        """
        Get progress for all operations.
        
        Returns:
            Dictionary of operation_id to progress dict
        """
        return {
            op_id: progress.to_dict()
            for op_id, progress in self._progresses.items()
        }
    
    def cleanup_completed(self) -> None:
        """Remove completed operations from tracking."""
        completed_ids = [
            op_id for op_id, progress in self._progresses.items()
            if progress.status in (ProcessingStatus.COMPLETED, ProcessingStatus.FAILED, ProcessingStatus.CANCELLED)
        ]
        
        for op_id in completed_ids:
            del self._progresses[op_id]


# Global progress tracker instance
progress_tracker = ProgressTracker()