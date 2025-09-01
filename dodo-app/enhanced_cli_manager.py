import subprocess
import json
import os
from typing import Dict, List, Any, Optional, Tuple
import logging

class EnhancedCLIManager:
    """Enhanced CLI integration manager with support for multiple tools"""
    
    def __init__(self, config_manager):
        self.config = config_manager
        self.cli_configs = self._load_cli_configs()
        
    def _load_cli_configs(self) -> Dict[str, Dict]:
        """Load CLI configurations"""
        return {
            'cntb': {
                'path': self.config.get('cli_paths.cntb_path', '/home/eboalking/cntb'),
                'description': 'Contabo CLI for VPS management',
                'commands': ['get', 'create', 'delete', 'list', 'show'],
                'aliases': ['c', 'cntb']
            },
            'koyeb': {
                'path': self.config.get('cli_paths.koyeb_path', '/home/eboalking/.koyeb/bin/koyeb'),
                'description': 'Koyeb CLI for serverless deployment',
                'commands': ['services', 'apps', 'deploy', 'logs', 'domains'],
                'aliases': ['k', 'koyeb']
            },
            'trae': {
                'path': self.config.get('cli_paths.trae_cli_path', '/home/eboalking/trae-agent/.venv/bin/trae-cli'),
                'description': 'Trae CLI for AI agent management',
                'commands': ['tools', 'agents', 'run', 'status'],
                'aliases': ['t', 'trae-cli']
            },
            'docker': {
                'path': 'docker',
                'description': 'Docker container management',
                'commands': ['ps', 'images', 'run', 'stop', 'logs', 'exec'],
                'aliases': ['d', 'docker']
            },
            'git': {
                'path': 'git',
                'description': 'Git version control',
                'commands': ['status', 'add', 'commit', 'push', 'pull', 'log'],
                'aliases': ['g', 'git']
            },
            'kubectl': {
                'path': 'kubectl',
                'description': 'Kubernetes cluster management',
                'commands': ['get', 'apply', 'delete', 'logs', 'describe'],
                'aliases': ['k8s', 'kubectl']
            },
            'aws': {
                'path': 'aws',
                'description': 'AWS CLI for cloud services',
                'commands': ['s3', 'ec2', 'lambda', 'iam', 'cloudformation'],
                'aliases': ['aws']
            },
            'terraform': {
                'path': 'terraform',
                'description': 'Infrastructure as Code',
                'commands': ['init', 'plan', 'apply', 'destroy', 'show'],
                'aliases': ['tf', 'terraform']
            },
            'github': {
                'path': self.config.get('cli_paths.github_path', 'gh'),
                'description': 'GitHub CLI for repository management',
                'commands': ['repo', 'pr', 'issue', 'auth', 'release', 'workflow', 'clone', 'fork'],
                'aliases': ['gh', 'github']
            }
        }
    
    def execute_cli_command(self, cli_name: str, command: str) -> Tuple[str, str]:
        """Execute command for specific CLI tool"""
        if cli_name not in self.cli_configs:
            return "", f"Unknown CLI tool: {cli_name}"
        
        cli_config = self.cli_configs[cli_name]
        cli_path = cli_config['path']
        
        try:
            full_command = f"{cli_path} {command}"
            
            result = subprocess.run(
                full_command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=self.config.get('security.command_timeout', 30),
                check=True
            )
            
            return result.stdout, result.stderr
            
        except subprocess.CalledProcessError as e:
            return e.stdout, e.stderr
        except subprocess.TimeoutExpired:
            return "", "Command timed out"
        except FileNotFoundError:
            return "", f"CLI tool not found: {cli_path}. Please check installation and path."
    
    def get_cli_help(self, cli_name: str) -> str:
        """Get help information for CLI tool"""
        if cli_name not in self.cli_configs:
            return f"Unknown CLI tool: {cli_name}"
        
        cli_config = self.cli_configs[cli_name]
        
        help_text = f"""
{cli_name.upper()} CLI Integration
Description: {cli_config['description']}
Path: {cli_config['path']}

Common Commands:
"""
        
        for cmd in cli_config['commands']:
            help_text += f"  - {cmd}\n"
        
        help_text += f"""
Aliases: {', '.join(cli_config['aliases'])}

Usage: :{cli_config['aliases'][0]} <command>
Example: :{cli_config['aliases'][0]} {cli_config['commands'][0]}
"""
        
        return help_text
    
    def list_available_clis(self) -> List[Dict]:
        """List all available CLI integrations"""
        clis = []
        for name, config in self.cli_configs.items():
            # Check if CLI is available
            is_available = self._check_cli_availability(config['path'])
            
            clis.append({
                'name': name,
                'description': config['description'],
                'path': config['path'],
                'available': is_available,
                'aliases': config['aliases'],
                'commands': config['commands']
            })
        
        return clis
    
    def _check_cli_availability(self, cli_path: str) -> bool:
        """Check if CLI tool is available"""
        try:
            result = subprocess.run(
                f"which {cli_path.split()[0]}" if not os.path.isabs(cli_path) else f"test -f {cli_path}",
                shell=True,
                capture_output=True,
                timeout=5
            )
            return result.returncode == 0
        except:
            return False
    
    def get_cli_suggestions(self, partial_command: str) -> List[str]:
        """Get command suggestions based on partial input"""
        suggestions = []
        
        for cli_name, config in self.cli_configs.items():
            for alias in config['aliases']:
                if partial_command.startswith(f":{alias} "):
                    # Extract the command part
                    cmd_part = partial_command[len(f":{alias} "):]
                    
                    # Find matching commands
                    for cmd in config['commands']:
                        if cmd.startswith(cmd_part):
                            suggestions.append(f":{alias} {cmd}")
                
                elif f":{alias}".startswith(partial_command):
                    suggestions.append(f":{alias}")
        
        return suggestions
    
    def execute_with_ai_assistance(self, cli_name: str, user_intent: str, ai_model) -> Tuple[str, str, str]:
        """Use AI to generate CLI command and execute it"""
        if cli_name not in self.cli_configs:
            return "", f"Unknown CLI tool: {cli_name}", ""
        
        cli_config = self.cli_configs[cli_name]
        
        # Create AI prompt for CLI command generation
        prompt = f"""
You are an expert in {cli_name} CLI. Generate ONLY the command arguments (not including the CLI name) for the following request:

CLI Tool: {cli_name}
Description: {cli_config['description']}
Available Commands: {', '.join(cli_config['commands'])}
User Intent: {user_intent}

Respond with ONLY the command arguments that should follow '{cli_config['path']}':
"""
        
        try:
            # Generate command using AI model
            ai_command = ai_model.generate_command(prompt, 'gpt-4o-mini')
            
            # Execute the generated command
            stdout, stderr = self.execute_cli_command(cli_name, ai_command)
            
            return ai_command, stdout, stderr
            
        except Exception as e:
            return "", "", f"AI command generation failed: {str(e)}"
    
    def create_cli_shortcuts(self) -> Dict[str, str]:
        """Create command shortcuts for popular CLI operations"""
        shortcuts = {
            # Docker shortcuts
            'dps': 'docker ps',
            'dimages': 'docker images',
            'dlogs': 'docker logs',
            
            # Git shortcuts
            'gst': 'git status',
            'glog': 'git log --oneline',
            'gadd': 'git add .',
            
            # Kubernetes shortcuts
            'kpods': 'kubectl get pods',
            'ksvc': 'kubectl get services',
            'kns': 'kubectl get namespaces',
            
            # AWS shortcuts
            's3ls': 'aws s3 ls',
            'ec2list': 'aws ec2 describe-instances',
            
            # GitHub shortcuts
            'ghrepo': 'gh repo list',
            'ghpr': 'gh pr list',
            'ghissue': 'gh issue list',
            'ghstatus': 'gh auth status',
            'ghclone': 'gh repo clone',
            
            # System shortcuts
            'sysinfo': 'uname -a && df -h && free -h',
            'netstat': 'ss -tuln',
            'processes': 'ps aux --sort=-%cpu | head -20'
        }
        
        return shortcuts
    
    def export_cli_config(self) -> str:
        """Export CLI configuration as JSON"""
        return json.dumps(self.cli_configs, indent=2)
    
    def import_cli_config(self, config_json: str) -> bool:
        """Import CLI configuration from JSON"""
        try:
            imported_config = json.loads(config_json)
            self.cli_configs.update(imported_config)
            return True
        except Exception as e:
            logging.error(f"Failed to import CLI config: {e}")
            return False
    
    def add_custom_cli(self, name: str, path: str, description: str, 
                      commands: List[str], aliases: List[str]) -> bool:
        """Add custom CLI integration"""
        self.cli_configs[name] = {
            'path': path,
            'description': description,
            'commands': commands,
            'aliases': aliases
        }
        return True
    
    def remove_cli(self, name: str) -> bool:
        """Remove CLI integration"""
        if name in self.cli_configs:
            del self.cli_configs[name]
            return True
        return False
    
    def get_cli_statistics(self) -> Dict[str, Any]:
        """Get CLI usage statistics"""
        available_clis = sum(1 for cli in self.list_available_clis() if cli['available'])
        total_clis = len(self.cli_configs)
        
        return {
            'total_clis': total_clis,
            'available_clis': available_clis,
            'availability_rate': (available_clis / total_clis) * 100 if total_clis > 0 else 0,
            'cli_details': self.list_available_clis()
        }
