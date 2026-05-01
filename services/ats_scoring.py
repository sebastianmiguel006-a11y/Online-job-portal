import re
from typing import Dict, List, Set, Tuple
from collections import Counter
import logging

logger = logging.getLogger(__name__)

class ATSScoringService:
    """Service for calculating ATS (Applicant Tracking System) compatibility scores."""

    def __init__(self):
        # Common ATS keywords by category
        self.ats_keywords = {
            'technical_skills': [
                'python', 'java', 'javascript', 'c++', 'c#', 'php', 'ruby', 'go', 'rust',
                'sql', 'mysql', 'postgresql', 'mongodb', 'redis', 'elasticsearch',
                'html', 'css', 'react', 'angular', 'vue', 'node.js', 'django', 'flask',
                'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'jenkins', 'git',
                'linux', 'windows', 'macos', 'api', 'rest', 'graphql', 'json', 'xml'
            ],
            'soft_skills': [
                'communication', 'leadership', 'teamwork', 'problem solving',
                'analytical', 'project management', 'time management', 'adaptability',
                'collaboration', 'creativity', 'critical thinking', 'decision making'
            ],
            'certifications': [
                'aws certified', 'azure certified', 'google cloud', 'cism', 'cissp',
                'pmp', 'scrum master', 'itil', 'ccna', 'ccnp', 'comptia', 'cfa'
            ],
            'education': [
                'bachelor', 'master', 'phd', 'mba', 'computer science', 'engineering',
                'business administration', 'data science', 'information technology'
            ],
            'experience_levels': [
                'entry level', 'junior', 'senior', 'lead', 'principal', 'manager',
                'director', 'vp', 'executive', 'internship', 'contractor', 'freelance'
            ]
        }

        # Common formatting issues that hurt ATS scores
        self.formatting_penalties = {
            'graphics_heavy': -20,
            'complex_tables': -15,
            'columns': -10,
            'text_in_images': -25,
            'unusual_fonts': -5,
            'small_font': -10,
            'inconsistent_formatting': -5
        }

    def calculate_overall_ats_score(self, resume_data: Dict, job_keywords: List[str] = None) -> Dict:
        """
        Calculate comprehensive ATS score for a resume.

        Args:
            resume_data: Parsed resume data
            job_keywords: Optional job-specific keywords

        Returns:
            Comprehensive ATS scoring breakdown
        """
        scores = {
            'keyword_score': self._calculate_keyword_score(resume_data, job_keywords),
            'content_score': self._calculate_content_score(resume_data),
            'format_score': self._calculate_format_score(resume_data),
            'structure_score': self._calculate_structure_score(resume_data)
        }

        # Weighted overall score
        overall_score = (
            scores['keyword_score'] * 0.4 +
            scores['content_score'] * 0.3 +
            scores['format_score'] * 0.2 +
            scores['structure_score'] * 0.1
        )

        return {
            'overall_score': round(overall_score),
            'breakdown': scores,
            'recommendations': self._generate_recommendations(scores, resume_data)
        }

    def _calculate_keyword_score(self, resume_data: Dict, job_keywords: List[str] = None) -> int:
        """Calculate keyword matching score."""
        if not resume_data.get('raw_text'):
            return 0

        resume_text = resume_data['raw_text'].lower()
        matched_keywords = []

        # Use job-specific keywords if provided, otherwise use general ATS keywords
        if job_keywords:
            keywords_to_check = [kw.lower() for kw in job_keywords]
        else:
            keywords_to_check = []
            for category in self.ats_keywords.values():
                keywords_to_check.extend([kw.lower() for kw in category])

        # Count matches
        for keyword in keywords_to_check:
            if keyword in resume_text:
                matched_keywords.append(keyword)

        # Calculate score based on keyword density and variety
        total_keywords = len(keywords_to_check)
        matched_count = len(set(matched_keywords))

        if total_keywords == 0:
            return 50  # Default score if no keywords to check

        base_score = (matched_count / total_keywords) * 100

        # Bonus for keyword variety and density
        keyword_density = len(matched_keywords) / len(resume_text.split()) * 1000
        density_bonus = min(keyword_density * 2, 20)  # Max 20 points bonus

        final_score = min(base_score + density_bonus, 100)

        return round(final_score)

    def _calculate_content_score(self, resume_data: Dict) -> int:
        """Calculate content quality score."""
        score = 50  # Base score

        # Check for quantifiable achievements
        raw_text = resume_data.get('raw_text', '')
        quantifiable_indicators = [
            r'\d+%', r'\$\d+', r'\d+ (people|users|customers)',
            r'increased.*\d+', r'reduced.*\d+', r'improved.*\d+'
        ]

        quantifiable_count = 0
        for pattern in quantifiable_indicators:
            matches = re.findall(pattern, raw_text, re.IGNORECASE)
            quantifiable_count += len(matches)

        # Bonus for quantifiable achievements
        if quantifiable_count > 0:
            score += min(quantifiable_count * 5, 25)

        # Check for skills section
        if resume_data.get('skills') and len(resume_data['skills']) > 0:
            score += 10

        # Check for experience details
        if resume_data.get('experience') and len(resume_data['experience']) > 0:
            score += 10

        # Check for education
        if resume_data.get('education') and len(resume_data['education']) > 0:
            score += 5

        # Penalty for very short resume
        word_count = len(raw_text.split())
        if word_count < 200:
            score -= 20
        elif word_count > 800:
            score -= 10  # Penalty for overly long resumes

        return max(0, min(score, 100))

    def _calculate_format_score(self, resume_data: Dict) -> int:
        """Calculate format compatibility score."""
        score = 80  # Start with high base score for text-based PDFs

        raw_text = resume_data.get('raw_text', '')

        # Check for common formatting issues
        if self._has_complex_formatting(raw_text):
            score -= 15

        # Check for readable text structure
        lines = raw_text.split('\n')
        long_lines = [line for line in lines if len(line) > 100]
        if len(long_lines) > len(lines) * 0.3:  # More than 30% long lines
            score -= 10

        # Check for proper section headers
        section_headers = ['experience', 'education', 'skills', 'projects', 'certifications']
        found_headers = 0
        for header in section_headers:
            if header.lower() in raw_text.lower():
                found_headers += 1

        header_bonus = found_headers * 3
        score += min(header_bonus, 15)

        return max(0, min(score, 100))

    def _calculate_structure_score(self, resume_data: Dict) -> int:
        """Calculate resume structure score."""
        score = 60  # Base score

        # Check for contact information
        personal_info = resume_data.get('personal_info', {})
        if personal_info.get('email'):
            score += 10
        if personal_info.get('phone'):
            score += 5
        if personal_info.get('name'):
            score += 5

        # Check for summary/objective
        if personal_info.get('summary') or 'summary' in resume_data.get('raw_text', '').lower():
            score += 10

        # Check for chronological order (basic check)
        raw_text = resume_data.get('raw_text', '')
        if self._has_chronological_structure(raw_text):
            score += 10

        return max(0, min(score, 100))

    def _has_complex_formatting(self, text: str) -> bool:
        """Check if text has complex formatting that might confuse ATS."""
        # Look for unusual characters that might indicate complex formatting
        complex_chars = ['■', '●', '○', '→', '←', '↑', '↓', '★', '☆']
        for char in complex_chars:
            if char in text:
                return True

        # Check for excessive special characters
        special_chars = re.findall(r'[^\w\s]', text)
        if len(special_chars) > len(text) * 0.1:  # More than 10% special chars
            return True

        return False

    def _has_chronological_structure(self, text: str) -> bool:
        """Check if resume has chronological structure."""
        # Look for date patterns
        date_patterns = [
            r'\b\d{4}\b',  # Years like 2020
            r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4}\b',  # Month Year
            r'\b\d{1,2}/\d{4}\b'  # MM/YYYY
        ]

        date_count = 0
        for pattern in date_patterns:
            matches = re.findall(pattern, text)
            date_count += len(matches)

        return date_count >= 3  # At least 3 date references suggest chronological structure

    def _generate_recommendations(self, scores: Dict, resume_data: Dict) -> List[str]:
        """Generate specific recommendations based on scoring breakdown."""
        recommendations = []

        if scores['keyword_score'] < 70:
            recommendations.append("Add more industry-specific keywords to improve ATS matching")
            recommendations.append("Include both technical skills and soft skills relevant to your target roles")

        if scores['content_score'] < 70:
            recommendations.append("Add quantifiable achievements and metrics to demonstrate impact")
            recommendations.append("Ensure all major sections (experience, education, skills) are present")

        if scores['format_score'] < 80:
            recommendations.append("Use standard fonts and avoid complex formatting or graphics")
            recommendations.append("Ensure text is easily readable and properly structured")

        if scores['structure_score'] < 70:
            recommendations.append("Include complete contact information at the top")
            recommendations.append("Add a professional summary highlighting your key qualifications")

        # General recommendations
        if len(recommendations) < 3:
            recommendations.append("Keep your resume to 1-2 pages for optimal ATS processing")
            recommendations.append("Use standard section headers like 'Experience', 'Education', 'Skills'")

        return recommendations[:5]  # Limit to top 5 recommendations

    def compare_resume_to_job(self, resume_data: Dict, job_data: Dict) -> Dict:
        """
        Compare resume to specific job requirements.

        Args:
            resume_data: Parsed resume data
            job_data: Job posting data

        Returns:
            Detailed comparison analysis
        """
        job_description = job_data.get('description', '')
        job_requirements = job_data.get('requirements', [])

        # Extract keywords from job
        job_keywords = self._extract_job_keywords(job_description, job_requirements)

        # Calculate match scores
        keyword_matches = self._find_keyword_matches(resume_data, job_keywords)
        skill_matches = self._analyze_skill_matches(resume_data, job_data)

        # Overall match score
        keyword_score = len(keyword_matches['matched']) / len(job_keywords) * 100 if job_keywords else 50
        skill_score = skill_matches['score']

        overall_match = (keyword_score * 0.6) + (skill_score * 0.4)

        return {
            'match_score': round(overall_match),
            'keyword_analysis': keyword_matches,
            'skill_analysis': skill_matches,
            'missing_requirements': keyword_matches['missing'],
            'matched_requirements': keyword_matches['matched']
        }

    def _extract_job_keywords(self, job_description: str, requirements: List[str]) -> List[str]:
        """Extract keywords from job posting."""
        text = job_description + ' ' + ' '.join(requirements)
        text = text.lower()

        keywords = []

        # Check against known ATS keywords
        for category, category_keywords in self.ats_keywords.items():
            for keyword in category_keywords:
                if keyword in text:
                    keywords.append(keyword)

        # Extract additional keywords using simple heuristics
        words = re.findall(r'\b\w+\b', text)
        word_freq = Counter(words)

        # Add frequent technical terms
        for word, freq in word_freq.items():
            if freq >= 2 and len(word) > 3 and word not in ['with', 'from', 'that', 'this', 'will', 'have']:
                if word not in keywords:
                    keywords.append(word)

        return list(set(keywords))

    def _find_keyword_matches(self, resume_data: Dict, job_keywords: List[str]) -> Dict:
        """Find which job keywords are present in resume."""
        resume_text = resume_data.get('raw_text', '').lower()

        matched = []
        missing = []

        for keyword in job_keywords:
            if keyword.lower() in resume_text:
                matched.append(keyword)
            else:
                missing.append(keyword)

        return {
            'matched': matched,
            'missing': missing,
            'match_percentage': len(matched) / len(job_keywords) * 100 if job_keywords else 0
        }

    def _analyze_skill_matches(self, resume_data: Dict, job_data: Dict) -> Dict:
        """Analyze skill matching between resume and job."""
        resume_skills = set(skill.lower() for skill in resume_data.get('skills', []))
        job_skills = set()

        # Extract skills from job description
        job_text = (job_data.get('description', '') + ' ' + ' '.join(job_data.get('requirements', []))).lower()

        for skill in resume_skills:
            if skill in job_text:
                job_skills.add(skill)

        matched_skills = resume_skills.intersection(job_skills)
        missing_skills = job_skills - resume_skills

        score = len(matched_skills) / len(job_skills) * 100 if job_skills else 50

        return {
            'score': round(score),
            'matched_skills': list(matched_skills),
            'missing_skills': list(missing_skills),
            'resume_skills': list(resume_skills)
        }


# Module-level functions for easy importing
_scorer = ATSScoringService()

def calculate_overall_ats_score(resume_data: Dict, job_keywords: List[str] = None) -> Dict:
    """Calculate overall ATS score."""
    return _scorer.calculate_overall_ats_score(resume_data, job_keywords)
