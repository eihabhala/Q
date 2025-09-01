#!/bin/bash

# Unified Setup Script
# This script sets up Neovim and the DoDo application

set -e  # Exit on any error

echo "Starting unified setup..."

# Check if running on Ubuntu/Debian or CentOS/RHEL
if command -v apt-get &> /dev/null; then
    PACKAGE_MANAGER="apt"
elif command -v yum &> /dev/null; then
    PACKAGE_MANAGER="yum"
elif command -v dnf &> /dev/null; then
    PACKAGE_MANAGER="dnf"
elif command -v pacman &> /dev/null; then
    PACKAGE_MANAGER="pacman"
else
    echo "Unsupported package manager. Please install Neovim manually."
    exit 1
fi

# Function to install Neovim
install_neovim() {
    echo "Checking Neovim installation..."
    
    if command -v nvim &> /dev/null; then
        echo "Neovim is already installed."
        nvim --version | head -n 1
    else
        echo "Installing Neovim..."
        case $PACKAGE_MANAGER in
            "apt")
                sudo apt update
                sudo apt install -y neovim
                ;;
            "yum")
                sudo yum install -y neovim
                ;;
            "dnf")
                sudo dnf install -y neovim
                ;;
            "pacman")
                sudo pacman -S neovim
                ;;
        esac
        
        if command -v nvim &> /dev/null; then
            echo "Neovim successfully installed."
        else
            echo "Failed to install Neovim. Please install it manually."
            exit 1
        fi
    fi
}

# Function to set up Neovim configuration
setup_neovim_config() {
    echo "Setting up Neovim configuration..."
    
    # Create nvim config directory if it doesn't exist
    mkdir -p ~/.config/nvim
    
    # Copy configuration files
    cp -r ../nvim-config/nvim/* ~/.config/nvim/
    
    echo "Neovim configuration set up successfully."
}

# Function to set up DoDo app
setup_dodo_app() {
    echo "Setting up DoDo application..."
    
    # Create virtual environment
    python3 -m venv dodo-env
    
    # Activate virtual environment
    source dodo-env/bin/activate
    
    # Install dependencies
    pip install -r ../dodo-app/requirements.txt
    
    echo "DoDo application set up successfully."
    echo "To run DoDo, activate the environment with: source dodo-env/bin/activate"
    echo "Then run: python ../dodo-app/main.py"
}

# Main execution
main() {
    echo "========================================="
    echo "  Unified Setup: Neovim + DoDo App"
    echo "========================================="
    
    # Install Neovim if needed
    install_neovim
    
    # Set up Neovim configuration
    setup_neovim_config
    
    # Set up DoDo application
    setup_dodo_app
    
    echo "========================================="
    echo "Setup completed successfully!"
    echo "========================================="
    echo ""
    echo "To use Neovim, simply run: nvim"
    echo "To use DoDo app:"
    echo "  1. cd scripts/"
    echo "  2. source dodo-env/bin/activate"
    echo "  3. python ../dodo-app/main.py"
    echo ""
    echo "Enjoy your development environment!"
}

# Run main function
main