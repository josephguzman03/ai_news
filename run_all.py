"""
Run the full pipeline.
"""

import subprocess
import sys


def run(script):
    print(f"\n{'='*60}")
    print(f"Running {script}...")
    print('='*60)
    
    result = subprocess.run([sys.executable, script])
    return result.returncode == 0


def main():
    scripts = [
        "phases/collect.py",
        "phases/cluster.py",
        "phases/rank.py",
        "phases/summarize.py",
        # "phases/export.py" 
    ]
    
    print("\n" + "="*60)
    print("FULL PIPELINE")
    print("="*60)
    
    for script in scripts:
        if not run(script):
            print(f"\n Pipeline stopped at {script}")
            sys.exit(1)
    
    print("\n" + "="*60)
    print(" PIPELINE COMPLETE!")
    print("="*60)
    print("\nOutput files:")
    print("  - data/*_collected.json")
    print("  - data/*_clustered.json")
    print("  - data/*_ranked.json")
    print("  - data/*_summaries.json")
    print("\nRun: python view.py")
    print("\n")


if __name__ == "__main__":
    main()