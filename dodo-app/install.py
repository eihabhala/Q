#!/usr/bin/env python3
"""
DoDo AI Terminal Control v2.0 - Installation Script
Comprehensive setup and installation for the enhanced DoDo system
"""

import os
import sys
import subprocess
import json
import shutil
from pathlib import Path
import platform

class DodoInstaller:
    def __init__(self):
        self.system = platform.system().lower()
        self.python_version = sys.version_info
        self.install_dir = Path.cwd()
        self.errors = []
        self.warnings = []
        
    def print_banner(self):
        """Print installation banner"""
        print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                      DoDo AI Terminal Control v2.0                          ║
║                           Installation Script                                ║
║                                                                              ║
║  🤖 Advanced AI-powered terminal command generation and execution system     ║
╚══════════════════════════════════════════════════════════════════════════════╝

🚀 Starting installation process...
""")

    def check_requirements(self):
        """Check system requirements"""
        print("🔍 Checking system requirements...")
        
        # Check Python version
        if self.python_version < (3, 8):
            self.errors.append(f"Python 3.8+ required, found {self.python_version.major}.{self.python_version.minor}")
        else:
            print(f"✅ Python {self.python_version.major}.{self.python_version.minor}.{self.python_version.micro}")
        
        # Check pip
        try:
            subprocess.run([sys.executable, "-m", "pip", "--version"], 
                         capture_output=True, check=True)
            print("✅ pip is available")
        except subprocess.CalledProcessError:
            self.errors.append("pip is not available")
        
        # Check git (optional)
        try:
            subprocess.run(["git", "--version"], capture_output=True, check=True)
            print("✅ git is available")
        except (subprocess.CalledProcessError, FileNotFoundError):
            self.warnings.append("git not found - version control features may not work")
        
        return len(self.errors) == 0

    def install_dependencies(self):
        """Install Python dependencies"""
        print("\n📦 Installing Python dependencies...")
        
        try:
            # Upgrade pip first
            subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"], 
                         check=True)
            print("✅ pip upgraded")
            
            # Install requirements
            requirements_file = self.install_dir / "requirements.txt"
            if requirements_file.exists():
                subprocess.run([sys.executable, "-m", "pip", "install", "-r", str(requirements_file)], 
                             check=True)
                print("✅ Dependencies installed from requirements.txt")
            else:
                # Install core dependencies manually
                core_deps = [
                    "openai>=1.0.0",
                    "googlesearch-python>=1.2.3",
                    "python-dotenv>=1.0.0",
                    "psutil>=5.9.0",
                    "schedule>=1.2.0",
                    "click>=8.1.0",
                    "rich>=13.0.0",
                    "requests>=2.28.0"
                ]
                
                for dep in core_deps:
                    subprocess.run([sys.executable, "-m", "pip", "install", dep], 
                                 check=True)
                    print(f"✅ Installed {dep}")
            
            return True
            
        except subprocess.CalledProcessError as e:
            self.errors.append(f"Failed to install dependencies: {e}")
            return False

    def setup_configuration(self):
        """Set up configuration files"""
        print("\n⚙️  Setting up configuration...")
        
        # Create config.json if it doesn't exist
        config_file = self.install_dir / "config.json"
        if not config_file.exists():
            default_config = {
                "OPENAI_API_KEY": "",
                "ANTHROPIC_API_KEY": "",
                "GOOGLE_API_KEY": "",
                "LOCAL_MODEL_ENDPOINT": "http://localhost:11434",
                "LOCAL_MODEL_NAME": "llama2",
                "colors": {
                    "main_title": "95",
                    "info": "93",
                    "prompt": "96",
                    "output": "92",
                    "error": "91",
                    "model_selection": "94",
                    "success": "32",
                    "warning": "33",
                    "danger": "31"
                },
                "security": {
                    "max_command_length": 1000,
                    "dangerous_commands_enabled": False,
                    "command_timeout": 30,
                    "max_retries": 3,
                    "dangerous_patterns": ["rm -rf", "sudo rm", "mkfs", "dd if=", "> /dev/", "chmod 777", "chown -R"]
                },
                "logging": {
                    "log_level": "INFO",
                    "log_file": "dodo_app.log",
                    "chat_journal_path": "chat_journal.txt",
                    "analytics_enabled": True
                },
                "cli_paths": {
                    "cntb_path": "/home/eboalking/cntb",
                    "koyeb_path": "/home/eboalking/.koyeb/bin/koyeb",
                    "trae_cli_path": "/home/eboalking/trae-agent/.venv/bin/trae-cli"
                },
                "performance": {
                    "cache_enabled": True,
                    "cache_expiry": 3600,
                    "rate_limit": 100,
                    "concurrent_requests": 5
                },
                "ui": {
                    "theme": "dark",
                    "animation_enabled": True,
                    "sound_enabled": False
                }
            }
            
            with open(config_file, 'w') as f:
                json.dump(default_config, f, indent=2)
            
            print("✅ Created default config.json")
            print("⚠️  Please edit config.json to add your API keys")
        else:
            print("✅ config.json already exists")
        
        # Create .env file if it doesn't exist
        env_file = self.install_dir / ".env"
        if not env_file.exists():
            env_content = """# DoDo AI Terminal Control Configuration

