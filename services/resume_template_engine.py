"""
Resume Template Engine - Core data models and validation for the resume builder.
Controls the structure of resume data while keeping design/layout immutable.
"""

from dataclasses import dataclass, asdict, field
from typing import List, Optional, Dict, Any
from enum import Enum
import json


class TemplateType(Enum):
    """Available resume templates."""
    MODERN = "modern"
    CORPORATE = "corporate"
    MINIMAL = "minimal"


@dataclass
class ContactInfo:
    """User contact information - immutable in template position."""
    full_name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    linkedin: Optional[str] = None
    website: Optional[str] = None
    
    def to_dict(self) -> Dict[str, str]:
        return {k: v for k, v in asdict(self).items() if v}


@dataclass
class ExperienceEntry:
    """Work experience entry with fixed template styling."""
    job_title: str = ""
    company_name: str = ""
    location: str = ""
    start_date: str = ""
    end_date: str = ""
    is_current: bool = False
    description: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class EducationEntry:
    """Education entry with fixed template styling."""
    degree: str = ""
    institution: str = ""
    field_of_study: str = ""
    graduation_date: str = ""
    gpa: Optional[str] = None
    honors: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CertificationEntry:
    """Certification/credential entry."""
    title: str = ""
    issuer: str = ""
    issue_date: str = ""
    expiration_date: Optional[str] = None
    credential_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ProjectEntry:
    """Project portfolio entry."""
    project_name: str = ""
    description: str = ""
    technologies: str = ""
    start_date: str = ""
    end_date: Optional[str] = None
    link: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ResumeData:
    """
    Complete resume data model - maps to template placeholders.
    Template design is LOCKED. Only this data structure changes.
    """
    contact_info: ContactInfo = field(default_factory=ContactInfo)
    professional_summary: str = ""
    skills: List[str] = field(default_factory=list)
    experience: List[ExperienceEntry] = field(default_factory=list)
    education: List[EducationEntry] = field(default_factory=list)
    certifications: List[CertificationEntry] = field(default_factory=list)
    projects: List[ProjectEntry] = field(default_factory=list)
    template_type: TemplateType = TemplateType.MODERN
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for template rendering."""
        return {
            'contact_info': self.contact_info.to_dict(),
            'professional_summary': self.professional_summary,
            'skills': self.skills,
            'experience': [e.to_dict() for e in self.experience],
            'education': [e.to_dict() for e in self.education],
            'certifications': [c.to_dict() for c in self.certifications],
            'projects': [p.to_dict() for p in self.projects],
            'template_type': self.template_type.value
        }
    
    @staticmethod
    def from_dict(data: Dict[str, Any]) -> 'ResumeData':
        """Reconstruct ResumeData from dictionary."""
        resume = ResumeData()
        
        # Contact info
        if 'contact_info' in data:
            resume.contact_info = ContactInfo(**data['contact_info'])
        
        # Basic fields
        resume.professional_summary = data.get('professional_summary', '')
        resume.skills = data.get('skills', [])
        
        # Experience
        resume.experience = [ExperienceEntry(**e) for e in data.get('experience', [])]
        
        # Education
        resume.education = [EducationEntry(**e) for e in data.get('education', [])]
        
        # Certifications
        resume.certifications = [CertificationEntry(**c) for c in data.get('certifications', [])]
        
        # Projects
        resume.projects = [ProjectEntry(**p) for p in data.get('projects', [])]
        
        # Template type
        template_str = data.get('template_type', 'modern')
        resume.template_type = TemplateType(template_str)
        
        return resume
    
    def to_json(self) -> str:
        """Serialize to JSON for storage."""
        return json.dumps(self.to_dict())
    
    @staticmethod
    def from_json(json_str: str) -> 'ResumeData':
        """Deserialize from JSON."""
        data = json.loads(json_str)
        return ResumeData.from_dict(data)


class ResumeValidator:
    """Validates resume data before rendering to prevent template breakage."""
    
    @staticmethod
    def validate_resume(resume: ResumeData) -> tuple[bool, List[str]]:
        """
        Validate resume data.
        Returns: (is_valid, list_of_errors)
        """
        errors = []
        
        # Contact info validation
        if not resume.contact_info.full_name or len(resume.contact_info.full_name.strip()) == 0:
            errors.append("Full name is required")
        
        if not resume.contact_info.email or len(resume.contact_info.email.strip()) == 0:
            errors.append("Email is required")
        
        if not resume.contact_info.phone or len(resume.contact_info.phone.strip()) == 0:
            errors.append("Phone is required")
        
        # Length validations to prevent template overflow
        if len(resume.contact_info.full_name) > 30:
            errors.append("Full name too long (max 30 characters)")
        
        if len(resume.contact_info.email) > 30:
            errors.append("Email too long (max 30 characters)")
        
        if len(resume.contact_info.location) > 30:
            errors.append("Location too long (max 30 characters)")
        
        if len(resume.contact_info.linkedin) > 30:
            errors.append("LinkedIn URL too long (max 30 characters)")
        
        if len(resume.contact_info.website) > 30:
            errors.append("Website URL too long (max 30 characters)")
        
        if len(resume.professional_summary) > 500:
            errors.append("Professional summary too long (max 500 characters)")
        
        if len(resume.skills) > 30:
            errors.append("Too many skills (max 30)")
        
        if len(resume.experience) > 10:
            errors.append("Too many job entries (max 10)")
        
        if len(resume.education) > 5:
            errors.append("Too many education entries (max 5)")
        
        if len(resume.certifications) > 10:
            errors.append("Too many certifications (max 10)")
        
        if len(resume.projects) > 8:
            errors.append("Too many projects (max 8)")
        
        # Experience validation
        for i, exp in enumerate(resume.experience):
            if not exp.job_title.strip():
                errors.append(f"Experience entry {i+1}: job title is required")
            if not exp.company_name.strip():
                errors.append(f"Experience entry {i+1}: company name is required")
            if len(exp.description) > 250:
                errors.append(f"Experience entry {i+1}: description too long (max 250 characters)")
        
        # Education validation
        for i, edu in enumerate(resume.education):
            if not edu.degree.strip():
                errors.append(f"Education entry {i+1}: degree is required")
            if not edu.institution.strip():
                errors.append(f"Education entry {i+1}: institution is required")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def sanitize_text(text: str, max_length: int = 500) -> str:
        """Sanitize user input to prevent injection and overflow."""
        if not isinstance(text, str):
            text = str(text)
        
        # Remove potentially dangerous characters
        text = text.strip()
        text = text[:max_length]
        
        # HTML escape
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        text = text.replace('"', '&quot;')
        text = text.replace("'", '&#x27;')
        
        return text
    
    @staticmethod
    def sanitize_resume(resume: ResumeData) -> ResumeData:
        """Sanitize all user-provided data in resume."""
        resume.contact_info.full_name = ResumeValidator.sanitize_text(
            resume.contact_info.full_name, 30
        )
        resume.contact_info.email = ResumeValidator.sanitize_text(
            resume.contact_info.email, 30
        )
        resume.contact_info.phone = ResumeValidator.sanitize_text(
            resume.contact_info.phone, 20
        )
        resume.contact_info.location = ResumeValidator.sanitize_text(
            resume.contact_info.location, 30
        )
        resume.contact_info.linkedin = ResumeValidator.sanitize_text(
            resume.contact_info.linkedin or "", 30
        )
        resume.contact_info.website = ResumeValidator.sanitize_text(
            resume.contact_info.website or "", 30
        )
        
        resume.professional_summary = ResumeValidator.sanitize_text(
            resume.professional_summary, 500
        )
        
        resume.skills = [
            ResumeValidator.sanitize_text(skill, 50) for skill in resume.skills
        ]
        
        for exp in resume.experience:
            exp.job_title = ResumeValidator.sanitize_text(exp.job_title, 100)
            exp.company_name = ResumeValidator.sanitize_text(exp.company_name, 100)
            exp.location = ResumeValidator.sanitize_text(exp.location, 100)
            exp.description = ResumeValidator.sanitize_text(exp.description, 250)
        
        for edu in resume.education:
            edu.degree = ResumeValidator.sanitize_text(edu.degree, 100)
            edu.institution = ResumeValidator.sanitize_text(edu.institution, 100)
            edu.field_of_study = ResumeValidator.sanitize_text(edu.field_of_study, 100)
        
        for cert in resume.certifications:
            cert.title = ResumeValidator.sanitize_text(cert.title, 100)
            cert.issuer = ResumeValidator.sanitize_text(cert.issuer, 100)
        
        for proj in resume.projects:
            proj.project_name = ResumeValidator.sanitize_text(proj.project_name, 100)
            proj.description = ResumeValidator.sanitize_text(proj.description, 300)
            proj.technologies = ResumeValidator.sanitize_text(proj.technologies, 200)
        
        return resume
