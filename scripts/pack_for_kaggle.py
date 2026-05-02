import os
import zipfile

def pack():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(script_dir)
    zip_path = os.path.join(project_dir, "retrieval_kaggle.zip")
    
    print(f"[PACK] Starting packaging process. Target: {zip_path}")
    
    # Files/folders to explicitly include
    includes = [
        "requirements.txt",
        ".env",
    ]
    
    # Subdirectories to recursively include
    include_dirs = [
        "app",
        "scripts",
    ]
    
    # Specific files from data/ directory (we only need the zipped database!)
    specific_data_files = [
        "data/hpo_annotations.zip"
    ]
    
    # Track zipped files count
    zipped_count = 0
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        # 1. Package single files
        for filename in includes:
            file_path = os.path.join(project_dir, filename)
            if os.path.exists(file_path):
                zipf.write(file_path, filename)
                print(f"  Added file: {filename}")
                zipped_count += 1
            else:
                print(f"  [WARN] {filename} not found, skipping.")
        
        # 2. Package include directories
        for directory in include_dirs:
            dir_path = os.path.join(project_dir, directory)
            if os.path.exists(dir_path):
                for root, dirs, files in os.walk(dir_path):
                    # Skip __pycache__ folders
                    if "__pycache__" in dirs:
                        dirs.remove("__pycache__")
                    for file in files:
                        # Skip compiled files or generated/backup zips (except database zip)
                        if file.endswith(('.pyc', '.pyo', '.zip')) and file != "hpo_annotations.zip":
                            continue
                        full_path = os.path.join(root, file)
                        rel_path = os.path.relpath(full_path, project_dir)
                        # Avoid adding the output zip to itself
                        if rel_path == "retrieval_kaggle.zip":
                            continue
                        zipf.write(full_path, rel_path)
                        zipped_count += 1
                print(f"  Added directory recursive: {directory}/")
            else:
                print(f"  [WARN] Directory {directory} not found, skipping.")
        
        # 3. Package specific data files
        for filename in specific_data_files:
            file_path = os.path.join(project_dir, filename)
            if os.path.exists(file_path):
                zipf.write(file_path, filename)
                print(f"  Added data file: {filename}")
                zipped_count += 1
            else:
                print(f"  [WARN] Data file {filename} not found. The pipeline will not run without database!")
                
    print(f"\n[SUCCESS] Packaging completed successfully! Added {zipped_count} files.")
    print(f"Packaged ZIP is located at: {zip_path}")
    print("Now you can upload 'retrieval_kaggle.zip' to Kaggle as a private Dataset.")

if __name__ == "__main__":
    pack()
