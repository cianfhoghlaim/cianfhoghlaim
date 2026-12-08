import os
import re
import shutil

def replace_in_file(filepath):
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
    except UnicodeDecodeError:
        return # Skip binary files

    new_content = content.replace('cianfhoghlaim', 'cianfhoghlaim')
    
    lines = new_content.split('\n')
    out_lines = []
    for line in lines:
        if 'github.com' in line and 'biep' in line.lower():
            out_lines.append(line)
            continue
        
        # Replace case-insensitively
        line = line.replace('biep', 'biep')
        line = line.replace('BIEP', 'BIEP')
        line = line.replace('Biep', 'Biep')
        out_lines.append(line)
        
    new_content = '\n'.join(out_lines)

    if new_content != content:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(new_content)
        print(f"Updated content of {filepath}")

def rename_path(path):
    dirname, basename = os.path.split(path)
    new_basename = basename.replace('cianfhoghlaim', 'cianfhoghlaim')
    
    if 'biep' in new_basename.lower() and 'biep-hackathon-public' not in new_basename.lower():
        new_basename = new_basename.replace('biep', 'biep')
        new_basename = new_basename.replace('BIEP', 'BIEP')
        new_basename = new_basename.replace('Biep', 'Biep')
        
    if new_basename != basename:
        new_path = os.path.join(dirname, new_basename)
        os.rename(path, new_path)
        print(f"Renamed {path} to {new_path}")
        return new_path
    return path

def main():
    root_dir = '/Users/cianmacandeisigh/dev/cianfhoghlaim'
    exclude_dirs = {'.git', '.venv', '.mypy_cache', '.ruff_cache', 'node_modules', '__pycache__', '.claude', '.turbo'}

    # Collect all files and directories first to avoid issues with renaming while walking
    files_to_process = []
    dirs_to_rename = []

    for dirpath, dirnames, filenames in os.walk(root_dir, topdown=True):
        dirnames[:] = [d for d in dirnames if d not in exclude_dirs]
        for filename in filenames:
            if filename.startswith('.DS_Store'):
                continue
            filepath = os.path.join(dirpath, filename)
            files_to_process.append(filepath)
            
        for dirname in dirnames:
            dirs_to_rename.append(os.path.join(dirpath, dirname))

    # Process files
    for filepath in files_to_process:
        if os.path.exists(filepath):
            replace_in_file(filepath)
            rename_path(filepath)

    # Process directories bottom-up to avoid invalidating paths
    dirs_to_rename.sort(key=lambda x: path_depth(x), reverse=True)
    for dirpath in dirs_to_rename:
        if os.path.exists(dirpath):
            rename_path(dirpath)

def path_depth(path):
    return len(path.split(os.sep))

if __name__ == '__main__':
    main()
