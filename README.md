# Unified Project: Neovim Configuration with DoDo App

This project combines Neovim configuration with the DoDo application to provide a complete development environment.

## Project Structure

- `nvim-config/` - Neovim configuration files
- `dodo-app/` - DoDo application files
- `scripts/` - Utility scripts for installation and management

## Features

1. Complete Neovim setup with plugins
2. DoDo application for task management
3. Easy installation and setup scripts

## Installation

```bash
# Clone this repository
git clone <repository-url> unified-project
cd unified-project

# Run the setup script
./scripts/setup.sh
```

## Components

### Neovim Configuration
Based on the nvimdronat repository, this provides a complete Neovim configuration with:
- Plugin management
- Custom keybindings
- Language support
- IDE-like features

### DoDo Application
Advanced AI-powered terminal control system providing:
- **Multi-Model AI Support**: OpenAI GPT, Anthropic Claude, Google Gemini, local models via Ollama
- **Intelligent Command Generation**: Natural language to shell commands
- **Security Layer**: Command validation and dangerous operation prevention
- **CLI Integrations**: GitHub, Contabo, Koyeb, Trae CLI support
- **Analytics & Monitoring**: Usage tracking and performance optimization
- **Plugin System**: Extensible architecture for custom integrations
- **Session Management**: Context-aware conversations with command history

## Usage

After installation, you can:
1. Launch Neovim with `nvim`
2. Run the DoDo app with `python3 dodo-app/main.py`