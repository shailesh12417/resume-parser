"""
Pydantic models for the Resume Parser application.
Defines the data schemas for resume extraction and API responses.
"""

from typing import Optional
from pydantic import BaseModel, Field


class ContactInfo(BaseModel):
    """Contact information extracted from resume."""
    name: Optional[str] = Field(None, description="Full name of the candidate")
    email: Optional[str] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, description="Phone number")
    location: Optional[str] = Field(None, description="Location or address")
    linkedin: Optional[str] = Field(None, description="LinkedIn profile URL")
    github: Optional[str] = Field(None, description="GitHub profile URL")


class WorkExperience(BaseModel):
    """A single work experience entry."""
    company: Optional[str] = Field(None, description="Company or organization name")
    role: Optional[str] = Field(None, description="Job title or role")
    duration: Optional[str] = Field(None, description="Duration of employment (e.g. 'Jan 2020 - Dec 2022')")
    responsibilities: list[str] = Field(default_factory=list, description="List of responsibilities or achievements")


class Education(BaseModel):
    """A single education entry."""
    degree: Optional[str] = Field(None, description="Degree or certification obtained")
    institution: Optional[str] = Field(None, description="Educational institution name")
    year: Optional[str] = Field(None, description="Year of graduation or attendance period")


class ResumeData(BaseModel):
    """Complete structured resume data extracted by the LLM."""
    contact: Optional[ContactInfo] = Field(default_factory=ContactInfo, description="Contact information")
    summary: Optional[str] = Field(None, description="Professional summary or objective")
    work_experience: list[WorkExperience] = Field(default_factory=list, description="List of work experiences")
    education: list[Education] = Field(default_factory=list, description="List of education entries")
    skills: list[str] = Field(default_factory=list, description="List of skills")
    certifications: list[str] = Field(default_factory=list, description="List of certifications")


class UploadResponse(BaseModel):
    """Response returned after successful resume upload and parsing."""
    document_id: str = Field(..., description="Unique identifier for the parsed document")
    data: ResumeData = Field(..., description="Extracted resume data")


class ErrorResponse(BaseModel):
    """Error response payload."""
    detail: str = Field(..., description="Human-readable error message")


class UserAuth(BaseModel):
    """User credentials schema for signup and login."""
    username: str = Field(..., min_length=3, max_length=50, description="Unique username")
    password: str = Field(..., min_length=6, description="User password")


class TokenResponse(BaseModel):
    """Token response schema after successful login."""
    access_token: str = Field(..., description="JWT access token")
    token_type: str = Field("bearer", description="Token type")


class ResumeSummary(BaseModel):
    """Summary of a parsed resume for list view."""
    document_id: str = Field(..., description="Unique resume identifier")
    filename: str = Field(..., description="Name of the uploaded file")
    created_at: str = Field(..., description="Parsing timestamp")


class HistoryResponse(BaseModel):
    """Response containing list of parsed resumes."""
    resumes: list[ResumeSummary] = Field(default_factory=list, description="List of user's parsed resumes")
