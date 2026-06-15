"""
LLM integration service using LangChain with Groq API.
Extracts structured resume data from plain text using ChatGroq.
"""

import os
import json
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

from app.models import ResumeData
from app.utils.logger import logger

# Load environment variables dynamically inside the function to support hot-reloads
load_dotenv(override=True)



class LLMParseError(Exception):
    """Raised when the LLM fails to return valid structured data."""
    pass


# System prompt that instructs the LLM on exactly what to extract and how to format it
SYSTEM_PROMPT = """You are an expert resume parser. Your task is to extract structured information from resume text.

Read the resume text carefully and extract the following fields into a JSON object:

{
  "contact": {
    "name": "Full name of the candidate or null",
    "email": "Email address or null",
    "phone": "Phone number or null",
    "location": "Location/address or null",
    "linkedin": "LinkedIn profile URL or null",
    "github": "GitHub profile URL or null"
  },
  "summary": "Professional summary or objective statement, or null if not present",
  "work_experience": [
    {
      "company": "Company name or null",
      "role": "Job title or null",
      "duration": "Employment period (e.g. 'Jan 2020 - Dec 2022') or null",
      "responsibilities": ["List of key responsibilities or achievements"]
    }
  ],
  "education": [
    {
      "degree": "Degree name or null",
      "institution": "Institution name or null",
      "year": "Graduation year or attendance period or null"
    }
  ],
  "skills": ["List of technical and soft skills"],
  "certifications": ["List of certifications"]
}

RULES:
1. Output ONLY valid JSON. No markdown fences, no preamble, no commentary.
2. If a field is not found in the resume, use null for strings and empty arrays [] for lists.
3. Extract ALL work experiences and education entries found.
4. For responsibilities, break them into individual bullet points as separate list items.
5. Be thorough — do not miss any information present in the resume."""


def _get_llm() -> ChatGroq:
    """Initialize and return the ChatGroq LLM instance."""
    groq_api_key = os.getenv("GROQ_API_KEY")
    groq_model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    
    if not groq_api_key:
        raise LLMParseError(
            "GROQ_API_KEY is not set. Please add it to your .env file."
        )

    return ChatGroq(
        api_key=groq_api_key,
        model=groq_model,
        temperature=0,
        max_tokens=4096,
    )


def extract_fields(text: str) -> ResumeData:
    """
    Extract structured resume fields from plain text using the Groq LLM.

    Args:
        text: Plain text content extracted from a resume file.

    Returns:
        A validated ResumeData object containing all extracted fields.

    Raises:
        LLMParseError: If the LLM call fails or returns invalid data.
    """
    try:
        groq_model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
        
        logger.info(f"Sending {len(text)} characters to Groq LLM (model: {groq_model})")

        llm = _get_llm()

        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=f"Extract all relevant fields from the following resume text:\n\n{text[:12000]}"), # Truncate to 12k chars to avoid token limits
        ]

        response = llm.invoke(messages)

        if not response or not response.content:
            raise LLMParseError("LLM returned an empty response.")

        raw_content = response.content.strip()
        
        # Clean markdown code fences if present
        clean_content = raw_content
        if clean_content.startswith("```json"):
            clean_content = clean_content[7:]
        elif clean_content.startswith("```"):
            clean_content = clean_content[3:]
        if clean_content.endswith("```"):
            clean_content = clean_content[:-3]
        clean_content = clean_content.strip()

        try:
            parsed_json = json.loads(clean_content)
        except json.JSONDecodeError as jde:
            logger.error(f"Failed to parse JSON from LLM response: {jde}")
            logger.error(f"Raw response was: {raw_content}")
            raise LLMParseError(f"LLM returned invalid JSON: {jde}")

        try:
            resume_data = ResumeData.model_validate(parsed_json)
        except Exception as ve:
            logger.error(f"Validation failed for parsed JSON: {ve}")
            raise LLMParseError(f"LLM output structure does not match ResumeData: {ve}")

        logger.info("Successfully parsed and validated resume data from LLM response")
        return resume_data

    except Exception as e:
        if not isinstance(e, LLMParseError):
            logger.error(f"LLM extraction failed: {e}")
            raise LLMParseError(f"Failed to extract resume data: {e}")
        raise
