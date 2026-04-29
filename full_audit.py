
import subprocess

def run(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)

def audit_full():
    cmd = 'git log retrieval --reverse --pretty=format:"%h | %at | %ai | %s"'
    res = run(cmd)
    lines = res.stdout.strip().split('\n')
    
    prev_at = -1
    prev_h = ""
    prev_d = ""
    
    for line in lines:
        parts = line.split(' | ')
        if len(parts) < 4: continue
        h, at, d, s = parts[0], int(parts[1]), parts[2], parts[3]
        
        if prev_at != -1 and at < prev_at:
            print(f"!!! INVERSION: {h} ({d}) is EARLIER than {prev_h} ({prev_d})")
        
        prev_at = at
        prev_h = h
        prev_d = d

if __name__ == "__main__":
    audit_full()
