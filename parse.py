import re
import json
import html
import os
import pypdf
import zipfile
import xml.etree.ElementTree as ET

def extract_pdf_text(file_path):
    if not os.path.exists(file_path):
        return ""
    try:
        reader = pypdf.PdfReader(file_path)
        text = ""
        for page in reader.pages:
            extracted = page.extract_text()
            if extracted:
                text += extracted + "\n"
        return text.strip()
    except Exception as e:
        print(f"Error extracting PDF {file_path}: {e}")
        return ""

def extract_odt_text(file_path):
    if not os.path.exists(file_path):
        return ""
    try:
        with zipfile.ZipFile(file_path) as z:
            content_xml = z.read('content.xml')
            root = ET.fromstring(content_xml)
            texts = []
            for elem in root.iter():
                if elem.tag.endswith('p') or elem.tag.endswith('h'):
                    text = "".join(elem.itertext())
                    if text.strip():
                        texts.append(text.strip())
            return "\n".join(texts)
    except Exception as e:
        print(f"Error extracting ODT {file_path}: {e}")
        return ""

def escape_js_template_literal(text):
    if not text:
        return ""
    text = text.replace("\\", "\\\\")
    text = text.replace("`", "\\`")
    text = text.replace("$", "\\$")
    return text

def parse_user_file(file_path):
    if not os.path.exists(file_path):
        print(f"Error: File {file_path} not found.")
        return []
        
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    # Split content by '<li id="job_'
    job_blocks = content.split('<li id="job_')
    
    offers = []
    
    # The first split part is the header, skip it
    for block in job_blocks[1:]:
        # Get job ID
        id_match = re.match(r'^(\d+)', block)
        if not id_match:
            continue
        job_id = id_match.group(1)
        
        # 1. Title and Detail Link
        title = None
        detail_link = None
        link_match = re.search(r'href="([^"]*/detail-offre/[^"]+)"[^>]*>([^<]+)</a>', block)
        if link_match:
            detail_link = link_match.group(1)
            title = html.unescape(link_match.group(2).strip())
        else:
            # Fallback
            link_match = re.search(r'href="([^"]*/detail-offre/[^"]+)"', block)
            if link_match:
                detail_link = link_match.group(1)
            
            title_match = re.search(r'title="D(?:&eacute;|é)tails de l(?:&#39;|\'|&apos;)offre\s*:\s*([^"]+)"', block)
            if title_match:
                title = html.unescape(title_match.group(1).strip())
                
        # 2. Company
        company = None
        company_match = re.search(r'class="mb-2 ff-gt-pressura-light"[^>]*>\s*<a[^>]*>([^<]+)</a>', block, re.DOTALL)
        if not company_match:
            company_match = re.search(r'class="mb-2 ff-gt-pressura-light"[^>]*>\s*([^\n<]+)', block)
        if company_match:
            company = html.unescape(company_match.group(1).strip())
        else:
            company_match = re.search(r'ff-gt-pressura-light"[^>]*>\s*([^\n<]+)', block)
            if company_match:
                company = html.unescape(company_match.group(1).strip())
            
        # 3. Logo
        logo = None
        logo_match = re.search(r'<img[^>]*class="img-fluid[^"]*"[^>]*src="([^"]+)"', block)
        if logo_match:
            logo = logo_match.group(1)
        else:
            text_logo_match = re.search(r'class="[^"]*text-white bg-ej"[^>]*>\s*([A-Z0-9\s]+?)\s*</div>', block)
            if text_logo_match:
                logo = f"TEXT:{text_logo_match.group(1).strip()}"
            
        # 4. Date published
        published_date = None
        date_match = re.search(r'Publi.*?le\s+(\d{2}/\d{2}/\d{4})', block, re.IGNORECASE)
        if date_match:
            published_date = date_match.group(1)
            
        # 5. Contract
        contract = None
        contract_match = re.search(r'<dt[^>]*>Contrat</dt>\s*<dd[^>]*>(.*?)</dd>', block, re.DOTALL)
        if contract_match:
            contract = html.unescape(contract_match.group(1).strip())
            
        # 6. Location
        location = None
        location_match = re.search(r'<dt[^>]*>Localisation</dt>\s*<dd[^>]*>(.*?)</dd>', block, re.DOTALL)
        if location_match:
            location = html.unescape(location_match.group(1).strip())
            
        # 7. Education Level
        education = None
        education_match = re.search(r'<dt[^>]*>Niveau d.*?</dt>\s*<dd[^>]*>(.*?)</dd>', block, re.DOTALL)
        if education_match:
            education = html.unescape(education_match.group(1).strip())
            
        # 8. Missions / Description
        missions = None
        missions_match = re.search(r'<aside[^>]*class="[^"]*mission-collapse[^"]*"[^>]*>(.*?)</aside>', block, re.DOTALL)
        if missions_match:
            raw_missions = missions_match.group(1)
            raw_missions = re.sub(r'<br\s*/?>', '\n', raw_missions)
            raw_missions = re.sub(r'<li>', '\n- ', raw_missions)
            raw_missions = re.sub(r'<[^>]+>', '', raw_missions)
            missions = html.unescape(raw_missions.strip())
            
        job_url = None
        if detail_link:
            job_url = detail_link if detail_link.startswith("http") else "https://www.engagement-jeunes.com" + detail_link
            
        offers.append({
            "id": job_id,
            "title": title or "Sans Titre",
            "company": company or "Inconnu",
            "logo": logo,
            "published_date": published_date,
            "contract": contract or "N/A",
            "location": location or "Non spécifié",
            "education": education or "Non spécifié",
            "missions": missions or "Aucune description fournie.",
            "url": job_url,
            "isNew": False,
            "isFavorite": False,
            "isApplied": False,
            "isHidden": False
        })
        
    return offers

