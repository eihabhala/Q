import json
import os
import re
import time
import schedule
import threading
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import logging

@dataclass
class CommandTemplate:
    name: str
    description: str
    template: str
    parameters: List[str]
    category: str
    created_at: str
    usage_count: int = 0

@dataclass
class CommandMacro:
    name: str
    description: str
    commands: List[str]
    parameters: List[str]
    created_at: str
    usage_count: int = 0

@dataclass
class ScheduledTask:
    id: str
    name: str
    command: str
    schedule_type: str  # 'once', 'daily', 'weekly', 'cron'
    schedule_value: str
    next_run: str
    last_run: Optional[str] = None
    enabled: bool = True
    created_at: str = None

class CommandManager:
    """Advanced command management with templates, macros, and scheduling"""
    
    def __init__(self, config_manager):
        self.config = config_manager
        self.templates: Dict[str, CommandTemplate] = {}
        self.macros: Dict[str, CommandMacro] = {}
        self.scheduled_tasks: Dict[str, ScheduledTask] = {}
        self.command_history: List[str] = []
        self.favorites: List[str] = []
        
        self._load_data()
        self._start_scheduler()
    
    def _load_data(self):
        """Load templates, macros, and scheduled tasks from files"""
        
        # Load templates
        templates_file = 'command_templates.json'
        if os.path.exists(templates_file):
            try:
                with open(templates_file, 'r') as f:
                    templates_data = json.load(f)
                    for name, data in templates_data.items():
                        self.templates[name] = CommandTemplate(**data)
            except Exception as e:
                logging.error(f"Failed to load templates: {e}")
        
        # Load macros
        macros_file = 'command_macros.json'
        if os.path.exists(macros_file):
            try:
                with open(macros_file, 'r') as f:
                    macros_data = json.load(f)
                    for name, data in macros_data.items():
                        self.macros[name] = CommandMacro(**data)
            except Exception as e:
                logging.error(f"Failed to load macros: {e}")
        
        # Load scheduled tasks
        tasks_file = 'scheduled_tasks.json'
        if os.path.exists(tasks_file):
            try:
                with open(tasks_file, 'r') as f:
                    tasks_data = json.load(f)
                    for task_id, data in tasks_data.items():
                        self.scheduled_tasks[task_id] = ScheduledTask(**data)
            except Exception as e:
                logging.error(f"Failed to load scheduled tasks: {e}")
        
        # Load favorites
        favorites_file = 'command_favorites.json'
        if os.path.exists(favorites_file):
            try:
                with open(favorites_file, 'r') as f:
                    self.favorites = json.load(f)
            except Exception as e:
                logging.error(f"Failed to load favorites: {e}")
    
    def _save_data(self):
        """Save all data to files"""
        try:
            # Save templates
            with open('command_templates.json', 'w') as f:
                json.dump({name: asdict(template) for name, template in self.templates.items()}, f, indent=2)
            
            # Save macros
            with open('command_macros.json', 'w') as f:
                json.dump({name: asdict(macro) for name, macro in self.macros.items()}, f, indent=2)
            
            # Save scheduled tasks
            with open('scheduled_tasks.json', 'w') as f:
                json.dump({task_id: asdict(task) for task_id, task in self.scheduled_tasks.items()}, f, indent=2)
            
            # Save favorites
            with open('command_favorites.json', 'w') as f:
                json.dump(self.favorites, f, indent=2)
                
        except Exception as e:
            logging.error(f"Failed to save data: {e}")
    
    def _start_scheduler(self):
        """Start the task scheduler in background thread"""
        scheduler_thread = threading.Thread(target=self._run_scheduler, daemon=True)
        scheduler_thread.start()
    
    def _run_scheduler(self):
        """Run the task scheduler"""
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    
    # Template Management
    def create_template(self, name: str, template: str, description: str = "", 
                       parameters: List[str] = None, category: str = "general") -> bool:
        """Create a new command template"""
        if parameters is None:
            parameters = self._extract_parameters(template)
        
        self.templates[name] = CommandTemplate(
            name=name,
            description=description,
            template=template,
            parameters=parameters,
            category=category,
            created_at=datetime.now().isoformat()
        )
        
        self._save_data()
        return True
    
    def _extract_parameters(self, template: str) -> List[str]:
        """Extract parameters from template using {param} syntax"""
        return re.findall(r'\{(\w+)\}', template)
    
    def use_template(self, name: str, parameters: Dict[str, str] = None) -> Optional[str]:
        """Use a template with provided parameters"""
        if name not in self.templates:
            return None
        
        template = self.templates[name]
        command = template.template
        
        if parameters:
            for param, value in parameters.items():
                command = command.replace(f"{{{param}}}", value)
        
        # Update usage count
        template.usage_count += 1
        self._save_data()
        
        return command
    
    def list_templates(self, category: str = None) -> List[Dict]:
        """List available templates"""
        templates = []
        for template in self.templates.values():
            if category is None or template.category == category:
                templates.append({
                    'name': template.name,
                    'description': template.description,
                    'parameters': template.parameters,
                    'category': template.category,
                    'usage_count': template.usage_count
                })
        
        return sorted(templates, key=lambda x: x['usage_count'], reverse=True)
    
    def delete_template(self, name: str) -> bool:
        """Delete a template"""
        if name in self.templates:
            del self.templates[name]
            self._save_data()
            return True
        return False
    
    # Macro Management
    def create_macro(self, name: str, commands: List[str], description: str = "", 
                    parameters: List[str] = None) -> bool:
        """Create a new macro (sequence of commands)"""
        if parameters is None:
            parameters = []
            for cmd in commands:
                parameters.extend(self._extract_parameters(cmd))
            parameters = list(set(parameters))  # Remove duplicates
        
        self.macros[name] = CommandMacro(
            name=name,
            description=description,
            commands=commands,
            parameters=parameters,
            created_at=datetime.now().isoformat()
        )
        
        self._save_data()
        return True
    
    def execute_macro(self, name: str, parameters: Dict[str, str] = None) -> Optional[List[str]]:
        """Execute a macro and return list of commands to run"""
        if name not in self.macros:
            return None
        
        macro = self.macros[name]
        commands = []
        
        for cmd in macro.commands:
            processed_cmd = cmd
            if parameters:
                for param, value in parameters.items():
                    processed_cmd = processed_cmd.replace(f"{{{param}}}", value)
            commands.append(processed_cmd)
        
        # Update usage count
        macro.usage_count += 1
        self._save_data()
        
        return commands
    
    def list_macros(self) -> List[Dict]:
        """List available macros"""
        macros = []
        for macro in self.macros.values():
            macros.append({
                'name': macro.name,
                'description': macro.description,
                'commands': macro.commands,
                'parameters': macro.parameters,
                'usage_count': macro.usage_count
            })
        
        return sorted(macros, key=lambda x: x['usage_count'], reverse=True)
    
    def delete_macro(self, name: str) -> bool:
        """Delete a macro"""
        if name in self.macros:
            del self.macros[name]
            self._save_data()
            return True
        return False
    
    # Scheduling Management
    def schedule_command(self, name: str, command: str, schedule_type: str, 
                        schedule_value: str) -> str:
        """Schedule a command to run automatically"""
        task_id = f"task_{int(time.time())}_{len(self.scheduled_tasks)}"
        
        # Calculate next run time
        next_run = self._calculate_next_run(schedule_type, schedule_value)
        
        task = ScheduledTask(
            id=task_id,
            name=name,
            command=command,
            schedule_type=schedule_type,
            schedule_value=schedule_value,
            next_run=next_run,
            created_at=datetime.now().isoformat()
        )
        
        self.scheduled_tasks[task_id] = task
        self._setup_scheduled_task(task)
        self._save_data()
        
        return task_id
    
    def _calculate_next_run(self, schedule_type: str, schedule_value: str) -> str:
        """Calculate next run time for scheduled task"""
        now = datetime.now()
        
        if schedule_type == 'once':
            # schedule_value is datetime string
            return schedule_value
        elif schedule_type == 'daily':
            # schedule_value is time like "14:30"
            time_parts = schedule_value.split(':')
            next_run = now.replace(hour=int(time_parts[0]), minute=int(time_parts[1]), second=0)
            if next_run <= now:
                next_run += timedelta(days=1)
            return next_run.isoformat()
        elif schedule_type == 'weekly':
            # schedule_value is like "monday:14:30"
            day_time = schedule_value.split(':')
            # Implementation for weekly scheduling
            return (now + timedelta(days=7)).isoformat()
        
        return now.isoformat()
    
    def _setup_scheduled_task(self, task: ScheduledTask):
        """Setup scheduled task with schedule library"""
        if task.schedule_type == 'daily':
            schedule.every().day.at(task.schedule_value).do(self._execute_scheduled_task, task.id)
        elif task.schedule_type == 'weekly':
            # Implementation for weekly tasks
            pass
    
    def _execute_scheduled_task(self, task_id: str):
        """Execute a scheduled task"""
        if task_id in self.scheduled_tasks:
            task = self.scheduled_tasks[task_id]
            if task.enabled:
                # Log execution
                logging.info(f"Executing scheduled task: {task.name}")
                task.last_run = datetime.now().isoformat()
                self._save_data()
                
                # The actual command execution should be handled by the main application
                return task.command
    
    def list_scheduled_tasks(self) -> List[Dict]:
        """List all scheduled tasks"""
        tasks = []
        for task in self.scheduled_tasks.values():
            tasks.append({
                'id': task.id,
                'name': task.name,
                'command': task.command,
                'schedule_type': task.schedule_type,
                'schedule_value': task.schedule_value,
                'next_run': task.next_run,
                'last_run': task.last_run,
                'enabled': task.enabled
            })
        
        return sorted(tasks, key=lambda x: x['next_run'])
    
    def toggle_scheduled_task(self, task_id: str) -> bool:
        """Enable/disable a scheduled task"""
        if task_id in self.scheduled_tasks:
            task = self.scheduled_tasks[task_id]
            task.enabled = not task.enabled
            self._save_data()
            return task.enabled
        return False
    
    def delete_scheduled_task(self, task_id: str) -> bool:
        """Delete a scheduled task"""
        if task_id in self.scheduled_tasks:
            del self.scheduled_tasks[task_id]
            self._save_data()
            return True
        return False
    
    # Favorites Management
    def add_favorite(self, command: str) -> bool:
        """Add command to favorites"""
        if command not in self.favorites:
            self.favorites.append(command)
            self._save_data()
            return True
        return False
    
    def remove_favorite(self, command: str) -> bool:
        """Remove command from favorites"""
        if command in self.favorites:
            self.favorites.remove(command)
            self._save_data()
            return True
        return False
    
    def list_favorites(self) -> List[str]:
        """List favorite commands"""
        return self.favorites.copy()
    
    # Command History Management
    def add_to_history(self, command: str):
        """Add command to history"""
        if command in self.command_history:
            self.command_history.remove(command)
        
        self.command_history.insert(0, command)
        
        # Keep only last 100 commands
        if len(self.command_history) > 100:
            self.command_history = self.command_history[:100]
    
    def get_history(self, limit: int = 20) -> List[str]:
        """Get recent command history"""
        return self.command_history[:limit]
    
    def search_history(self, query: str) -> List[str]:
        """Search command history"""
        return [cmd for cmd in self.command_history if query.lower() in cmd.lower()]
    
    # Built-in Templates
    def _create_builtin_templates(self):
        """Create some built-in useful templates"""
        builtin_templates = [
            {
                'name': 'backup',
                'template': 'tar -czf {backup_name}.tar.gz {source_path}',
                'description': 'Create compressed backup of directory',
                'parameters': ['backup_name', 'source_path'],
                'category': 'system'
            },
            {
                'name': 'find_large_files',
                'template': 'find {path} -type f -size +{size} -exec ls -lh {} \\;',
                'description': 'Find large files in directory',
                'parameters': ['path', 'size'],
                'category': 'system'
            },
            {
                'name': 'git_commit',
                'template': 'git add . && git commit -m "{message}" && git push',
                'description': 'Add, commit and push changes',
                'parameters': ['message'],
                'category': 'git'
            },
            {
                'name': 'docker_run',
                'template': 'docker run -d --name {container_name} -p {port}:{port} {image}',
                'description': 'Run Docker container',
                'parameters': ['container_name', 'port', 'image'],
                'category': 'docker'
            }
        ]
        
        for template_data in builtin_templates:
            if template_data['name'] not in self.templates:
                self.create_template(**template_data)
