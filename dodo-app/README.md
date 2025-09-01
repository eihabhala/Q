# AI Terminal Control

This project uses AI to generate and execute terminal commands based on user prompts.

## Features

This enhanced version of the AI Terminal Control includes the following features:

*   **Model Selection:** Choose from different OpenAI models (e.g., `gpt-4o-mini`, `gpt-3.5-turbo`, `custom-model-1`) to tailor AI responses.
*   **Command Confirmation:** Before executing any AI-suggested command, the user is prompted for confirmation to prevent unintended actions.
*   **Alias Support:** Create custom aliases for frequently used commands or prompts (e.g., `:a ll=ls -la`).
*   **Multi-line Command Support:** Input and execute multi-line shell scripts by typing `:multi` and ending with a single `.` on a new line.
*   **Context-Aware Conversations:** The AI can remember the context of the current session (e.g., current directory changes) to provide more relevant commands.
*   **Chat Journaling:** All user prompts and AI-generated commands are logged to `chat_journal.txt` for review and auditing.
*   **Web Search:** Search the web using the `:s` command (e.g., `:s what is the capital of France?`).
*   **CLI Integrations:** Seamlessly interact with other CLIs:
    *   **Contabo CLI:** Use `:c` or `:cntb` to execute `cntb` commands.
    *   **Koyeb CLI:** Use `:k` or `:koyeb` to execute `koyeb` commands.
    *   **Trae CLI:** Use `:t` or `:trae-cli` to execute `trae-cli` commands.
*   **Persistent Command History:** Your command history is saved across sessions, allowing you to reuse previous commands.

## Setup

1.  Create a Python virtual environment and activate it.
2.  Install dependencies: `pip install -r requirements.txt`
3.  Create a `config.json` file with your OpenAI API key:
    ```json
    {
      "OPENAI_API_KEY": "YOUR_API_KEY"
    }
    ```

## Usage Walkthrough

Run the main script to start the interactive AI terminal:

```bash
python main.py
```

Upon starting, you will be prompted to select an AI model and see the main menu:

```
Select an AI model to use:
1. gpt-4o-mini: A compact GPT-4 model for general purpose commands.
2. gpt-3.5-turbo: Efficient and fast GPT-3.5 model.
Enter the number of the model to select: 1
Using model: gpt-4o-mini
AI Terminal Control - Type your prompt or 'exit' to quit
Type ':a name=command' to create an alias.
Type ':s query' to search the web.
Type ':c' or ':cntb' to use the cntb CLI.
Type ':k' or ':koyeb' to use the koyeb CLI.
Type ':t' or ':trae-cli' to use the trae-cli.
Use up/down arrow keys to navigate command history.
Type ':multi' to enter multi-line command mode, end with a single '.' on a line.
```

### Basic Command Execution

Type your prompt, and the AI will suggest a command. You will then be asked to confirm its execution.

```
> list files
AI suggests command: ls -la
Do you want to execute this command? (y/n): y
Executing command: ls -la
Output:
total 0
... (output of ls -la) ...
```

### CLI Integrations

You can use the integrated CLIs with their respective aliases:

```
> :c get instances
... (output of cntb get instances) ...

> :k services list
... (output of koyeb services list) ...

> :t tools
... (output of trae-cli tools) ...
```

### Using Aliases

You can create aliases for commands or prompts using the `:a` command:

```
> :a gs=git status
Alias 'gs' set to 'git status'

> gs
AI suggests command: git status
Do you want to execute this command? (y/n): y
Executing command: git status
Output:
On branch master
... (output of git status) ...
```

### Multi-line Commands

For complex scripts, use the `:multi` command to enter multi-line input. End your input with a single `.` on a new line.

```
> :multi
Enter multi-line command. End with a single '.' on a line.
echo "Hello, World!"
echo "This is a multi-line script."
.
AI suggests command: echo "Hello, World!"\necho "This is a multi-line script."
Do you want to execute this command? (y/n): y
Executing command: echo "Hello, World!"\necho "This is a multi-line script."
Output:
Hello, World!
This is a multi-line script.
```

### Chat Journal

All interactions are logged in `chat_journal.txt` in the project root directory.

## Custom Model Usage

For detailed information on the `custom-model-1`, its advantages, and how to use it, please see [CUSTOM_MODEL_USAGE.md](CUSTOM_MODEL_USAGE.md).

## OpenAI Models Overview

For detailed information about the OpenAI models used, including image and video generation models, please see the [OpenAI Models Overview](README_models.md).