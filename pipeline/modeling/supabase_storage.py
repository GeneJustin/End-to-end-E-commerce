import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

BUCKET = "ml-artifacts"


def get_supabase():
    url = os.getenv("SUPA_URL")
    key = os.getenv("SUPA_SECRET")

    if not url or not key:
        raise ValueError("Supabase credentials not found")

    return create_client(url, key)


def upload_artifact(local_path, remote_path):

    supabase = get_supabase()

    with open(local_path, "rb") as file:
        supabase.storage.from_(BUCKET).upload(
            path=remote_path,
            file=file,
            file_options={
                "upsert": "true",
                "content-type": "application/octet-stream"
            }
        )

    print(f"Uploaded to Supabase: {remote_path}")


def download_artifact(remote_path, local_path):

    supabase = get_supabase()

    os.makedirs(os.path.dirname(local_path), exist_ok=True)

    response = supabase.storage.from_(BUCKET).download(
        remote_path
    )

    with open(local_path, "wb") as file:
        file.write(response)

    print(f"Downloaded from Supabase: {remote_path}")
