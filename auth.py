from fastapi import Header, HTTPException, status
from dotenv import load_dotenv
import os

load_dotenv()  # It loads environment variables from .env file

API_KEY = os.getenv("API_KEY")

def verify_api_key( api_key : str = Header(...)):
    if api_key != API_KEY :
        raise HTTPException(
            status_code = status.HTTP_401_UNAUTHORIZED,
            detail = "Invalid API Key"
        )
    return True