def generate_data_js(offers, cv_text, lm1_text, lm2_text, output_file):
    offers_json = json.dumps(offers, ensure_ascii=False)
    content = f"""// Database seed injection
const INITIAL_OFFERS = {offers_json};

// Candidate Context Injection
const CV_TEXT = `{cv_text}`;
const LM1_TEXT = `{lm1_text}`;
const LM2_TEXT = `{lm2_text}`;
"""
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Generated data file: {output_file}")

if __name__ == "__main__":
    cv_path = "c:/Users/Quentin/Documents/cdi/tools/engagement-jeunes/CV WAROQUET Quentin Data Engineer.pdf"
    lm1_path = "c:/Users/Quentin/Documents/cdi/tools/engagement-jeunes/lettre_motivation_waroquet_q_mastere.odt"
    lm2_path = "c:/Users/Quentin/Documents/cdi/tools/engagement-jeunes/lettre_motivation_waroquet_q_mastere2.odt"
    
    print("Extracting CV and Cover Letters text...")
    cv_text = escape_js_template_literal(extract_pdf_text(cv_path))
    lm1_text = escape_js_template_literal(extract_odt_text(lm1_path))
    lm2_text = escape_js_template_literal(extract_odt_text(lm2_path))
    print(f"Extracted CV ({len(cv_text)} chars), LM1 ({len(lm1_text)} chars), LM2 ({len(lm2_text)} chars).")

    candidates = [
        "c:/Users/Quentin/Documents/cdi/tools/engagement-jeunes/Engagement Jeunes - Toutes les offres.html",
        "c:/Users/Quentin/Documents/cdi/tools/engagement-jeunes/test.html",
        "c:/Users/Quentin/Documents/cdi/tools/engagement-jeunes/test.txt",
        "c:/Users/Quentin/Documents/cdi/tools/engagement-jeunes/Nouveau Document texte.txt"
    ]
    
    # Start with an empty database by default as requested.
    # Users can import their HTML files via drag-and-drop on the page.
    offers = []
    dest_file = "c:/Users/Quentin/Documents/cdi/tools/engagement-jeunes/data.js"
    print("Starting with an empty offers list.")
    
    print("Generating the data.js file...")
    generate_data_js(offers, cv_text, lm1_text, lm2_text, dest_file)
    print("Done!")
