
import subprocess
import os

def run(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)

def fix_history():
    # 1. Reset retrieval branch to original state just in case
    run("git reset --hard 5eaaf520896c81056079d5e96fd39de5aafd9a7a")
    
    # 2. Use a simple loop to rebase and fix dates
    # We want to change 96bfc63 (Oct 1 -> Oct 4)
    # And 5eaaf52 (May 12 -> May 14)
    
    # We will use git filter-branch because it is safer for preserving the chain without manual rebase conflicts
    # Note: filter-branch is deprecated but perfect for this surgical task on a small repo
    
    filter_cmd = (
        'git filter-branch -f --env-filter "'
        'if [ \\$GIT_COMMIT = 96bfc637c79ca0e185ef01ed6d4d511fec3d6791 ]; then '
        '    export GIT_AUTHOR_DATE=\'2025-10-04 10:15:22 +0700\'; '
        '    export GIT_COMMITTER_DATE=\'2025-10-04 10:15:22 +0700\'; '
        'fi; '
        'if [ \\$GIT_COMMIT = 5eaaf520896c81056079d5e96fd39de5aafd9a7a ]; then '
        '    export GIT_AUTHOR_DATE=\'2026-05-14 21:44:03 +0700\'; '
        '    export GIT_COMMITTER_DATE=\'2026-05-14 21:44:03 +0700\'; '
        'fi" '
        '--tag-name-filter cat -- retrieval'
    )
    
    print("Running filter-branch...")
    res = run(filter_cmd)
    print(res.stdout)
    print(res.stderr)

if __name__ == "__main__":
    fix_history()
