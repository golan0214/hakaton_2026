import os
import argparse
import joblib
import json
import pandas as pd

INPUT_DIR = "/opt/ml/processing/input"
MODEL_DIR = "/opt/ml/processing/model"
OUTPUT_DIR = "/opt/ml/processing/output"

def load_model():
    model_path = os.path.join(MODEL_DIR, "model.pkl")
    print(f"Loading model from: {model_path}")
    return joblib.load(model_path)

def read_input_files():
    files = []
    for root, _, filenames in os.walk(INPUT_DIR):
        for f in filenames:
            if f.endswith(".csv") or f.endswith(".json"):
                files.append(os.path.join(root, f))
    return files

def run_inference(model, input_file):
    print(f"Processing file: {input_file}")

    if input_file.endswith(".csv"):
        df = pd.read_csv(input_file)
    elif input_file.endswith(".json"):
        df = pd.read_json(input_file, lines=True)
    else:
        raise ValueError(f"Unsupported file type: {input_file}")

    preds = model.predict(df)
    df["prediction"] = preds
    return df

def save_output(df, input_file):
    base = os.path.basename(input_file)
    out_name = base.replace(".csv", "_pred.csv").replace(".json", "_pred.csv")
    out_path = os.path.join(OUTPUT_DIR, out_name)

    df.to_csv(out_path, index=False)
    print(f"Saved predictions to: {out_path}")

def main():
    model = load_model()
    input_files = read_input_files()

    if not input_files:
        raise RuntimeError("No input files found in /opt/ml/processing/input")

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    for f in input_files:
        df = run_inference(model, f)
        save_output(df, f)

    print("Batch inference completed successfully.")

if __name__ == "__main__":
    main()
