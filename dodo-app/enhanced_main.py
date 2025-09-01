#!/usr/bin/env python3
"""
DoDo AI Terminal Control - Enhanced Version
Advanced AI-powered terminal command generation and execution system
"""

import os
import sys
import readline
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List

# Import our enhanced components
from config_manager import ConfigManager
from security_manager import SecurityManager
from model_manager import ModelManager
from command_manager import CommandManager
from analytics_manager import AnalyticsManager, CommandExecution
from plugin_manager import PluginManager
from enhanced_cli_manager import EnhancedCLIManager

class DoDo:
    """Main DoDo AI Terminal Control application"""
    
    def __init__(self):
        """Initialize DoDo application"""
        self.version = "2.0.0"
        self.session_id = f"session_{int(datetime.now().timestamp())}"
        
        # Initialize core components
        self.config = ConfigManager()
        self.security = SecurityManager(self.config)
        self.model_manager = ModelManager(self.config)
        self.command_manager = CommandManager(self.config)
        self.analytics = AnalyticsManager(self.config)
        self.plugin_manager = PluginManager(self.config)
        self.cli_manager = EnhancedCLIManager(self.config)
        
        # Application state
        self.current_model = None
        self.context = {
            'current_directory': os.getcwd(),
            'recent_commands': [],
            'session_start': datetime.now()
        }
        
        self._setup_logging()
        self._setup_history()
        self._validate_setup()
        
    def _setup_logging(self):
        """Setup application logging"""
        log_level = self.config.get('logging.log_level', 'INFO')
        log_file = self.config.get('logging.log_file', 'dodo_app.log')
        
        logging.basicConfig(
            level=getattr(logging, log_level),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler(sys.stdout)
            ]
        )
        
        self.logger = logging.getLogger('DoDo')
        self.logger.info(f"DoDo v{self.version} starting up...")
    
    def _setup_history(self):
        """Setup command history"""
        history_file = os.path.join(os.path.expanduser("~"), ".dodo_history")
        try:
            readline.read_history_file(history_file)
        except FileNotFoundError:
            pass
        
        # Set history length
        readline.set_history_length(1000)
    
    def _validate_setup(self):
        """Validate application setup"""
        # Validate configuration
        issues = self.config.validate_config()
        if issues:
            self.logger.warning(f"Configuration issues: {issues}")
        
        # Check CLI availability
        cli_stats = self.cli_manager.get_cli_statistics()
        self.logger.info(f"CLI tools available: {cli_stats['available_clis']}/{cli_stats['total_clis']}")
        
        # Load plugins
        plugins = self.plugin_manager.list_plugins()
        self.logger.info(f"Loaded plugins: {len(plugins)}")
    
    def display_banner(self):
        """Display application banner"""
        colors = self.config.get('colors', {})
        banner = f"""
\033[{colors.get('main_title', '95')}m
╔══════════════════════════════════════════════════════════════════════════════╗
║                      DoDo AI Terminal Control v{self.version}                      ║
║                    Advanced AI-Powered Command Generation                    ║
╚══════════════════════════════════════════════════════════════════════════════╝
\033[0m

\033[{colors.get('info', '93')}mAvailable Commands:\033[0m
  • Type your command in natural language
  • \033[{colors.get('info', '93')}m:help\033[0m - Show help and commands
  • \033[{colors.get('info', '93')}m:models\033[0m - List available AI models
  • \033[{colors.get('info', '93')}m:templates\033[0m - Manage command templates
  • \033[{colors.get('info', '93')}m:macros\033[0m - Manage command macros
  • \033[{colors.get('info', '93')}m:schedule\033[0m - Schedule commands
  • \033[{colors.get('info', '93')}m:favorites\033[0m - Manage favorite commands
  • \033[{colors.get('info', '93')}m:plugins\033[0m - Manage plugins
  • \033[{colors.get('info', '93')}m:security\033[0m - Security status
  • \033[{colors.get('info', '93')}m:analytics\033[0m - Usage analytics
  • \033[{colors.get('info', '93')}m:clis\033[0m - Available CLI integrations
  • \033[{colors.get('info', '93')}m:mu\033[0m - Multi-line input mode
  • \033[{colors.get('info', '93')}m:q\033[0m - Qoder CLI integration
  • \033[{colors.get('info', '93')}m:plombier\033[0m - Show French plumber ASCII art
  • \033[{colors.get('info', '93')}mexit\033[0m - Exit application

\033[{colors.get('info', '93')}mCLI Shortcuts:\033[0m :c (contabo), :k (koyeb), :t (trae), :d (docker), :g (git), :q (qoder)
"""
        print(banner)
    
    def select_model(self) -> str:
        """Model selection interface"""
        models = self.model_manager.get_available_models()
        colors = self.config.get('colors', {})
        
        print(f"\033[{colors.get('model_selection', '94')}mSelect an AI model:\033[0m")
        
        model_list = []
        index = 1
        
        for provider, provider_models in models.items():
            print(f"\n\033[{colors.get('info', '93')}m{provider.upper()} Models:\033[0m")
            for model in provider_models:
                print(f"{index}. \033[{colors.get('model_selection', '94')}m{model['name']}\033[0m: {model['description']}")
                model_list.append((provider, model))
                index += 1
        
        while True:
            try:
                choice = input(f"\033[{colors.get('prompt', '96')}mEnter model number (1-{len(model_list)}): \033[0m")
                choice_idx = int(choice) - 1
                
                if 0 <= choice_idx < len(model_list):
                    provider, model = model_list[choice_idx]
                    selected_model = model['id']
                    print(f"\033[{colors.get('output', '92')}mUsing: {model['name']}\033[0m")
                    return selected_model
                else:
                    print(f"\033[{colors.get('error', '91')}mInvalid selection. Please try again.\033[0m")
            
            except (ValueError, KeyboardInterrupt):
                print(f"\033[{colors.get('error', '91')}mInvalid input. Please enter a number.\033[0m")
    
    def handle_special_commands(self, user_input: str) -> bool:
        """Handle special system commands"""
        colors = self.config.get('colors', {})
        
        if user_input == ':help':
            self.show_help()
            return True
        
        elif user_input == ':models':
            self.show_models()
            return True
        
        elif user_input == ':templates':
            self.manage_templates()
            return True
        
        elif user_input == ':macros':
            self.manage_macros()
            return True
        
        elif user_input == ':schedule':
            self.manage_scheduled_tasks()
            return True
        
        elif user_input == ':favorites':
            self.manage_favorites()
            return True
        
        elif user_input == ':plugins':
            self.manage_plugins()
            return True
        
        elif user_input == ':security':
            self.show_security_status()
            return True
        
        elif user_input == ':analytics':
            self.show_analytics()
            return True
        
        elif user_input == ':clis':
            self.show_cli_status()
            return True
        
        # Change :multi to :mu
        elif user_input == ':mu':
            user_input = self._handle_multiline_input()
            if user_input:
                self.execute_command(user_input)
            return True
        
        # Add :q command for qoder-cli
        elif user_input.startswith(':q '):
            qoder_command = user_input[3:].strip()
            self._execute_qoder_cli(qoder_command)
            return True
        
        # Add :plombier command to show ASCII art
        elif user_input == ':plombier':
            self._show_plombier_ascii()
            return True
        
        elif user_input.startswith(':template '):
            template_name, params = self.parse_template_command(user_input)
            if template_name:
                self.execute_template(template_name, params)
            return True
        
        elif user_input.startswith(':macro '):
            macro_name, params = self.parse_macro_command(user_input)
            if macro_name:
                self.execute_macro(macro_name, params)
            return True
        
        # CLI integrations
        elif any(user_input.startswith(f':{alias} ') for cli_config in self.cli_manager.cli_configs.values() for alias in cli_config['aliases']):
            self.handle_cli_command(user_input)
            return True
        
        return False
    
    def show_help(self):
        """Show comprehensive help"""
        colors = self.config.get('colors', {})
        help_text = f"""
\033[{colors.get('main_title', '95')}mDoDo AI Terminal Control - Help\033[0m

\033[{colors.get('info', '93')}mBasic Usage:\033[0m
  • Type commands in natural language (e.g., "list all files")
  • Commands are generated by AI and require confirmation before execution
  • Use up/down arrows to navigate command history

\033[{colors.get('info', '93')}mSpecial Commands:\033[0m
  :help              - Show this help
  :models            - List and switch AI models
  :templates         - Manage command templates
  :macros            - Manage command macros
  :schedule          - Manage scheduled tasks
  :favorites         - Manage favorite commands
  :plugins           - Manage plugins
  :security          - Show security status
  :analytics         - Show usage analytics
  :clis              - Show CLI integrations
  :mu                - Enter multi-line mode
  :q <command>       - Execute qoder-cli command
  :plombier          - Show ASCII art for French plumber

\033[{colors.get('info', '93')}mTemplate Usage:\033[0m
  :template <name> param1=value1 param2=value2

\033[{colors.get('info', '93')}mMacro Usage:\033[0m
  :macro <name> param1=value1 param2=value2

\033[{colors.get('info', '93')}mCLI Shortcuts:\033[0m
  :c <command>       - Contabo CLI
  :k <command>       - Koyeb CLI
  :t <command>       - Trae CLI
  :d <command>       - Docker CLI
  :g <command>       - Git CLI
  :q <command>       - Qoder CLI

\033[{colors.get('info', '93')}mSecurity Features:\033[0m
  • All commands are validated for safety
  • Dangerous patterns are blocked by default
  • Rate limiting prevents abuse
  • All activity is logged for security audit

\033[{colors.get('info', '93')}mConfiguration:\033[0m
  • Edit config.json for API keys and settings
  • Use .env file for environment variables
  • Security settings in config.json
"""
        print(help_text)
    
    def show_models(self):
        """Show available models and allow switching"""
        models = self.model_manager.get_available_models()
        stats = self.model_manager.get_model_stats()
        colors = self.config.get('colors', {})
        
        print(f"\033[{colors.get('main_title', '95')}mAvailable AI Models:\033[0m\n")
        
        for provider, provider_models in models.items():
            print(f"\033[{colors.get('info', '93')}m{provider.upper()}:\033[0m")
            for model in provider_models:
                # Get usage stats if available
                usage_info = ""
                if model['id'] in stats:
                    model_stats = stats[model['id']]
                    usage_info = f" (Used: {model_stats['total_requests']} times, Avg: {model_stats['avg_response_time']:.2f}s)"
                
                print(f"  • {model['name']}: {model['description']}{usage_info}")
                print(f"    Context: {model['context_length']} tokens, Cost: ${model['cost_per_1k_tokens']}/1k tokens")
            print()
        
        # Allow model switching
        switch = input(f"\033[{colors.get('prompt', '96')}mSwitch model? (y/n): \033[0m").lower()
        if switch == 'y':
            self.current_model = self.select_model()
    
    def show_security_status(self):
        """Show security status and statistics"""
        colors = self.config.get('colors', {})
        stats = self.security.get_security_stats()
        rate_limit = self.security._get_rate_limit_status()
        
        print(f"\033[{colors.get('main_title', '95')}mSecurity Status:\033[0m\n")
        print(f"Secure Mode: {'✓ Enabled' if self.security.is_secure_mode() else '✗ Disabled'}")
        print(f"Commands Executed: {stats['total_commands']}")
        print(f"Commands Blocked: {stats['blocked_commands']}")
        print(f"Success Rate: {stats['success_rate']:.2%}")
        print(f"Session Duration: {stats['session_duration']}")
        print(f"\nRate Limit Status:")
        print(f"  Commands in last hour: {rate_limit['commands_in_last_hour']}/{rate_limit['rate_limit']}")
        print(f"  Usage: {rate_limit['percentage_used']:.1f}%")
        print(f"  Remaining: {rate_limit['remaining']}")
    
    def show_analytics(self):
        """Show usage analytics"""
        colors = self.config.get('colors', {})
        stats = self.analytics.get_usage_statistics(7)  # Last 7 days
        health = self.analytics.get_system_health()
        
        print(f"\033[{colors.get('main_title', '95')}mUsage Analytics (Last 7 Days):\033[0m\n")
        print(f"Total Commands: {stats['total_commands']}")
        print(f"Success Rate: {stats['success_rate']:.1f}%")
        print(f"Average Execution Time: {stats['avg_execution_time']}s")
        print(f"Average Risk Score: {stats['avg_risk_score']:.2f}")
        
        if stats['model_usage']:
            print(f"\nModel Usage:")
            for model, count in list(stats['model_usage'].items())[:5]:
                print(f"  • {model}: {count} commands")
        
        if stats['popular_commands']:
            print(f"\nPopular Commands:")
            for cmd, count in list(stats['popular_commands'].items())[:5]:
                print(f"  • {cmd}: {count} uses")
        
        if health:
            print(f"\nSystem Health:")
            print(f"  CPU: {health['cpu_percent']:.1f}%")
            print(f"  Memory: {health['memory_percent']:.1f}%")
            print(f"  Health Score: {health['health_score']}/100")
    
    def show_cli_status(self):
        """Show CLI integration status"""
        colors = self.config.get('colors', {})
        clis = self.cli_manager.list_available_clis()
        
        print(f"\033[{colors.get('main_title', '95')}mCLI Integrations:\033[0m\n")
        
        for cli in clis:
            status = "✓ Available" if cli['available'] else "✗ Not Found"
            status_color = colors.get('success', '32') if cli['available'] else colors.get('error', '91')
            
            print(f"\033[{colors.get('info', '93')}m{cli['name'].upper()}\033[0m")
            print(f"  Description: {cli['description']}")
            print(f"  Status: \033[{status_color}m{status}\033[0m")
            print(f"  Aliases: {', '.join(cli['aliases'])}")
            print(f"  Commands: {', '.join(cli['commands'][:5])}")
            print()
    
    def execute_command(self, user_input: str):
        """Execute AI-generated command with full workflow"""
        colors = self.config.get('colors', {})
        start_time = datetime.now()
        
        try:
            # Generate command using AI
            self.logger.info(f"Generating command for: {user_input}")
            
            context_prompt = self._build_context_prompt(user_input)
            ai_command, metadata = self.model_manager.generate_command(
                context_prompt, self.current_model, self.context
            )
            
            # Validate command security
            is_safe, security_message = self.security.validate_command(ai_command, user_input)
            
            if not is_safe:
                print(f"\033[{colors.get('error', '91')}m🛡️  Command blocked by security: {security_message}\033[0m")
                self._record_execution(user_input, ai_command, False, 0, f"Security: {security_message}")
                return
            
            # Calculate risk score
            risk_score = self.security.get_command_risk_score(ai_command)
            
            # Display command and risk information
            self._display_command_info(ai_command, risk_score, metadata)
            
            # Confirm execution (following command safety protocol)
            if not self._confirm_execution(ai_command, risk_score):
                print(f"\033[{colors.get('warning', '33')}mCommand execution cancelled.\033[0m")
                self._record_execution(user_input, ai_command, False, 0, "Cancelled by user")
                return
            
            # Execute command
            print(f"\033[{colors.get('info', '93')}mExecuting: {ai_command}\033[0m")
            stdout, stderr = self._execute_system_command(ai_command)
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            # Display output
            if stdout:
                print(f"\033[{colors.get('output', '92')}mOutput:\033[0m")
                print(stdout)
            
            if stderr:
                print(f"\033[{colors.get('error', '91')}mErrors:\033[0m")
                print(stderr)
            
            # Update context and history
            self._update_context(ai_command)
            self.command_manager.add_to_history(ai_command)
            
            # Record successful execution
            self._record_execution(user_input, ai_command, True, execution_time)
            
        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            error_msg = f"Execution failed: {str(e)}"
            print(f"\033[{colors.get('error', '91')}m❌ {error_msg}\033[0m")
            self.logger.error(error_msg)
            self._record_execution(user_input, "", False, execution_time, error_msg)
    
    def _build_context_prompt(self, user_input: str) -> str:
        """Build context-aware prompt"""
        context_info = f"Current directory: {self.context['current_directory']}\n"
        
        if self.context['recent_commands']:
            context_info += f"Recent commands: {', '.join(self.context['recent_commands'][-3:])}\n"
        
        return f"{context_info}User request: {user_input}"
    
    def _display_command_info(self, command: str, risk_score: float, metadata: Dict):
        """Display command information with risk assessment"""
        colors = self.config.get('colors', {})
        
        # Determine risk level and color
        if risk_score < 0.3:
            risk_level = "LOW"
            risk_color = colors.get('success', '32')
        elif risk_score < 0.7:
            risk_level = "MEDIUM"
            risk_color = colors.get('warning', '33')
        else:
            risk_level = "HIGH"
            risk_color = colors.get('danger', '31')
        
        print(f"\n\033[{colors.get('info', '93')}mAI Generated Command:\033[0m {command}")
        print(f"\033[{colors.get('info', '93')}mModel:\033[0m {metadata.get('model', 'unknown')}")
        print(f"\033[{colors.get('info', '93')}mRisk Level:\033[0m \033[{risk_color}m{risk_level} ({risk_score:.2f})\033[0m")
        print(f"\033[{colors.get('info', '93')}mGeneration Time:\033[0m {metadata.get('duration', 0):.2f}s")
    
    def _confirm_execution(self, command: str, risk_score: float) -> bool:
        """Confirm command execution following safety protocol"""
        colors = self.config.get('colors', {})
        
        while True:
            if risk_score > 0.7:
                prompt = f"\033[{colors.get('danger', '31')}m⚠️  HIGH RISK command. Are you sure? (yes/no): \033[0m"
                confirm = input(prompt).strip().lower()
                return confirm == 'yes'
            else:
                confirm = input(f"\033[{colors.get('prompt', '96')}mExecute command? (y/n): \033[0m").strip().lower()
                if confirm in ['y', 'yes']:
                    return True
                elif confirm in ['n', 'no']:
                    return False
                else:
                    print("Please enter 'y' or 'n'.")
    
    def _execute_system_command(self, command: str) -> tuple:
        """Execute system command with timeout and security"""
        import subprocess
        
        try:
            result = subprocess.run(
                ["bash", "-c", command],
                capture_output=True,
                text=True,
                timeout=self.config.get('security.command_timeout', 30),
                check=False  # Don't raise exception on non-zero exit
            )
            return result.stdout, result.stderr
            
        except subprocess.TimeoutExpired:
            return "", "Command timed out"
        except Exception as e:
            return "", f"Execution error: {str(e)}"
    
    def _update_context(self, command: str):
        """Update application context"""
        # Track directory changes
        if command.startswith('cd '):
            new_dir = command[3:].strip()
            if os.path.exists(new_dir):
                self.context['current_directory'] = os.path.abspath(new_dir)
        
        # Add to recent commands
        if command not in self.context['recent_commands']:
            self.context['recent_commands'].append(command)
            if len(self.context['recent_commands']) > 10:
                self.context['recent_commands'] = self.context['recent_commands'][-10:]
    
    def _record_execution(self, user_input: str, command: str, success: bool, 
                         execution_time: float, error_msg: str = None):
        """Record command execution for analytics"""
        execution = CommandExecution(
            timestamp=datetime.now().isoformat(),
            user_input=user_input,
            generated_command=command,
            execution_success=success,
            execution_time=execution_time,
            model_used=self.current_model or "unknown",
            risk_score=self.security.get_command_risk_score(command) if command else 0.0,
            output_length=len(command),
            error_message=error_msg
        )
        
        self.analytics.record_command_execution(execution)
    
    def handle_cli_command(self, user_input: str):
        """Handle CLI integration commands"""
        colors = self.config.get('colors', {})
        
        # Parse CLI command
        for cli_name, cli_config in self.cli_manager.cli_configs.items():
            for alias in cli_config['aliases']:
                if user_input.startswith(f':{alias} '):
                    command = user_input[len(f':{alias} '):]
                    
                    print(f"\033[{colors.get('info', '93')}mExecuting {cli_name}: {command}\033[0m")
                    stdout, stderr = self.cli_manager.execute_cli_command(cli_name, command)
                    
                    if stdout:
                        print(f"\033[{colors.get('output', '92')}mOutput:\033[0m")
                        print(stdout)
                    
                    if stderr:
                        print(f"\033[{colors.get('error', '91')}mErrors:\033[0m")
                        print(stderr)
                    
                    return
    
    def run(self):
        """Main application loop"""
        try:
            # Display banner and select model
            self.display_banner()
            self.current_model = self.select_model()
            
            colors = self.config.get('colors', {})
            print(f"\033[{colors.get('main_title', '95')}m\n🚀 DoDo AI Terminal Control is ready!\033[0m")
            print(f"\033[{colors.get('info', '93')}mType your commands in natural language or use ':help' for assistance.\033[0m\n")
            
            # Main interaction loop
            while True:
                try:
                    user_input = input(f"\033[{colors.get('prompt', '96')}m> \033[0m").strip()
                    
                    if not user_input:
                        continue
                    
                    if user_input.lower() == 'exit':
                        break
                    
                    # Handle special commands
                    if self.handle_special_commands(user_input):
                        continue
                    
                    # Handle multi-line input
                    if user_input == ':multi':
                        user_input = self._handle_multiline_input()
                        if not user_input:
                            continue
                    
                    # Execute regular command
                    self.execute_command(user_input)
                    
                except KeyboardInterrupt:
                    print(f"\n\033[{colors.get('warning', '33')}mUse 'exit' to quit.\033[0m")
                    continue
                except EOFError:
                    break
        
        finally:
            self._cleanup()
    
    def _handle_multiline_input(self) -> str:
        """Handle multi-line input mode"""
        colors = self.config.get('colors', {})
        print(f"\033[{colors.get('info', '93')}mEnter multi-line input. End with a single '.' on a line:\033[0m")
        
        lines = []
        while True:
            try:
                line = input()
                if line.strip() == '.':
                    break
                lines.append(line)
            except (KeyboardInterrupt, EOFError):
                return ""
        
        return '\n'.join(lines)
    
    def _cleanup(self):
        """Cleanup application resources"""
        colors = self.config.get('colors', {})
        
        # Save command history
        history_file = os.path.join(os.path.expanduser("~"), ".dodo_history")
        try:
            readline.write_history_file(history_file)
        except:
            pass
        
        # Generate final analytics report
        if self.config.get('logging.analytics_enabled', True):
            try:
                report = self.analytics.generate_analytics_report()
                with open('session_report.txt', 'w') as f:
                    f.write(report)
                print(f"\033[{colors.get('info', '93')}m📊 Session report saved to session_report.txt\033[0m")
            except Exception as e:
                self.logger.error(f"Failed to generate session report: {e}")
        
        print(f"\033[{colors.get('main_title', '95')}m\n👋 Thank you for using DoDo AI Terminal Control!\033[0m")
        print(f"\033[{colors.get('info', '93')}mSession duration: {datetime.now() - self.context['session_start']}\033[0m")

    def _show_plombier_ascii(self):
        """Display ASCII art for 'plombier' (French for plumber)"""
        colors = self.config.get('colors', {})
        ascii_art = f"""\033[{colors.get('main_title', '95')}m
  _____ _                                
 |  __ | |                               
 | |__) | | ___   _ _ __ ___   ___  ___ 
 |  ___/| |/ / | | | '_ ` _ \ / _ \/ __|
 | |    |   <| |_| | | | | | |  __/\__ \\
 |_|    |_| \\\\__,_|_| |_| |_|\\___||___/
                                         
\033[0m
\033[{colors.get('info', '93')}mPlombier (French for Plumber)\033[0m

\033[{colors.get('output', '92')}m
    .--.      .--.
   /    \    /    \\
  |      |  |      |
  \    /    \    /
   '--'      '--'
   /.-.\    /.-.\\
  ( (o) )  ( (o) )
   '-`-'    '-`-'
   
   \\___/
   |___|
\033[0m
"""
        print(ascii_art)
    
    def _execute_qoder_cli(self, command: str):
        r"""Execute qoder-cli command."""
        colors = self.config.get('colors', {})
        try:
            import shlex
            import subprocess
            
            # Split the command into arguments
            args = shlex.split(command)
            
            # Execute qoder-cli with the provided arguments
            result = subprocess.run(
                ['qoder-cli'] + args,
                capture_output=True,
                text=True,
                timeout=self.config.get('security.command_timeout', 30)
            )
            
            if result.stdout:
                print(f"\033[{colors.get('output', '92')}mOutput:\033[0m")
                print(f"\033[{colors.get('output', '92')}m{result.stdout}\033[0m")
            
            if result.stderr:
                print(f"\033[{colors.get('error', '91')}mErrors:\033[0m")
                print(f"\033[{colors.get('error', '91')}m{result.stderr}\033[0m")
                
        except subprocess.TimeoutExpired:
            print(f"\033[{colors.get('error', '91')}mError: Command timed out\033[0m")
        except FileNotFoundError:
            print(f"\033[{colors.get('error', '91')}mError: qoder-cli not found. Please install qoder-cli.\033[0m")
        except Exception as e:
            print(f"\033[{colors.get('error', '91')}mError executing qoder-cli command: {str(e)}\033[0m")

def main():
    """Main entry point"""
    try:
        app = DoDo()
        app.run()
    except KeyboardInterrupt:
        print("\n\nGoodbye!")
    except Exception as e:
        print(f"Fatal error: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
