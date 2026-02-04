import threading
import time
import logging
from datetime import datetime
from typing import Dict, List, Callable, Optional
from dataclasses import dataclass
import os

@dataclass
class ExtractionTask:
    """Represents a single extraction task"""
    name: str
    function: Callable
    args: tuple
    kwargs: dict
    status: str = "pending"  # pending, running, completed, failed
    result: Optional[Dict] = None
    error: Optional[str] = None
    start_time: Optional[float] = None
    end_time: Optional[float] = None

class ParallelExtractionManager:
    """Manages parallel execution of multiple extraction tasks"""
    
    def __init__(self, progress_callback: Optional[Callable] = None):
        self.progress_callback = progress_callback
        self.tasks: Dict[str, ExtractionTask] = {}
        self.results: Dict[str, Dict] = {}
        self.errors: Dict[str, str] = {}
        self.completed_count = 0
        self.total_tasks = 0
        self.lock = threading.Lock()
        
    def add_task(self, name: str, function: Callable, *args, **kwargs):
        """Add a task to the extraction queue"""
        task = ExtractionTask(
            name=name,
            function=function,
            args=args,
            kwargs=kwargs
        )
        self.tasks[name] = task
        self.total_tasks = len(self.tasks)
        
    def _execute_task(self, task: ExtractionTask):
        """Execute a single task in its own thread"""
        try:
            task.status = "running"
            task.start_time = time.time()
            
            # Execute the task
            result = task.function(*task.args, **task.kwargs)
            
            task.status = "completed"
            task.result = result
            task.end_time = time.time()
            
            with self.lock:
                self.results[task.name] = result
                self.completed_count += 1
                
        except Exception as e:
            task.status = "failed"
            task.error = str(e)
            task.end_time = time.time()
            
            with self.lock:
                self.errors[task.name] = str(e)
                self.completed_count += 1
                
            logging.error(f"Task '{task.name}' failed: {e}")
    
    def _update_progress(self):
        """Update progress if callback is set"""
        if self.progress_callback:
            progress = {
                'completed': self.completed_count,
                'total': self.total_tasks,
                'percentage': (self.completed_count / self.total_tasks) * 100 if self.total_tasks > 0 else 0,
                'status': f"Completed {self.completed_count}/{self.total_tasks} tasks",
                'results': self.results,
                'errors': self.errors
            }
            self.progress_callback(progress)
    
    def execute_all(self, max_workers: int = 2) -> Dict[str, Dict]:
        """Execute all tasks in parallel with specified number of workers"""
        if not self.tasks:
            return {}
        
        # Create threads for each task
        threads = []
        for task in self.tasks.values():
            thread = threading.Thread(target=self._execute_task, args=(task,))
            thread.daemon = True
            threads.append(thread)
        
        # Start all threads
        for thread in threads:
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Final progress update
        self._update_progress()
        
        return self.results
    
    def get_task_status(self, task_name: str) -> Dict:
        """Get status of a specific task"""
        if task_name not in self.tasks:
            return {}
        
        task = self.tasks[task_name]
        return {
            'name': task.name,
            'status': task.status,
            'result': task.result,
            'error': task.error,
            'duration': task.end_time - task.start_time if task.end_time and task.start_time else None
        }
    
    def get_overall_status(self) -> Dict:
        """Get overall status of all tasks"""
        return {
            'total_tasks': self.total_tasks,
            'completed': self.completed_count,
            'pending': len([t for t in self.tasks.values() if t.status == "pending"]),
            'running': len([t for t in self.tasks.values() if t.status == "running"]),
            'completed_tasks': len([t for t in self.tasks.values() if t.status == "completed"]),
            'failed_tasks': len([t for t in self.tasks.values() if t.status == "failed"]),
            'success_rate': (len([t for t in self.tasks.values() if t.status == "completed"]) / self.total_tasks * 100) if self.total_tasks > 0 else 0
        }