# OpenAI Configuration
OPENAI_API_KEY=

# Anthropic Claude Configuration (Optional)
ANTHROPIC_API_KEY=

# Google Gemini Configuration (Optional)  
GOOGLE_API_KEY=

# Local Model Configuration
LOCAL_MODEL_ENDPOINT=http://localhost:11434
LOCAL_MODEL_NAME=llama2

# Security Configuration
MAX_COMMAND_LENGTH=1000
DANGEROUS_COMMANDS_ENABLED=false
COMMAND_TIMEOUT=30

# Performance Settings
CACHE_ENABLED=true
RATE_LIMIT=100
"""
            
            with open(env_file, 'w') as f:
                f.write(env_content)
            
            print("✅ Created .env template")
            print("⚠️  Please edit .env file to configure your settings")
        else:
            print("✅ .env file already exists")

    def create_directories(self):
        """Create necessary directories"""
        print("\n📁 Creating directories...")
        
        directories = [
            "cache",
            "plugins", 
            "logs",
            "backups",
            "tests"
        ]
        
        for directory in directories:
            dir_path = self.install_dir / directory
            dir_path.mkdir(exist_ok=True)
            print(f"✅ Created {directory}/ directory")
        
        # Create plugins __init__.py
        plugins_init = self.install_dir / "plugins" / "__init__.py"
        if not plugins_init.exists():
            plugins_init.write_text("# DoDo Plugins Directory\n")

    def setup_cli_integrations(self):
        """Set up CLI integrations"""
        print("\n�� Checking CLI integrations...")
        
        cli_tools = {
            "docker": "Docker container management",
            "git": "Version control",
            "kubectl": "Kubernetes management", 
            "aws": "AWS CLI",
            "terraform": "Infrastructure as Code"
        }
        
        available_clis = []
        missing_clis = []
        
        for cli, description in cli_tools.items():
            try:
                subprocess.run([cli, "--version"], capture_output=True, check=True)
                available_clis.append(f"{cli} - {description}")
                print(f"✅ {cli} is available")
            except (subprocess.CalledProcessError, FileNotFoundError):
                missing_clis.append(f"{cli} - {description}")
                print(f"⚠️  {cli} not found")
        
        if missing_clis:
            print("\n📝 Optional CLI tools not found (install if needed):")
            for cli in missing_clis:
                print(f"   • {cli}")

    def create_shortcuts(self):
        """Create shortcuts and convenience scripts"""
        print("\n🔗 Creating shortcuts...")
        
        # Create run script
        run_script = self.install_dir / "run_dodo.py"
        run_content = f"""#!/usr/bin/env python3
import sys
import os

# Add current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import and run DoDo
from enhanced_main import main

if __name__ == "__main__":
    sys.exit(main())
