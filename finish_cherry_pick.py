
import subprocess
import os
import time

def run(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)

def finish():
    while True:
        res = run("git cherry-pick --continue")
        print(res.stdout, res.stderr)
        if "nothing to commit" in res.stdout or "empty" in res.stderr:
            run("git cherry-pick --skip")
        if "Cherry-pick currently in progress" not in run("git status").stdout:
            break
        time.sleep(0.5)

if __name__ == "__main__":
    finish()
