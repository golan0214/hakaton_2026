from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import boto3
import pandas as pd
import uuid
import os
import time

app = FastAPI()

# CORS – לאפשר גישה מאנגולר
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # אפשר לצמצם לכתובת של האנגולר
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

S3_BUCKET = "amazon-sagemaker-130854680386-us-east-1-57yd5kmiojz73b"          # לשנות לשם ה‑bucket שלך
MODEL_NAME = "canvas-model-2026-05-10-10-59-04-983009"   # לשנות לשם המודל מ‑Canvas

s3 = boto3.client("s3")
sm = boto3.client("sagemaker")


@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    job_id = f"canvas-job-{uuid.uuid4()}"
    s3_key = f"input/{job_id}.csv"

    # העלאת הקובץ ל‑S3
    s3.upload_fileobj(file.file, S3_BUCKET, s3_key)

    # יצירת Batch Transform Job
    sm.create_transform_job(
        TransformJobName=job_id,
        ModelName=MODEL_NAME,
        TransformInput={
            "DataSource": {
                "S3DataSource": {
                    "S3Uri": f"s3://{S3_BUCKET}/{s3_key}",
                    "S3DataType": "S3Prefix"
                }
            },
            "ContentType": "text/csv"
        },
        TransformOutput={
            "S3OutputPath": f"s3://{S3_BUCKET}/output/{job_id}/"
        },
        TransformResources={
            "InstanceType": "ml.m5.large",
            "InstanceCount": 1
        }
    )

    return {"job_id": job_id}


@app.get("/download/{job_id}")
async def download(job_id: str):
    # מחכים שה‑Job יסתיים (פולינג פשוט)
    while True:
        job = sm.describe_transform_job(TransformJobName=job_id)
        status = job["TransformJobStatus"]
        if status in ["Completed", "Failed", "Stopped"]:
            break
        time.sleep(5)

    if status != "Completed":
        return {"error": f"Job not completed. Status: {status}"}

    # מפתח פלט – צריך להתאים לשם שהמודל יוצר
    output_key = f"output/{job_id}/{job_id}.csv.out"
    local_file = f"/tmp/{job_id}.csv"

    s3.download_file(S3_BUCKET, output_key, local_file)

    # מיון לפי עמודת prediction (לשנות אם שם העמודה שונה)
    df = pd.read_csv(local_file)
    df_sorted = df.sort_values(by="prediction", ascending=False)

    sorted_file = f"/tmp/{job_id}_sorted.csv"
    df_sorted.to_csv(sorted_file, index=False)

    return FileResponse(sorted_file, filename="sorted_debts.csv")
