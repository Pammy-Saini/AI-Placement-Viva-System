import io
import re

ROLE_BENCHMARKS = {
    "software_engineer": {
        "title": "Software Development Engineer (SDE)",
        "essential_skills": ["python", "java", "c++", "dsa", "algorithms", "data structures", "git", "sql", "oops", "operating systems"],
        "bonus_skills": ["docker", "linux", "system design", "rest api", "unit testing", "ci/cd", "redis"]
    },
    "full_stack": {
        "title": "Full Stack Web Developer",
        "essential_skills": ["javascript", "html", "css", "react", "node.js", "express", "sql", "mongodb", "git", "rest api"],
        "bonus_skills": ["typescript", "tailwind", "next.js", "docker", "graphql", "aws", "redux"]
    },
    "data_science": {
        "title": "Data Scientist / Machine Learning Engineer",
        "essential_skills": ["python", "machine learning", "pandas", "numpy", "scikit-learn", "sql", "data analysis", "statistics", "math"],
        "bonus_skills": ["deep learning", "pytorch", "tensorflow", "nlp", "computer vision", "tableau", "power bi"]
    },
    "devops_cloud": {
        "title": "DevOps & Cloud Engineer",
        "essential_skills": ["linux", "docker", "kubernetes", "git", "ci/cd", "aws", "bash", "python", "networking"],
        "bonus_skills": ["terraform", "ansible", "jenkins", "prometheus", "grafana", "azure", "gcp"]
    }
}

def _extract_pdf_text(file_stream):
    """Extract text from PDF using pypdf (standard + layout), with optional library fallbacks."""
    if hasattr(file_stream, "seek"):
        file_stream.seek(0)
    raw_bytes = file_stream.read()
    text_parts = []

    # 1. Try pypdf (standard + layout modes + encrypted fallback)
    try:
        import pypdf
        reader = pypdf.PdfReader(io.BytesIO(raw_bytes))
        if getattr(reader, "is_encrypted", False):
            try:
                reader.decrypt("")
            except Exception:
                pass
        for page in reader.pages:
            pt = page.extract_text() or ""
            if not pt.strip():
                try:
                    pt = page.extract_text(extraction_mode="layout") or ""
                except Exception:
                    pass
            if pt.strip():
                text_parts.append(pt.strip())
    except ImportError:
        return {"error": "pypdf library not installed. Please run: pip install pypdf"}
    except Exception as e:
        return {"error": f"Failed to parse PDF file: {str(e)}"}

    if text_parts:
        return {"text": "\n".join(text_parts)}

    # 2. Optional fallback: pdfplumber
    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(raw_bytes)) as pdf:
            for page in pdf.pages:
                pt = page.extract_text() or ""
                if pt.strip():
                    text_parts.append(pt.strip())
        if text_parts:
            return {"text": "\n".join(text_parts)}
    except ImportError:
        pass
    except Exception:
        pass

    # 3. Optional fallback: PyMuPDF (fitz)
    try:
        import fitz
        doc = fitz.open(stream=raw_bytes, filetype="pdf")
        for page in doc:
            pt = page.get_text("text") or ""
            if pt.strip():
                text_parts.append(pt.strip())
        if text_parts:
            return {"text": "\n".join(text_parts)}
    except ImportError:
        pass
    except Exception:
        pass

    # 4. Optional fallback: OCR on embedded PDF images via pytesseract + PIL
    try:
        import pypdf
        import pytesseract
        from PIL import Image
        reader = pypdf.PdfReader(io.BytesIO(raw_bytes))
        for page in reader.pages:
            for img_file in getattr(page, "images", []):
                try:
                    pil_img = Image.open(io.BytesIO(img_file.data))
                    ocr_text = pytesseract.image_to_string(pil_img) or ""
                    if ocr_text.strip():
                        text_parts.append(ocr_text.strip())
                except Exception:
                    continue
        if text_parts:
            return {"text": "\n".join(text_parts)}
    except ImportError:
        pass
    except Exception:
        pass

    return {"text": ""}