"""
        
        run_script.write_text(run_content)
        
        # Make executable on Unix-like systems
        if self.system in ['linux', 'darwin']:
            os.chmod(run_script, 0o755)
        
        print("✅ Created run_dodo.py")
        
        # Create test script
        test_script = self.install_dir / "run_tests_simple.py"
        test_content = f"""#!/usr/bin/env python3
import sys
import os

# Add current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import and run tests
from run_tests import main

if __name__ == "__main__":
    sys.exit(main())
"""
        
        test_script.write_text(test_content)
        
        if self.system in ['linux', 'darwin']:
            os.chmod(test_script, 0o755)
        
        print("✅ Created run_tests_simple.py")

    def validate_installation(self):
        """Validate the installation"""
        print("\n🔍 Validating installation...")
        
        # Check core files exist
        core_files = [
            "enhanced_main.py",
            "config_manager.py", 
            "security_manager.py",
            "model_manager.py",
            "config.json"
        ]
        
        for file in core_files:
            file_path = self.install_dir / file
            if file_path.exists():
                print(f"✅ {file}")
            else:
                self.errors.append(f"Missing core file: {file}")
        
        # Try importing core modules
        try:
            sys.path.insert(0, str(self.install_dir))
            
            from config_manager import ConfigManager
            from security_manager import SecurityManager
            print("✅ Core modules import successfully")
            
            # Test configuration loading
            config = ConfigManager()
            print("✅ Configuration system working")
            
        except Exception as e:
            self.errors.append(f"Module import failed: {e}")
        
        return len(self.errors) == 0

    def print_completion_message(self):
        """Print installation completion message"""
        if self.errors:
            print("\n❌ Installation completed with ERRORS:")
            for error in self.errors:
                print(f"   • {error}")
        else:
            print("\n🎉 Installation completed successfully!")
        
        if self.warnings:
            print("\n⚠️  Warnings:")
            for warning in self.warnings:
                print(f"   • {warning}")
        
        print(f"""
📋 Next Steps:

1. 🔑 Configure API Keys:
   Edit config.json or .env file to add your OpenAI API key:
   
   Option A - config.json:
   {{
     "OPENAI_API_KEY": "your_api_key_here"
   }}
   
   Option B - .env file:
   OPENAI_API_KEY=your_api_key_here

2. 🚀 Run DoDo:
   python enhanced_main.py
   
   Or use the shortcut:
   python run_dodo.py

3. 🧪 Run Tests:
   python run_tests.py
   
   Or use the shortcut:
   python run_tests_simple.py

4. 📖 Read Documentation:
   View ENHANCED_README.md for comprehensive usage guide

5. 🔧 Optional Setup:
   • Install Docker for container management
   • Install kubectl for Kubernetes support  
   • Install AWS CLI for cloud integration
   • Configure additional CLI tools as needed

🎯 Quick Start Commands:
   :help           - Show help
   :models         - List AI models
   :templates      - Manage templates
   :security       - Security status
   :analytics      - Usage analytics

🛡️  Security Note:
   DoDo runs with safety protocols enabled by default.
   All commands require confirmation before execution.

�� Support:
   • Documentation: ENHANCED_README.md
   • Tests: Run 'python run_tests.py'
   • Issues: Check logs in dodo_app.log

Happy commanding! 🤖✨
""")

    def run_installation(self):
        """Run the complete installation process"""
        try:
            self.print_banner()
            
            if not self.check_requirements():
                print("❌ System requirements not met. Please resolve the following errors:")
                for error in self.errors:
                    print(f"   • {error}")
                return False
            
            if not self.install_dependencies():
                return False
            
            self.setup_configuration()
            self.create_directories()
            self.setup_cli_integrations()
            self.create_shortcuts()
            
            if not self.validate_installation():
                print("❌ Installation validation failed:")
                for error in self.errors:
                    print(f"   • {error}")
                return False
            
            self.print_completion_message()
            return len(self.errors) == 0
            
        except KeyboardInterrupt:
            print("\n\n⚠️  Installation cancelled by user")
            return False
        except Exception as e:
            print(f"\n❌ Installation failed with error: {e}")
            return False

def main():
    """Main installation entry point"""
    installer = DodoInstaller()
    success = installer.run_installation()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())
