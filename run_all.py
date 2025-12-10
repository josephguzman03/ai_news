"""
Run the full pipeline from project root.
Keeps data folder in project root, not in phases/
"""
import subprocess
import sys
import os

def run_script(script_path):
    """Run a script from PROJECT ROOT so data/ is created there."""
    print(f"\n{'='*60}")
    print(f"Running {script_path}...")
    print('='*60)
    
    # Get project root (current directory)
    project_root = os.getcwd()
    
    # Set PYTHONPATH to include project root AND phases folder
    env = os.environ.copy()
    phases_folder = os.path.join(project_root, 'phases')
    
    env['PYTHONPATH'] = project_root + ':' + phases_folder + ':' + env.get('PYTHONPATH', '')
    
    # RUN FROM PROJECT ROOT (not from phases/)
    # This means data/ gets created in project root
    result = subprocess.run(
        [sys.executable, script_path],
        env=env
        # NOTE: No cwd= parameter, so runs from project root
    )
    
    return result.returncode == 0

def main():
    scripts = [
        # "phases/collect.py",
        "phases/cluster.py",
        "phases/rank.py",
        "phases/summarize.py",
        "phases/export.py" 
    ]
    
    print("\n" + "="*60)
    print("FULL PIPELINE")
    print("="*60)
    
    for script in scripts:
        if not run_script(script):
            print(f"\n❌ Pipeline stopped at {script}")
            sys.exit(1)
    
    print("\n" + "="*60)
    print("✅ PIPELINE COMPLETE!")
    print("="*60)
    print("\nOutput files:")
    print("  - data/*_collected.json")
    print("  - data/*_clustered.json")
    print("  - data/*_ranked.json")
    print("  - data/*_summaries.json")
    print("\n")

if __name__ == "__main__":
    main()