def _extract_docx_text(file_stream):
    """Extract text from Word (.docx) paragraphs, tables, and headers/footers."""
    if hasattr(file_stream, "seek"):
        file_stream.seek(0)
    try:
        import docx
        doc = docx.Document(file_stream)
        chunks = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_vals = [cell.text.strip() for cell in row.cells if cell.text and cell.text.strip()]
                if row_vals:
                    chunks.append(" | ".join(row_vals))
        for section in doc.sections:
            for p in section.header.paragraphs:
                if p.text and p.text.strip():
                    chunks.append(p.text.strip())
        return {"text": "\n".join(chunks)}
    except ImportError:
        return {"error": "python-docx library not installed. Please run: pip install python-docx"}
    except Exception as e:
        return {"error": f"Failed to parse DOCX file: {str(e)}"}


def extract_text_from_file(file_stream, filename):
    """
    Extracts plain text from an uploaded resume file: PDF (.pdf), Word (.docx), or Text (.txt).
    """
    fname = filename.lower()
    text = ""

    try:
        if fname.endswith(".pdf"):
            pdf_res = _extract_pdf_text(file_stream)
            if "error" in pdf_res:
                return pdf_res
            text = pdf_res.get("text", "")

        elif fname.endswith(".docx"):
            docx_res = _extract_docx_text(file_stream)
            if "error" in docx_res:
                return docx_res
            text = docx_res.get("text", "")

        elif fname.endswith(".txt"):
            try:
                if hasattr(file_stream, "seek"):
                    file_stream.seek(0)
                if hasattr(file_stream, "read"):
                    raw = file_stream.read()
                    text = raw.decode("utf-8", errors="ignore") if isinstance(raw, bytes) else str(raw)
                else:
                    text = str(file_stream)
            except Exception as e:
                return {"error": f"Failed to read TXT file: {str(e)}"}
        else:
            return {"error": "Unsupported file format. Please upload .pdf, .docx, or .txt"}

        text = text.strip()
        if not text:
            return {
                "error": f"'{filename}' appears to be an image-based / Canva-flattened PDF without selectable text. Please export as a text-selectable PDF or Word (.docx), or paste your resume text in Option 2.",
                "error_code": "IMAGE_ONLY_PDF"
            }

        return {"text": text}
    except Exception as e:
        return {"error": f"Error extracting resume text: {str(e)}"}

def _match_skill(skill, text_clean):
    pattern = r'(?<!\w)' + re.escape(skill) + r'(?!\w)'
    return bool(re.search(pattern, text_clean))

def scan_resume(resume_text, target_role="software_engineer"):
    if not resume_text:
        return {"error": "Please provide resume text or upload a resume file."}
        
    text_clean = resume_text.lower()
    
    benchmark = ROLE_BENCHMARKS.get(target_role, ROLE_BENCHMARKS["software_engineer"])
    essential = benchmark["essential_skills"]
    bonus = benchmark["bonus_skills"]
    
    matched_essential = [s for s in essential if _match_skill(s, text_clean)]
    missing_essential = [s for s in essential if s not in matched_essential]
    
    matched_bonus = [s for s in bonus if _match_skill(s, text_clean)]
    
    # Calculate ATS Score (0 to 100)
    # 70% weight on essential skills, 30% weight on bonus skills
    ess_score = (len(matched_essential) / max(1, len(essential))) * 70.0
    bon_score = (len(matched_bonus) / max(1, len(bonus))) * 30.0
    total_ats = round(min(100.0, ess_score + bon_score), 1)
    
    if total_ats >= 80.0:
        status = "Strong Match"
        badge = "success"
    elif total_ats >= 60.0:
        status = "Good Match"
        badge = "primary"
    elif total_ats >= 40.0:
        status = "Moderate Match"
        badge = "warning"
    else:
        status = "Weak Match - Major Gaps"
        badge = "danger"
        
    recommendations = []
    if missing_essential:
        recommendations.append(f"Add projects and clear mentions of missing core requirements: {', '.join(missing_essential[:4])}.")
    if len(matched_bonus) < 2:
        recommendations.append(f"Enhance competitive edge with tooling/framework keywords: {', '.join(bonus[:3])}.")
    recommendations.append("Ensure measurable metrics in bullet points (e.g. 'Improved query latency by 35%').")
    
    return {
        "role_title": benchmark["title"],
        "ats_score": total_ats,
        "status": status,
        "badge": badge,
        "matched_essential": matched_essential,
        "missing_essential": missing_essential,
        "matched_bonus": matched_bonus,
        "recommendations": recommendations
    }
