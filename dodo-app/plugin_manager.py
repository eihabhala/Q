import os
import importlib
import json
from typing import Dict, List, Any, Optional, Callable
from abc import ABC, abstractmethod
import logging

class Plugin(ABC):
    """Base class for all DoDo plugins"""
    
    @abstractmethod
    def get_name(self) -> str:
        """Return the plugin name"""
        pass
    
    @abstractmethod
    def get_version(self) -> str:
        """Return the plugin version"""
        pass
    
    @abstractmethod
    def get_description(self) -> str:
        """Return the plugin description"""
        pass
    
    @abstractmethod
    def initialize(self, config: Dict[str, Any]) -> bool:
        """Initialize the plugin"""
        pass
    
    @abstractmethod
    def execute(self, command: str, args: List[str]) -> Dict[str, Any]:
        """Execute plugin command"""
        pass
    
    def get_commands(self) -> List[str]:
        """Return list of commands this plugin handles"""
        return []
    
    def cleanup(self):
        """Cleanup plugin resources"""
        pass

class PluginManager:
    """Advanced plugin management system"""
    
    def __init__(self, config_manager, plugins_dir: str = 'plugins'):
        self.config = config_manager
        self.plugins_dir = plugins_dir
        self.plugins: Dict[str, Plugin] = {}
        self.command_mapping: Dict[str, str] = {}
        self._ensure_plugins_dir()
        self._load_plugins()
    
    def _ensure_plugins_dir(self):
        """Ensure plugins directory exists"""
        if not os.path.exists(self.plugins_dir):
            os.makedirs(self.plugins_dir)
            
        # Create __init__.py if it doesn't exist
        init_file = os.path.join(self.plugins_dir, '__init__.py')
        if not os.path.exists(init_file):
            with open(init_file, 'w') as f:
                f.write('# DoDo Plugins Directory\n')
    
    def _load_plugins(self):
        """Load all plugins from the plugins directory"""
        if not os.path.exists(self.plugins_dir):
            return
        
        for filename in os.listdir(self.plugins_dir):
            if filename.endswith('.py') and not filename.startswith('__'):
                plugin_name = filename[:-3]
                try:
                    self._load_plugin(plugin_name)
                except Exception as e:
                    logging.error(f"Failed to load plugin {plugin_name}: {e}")
    
    def _load_plugin(self, plugin_name: str):
        """Load a specific plugin"""
        try:
            module_name = f"{self.plugins_dir}.{plugin_name}"
            module = importlib.import_module(module_name)
            
            # Look for Plugin class in the module
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if (isinstance(attr, type) and 
                    issubclass(attr, Plugin) and 
                    attr != Plugin):
                    
                    plugin_instance = attr()
                    
                    # Initialize plugin
                    plugin_config = self.config.get(f'plugins.{plugin_name}', {})
                    if plugin_instance.initialize(plugin_config):
                        self.plugins[plugin_name] = plugin_instance
                        
                        # Register commands
                        for command in plugin_instance.get_commands():
                            self.command_mapping[command] = plugin_name
                        
                        logging.info(f"Loaded plugin: {plugin_instance.get_name()} v{plugin_instance.get_version()}")
                    else:
                        logging.error(f"Failed to initialize plugin: {plugin_name}")
                    
                    break
        
        except Exception as e:
            logging.error(f"Error loading plugin {plugin_name}: {e}")
    
    def execute_plugin_command(self, command: str, args: List[str]) -> Optional[Dict[str, Any]]:
        """Execute a plugin command"""
        plugin_name = self.command_mapping.get(command)
        if not plugin_name or plugin_name not in self.plugins:
            return None
        
        try:
            return self.plugins[plugin_name].execute(command, args)
        except Exception as e:
            logging.error(f"Plugin {plugin_name} execution failed: {e}")
            return {'error': str(e)}
    
    def is_plugin_command(self, command: str) -> bool:
        """Check if a command is handled by a plugin"""
        return command in self.command_mapping
    
    def list_plugins(self) -> List[Dict[str, Any]]:
        """List all loaded plugins"""
        plugins_info = []
        for name, plugin in self.plugins.items():
            plugins_info.append({
                'name': plugin.get_name(),
                'version': plugin.get_version(),
                'description': plugin.get_description(),
                'commands': plugin.get_commands(),
                'internal_name': name
            })
        return plugins_info
    
    def get_plugin_info(self, plugin_name: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific plugin"""
        if plugin_name not in self.plugins:
            return None
        
        plugin = self.plugins[plugin_name]
        return {
            'name': plugin.get_name(),
            'version': plugin.get_version(),
            'description': plugin.get_description(),
            'commands': plugin.get_commands()
        }
    
    def reload_plugin(self, plugin_name: str) -> bool:
        """Reload a specific plugin"""
        if plugin_name in self.plugins:
            # Cleanup existing plugin
            self.plugins[plugin_name].cleanup()
            
            # Remove command mappings
            commands_to_remove = [cmd for cmd, pname in self.command_mapping.items() if pname == plugin_name]
            for cmd in commands_to_remove:
                del self.command_mapping[cmd]
            
            # Remove from plugins
            del self.plugins[plugin_name]
        
        # Reload the plugin
        try:
            self._load_plugin(plugin_name)
            return True
        except Exception as e:
            logging.error(f"Failed to reload plugin {plugin_name}: {e}")
            return False
    
    def install_plugin(self, plugin_path: str) -> bool:
        """Install a plugin from a file"""
        try:
            plugin_filename = os.path.basename(plugin_path)
            destination = os.path.join(self.plugins_dir, plugin_filename)
            
            # Copy plugin file
            with open(plugin_path, 'r') as src:
                with open(destination, 'w') as dst:
                    dst.write(src.read())
            
            # Load the new plugin
            plugin_name = plugin_filename[:-3] if plugin_filename.endswith('.py') else plugin_filename
            self._load_plugin(plugin_name)
            
            return True
            
        except Exception as e:
            logging.error(f"Failed to install plugin from {plugin_path}: {e}")
            return False
    
    def uninstall_plugin(self, plugin_name: str) -> bool:
        """Uninstall a plugin"""
        try:
            if plugin_name in self.plugins:
                # Cleanup
                self.plugins[plugin_name].cleanup()
                
                # Remove command mappings
                commands_to_remove = [cmd for cmd, pname in self.command_mapping.items() if pname == plugin_name]
                for cmd in commands_to_remove:
                    del self.command_mapping[cmd]
                
                # Remove from plugins
                del self.plugins[plugin_name]
            
            # Remove plugin file
            plugin_file = os.path.join(self.plugins_dir, f"{plugin_name}.py")
            if os.path.exists(plugin_file):
                os.remove(plugin_file)
            
            return True
            
        except Exception as e:
            logging.error(f"Failed to uninstall plugin {plugin_name}: {e}")
            return False
    
    def create_plugin_template(self, plugin_name: str) -> str:
        """Create a template for a new plugin"""
        template = f'''from plugin_manager import Plugin
from typing import Dict, List, Any

class {plugin_name.capitalize()}Plugin(Plugin):
    """Custom plugin for {plugin_name}"""
    
    def get_name(self) -> str:
        return "{plugin_name.capitalize()} Plugin"
    
    def get_version(self) -> str:
        return "1.0.0"
    
    def get_description(self) -> str:
        return "Description of {plugin_name} plugin functionality"
    
    def get_commands(self) -> List[str]:
        return [":{plugin_name}"]
    
    def initialize(self, config: Dict[str, Any]) -> bool:
        """Initialize the plugin"""
        self.config = config
        # Add initialization logic here
        return True
    
    def execute(self, command: str, args: List[str]) -> Dict[str, Any]:
        """Execute plugin command"""
        if command == ":{plugin_name}":
            # Add command execution logic here
            return {{"success": True, "message": "Plugin executed successfully"}}
        
        return {{"error": "Unknown command"}}
    
    def cleanup(self):
        """Cleanup plugin resources"""
        pass
'''
        
        plugin_file = os.path.join(self.plugins_dir, f"{plugin_name}.py")
        with open(plugin_file, 'w') as f:
            f.write(template)
        
        return plugin_file
