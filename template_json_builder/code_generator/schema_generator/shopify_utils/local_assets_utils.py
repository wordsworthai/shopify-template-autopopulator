import json
import os
import subprocess
import re
import logging
from typing import List
from typing import Optional

logger = logging.getLogger(__name__)


def parse_json_without_comment(json_content):
    """
    This function removes the comment at the top of the JSON content and parses the JSON.
    
    :param json_content: str, JSON content as a string with a comment at the top
    :return: dict, Parsed JSON content
    """
    # Regular expression to remove the comment at the top
    cleaned_json_content = re.sub(r'/\*[\s\S]*?\*/', '', json_content).strip()
    
    try:
        # Parse the cleaned JSON content
        parsed_json = json.loads(cleaned_json_content)
        return parsed_json
    except json.JSONDecodeError as error:
        print(f"Error parsing JSON: {error}")
        return None


def get_current_branch(repo_path):
    try:
        # Navigate to the repository path and get the current branch
        result = subprocess.run(['git', '-C', repo_path, 'rev-parse', '--abbrev-ref', 'HEAD'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        
        if result.returncode == 0:
            return result.stdout.strip()
        else:
            print("Error:", result.stderr)
            return None
    except Exception as e:
        print("Exception:", str(e))
        return None


def read_file_from_branch_latest_commit(repo_path, file_path, branch_name):
    try:
        # Navigate to the repository path and get the file content from the specified branch
        result = subprocess.run(['git', '-C', repo_path, 'show', f'{branch_name}:{file_path}'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        
        if result.returncode == 0:
            content = result.stdout
            return content
        else:
            print("Error:", result.stderr)
            return None
    except Exception as e:
        print("Exception:", str(e))
        return None


def read_file_from_branch(repo_path, file_path, branch_name):
    # Also reads any un-committed changes in the working tree.
    try:
        # Step 1: Checkout the branch
        result = subprocess.run(['git', '-C', repo_path, 'checkout', branch_name], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if result.returncode != 0:
            print("Error checking out branch:", result.stderr)
            return None

        # Step 2: Read the file content from the working directory
        full_file_path = os.path.join(repo_path, file_path)
        if not os.path.exists(full_file_path):
            print("File does not exist:", full_file_path)
            return None

        with open(full_file_path, 'r') as f:
            content = f.read()

        return content
    except Exception as e:
        print("Exception:", str(e))
        return None



def write_json_to_git_branch(repo_path, branch, file_path, data):
    try:
        # Step 1: Checkout the branch
        result = subprocess.run(['git', '-C', repo_path, 'checkout', branch], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if result.returncode != 0:
            print("Error checking out branch:", result.stderr)
            return False

        # Step 2: Write JSON data to the file
        full_file_path = os.path.join(repo_path, file_path)
        with open(full_file_path, 'w') as f:
            json.dump(data, f, indent=4)

        return True
    except Exception as e:
        print("Exception:", str(e))
        return False


def write_content_to_git_branch(repo_path, branch, file_path, content):
    """
    Writes regular string content to a file in a specific Git branch.

    Parameters:
    - repo_path (str): The path to the local Git repository.
    - branch (str): The name of the Git branch to switch to.
    - file_path (str): The relative path (within the repository) of the file to write to.
    - content (str): The content to write to the file.

    Returns:
    - bool: True if the content was successfully written, False otherwise.
    """
    try:
        # Step 1: Checkout the branch
        result = subprocess.run(
            ['git', '-C', repo_path, 'checkout', branch],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        if result.returncode != 0:
            print("Error checking out branch:", result.stderr)
            return False

        # Step 2: Write the content to the file
        full_file_path = os.path.join(repo_path, file_path)
        with open(full_file_path, 'w') as f:
            f.write(content)

        return True
    except Exception as e:
        print("Exception:", str(e))
        return False
    

def write_or_validate_file_from_branch(
    repo_path: str,
    branch_name: str,
    relative_file_path: str,
    expected_content: str,
    bypass_check: bool = False
) -> Optional[str]:
    """
    Checks out the given branch and validates or writes the file.

    - If file exists and matches content, does nothing.
    - If file exists and content differs, raises error.
    - If file doesn't exist, writes it.

    Returns:
        str if file was written, None if file was already valid.
    """
    # Step 1: Checkout the branch
    result = subprocess.run(['git', '-C', repo_path, 'checkout', branch_name], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Error checking out branch {branch_name}: {result.stderr.strip()}")

    # Step 2: Get full path
    full_path = os.path.join(repo_path, relative_file_path)

    # Step 3: Read if exists
    if not bypass_check:
        if os.path.exists(full_path):
            with open(full_path, 'r') as f:
                existing_content = f.read()
            if existing_content != expected_content:
                raise ValueError(f"Content mismatch for '{relative_file_path}' in branch '{branch_name}'")
            return None

    # Step 4: Write if not exists
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, 'w') as f:
        f.write(expected_content)
    return full_path




def read_json_file_from_branch(repo_path, file_path, branch_name):
    json_content = read_file_from_branch(repo_path, file_path, branch_name)
    return parse_json_without_comment(json_content)


def run_git_command(repo_path: str, command: List[str]) -> None:
    """Execute a git command safely."""
    try:
        # Change to repository directory
        original_dir = os.getcwd()
        os.chdir(repo_path)
        # Run the command
        subprocess.run(["git"] + command, check=True, capture_output=True, text=True)
        # Change back to original directory
        os.chdir(original_dir)
    except subprocess.CalledProcessError as e:
        logger.error(f"Git command failed: {e.stderr}")
        raise RuntimeError(f"Git operation failed: {e.stderr}")
    except Exception as e:
        logger.error(f"Error in git command: {str(e)}")
        raise RuntimeError(f"Git operation error: {str(e)}")


def sync_repository(repo_path: str, branch_name: str) -> None:
    """Sync repository with remote and checkout specified branch."""    
    # Fetch, checkout, and pull
    run_git_command(repo_path, ["fetch", "origin"])
    run_git_command(repo_path, ["checkout", branch_name])
    run_git_command(repo_path, ["pull", "origin", branch_name])
