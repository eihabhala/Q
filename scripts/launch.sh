#!/bin/bash

# Launcher script for Neovim and DoDo app

show_menu() {
    echo "========================================="
    echo "  Unified Project Launcher"
    echo "========================================="
    echo "1. Launch Neovim"
    echo "2. Launch DoDo App"
    echo "3. Run DoDo App Setup"
    echo "4. Exit"
    echo "========================================="
}

launch_neovim() {
    echo "Launching Neovim..."
    nvim
}

launch_dodo() {
    echo "Launching DoDo App..."
    cd /home/eboalking/Directories/QNVIM/unified-project/scripts
    if [ -d "dodo-env" ]; then
        source dodo-env/bin/activate
        python ../dodo-app/main.py
    else
        echo "DoDo environment not found. Please run setup first (option 3)."
    fi
}

run_dodo_setup() {
    echo "Running DoDo App Setup..."
    cd /home/eboalking/Directories/QNVIM/unified-project/scripts
    ./setup.sh
}

# Main loop
while true; do
    show_menu
    read -p "Enter your choice (1-4): " choice
    
    case $choice in
        1)
            launch_neovim
            ;;
        2)
            launch_dodo
            ;;
        3)
            run_dodo_setup
            ;;
        4)
            echo "Goodbye!"
            exit 0
            ;;
        *)
            echo "Invalid choice. Please enter a number between 1-4."
            ;;
    esac
    
    echo ""
    read -p "Press Enter to continue..."
done