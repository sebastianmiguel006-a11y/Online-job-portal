from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.platypus.flowables import HRFlowable
import os
from datetime import datetime
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)

class ATSReportGenerator:
    """Service for generating ATS compatibility reports in PDF format."""

    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()

    def _setup_custom_styles(self):
        """Setup custom paragraph styles for the report."""
        self.styles.add(ParagraphStyle(
            name='ReportTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            alignment=1,  # Center alignment
            textColor=colors.HexColor('#1a365d')
        ))

        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading2'],
            fontSize=16,
            spaceAfter=15,
            textColor=colors.HexColor('#2d3748'),
            borderWidth=1,
            borderColor=colors.HexColor('#e2e8f0'),
            borderPadding=10,
            backgroundColor=colors.HexColor('#f7fafc')
        ))

        self.styles.add(ParagraphStyle(
            name='ScoreLabel',
            parent=self.styles['Normal'],
            fontSize=12,
            fontWeight='bold',
            textColor=colors.HexColor('#4a5568')
        ))

        self.styles.add(ParagraphStyle(
            name='ScoreValue',
            parent=self.styles['Normal'],
            fontSize=14,
            fontWeight='bold',
            textColor=colors.HexColor('#2b6cb0')
        ))

        self.styles.add(ParagraphStyle(
            name='Recommendation',
            parent=self.styles['Normal'],
            fontSize=11,
            leftIndent=20,
            bulletIndent=10,
            spaceAfter=8
        ))

        self.styles.add(ParagraphStyle(
            name='ContactInfo',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#4a5568'),
            spaceAfter=14
        ))

    def generate_ats_report(self, resume_data: Dict, ats_analysis: Dict, job_match_data: Dict = None, output_path: str = None) -> str:
        """
        Generate comprehensive ATS compatibility report.

        Args:
            resume_data: Parsed resume data
            ats_analysis: ATS scoring analysis
            job_match_data: Optional job matching data
            output_path: Optional custom output path

        Returns:
            Path to generated PDF report
        """
        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            resume_name = resume_data.get('personal_info', {}).get('name', 'resume').replace(' ', '_')
            output_path = f"ats_report_{resume_name}_{timestamp}.pdf"

        # Ensure output directory exists
        os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', exist_ok=True)

        # Create PDF document with A4 page size and standard margins
        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            leftMargin=inch,
            rightMargin=inch,
            topMargin=inch,
            bottomMargin=inch
        )
        story = []

        # Title
        story.append(Paragraph("ATS Compatibility Report", self.styles['ReportTitle']))
        story.append(Spacer(1, 12))

        # Report generation info
        generation_time = datetime.now().strftime("%B %d, %Y at %I:%M %p")
        story.append(Paragraph(f"Generated on {generation_time}", self.styles['Normal']))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#e2e8f0')))
        story.append(Spacer(1, 20))

        # Resume Overview
        story.extend(self._create_resume_overview_section(resume_data))
        story.append(Spacer(1, 20))

        # ATS Score Summary
        story.extend(self._create_ats_score_section(ats_analysis))
        story.append(Spacer(1, 20))

        # Detailed Breakdown
        story.extend(self._create_detailed_breakdown_section(ats_analysis))
        story.append(Spacer(1, 20))

        # Recommendations
        story.extend(self._create_recommendations_section(ats_analysis))
        story.append(Spacer(1, 20))

        # Job Match Analysis (if provided)
        if job_match_data:
            story.extend(self._create_job_match_section(job_match_data))
            story.append(Spacer(1, 20))

        # Skills Analysis
        story.extend(self._create_skills_analysis_section(resume_data, ats_analysis))
        story.append(Spacer(1, 20))

        # Footer
        story.extend(self._create_footer())

        # Build PDF
        try:
            doc.build(story)
            logger.info(f"ATS report generated successfully: {output_path}")
            return output_path
        except Exception as e:
            logger.error(f"Error generating ATS report: {e}")
            raise

    def generate_resume_pdf(self, resume_data: Dict, output_path: str) -> str:
        """Generate the standardized resume PDF using the official template."""
        os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', exist_ok=True)

        if not output_path.lower().endswith('.pdf'):
            output_path += '.pdf'

        doc = BaseDocTemplate(
            output_path,
            pagesize=A4,
            leftMargin=inch,
            rightMargin=inch,
            topMargin=inch,
            bottomMargin=inch
        )

        frame = Frame(
            doc.leftMargin,
            doc.bottomMargin,
            doc.width,
            doc.height,
            leftPadding=0,
            rightPadding=0,
            topPadding=0,
            bottomPadding=0,
            id='normal'
        )

        template = PageTemplate(id='ResumePage', frames=[frame], onPage=self._draw_page_header_footer)
        doc.addPageTemplates([template])
        doc.resume_name = resume_data.get('name', 'Resume')

        story = []
        story.append(Paragraph(resume_data.get('name', 'Full Name').upper(), self.styles['ReportTitle']))
        story.append(Spacer(1, 6))

        contact_parts = []
        if resume_data.get('address'):
            contact_parts.append(resume_data.get('address'))
        if resume_data.get('phone'):
            contact_parts.append(resume_data.get('phone'))
        if resume_data.get('email'):
            contact_parts.append(resume_data.get('email'))
        if resume_data.get('linkedin'):
            contact_parts.append(resume_data.get('linkedin'))

        if contact_parts:
            story.append(Paragraph(' | '.join(contact_parts), self.styles['ContactInfo']))
        story.append(Spacer(1, 12))

        story.append(Paragraph('Professional Summary', self.styles['SectionHeader']))
        story.append(Paragraph(resume_data.get('summary', 'No summary provided.'), self.styles['Normal']))
        story.append(Spacer(1, 14))

        story.append(Paragraph('Work Experience', self.styles['SectionHeader']))
        experience = resume_data.get('experience', [])
        if experience:
            for exp in experience:
                exp_header = []
                if exp.get('title'):
                    exp_header.append(exp.get('title'))
                if exp.get('company'):
                    exp_header.append(f'at {exp.get("company")}')
                if exp.get('start') or exp.get('end'):
                    exp_header.append(f'({exp.get("start", "")} – {exp.get("end", "Present")})')
                story.append(Paragraph(' '.join(exp_header).strip(), self.styles['Normal']))
                if exp.get('description'):
                    story.append(Paragraph(exp.get('description'), self.styles['Normal']))
                story.append(Spacer(1, 6))
        else:
            story.append(Paragraph('No work experience added yet.', self.styles['Normal']))
        story.append(Spacer(1, 14))

        story.append(Paragraph('Education', self.styles['SectionHeader']))
        education = resume_data.get('education', [])
        if education:
            for edu in education:
                edu_lines = []
                if edu.get('degree'):
                    edu_lines.append(edu.get('degree'))
                if edu.get('field'):
                    edu_lines.append(f'in {edu.get("field")}')
                if edu.get('school'):
                    edu_lines.append(f'– {edu.get("school")}')
                if edu.get('year'):
                    edu_lines.append(f'({edu.get("year")})')
                story.append(Paragraph(' '.join(edu_lines).strip(), self.styles['Normal']))
                story.append(Spacer(1, 6))
        else:
            story.append(Paragraph('No education entries provided.', self.styles['Normal']))
        story.append(Spacer(1, 14))

        story.append(Paragraph('Skills', self.styles['SectionHeader']))
        skills_text = ', '.join(resume_data.get('skills', [])) or 'No skills added.'
        story.append(Paragraph(skills_text, self.styles['Normal']))
        story.append(Spacer(1, 14))

        story.append(Paragraph('Projects', self.styles['SectionHeader']))
        projects = resume_data.get('projects', [])
        if projects:
            for project in projects:
                story.append(Paragraph(project.get('title', 'Project'), self.styles['Normal']))
                if project.get('description'):
                    story.append(Paragraph(project.get('description'), self.styles['Normal']))
                story.append(Spacer(1, 6))
        else:
            story.append(Paragraph('No projects added.', self.styles['Normal']))
        story.append(Spacer(1, 14))

        story.append(Paragraph('Certifications', self.styles['SectionHeader']))
        certifications = resume_data.get('certifications', [])
        if certifications:
            for cert in certifications:
                story.append(Paragraph(cert, self.styles['Normal']))
                story.append(Spacer(1, 6))
        else:
            story.append(Paragraph('No certifications provided.', self.styles['Normal']))

        try:
            doc.build(story)
            logger.info(f'Official resume PDF generated successfully: {output_path}')
            return output_path
        except Exception as e:
            logger.error(f'Error generating official resume PDF: {e}')
            raise

    def _draw_page_header_footer(self, canvas, doc):
        """Draw header and footer for each resume page."""
        canvas.saveState()

        # Footer page number
        page_number_text = f'Page {doc.page}'
        canvas.setFont('Helvetica', 9)
        canvas.setFillColor(colors.HexColor('#4a5568'))
        canvas.drawRightString(doc.pagesize[0] - doc.rightMargin, doc.bottomMargin - 12, page_number_text)

        # Header title on each page
        header_text = getattr(doc, 'resume_name', 'Resume')
        if header_text:
            canvas.setFont('Helvetica-Bold', 10)
            canvas.drawString(doc.leftMargin, doc.pagesize[1] - doc.topMargin + 6, header_text)

        canvas.restoreState()

    def _create_resume_overview_section(self, resume_data: Dict) -> List:
        """Create resume overview section."""
        elements = []

        elements.append(Paragraph("Resume Overview", self.styles['SectionHeader']))

        personal_info = resume_data.get('personal_info', {})

        # Basic info table
        data = [
            ['Name', personal_info.get('name', 'Not specified')],
            ['Email', personal_info.get('email', 'Not specified')],
            ['Phone', personal_info.get('phone', 'Not specified')],
            ['Skills Count', str(len(resume_data.get('skills', [])))],
            ['Experience Entries', str(len(resume_data.get('experience', [])))],
            ['Education Entries', str(len(resume_data.get('education', [])))]
        ]

        table = Table(data, colWidths=[2*inch, 4*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f7fafc')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#2d3748')),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e2e8f0')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')])
        ]))

        elements.append(table)
        return elements

    def _create_ats_score_section(self, ats_analysis: Dict) -> List:
        """Create ATS score summary section."""
        elements = []

        elements.append(Paragraph("ATS Score Summary", self.styles['SectionHeader']))

        overall_score = ats_analysis.get('overall_score', 0)

        # Score visualization
        score_color = self._get_score_color(overall_score)

        score_data = [
            ['Overall ATS Score', f"{overall_score}/100"],
            ['Keyword Match', f"{ats_analysis.get('keyword_score', 0)}/100"],
            ['Content Quality', f"{ats_analysis.get('content_score', 0)}/100"],
            ['Format Compatibility', f"{ats_analysis.get('format_score', 0)}/100"],
            ['Structure Score', f"{ats_analysis.get('structure_score', 0)}/100"]
        ]

        table = Table(score_data, colWidths=[3*inch, 2*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, 0), score_color),
            ('TEXTCOLOR', (0, 0), (0, 0), colors.white),
            ('TEXTCOLOR', (1, 0), (1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e2e8f0')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')])
        ]))

        elements.append(table)

        # Score interpretation
        interpretation = self._interpret_score(overall_score)
        elements.append(Spacer(1, 10))
        elements.append(Paragraph(f"<b>Score Interpretation:</b> {interpretation}", self.styles['Normal']))

        return elements

    def _create_detailed_breakdown_section(self, ats_analysis: Dict) -> List:
        """Create detailed scoring breakdown section."""
        elements = []

        elements.append(Paragraph("Detailed Analysis", self.styles['SectionHeader']))

        breakdown = ats_analysis.get('breakdown', {})

        # Keyword Analysis
        if 'matched_keywords' in ats_analysis:
            elements.append(Paragraph("Matched Keywords", self.styles['ScoreLabel']))
            matched_keywords = ats_analysis.get('matched_keywords', [])
            if matched_keywords:
                keywords_text = ", ".join(matched_keywords[:20])  # Limit to first 20
                if len(matched_keywords) > 20:
                    keywords_text += "..."
                elements.append(Paragraph(keywords_text, self.styles['Normal']))
            else:
                elements.append(Paragraph("No significant keyword matches found", self.styles['Normal']))

        # Missing Keywords
        if 'missing_keywords' in ats_analysis:
            elements.append(Spacer(1, 10))
            elements.append(Paragraph("Suggested Keywords to Add", self.styles['ScoreLabel']))
            missing_keywords = ats_analysis.get('missing_keywords', [])
            if missing_keywords:
                keywords_text = ", ".join(missing_keywords[:15])
                if len(missing_keywords) > 15:
                    keywords_text += "..."
                elements.append(Paragraph(keywords_text, self.styles['Normal']))
            else:
                elements.append(Paragraph("No missing keywords identified", self.styles['Normal']))

        return elements

    def _create_recommendations_section(self, ats_analysis: Dict) -> List:
        """Create recommendations section."""
        elements = []

        elements.append(Paragraph("Improvement Recommendations", self.styles['SectionHeader']))

        recommendations = ats_analysis.get('suggestions', [])
        if not recommendations:
            recommendations = [
                "Add more industry-specific keywords",
                "Include quantifiable achievements",
                "Ensure proper document formatting",
                "Add relevant certifications and skills"
            ]

        for rec in recommendations:
            elements.append(Paragraph(f"• {rec}", self.styles['Recommendation']))

        return elements

    def _create_job_match_section(self, job_match_data: Dict) -> List:
        """Create job match analysis section."""
        elements = []

        elements.append(Paragraph("Job Match Analysis", self.styles['SectionHeader']))

        match_score = job_match_data.get('match_score', 0)

        match_data = [
            ['Job Match Score', f"{match_score}/100"],
            ['Skills Match', f"{job_match_data.get('skill_analysis', {}).get('score', 0)}/100"],
            ['Keyword Match', f"{job_match_data.get('keyword_analysis', {}).get('match_percentage', 0):.1f}%"]
        ]

        table = Table(match_data, colWidths=[3*inch, 2*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, 0), self._get_score_color(match_score)),
            ('TEXTCOLOR', (0, 0), (0, 0), colors.white),
            ('TEXTCOLOR', (1, 0), (1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e2e8f0')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')])
        ]))

        elements.append(table)

        # Matched and missing skills
        skill_analysis = job_match_data.get('skill_analysis', {})
        if skill_analysis.get('matched_skills'):
            elements.append(Spacer(1, 10))
            elements.append(Paragraph("Matched Skills", self.styles['ScoreLabel']))
            matched_skills = ", ".join(skill_analysis['matched_skills'][:10])
            elements.append(Paragraph(matched_skills, self.styles['Normal']))

        if skill_analysis.get('missing_skills'):
            elements.append(Spacer(1, 10))
            elements.append(Paragraph("Missing Skills", self.styles['ScoreLabel']))
            missing_skills = ", ".join(skill_analysis['missing_skills'][:10])
            elements.append(Paragraph(missing_skills, self.styles['Normal']))

        return elements

    def _create_skills_analysis_section(self, resume_data: Dict, ats_analysis: Dict) -> List:
        """Create skills analysis section."""
        elements = []

        elements.append(Paragraph("Skills Analysis", self.styles['SectionHeader']))

        skills = resume_data.get('skills', [])
        if skills:
            # Group skills for display
            skill_chunks = [skills[i:i+10] for i in range(0, len(skills), 10)]

            for chunk in skill_chunks:
                skills_text = ", ".join(chunk)
                elements.append(Paragraph(skills_text, self.styles['Normal']))
                elements.append(Spacer(1, 5))
        else:
            elements.append(Paragraph("No skills identified in resume", self.styles['Normal']))

        # Strengths and weaknesses
        strengths = ats_analysis.get('strengths', [])
        if strengths:
            elements.append(Spacer(1, 10))
            elements.append(Paragraph("Strengths", self.styles['ScoreLabel']))
            for strength in strengths[:5]:
                elements.append(Paragraph(f"• {strength}", self.styles['Recommendation']))

        weaknesses = ats_analysis.get('weaknesses', [])
        if weaknesses:
            elements.append(Spacer(1, 10))
            elements.append(Paragraph("Areas for Improvement", self.styles['ScoreLabel']))
            for weakness in weaknesses[:5]:
                elements.append(Paragraph(f"• {weakness}", self.styles['Recommendation']))

        return elements

    def _create_footer(self) -> List:
        """Create report footer."""
        elements = []

        elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#e2e8f0')))
        elements.append(Spacer(1, 10))

        footer_text = """
        This ATS compatibility report was generated to help improve your resume's performance
        with Applicant Tracking Systems. Higher scores indicate better compatibility with
        automated screening processes used by most employers.
        """

        elements.append(Paragraph(footer_text, self.styles['Normal']))

        return elements

    def _get_score_color(self, score: int) -> colors.Color:
        """Get color based on score range."""
        if score >= 80:
            return colors.HexColor('#48bb78')  # Green
        elif score >= 60:
            return colors.HexColor('#ed8936')  # Orange
        else:
            return colors.HexColor('#f56565')  # Red

    def _interpret_score(self, score: int) -> str:
        """Provide interpretation of ATS score."""
        if score >= 90:
            return "Excellent! Your resume should perform very well with ATS systems."
        elif score >= 80:
            return "Good! Your resume is well-optimized for ATS systems with minor improvements possible."
        elif score >= 70:
            return "Fair. Your resume should pass most ATS filters but could benefit from optimization."
        elif score >= 60:
            return "Below average. Consider significant improvements to increase ATS compatibility."
        else:
            return "Poor. Major revisions needed to improve ATS compatibility and keyword matching."


# Module-level functions for easy importing
_generator = ATSReportGenerator()

def generate_ats_report(resume_data: Dict, ats_analysis: Dict, job_match_data: Dict = None, output_path: str = None) -> str:
    """Generate ATS report."""
    return _generator.generate_ats_report(resume_data, ats_analysis, job_match_data, output_path)


def generate_official_resume_pdf(resume_data: Dict, output_path: str) -> str:
    """Generate the official standardized resume PDF."""
    return _generator.generate_resume_pdf(resume_data, output_path)
