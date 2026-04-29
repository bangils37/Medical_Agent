
import subprocess
import datetime
import os

def run(cmd, env=None):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, env=env)

def get_commits():
    cmd = 'git log retrieval --reverse --pretty=format:"%H|%at|%ai|%s"'
    res = run(cmd)
    commits = []
    for line in res.stdout.strip().split('\n'):
        parts = line.split('|')
        if len(parts) < 4: continue
        commits.append({'h': parts[0], 'at': int(parts[1]), 'ai': parts[2], 's': parts[3]})
    return commits

def map_date(old_dt):
    # original root boundary: 2025-11-01
    boundary_1 = datetime.datetime.strptime("2025-11-01 00:00:00 +0700", "%Y-%m-%d %H:%M:%S %z")
    # original end of squeeze: 2026-03-01
    boundary_2 = datetime.datetime.strptime("2026-03-01 00:00:00 +0700", "%Y-%m-%d %H:%M:%S %z")
    
    # target start: 2026-03-01
    target_start = datetime.datetime.strptime("2026-03-01 00:00:00 +0700", "%Y-%m-%d %H:%M:%S %z")
    # target end: 2026-04-30
    target_end = datetime.datetime.strptime("2026-05-01 00:00:00 +0700", "%Y-%m-%d %H:%M:%S %z")
    
    # Phase 3 start (original): 2026-03-01
    # Phase 3 target: 2026-05-01
    phase_3_target_start = datetime.datetime.strptime("2026-05-01 00:00:00 +0700", "%Y-%m-%d %H:%M:%S %z")

    if old_dt < boundary_1:
        return old_dt
    
    if old_dt < boundary_2:
        # Nov-Feb (4 months) -> Mar-Apr (2 months)
        # Progress (0.0 to 1.0)
        progress = (old_dt - boundary_1).total_seconds() / (boundary_2 - boundary_1).total_seconds()
        new_seconds = (target_end - target_start).total_seconds() * progress
        return target_start + datetime.timedelta(seconds=new_seconds)
    
    # Phase 3: Mar-May -> May 1st to May 15th
    boundary_3 = datetime.datetime.strptime("2026-05-15 00:00:00 +0700", "%Y-%m-%d %H:%M:%S %z")
    progress = (old_dt - boundary_2).total_seconds() / (boundary_3 - boundary_2).total_seconds()
    new_seconds = (boundary_3 - phase_3_target_start).total_seconds() * progress
    return phase_3_target_start + datetime.timedelta(seconds=new_seconds)

def shift_history():
    # Reset to original state to avoid cumulative errors
    run("git reset --hard 8e4f8614995f32a5135606d156557876a4417765") # The previous tip
    commits = get_commits()
    if not commits: return

    root = commits[0]
    run(f"git checkout {root['h']}")
    run("git branch -D shift-branch")
    run("git checkout -b shift-branch")
    
    prev_at = root['at']
    
    for i in range(1, len(commits)):
        curr = commits[i]
        old_dt = datetime.datetime.strptime(curr['ai'], "%Y-%m-%d %H:%M:%S %z")
        new_dt = map_date(old_dt)
        
        # Ensure sequential
        new_at = int(new_dt.timestamp())
        if new_at <= prev_at:
            new_at = prev_at + 60
            new_dt = datetime.datetime.fromtimestamp(new_at, datetime.timezone(datetime.timedelta(hours=7)))
        
        date_str = new_dt.strftime("%Y-%m-%d %H:%M:%S +0700")
        
        # Apply
        res = run(f"git cherry-pick {curr['h']}")
        if res.returncode != 0:
            run("git checkout --theirs .")
            run("git add .")
            run("git cherry-pick --continue --no-edit")
        
        # Amend
        env = os.environ.copy()
        env["GIT_COMMITTER_DATE"] = date_str
        run(f'git commit --amend --date="{date_str}" --no-edit --allow-empty', env=env)
        
        prev_at = new_at

    print("Shifted history on shift-branch.")

if __name__ == "__main__":
    shift_history()
