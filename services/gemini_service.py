import google.generativeai as genai
import json
import logging
from typing import Dict, List, Optional, Any
import os

logger = logging.getLogger(__name__)

class GeminiService:
    """Service for interacting with Google Gemini AI for resume analysis."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv('GEMINI_API_KEY')
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY environment variable not set")

        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel('gemini-1.5-flash')

    def parse_resume_with_ai(self, resume_text: str) -> Dict:
        """
        Use Gemini AI to parse and structure resume data.

        Args:
            resume_text: Raw resume text

        Returns:
            Structured resume data
        """
        prompt = f"""
        Analyze this resume text and extract structured information. Return a JSON object with the following structure:

        {{
            "personal_info": {{
                "name": "string",
                "email": "string",
                "phone": "string",
                "location": "string",
                "linkedin": "string",
                "summary": "string"
            }},
            "skills": ["skill1", "skill2", ...],
            "experience": [
                {{
                    "title": "string",
                    "company": "string",
                    "duration": "string",
                    "description": "string",
                    "achievements": ["achievement1", "achievement2", ...]
                }}
            ],
            "education": [
                {{
                    "degree": "string",
                    "institution": "string",
                    "year": "string",
                    "gpa": "string"
                }}
            ],
            "certifications": ["cert1", "cert2", ...],
            "projects": [
                {{
                    "name": "string",
                    "description": "string",
                    "technologies": ["tech1", "tech2", ...]
                }}
            ],
            "languages": ["lang1", "lang2", ...]
        }}

        Resume text:
        {resume_text}

        Return only valid JSON, no additional text or formatting.
        """

        try:
            response = self.model.generate_content(prompt)
            result_text = response.text.strip()

            # Clean up the response (remove markdown code blocks if present)
            if result_text.startswith('```json'):
                result_text = result_text[7:]
            if result_text.endswith('```'):
                result_text = result_text[:-3]

            result_text = result_text.strip()

            # Parse JSON
            parsed_data = json.loads(result_text)
            return parsed_data

        except Exception as e:
            logger.error(f"Error parsing resume with Gemini: {e}")
            # Return basic structure if AI parsing fails
            return {
                "personal_info": {},
                "skills": [],
                "experience": [],
                "education": [],
                "certifications": [],
                "projects": [],
                "languages": []
            }

    def calculate_ats_score(self, resume_data: Dict, job_description: Optional[str] = None) -> Dict:
        """
        Calculate ATS compatibility score for a resume.

        Args:
            resume_data: Parsed resume data
            job_description: Optional job description for targeted scoring

        Returns:
            ATS score and analysis
        """
        resume_text = json.dumps(resume_data, indent=2)

        if job_description:
            prompt = f"""
            Analyze this resume for ATS compatibility against the following job description.
            Return a JSON object with ATS score and detailed analysis:

            {{
                "ats_score": 85,
                "keyword_match_score": 78,
                "format_score": 90,
                "content_score": 82,
                "overall_score": 85,
                "matched_keywords": ["keyword1", "keyword2", ...],
                "missing_keywords": ["keyword1", "keyword2", ...],
                "suggestions": ["suggestion1", "suggestion2", ...],
                "strengths": ["strength1", "strength2", ...],
                "weaknesses": ["weakness1", "weakness2", ...]
            }}

            Job Description:
            {job_description}

            Resume Data:
            {resume_text}

            Return only valid JSON.
            """
        else:
            prompt = f"""
            Analyze this resume for general ATS compatibility.
            Return a JSON object with ATS score and analysis:

            {{
                "ats_score": 85,
                "keyword_match_score": 78,
                "format_score": 90,
                "content_score": 82,
                "overall_score": 85,
                "matched_keywords": ["keyword1", "keyword2", ...],
                "missing_keywords": ["keyword1", "keyword2", ...],
                "suggestions": ["suggestion1", "suggestion2", ...],
                "strengths": ["strength1", "strength2", ...],
                "weaknesses": ["weakness1", "weakness2", ...]
            }}

            Resume Data:
            {resume_text}

            Return only valid JSON.
            """

        try:
            response = self.model.generate_content(prompt)
            result_text = response.text.strip()

            # Clean up response
            if result_text.startswith('```json'):
                result_text = result_text[7:]
            if result_text.endswith('```'):
                result_text = result_text[:-3]

            result_text = result_text.strip()

            ats_analysis = json.loads(result_text)
            return ats_analysis

        except Exception as e:
            logger.error(f"Error calculating ATS score: {e}")
            return {
                "ats_score": 50,
                "keyword_match_score": 50,
                "format_score": 50,
                "content_score": 50,
                "overall_score": 50,
                "matched_keywords": [],
                "missing_keywords": [],
                "suggestions": ["Unable to analyze - please try again"],
                "strengths": [],
                "weaknesses": []
            }

    def match_resume_to_job(self, resume_data: Dict, job_data: Dict) -> Dict:
        """
        Match resume to job posting and provide detailed analysis.

        Args:
            resume_data: Parsed resume data
            job_data: Job posting data

        Returns:
            Match analysis with score and recommendations
        """
        resume_text = json.dumps(resume_data, indent=2)
        job_text = json.dumps(job_data, indent=2)

        prompt = f"""
        Compare this resume to the job posting and provide a detailed match analysis.
        Return a JSON object with the following structure:

        {{
            "match_score": 85,
            "skill_match_score": 80,
            "experience_match_score": 90,
            "education_match_score": 85,
            "overall_score": 85,
            "matched_skills": {{"skill1": "matched", "skill2": "matched", ...}},
            "missing_skills": ["skill1", "skill2", ...],
            "matched_keywords": ["keyword1", "keyword2", ...],
            "missing_keywords": ["keyword1", "keyword2", ...],
            "analysis": "Detailed explanation of the match",
            "strengths": ["strength1", "strength2", ...],
            "weaknesses": ["weakness1", "weakness2", ...],
            "improvements": ["improvement1", "improvement2", ...],
            "recommendations": ["rec1", "rec2", ...]
        }}

        Resume Data:
        {resume_text}

        Job Data:
        {job_text}

        Return only valid JSON.
        """

        try:
            response = self.model.generate_content(prompt)
            result_text = response.text.strip()

            # Clean up response
            if result_text.startswith('```json'):
                result_text = result_text[7:]
            if result_text.endswith('```'):
                result_text = result_text[:-3]

            result_text = result_text.strip()

            match_analysis = json.loads(result_text)
            return match_analysis

        except Exception as e:
            logger.error(f"Error matching resume to job: {e}")
            return {
                "match_score": 50,
                "skill_match_score": 50,
                "experience_match_score": 50,
                "education_match_score": 50,
                "overall_score": 50,
                "matched_skills": {},
                "missing_skills": [],
                "matched_keywords": [],
                "missing_keywords": [],
                "analysis": "Unable to analyze match - please try again",
                "strengths": [],
                "weaknesses": [],
                "improvements": [],
                "recommendations": []
            }

    def generate_resume_summary(self, resume_data: Dict) -> str:
        """
        Generate a professional summary for the resume.

        Args:
            resume_data: Parsed resume data

        Returns:
            Professional summary text
        """
        resume_text = json.dumps(resume_data, indent=2)

        prompt = f"""
        Based on this resume data, generate a compelling professional summary (3-4 sentences).
        The summary should highlight key skills, experience, and career goals.

        Resume Data:
        {resume_text}

        Return only the summary text, no additional formatting.
        """

        try:
            response = self.model.generate_content(prompt)
            summary = response.text.strip()
            return summary

        except Exception as e:
            logger.error(f"Error generating resume summary: {e}")
            return "Professional with experience in various fields seeking new opportunities."

    def optimize_resume_for_job(self, resume_data: Dict, job_data: Dict) -> Dict:
        """
        Provide optimization suggestions for a resume targeting a specific job.

        Args:
            resume_data: Parsed resume data
            job_data: Job posting data

        Returns:
            Optimization suggestions
        """
        resume_text = json.dumps(resume_data, indent=2)
        job_text = json.dumps(job_data, indent=2)

        prompt = f"""
        Analyze this resume against the job posting and provide specific optimization suggestions.
        Return a JSON object with optimization recommendations:

        {{
            "keyword_suggestions": ["keyword1", "keyword2", ...],
            "skill_gaps": ["skill1", "skill2", ...],
            "experience_highlights": ["highlight1", "highlight2", ...],
            "summary_rewrite": "Suggested new summary text",
            "section_recommendations": {{
                "skills": "Suggestions for skills section",
                "experience": "Suggestions for experience section",
                "education": "Suggestions for education section"
            }},
            "ats_optimizations": ["optimization1", "optimization2", ...]
        }}

        Resume Data:
        {resume_text}

        Job Data:
        {job_text}

        Return only valid JSON.
        """

        try:
            response = self.model.generate_content(prompt)
            result_text = response.text.strip()

            # Clean up response
            if result_text.startswith('```json'):
                result_text = result_text[7:]
            if result_text.endswith('```'):
                result_text = result_text[:-3]

            result_text = result_text.strip()

            optimizations = json.loads(result_text)
            return optimizations

        except Exception as e:
            logger.error(f"Error optimizing resume: {e}")
            return {
                "keyword_suggestions": [],
                "skill_gaps": [],
                "experience_highlights": [],
                "summary_rewrite": "",
                "section_recommendations": {},
                "ats_optimizations": []
            }

    def extract_keywords_from_job(self, job_description: str) -> List[str]:
        """
        Extract important keywords from job description for ATS optimization.

        Args:
            job_description: Job posting text

        Returns:
            List of important keywords
        """
        prompt = f"""
        Extract the most important keywords and skills from this job description.
        Focus on technical skills, soft skills, qualifications, and industry-specific terms.
        Return a JSON array of keywords/phrases.

        Job Description:
        {job_description}

        Return only a JSON array, no additional text.
        """

        try:
            response = self.model.generate_content(prompt)
            result_text = response.text.strip()

            # Clean up response
            if result_text.startswith('```json'):
                result_text = result_text[7:]
            if result_text.endswith('```'):
                result_text = result_text[:-3]

            result_text = result_text.strip()

            keywords = json.loads(result_text)
            return keywords if isinstance(keywords, list) else []

        except Exception as e:
            logger.error(f"Error extracting keywords: {e}")
            return []


# Module-level functions for easy importing
_service = None

def _get_service() -> GeminiService:
    """Get or create the Gemini service instance."""
    global _service
    if _service is None:
        _service = GeminiService()
    return _service

def parse_resume_with_ai(resume_text: str) -> Dict:
    """Parse resume text using Gemini AI."""
    return _get_service().parse_resume_with_ai(resume_text)

def calculate_ats_score(resume_data: Dict, job_description: str = None) -> Dict:
    """Calculate ATS compatibility score."""
    return _get_service().calculate_ats_score(resume_data, job_description)

def match_resume_to_job(resume_data: Dict, job_description: str) -> Dict:
    """Match resume to job description."""
    return _get_service().match_resume_to_job(resume_data, job_description)

def generate_resume_summary(resume_data: Dict) -> str:
    """Generate professional summary."""
    return _get_service().generate_resume_summary(resume_data)

def optimize_resume_for_job(resume_data: Dict, job_description: str) -> Dict:
    """Optimize resume for specific job."""
    return _get_service().optimize_resume_for_job(resume_data, job_description)

def extract_keywords_from_job(job_description: str) -> List[str]:
    """Extract keywords from job description."""
    return _get_service().extract_keywords_from_job(job_description)