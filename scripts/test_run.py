import os
import sys
import argparse
from dotenv import load_dotenv

# Ensure the root directory of the project is in the system path
script_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(script_dir)
sys.path.insert(0, project_dir)

# Load environment variables
dotenv_path = os.path.join(project_dir, ".env")
if os.path.exists(dotenv_path):
    load_dotenv(dotenv_path=dotenv_path)

def main():
    parser = argparse.ArgumentParser(description="Test run the HPO Medical Retrieval Pipeline.")
    parser.add_argument(
        "--text",
        type=str,
        default="Patient is a 5-year-old child presenting with severe epilepsy, recurrent tonic-clonic seizures, sensorineural hearing loss, developmental delay, and mild fever.",
        help="Raw clinical text description of the case to analyze."
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.3,
        help="GLiNER confidence threshold for symptom extraction."
    )
    
    args = parser.parse_args()
    
    print("\n=======================================================")
    print("      STARTING HPO RETRIEVAL PIPELINE TEST RUN")
    print("=======================================================\n")
    print(f"Input Clinical Case Text:\n\"{args.text}\"\n")
    print(f"NER Extraction Threshold: {args.threshold}\n")
    print("Initializing components and preloading models (may take a moment)...")
    
    # Import pipeline elements after loading env variables and project paths
    from app.pipeline.orchestrator import orchestrator
    
    print("Executing pipeline...")
    markdown_report, structured_data = orchestrator.run(
        text=args.text,
        confidence_threshold=args.threshold
    )
    
    print("\n=======================================================")
    print("                 GENERATED CLINICAL REPORT")
    print("=======================================================\n")
    try:
        print(markdown_report)
    except UnicodeEncodeError:
        # Safe fallback for consoles with limited Unicode support (e.g., CP1252 on Windows)
        safe_encoding = sys.stdout.encoding or "utf-8"
        print(markdown_report.encode(safe_encoding, errors="replace").decode(safe_encoding))
    print("\n=======================================================")
    
    # Save a copy of the report as an artifact or result file
    output_dir = os.path.join(project_dir, "data")
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "last_diagnostic_report.md")
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(markdown_report)
        
    print(f"Successfully saved clinical report to: {output_path}")
    print(f"Pipeline executed in {structured_data['process_time_ms']:.2f} ms")
    print("=======================================================\n")

if __name__ == "__main__":
    main()
