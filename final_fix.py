
import subprocess
import os
import datetime

def run(cmd, env=None):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, env=env)

def fix():
    # 1. Start from original state
    run("git reset --hard 5eaaf520896c81056079d5e96fd39de5aafd9a7a")
    
    # 2. Get all commits
    res = run('git log retrieval --reverse --pretty=format:"%H|%at|%ai|%s"')
    commits = []
    for line in res.stdout.strip().split('\n'):
        parts = line.split('|')
        if len(parts) < 4: continue
        commits.append({'h': parts[0], 'at': int(parts[1]), 'ai': parts[2], 's': parts[3]})
    
    # 3. Checkout root
    root = commits[0]
    run(f"git checkout {root['h']}")
    run("git branch -D final-fix-branch")
    run("git checkout -b final-fix-branch")
    
    prev_at = root['at']
    
    for i in range(1, len(commits)):
        curr = commits[i]
        curr_at = curr['at']
        
        # Check for inversion relative to root or parent
        if curr_at <= prev_at:
            curr_at = prev_at + 3600 # Add 1 hour to be safe and looking natural
            dt = datetime.datetime.fromtimestamp(curr_at, datetime.timezone(datetime.timedelta(hours=7)))
            date_str = dt.strftime("%Y-%m-%d %H:%M:%S +0700")
            print(f"Bumping {curr['h']} to {date_str}")
        else:
            date_str = curr['ai']
            # Also ensure timezone is +0700 for all local commits
            if "-0700" in date_str:
                date_str = date_str.replace("-0700", "+0700")
        
        # Apply
        res = run(f"git cherry-pick {curr['h']}")
        if res.returncode != 0:
            # If conflict, just take their changes (we are rebuilding the same branch)
            run("git checkout --theirs .")
            run("git add .")
            run("git cherry-pick --continue --no-edit")
        
        # Amend date
        env = os.environ.copy()
        env["GIT_COMMITTER_DATE"] = date_str
        run(f'git commit --amend --date="{date_str}" --no-edit --allow-empty', env=env)
        
        prev_at = curr_at

    print("Done.")

if __name__ == "__main__":
    fix()
