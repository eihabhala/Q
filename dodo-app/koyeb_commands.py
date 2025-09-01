import subprocess

def run_koyeb_command(command):
    """
    Runs a koyeb command and returns the output.
    """
    try:
        result = subprocess.run(
            f"/home/eboalking/.koyeb/bin/koyeb {command}",
            shell=True,
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout, result.stderr
    except subprocess.CalledProcessError as e:
        return e.stdout, e.stderr
    except FileNotFoundError:
        return "", "Error: koyeb command not found. Make sure it is in your PATH."
