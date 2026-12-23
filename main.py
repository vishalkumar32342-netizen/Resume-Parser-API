
from pypdf import PdfReader
from google import genai
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile,File, HTTPException
from docx import Document

import traceback
import io
import re
import os
import json

# Initialize Gemini
load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")

)


app = FastAPI(
    title="Resume Parser API",
    description="API to extract details from resumes",
    version="1.0.0",

)

@app.get("/")
def home():
    return {
        "message": "Welcome to Resume Parser API",
    }


def extract_pdf_text(file_content):

    pdf = PdfReader(io.BytesIO(file_content))

    text = ""
    for page in pdf.pages:
        text += page.extract_text() or ""

    return text

def extract_docx_text(file_content):
    doc = Document(io.BytesIO(file_content))

    text = ""
    for paragraph in doc.paragraphs:
        text += paragraph.text + "\n"
    return text

def extract_email(text):

    email = re.search(
        r'[\w.+-]+@[\w.-]+\.[\w.-]+',
        text
    )

    if email:
        return email.group()

    return None

def extract_mobile(text):
    mobile = re.search(
        r'(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)',
        text
    )

    if mobile:
        return mobile.group()
    return None

# Extracting First name and Last Name
def extract_name(text):
    lines = text.split("\n")
    for line in lines[:5]:
        line = line.strip()
        if len(line.split()) == 2:
            return line.split()[0],line.split()[1]

    return None,None

def extract_education(text):

    education_keywords = [
        "B.Tech",
        "B.E",
        "Bachelor",
        "Master",
        "M.Tech",
        "MBA",
        "BCA",
        "MCA",
        "Diploma"
    ]

    for line in text.split("\n"):
        for keyword in education_keywords:

            if keyword.lower() in line.lower():
                return keyword
                # return line.strip()

    return None


#  for extracting experience
# def extract_experience(text):
#     if re.search(r'\bfresher\b', text, re.IGNORECASE):
#         return "Fresher"
#     elif re.search(r'\b\d+\+?\s+years?\s+(of\s+)?experience\b', text, re.IGNORECASE):
#         return "Experienced"
#     else:
#         return "Not Specified"
def extract_experience(text):
    text = text.lower()

#     check explicit fresher keywords
    fresher_keywords = [
        "fresher",
        "recent graduate",
        "entry level",
        "no experience"
    ]

    for keyword in fresher_keywords:
        if keyword in text:
            return "Fresher"

#     check experience duration
    experience_pattern = r'\b\d+\+?\s+years?\s+(?:of\s+)?experience\b'

    if re.search(experience_pattern, text):
        return "Experienced"

#     check internship or employment indicators
    experience_keywords = [
        "work experience",
        "professional experience",
        "employment history"

    ]

    for keyword in experience_keywords:
        if keyword in text:
            return "Experienced"

#     default condition
    return "Fresher"

def extract_skills_ai(text):

    prompt = f"""
    You are an expert resume analyzer.
    Analyze the following resume and extract All skills.
    identify skills from every industry, including:
    
    1. Technical skills
    2. Soft Skills
    3. Tools and Software
    4. Domain-Specicfic Skillls
    5. Management Skills
    6. Communication Skills
    7. Practical Skills
    
    Important:
    - Extract only skills actually mentioned in the resume.
    - Do not invent skills.
    - Avoid duplicate skills.
    - Do not include educational qualification as skills.
    - Return the result in JSON format.
    
    Rules:
    1. Extract a maximum of 10 skills.
    2. Include only the most important and relevant skills.
    3. Avoid duplicate or similar skills.
    4. Combine related skills where appropraite.
    5. Do not include generic phrases like "problem solving" unless explicitly mentioned as a skill.
    6. Do not include broad categories like "Soft Skills".
    7. Return skills as a simple JSON list.
    Resume:
    {text}
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config={
            "response_mime_type": "application/json"
        }
    )

    return json.loads(response.text)





# Post API --Upload Resume
# @app.post("/upload-resume")
# async def upload(file: UploadFile = File(...)):
#
#     print("STEP 1: file received")
#     #Read uploaded file
#     content = await file.read()
#
#     print("STEP 2: file read successfully")
#
#
#     # Extract text file from pdf
#     text = extract_pdf_text(content)
#
#     print("STEP 3: pdf text extracted")
#
#     first_name, last_name = extract_name(text)
#
#     email = extract_email(text)
#
#     mobile = extract_mobile(text)
#
#     education = extract_education(text)
#
#     experience = extract_experience(text)
#     print("STEP 4: BAsic details extracted")
#     skills = extract_skills_ai(text)
#     print("STEP 5:Gemini skills extracted")
#
#
#
#
#
#     return {
#         "message": "Resume parsed successfully",
#         "first_name": first_name,
#         "last_name": last_name,
#         "email":email,
#         "mobile_no":mobile,
#         "last_education_details":education,
#         "experience_type": experience,
#         "skills":skills
#
#     }

@app.post("/upload-resume")
async def upload(file: UploadFile = File(...)):

    try:
        print("UPLOAD API CALLED", flush=True)

        content = await file.read()

        if file.filename.endswith(".pdf"):
            text = extract_pdf_text(content)
            print("PDF TEXT EXTRACTED", flush=True)

        elif file.filename.endswith(".docx"):
            text = extract_docx_text(content)
            print("DOCX TEXT EXTRACTED", flush=True)

        else:
            raise HTTPException(
                status_code=400,
                detail="Only PDF and DOCX files are supported",
            )

        first_name, last_name = extract_name(text)
        email = extract_email(text)
        mobile = extract_mobile(text)
        education = extract_education(text)
        experience = extract_experience(text)

        print("BASIC DETAILS EXTRACTED", flush=True)

        skills = extract_skills_ai(text)

        print("GEMINI SKILLS EXTRACTED", flush=True)

        return {
            "message": "Resume parsed successfully",
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
            "mobile_no": mobile,
            "last_education_details": education,
            "experience_type": experience,
            "skills": skills
        }

    except Exception as e:
        print("ERROR OCCURRED:", repr(e), flush=True)
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )