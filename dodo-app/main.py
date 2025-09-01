import openai
import subprocess
from openai import OpenAI
import os
import json
from googlesearch import search
import readline
import shlex
import sys
from datetime import datetime
from cntb_commands import run_cntb_command
from koyeb_commands import run_koyeb_command
from trae_cli_commands import run_trae_cli_command

# Global state
aliases = {}
context_state = {}

def load_config():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(script_dir, 'config.json')
    with open(config_path, 'r') as f:
        return json.load(f)

def execute_command(command):
    try:
        result = subprocess.run(
            ["bash", "-c", command],
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout, result.stderr
    except subprocess.CalledProcessError as e:
        return e.stdout, e.stderr
    except FileNotFoundError:
        return "", f"Error: Command not found: {command}"

def search_web(query):
    try:
        return search(query, num_results=5)
    except Exception as e:
        return [f"An error occurred during search: {e}"]

def confirm_command(command):
    print(f"AI suggests command: {command}")
    while True:
        confirm = input("Do you want to execute this command? (y/n): ").strip().lower()
        if confirm == 'y':
            return True
        elif confirm == 'n':
            return False
        else:
            print("Please enter 'y' or 'n'.")

def apply_aliases(command):
    parts = shlex.split(command)
    if parts and parts[0] in aliases:
        aliased_command = aliases[parts[0]]
        if len(parts) > 1:
            aliased_command += ' ' + ' '.join(parts[1:])
        return aliased_command
    return command

def update_context(command):
    if command.startswith('cd '):
        path = command[3:].strip()
        context_state['current_directory'] = path

def get_context_aware_prompt(user_prompt):
    context_info = ''
    if 'current_directory' in context_state:
        context_info = f"Current directory is {context_state['current_directory']}. "
    return context_info + user_prompt

def get_ai_command_with_model(prompt, client, selected_model):
    response = client.chat.completions.create(
        model=selected_model,
        messages=[
            {"role": "system", "content": "You are a helpful assistant that ONLY responds with valid shell commands. You can create scripts, manage files, and interact with the system. When the user input is vague or incomplete, respond with helpful shell commands that prompt for more details or provide useful scaffolding commands. Examples include: \n- echo \"Please provide the specific app details or requirements.\"\n- echo \"What features do you want to include?\"\n- echo \"Starting project setup...\"\n- mkdir my_app && cd my_app\n- touch README.md\n- echo \"# Project Title\" > README.md\n- git init\n- echo \"Setup complete. Please specify next steps.\""},
            {"role": "user", "content": prompt}
        ]
    )
    return response.choices[0].message.content.strip()

def main():
    config = load_config()
    client = OpenAI(api_key=config["OPENAI_API_KEY"])
    colors = config.get("colors", {})
    journal_path = "chat_journal.txt"
    history_file = os.path.join(os.path.expanduser("~"), ".dodo_history")

    # Load command history
    try:
        readline.read_history_file(history_file)
    except FileNotFoundError:
        pass

    models = [
        {
            "name": "gpt-4o-mini",
            "description": "A compact GPT-4 model for general purpose commands.",
            "media": ["e2222/image1.jpg", "e2222/track.mp3"]
        },
        {
            "name": "gpt-3.5-turbo",
            "description": "Efficient and fast GPT-3.5 model.",
            "media": ["e2222/image2.png"]
        }
    ]

    print("Select an AI model to use:")
    for idx, model in enumerate(models, start=1):
        print(f"\033[{colors.get('model_selection', '94')}m{idx}. {model['name']}:\033[0m {model['description']}")

    selected_model = None
    while True:
        choice = input(f"\033[{colors.get('prompt', '96')}mEnter the number of the model to select: \033[0m")
        if choice.isdigit() and 1 <= int(choice) <= len(models):
            selected_model = models[int(choice) - 1]['name']
            break
        else:
            print(f"\033[{colors.get('error', '91')}mInvalid selection. Please enter a valid number.\033[0m")

    print(f"\033[{colors.get('output', '92')}mUsing model: {selected_model}\033[0m")

    print(f"\033[{colors.get('main_title', '95')}mAI Terminal Control - Type your prompt or 'exit' to quit\033[0m")
    print(f"\033[{colors.get('info', '93')}mType ':a name=command' to create an alias.\033[0m")
    print(f"\033[{colors.get('info', '93')}mType ':s query' to search the web.\033[0m")
    print(f"\033[{colors.get('info', '93')}mType ':c' or ':cntb' to use the cntb CLI.\033[0m")
    print(f"\033[{colors.get('info', '93')}mType ':k' or ':koyeb' to use the koyeb CLI.\033[0m")
    print(f"\033[{colors.get('info', '93')}mType ':t' or ':trae-cli' to use the trae-cli.\033[0m")
    print(f"\033[{colors.get('info', '93')}mType ':gh' or ':github' to use the GitHub CLI.\033[0m")
    print(f"\033[{colors.get('info', '93')}mUse up/down arrow keys to navigate command history.\033[0m")
    print(f"\033[{colors.get('info', '93')}mType ':multi' to enter multi-line command mode, end with a single '.' on a line.\033[0m")

    global command_history, history_index

    while True:
        try:
            user_input = input(f"\033[{colors.get('prompt', '96')}m> \033[0m")
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break

        if user_input.lower() == 'exit':
            break

        if user_input.startswith(':a '):
            alias_def = user_input[len(':a '):].strip()
            if '=' in alias_def:
                name, cmd = alias_def.split('=', 1)
                name = name.strip()
                cmd = cmd.strip()
                aliases[name] = cmd
                print(f"Alias '{name}' set to '{cmd}'")
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                with open(journal_path, "a") as journal_file:
                    journal_file.write(f"[{timestamp}] User: {user_input}\n\n")
            else:
                print("Invalid alias format. Use :a name=command")
            continue

        if user_input.startswith(':s '):
            query = user_input[len(':s '):].strip()
            results = search_web(query)
            print(f"\033[1;32mSearch results for '{query}':\033[0m")
            for result in results:
                print(f"- {result}")
            continue

        if user_input.startswith(':cntb ') or user_input.startswith(':c '):
            if user_input.startswith(':cntb '):
                cntb_command = user_input[len(':cntb '):].strip()
            else:
                cntb_command = user_input[len(':c '):].strip()
            stdout, stderr = run_cntb_command(cntb_command)
            print(f"\033[1;32mOutput:\033[0m")
            print(f"\033[1;32m{stdout}\033[0m")
            if stderr:
                print(f"\033[1;31mErrors:\033[0m\n{stderr}\033[0m")
            continue

        if user_input.startswith(':koyeb ') or user_input.startswith(':k '):
            if user_input.startswith(':koyeb '):
                koyeb_command = user_input[len(':koyeb '):].strip()
            else:
                koyeb_command = user_input[len(':k '):].strip()
            stdout, stderr = run_koyeb_command(koyeb_command)
            print(f"\033[1;32mOutput:\033[0m")
            print(f"\033[1;32m{stdout}\033[0m")
            if stderr:
                print(f"\033[1;31mErrors:\033[0m\n{stderr}\033[0m")
            continue

        if user_input.startswith(':trae-cli ') or user_input.startswith(':t '):
            if user_input.startswith(':trae-cli '):
                trae_cli_command = user_input[len(':trae-cli '):].strip()
            else:
                trae_cli_command = user_input[len(':t '):].strip()
            stdout, stderr = run_trae_cli_command(trae_cli_command)
            print(f"\033[1;32mOutput:\033[0m")
            print(f"\033[1;32m{stdout}\033[0m")
            if stderr:
                print(f"\033[1;31mErrors:\033[0m\n{stderr}\033[0m")
            continue

        if user_input == ':multi':
            print("Enter multi-line command. End with a single '.' on a line.")
            lines = []
            while True:
                line = input()
                if line.strip() == '.':
                    break
                lines.append(line)
            user_input = '\n'.join(lines)

        prompt_with_context = get_context_aware_prompt(user_input)
        ai_command = get_ai_command_with_model(prompt_with_context, client, selected_model)
        ai_command = apply_aliases(ai_command)

        if not confirm_command(ai_command):
            print("Command execution cancelled.")
            continue

        update_context(ai_command)

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(journal_path, "a") as journal_file:
            journal_file.write(f"[{timestamp}] User: {user_input}\n")
            journal_file.write(f"[{timestamp}] AI Command: {ai_command}\n\n")

        print(f"Executing command: {ai_command}")
        stdout, stderr = execute_command(ai_command)
        print(f"\033[{colors.get('output', '92')}mOutput:\033[0m")
        print(f"\033[{colors.get('output', '92')}m{stdout}\033[0m")
        if stderr:
            print(f"\033[{colors.get('error', '91')}mErrors:\033[0m\n{stderr}\033[0m")

    # Save command history
    readline.write_history_file(history_file)

if __name__ == "__main__":
    main()
