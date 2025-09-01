import subprocess

def run_cntb_command(command):
    """
    Runs a cntb command and returns the output.
    """
    try:
        result = subprocess.run(
            f"/home/eboalking/cntb {command}",
            shell=True,
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout, result.stderr
    except subprocess.CalledProcessError as e:
        return e.stdout, e.stderr
    except FileNotFoundError:
        return "", "Error: cntb command not found. Make sure it is in your PATH."
