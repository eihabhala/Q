import subprocess

def run_trae_cli_command(command):
    """
    Runs a trae-cli command and returns the output.
    """
    try:
        result = subprocess.run(
            f"/home/eboalking/trae-agent/.venv/bin/trae-cli {command}",
            shell=True,
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout, result.stderr
    except subprocess.CalledProcessError as e:
        return e.stdout, e.stderr
    except FileNotFoundError:
        return "", "Error: trae-cli command not found. Make sure it is in your PATH."
