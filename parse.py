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

def generate_index_html(offers, cv_text, lm1_text, lm2_text, output_file):
    # Serialized offers to embed directly in Javascript
    offers_json = json.dumps(offers, ensure_ascii=False)
    
    html_content = f"""<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Engagement Jeunes - Dashboard d'Offres</title>
    <!-- Inter Google Font -->
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&family=Plus+Jakarta+Sans:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg-base: #080B11;
            --bg-surface: #111827;
            --bg-card: #1F2937;
            --bg-card-hover: #374151;
            --border-color: #374151;
            --border-hover: #4B5563;
            --text-main: #F3F4F6;
            --text-muted: #9CA3AF;
            --text-dark: #6B7280;
            --primary: #6366F1;
            --primary-glow: rgba(99, 102, 241, 0.15);
            --primary-gradient: linear-gradient(135deg, #6366F1 0%, #8B5CF6 100%);
            --accent: #D946EF;
            
            /* Status Colors */
            --color-cdi: #10B981;
            --color-cdd: #3B82F6;
            --color-stage: #F59E0B;
            --color-alternance: #8B5CF6;
            --color-other: #EC4899;
            
            /* UI state colors */
            --color-new: #10B981;
            --color-favorite: #F59E0B;
            --color-applied: #3B82F6;
        }}

        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }}

        body {{
            background-color: var(--bg-base);
            color: var(--text-main);
            font-family: 'Plus Jakarta Sans', sans-serif;
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            overflow-x: hidden;
        }}

        header {{
            background: rgba(17, 24, 39, 0.7);
            backdrop-filter: blur(12px);
            border-bottom: 1px solid var(--border-color);
            position: sticky;
            top: 0;
            z-index: 50;
            padding: 1rem 2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}

        .brand-container {{
            display: flex;
            align-items: center;
            gap: 0.75rem;
        }}

        .brand-logo {{
            width: 2.2rem;
            height: 2.2rem;
            background: var(--primary-gradient);
            border-radius: 0.5rem;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            color: white;
            font-size: 1.2rem;
            box-shadow: 0 0 15px rgba(99, 102, 241, 0.4);
        }}

        .brand-title {{
            font-family: 'Outfit', sans-serif;
            font-size: 1.25rem;
            font-weight: 600;
            background: linear-gradient(to right, #F3F4F6, #D946EF);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}

        /* Import dropzone */
        .import-zone {{
            flex: 0 0 auto;
            border: 2px dashed var(--border-color);
            background: rgba(17, 24, 39, 0.4);
            border-radius: 0.75rem;
            padding: 0.5rem 1.5rem;
            cursor: pointer;
            transition: all 0.2s ease;
            display: flex;
            align-items: center;
            gap: 0.75rem;
            font-size: 0.85rem;
        }}

        .import-zone:hover {{
            border-color: var(--primary);
            background: rgba(99, 102, 241, 0.05);
        }}

        .import-zone input[type="file"] {{
            display: none;
        }}

        .import-icon {{
            font-size: 1.2rem;
            color: var(--primary);
        }}

        .stats-summary {{
            display: flex;
            gap: 1.5rem;
        }}

        .stat-badge {{
            background: rgba(31, 41, 55, 0.6);
            border: 1px solid var(--border-color);
            padding: 0.35rem 0.75rem;
            border-radius: 2rem;
            font-size: 0.8rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }}

        .stat-badge span {{
            font-weight: 700;
            color: var(--primary);
        }}

        .stat-badge.stat-new span {{
            color: var(--color-new);
        }}

        .stat-badge.stat-applied span {{
            color: var(--color-applied);
        }}

        .app-container {{
            display: flex;
            flex: 1;
            position: relative;
            height: calc(100vh - 65px);
            overflow: hidden;
        }}

        /* Sidebar - Filters */
        .sidebar {{
            width: 320px;
            background: var(--bg-surface);
            border-right: 1px solid var(--border-color);
            padding: 1.5rem;
            overflow-y: auto;
            display: flex;
            flex-direction: column;
            gap: 1.5rem;
            flex-shrink: 0;
        }}

        .filter-section {{
            display: flex;
            flex-direction: column;
            gap: 0.5rem;
        }}

        .filter-section label {{
            font-size: 0.8rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: var(--text-muted);
        }}

        .input-text {{
            width: 100%;
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 0.5rem;
            padding: 0.65rem 0.85rem;
            color: var(--text-main);
            font-family: inherit;
            font-size: 0.9rem;
            transition: all 0.2s ease;
        }}

        .input-text:focus {{
            outline: none;
            border-color: var(--primary);
            box-shadow: 0 0 0 2px var(--primary-glow);
        }}

        .keywords-hint {{
            font-size: 0.75rem;
            color: var(--text-dark);
            margin-top: 0.25rem;
        }}

        .contract-list {{
            display: flex;
            flex-direction: column;
            gap: 0.5rem;
            max-height: 200px;
            overflow-y: auto;
            padding-right: 0.25rem;
        }}

        .contract-item {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            font-size: 0.85rem;
            cursor: pointer;
        }}

        .checkbox-container {{
            display: flex;
            align-items: center;
            gap: 0.5rem;
            user-select: none;
        }}

        .checkbox-container input {{
            width: 1rem;
            height: 1rem;
            accent-color: var(--primary);
            cursor: pointer;
        }}

        .contract-count {{
            font-size: 0.75rem;
            color: var(--text-muted);
            background: rgba(31, 41, 55, 0.8);
            padding: 0.1rem 0.4rem;
            border-radius: 0.5rem;
        }}

        /* Main Content */
        .main-content {{
            flex: 1;
            display: flex;
            flex-direction: column;
            background: var(--bg-base);
            overflow: hidden;
        }}

        /* Toolbar */
        .toolbar {{
            background: rgba(17, 24, 39, 0.4);
            border-bottom: 1px solid var(--border-color);
            padding: 0.75rem 1.5rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 1rem;
            flex-wrap: wrap;
        }}

        .toolbar-left {{
            display: flex;
            align-items: center;
            gap: 0.5rem;
            flex-wrap: wrap;
        }}

        .tab-btn {{
            background: transparent;
            border: 1px solid transparent;
            color: var(--text-muted);
            padding: 0.4rem 0.85rem;
            border-radius: 0.5rem;
            font-family: inherit;
            font-size: 0.85rem;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.2s ease;
            display: flex;
            align-items: center;
            gap: 0.4rem;
        }}

        .tab-btn:hover {{
            background: rgba(31, 41, 55, 0.5);
            color: var(--text-main);
        }}

        .tab-btn.active {{
            background: var(--bg-card);
            border-color: var(--border-color);
            color: var(--text-main);
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}

        .toolbar-right {{
            display: flex;
            align-items: center;
            gap: 0.75rem;
        }}

        .sort-select {{
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 0.5rem;
            padding: 0.4rem 0.75rem;
            color: var(--text-main);
            font-family: inherit;
            font-size: 0.85rem;
            cursor: pointer;
        }}

        .sort-select:focus {{
            outline: none;
            border-color: var(--primary);
        }}

        .btn-action-global {{
            background: rgba(31, 41, 55, 0.6);
            border: 1px solid var(--border-color);
            color: var(--text-muted);
            padding: 0.4rem 0.75rem;
            border-radius: 0.5rem;
            font-family: inherit;
            font-size: 0.85rem;
            cursor: pointer;
            transition: all 0.2s ease;
        }}

        .btn-action-global:hover {{
            border-color: var(--primary);
            color: var(--text-main);
        }}

        #btn-clear-db:hover {{
            border-color: #EF4444 !important;
            color: #F87171 !important;
            background: rgba(239, 68, 68, 0.15) !important;
        }}

        /* Recherches Sauvegardées */
        .saved-searches-list {{
            display: flex;
            flex-direction: column;
            gap: 0.4rem;
            margin-top: 0.25rem;
            max-height: 180px;
            overflow-y: auto;
            padding-right: 0.25rem;
        }}

        .saved-search-item {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            background: rgba(31, 41, 55, 0.4);
            border: 1px solid var(--border-color);
            border-radius: 0.35rem;
            padding: 0.35rem 0.65rem;
            font-size: 0.8rem;
            transition: all 0.2s ease;
            cursor: pointer;
        }}

        .saved-search-item:hover {{
            border-color: var(--primary);
            background: rgba(99, 102, 241, 0.05);
        }}

        .saved-search-name {{
            font-weight: 500;
            color: var(--text-main);
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            flex: 1;
            padding-right: 0.5rem;
        }}

        .btn-delete-search {{
            background: transparent;
            border: none;
            color: var(--text-muted);
            cursor: pointer;
            font-size: 1rem;
            line-height: 1;
            display: flex;
            align-items: center;
            justify-content: center;
            width: 1.2rem;
            height: 1.2rem;
            border-radius: 0.25rem;
            transition: all 0.2s ease;
        }}

        .btn-delete-search:hover {{
            background: rgba(239, 68, 68, 0.15);
            color: #EF4444;
        }}

        /* Assistant IA Gemini */
        .gemini-key-missing-alert {{
            background: rgba(245, 158, 11, 0.08);
            border: 1px dashed rgba(245, 158, 11, 0.3);
            border-radius: 0.5rem;
            padding: 0.75rem;
            margin-top: 0.5rem;
            margin-bottom: 1rem;
        }}

        .gemini-output-box {{
            background: rgba(31, 41, 55, 0.6);
            border: 1px solid var(--border-color);
            border-radius: 0.5rem;
            padding: 1rem;
            max-height: 400px;
            overflow-y: auto;
            position: relative;
        }}

        .gemini-loading-spinner {{
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: 0.75rem;
            padding: 2rem 1rem;
            color: var(--text-muted);
        }}

        .spinner {{
            width: 32px;
            height: 32px;
            border: 3px solid rgba(99, 102, 241, 0.1);
            border-radius: 50%;
            border-top-color: var(--primary);
            animation: spin 1s ease-in-out infinite;
        }}

        @keyframes spin {{
            to {{ transform: rotate(360deg); }}
        }}

        .gemini-output-content {{
            font-size: 0.85rem;
            line-height: 1.5;
            color: var(--text-main);
        }}

        .gemini-output-content h4 {{
            color: var(--primary);
            font-size: 0.95rem;
            margin-top: 1rem;
            margin-bottom: 0.5rem;
            font-weight: 600;
            border-bottom: 1px solid rgba(99, 102, 241, 0.2);
            padding-bottom: 0.25rem;
        }}

        .gemini-output-content p {{
            margin-bottom: 0.75rem;
        }}

        .gemini-output-content ul {{
            margin-bottom: 0.75rem;
            padding-left: 1.25rem;
        }}

        .gemini-output-content li {{
            margin-bottom: 0.3rem;
        }}

        .gemini-badge {{
            display: inline-block;
            padding: 0.25rem 0.6rem;
            border-radius: 0.25rem;
            font-size: 0.75rem;
            font-weight: 700;
            text-transform: uppercase;
            margin-bottom: 0.75rem;
        }}

        .gemini-badge-green {{
            background: rgba(16, 185, 129, 0.15);
            border: 1px solid #10B981;
            color: #10B981;
        }}

        .gemini-badge-orange {{
            background: rgba(245, 158, 11, 0.15);
            border: 1px solid #F59E0B;
            color: #F59E0B;
        }}

        .gemini-badge-red {{
            background: rgba(239, 68, 68, 0.15);
            border: 1px solid #EF4444;
            color: #EF4444;
        }}

        /* Offers List */
        .offers-scroll-container {{
            flex: 1;
            overflow-y: auto;
            padding: 1.5rem;
        }}

        .offers-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(360px, 1fr));
            gap: 1.5rem;
            max-width: 1400px;
            margin: 0 auto;
        }}

        .empty-state {{
            grid-column: 1 / -1;
            text-align: center;
            padding: 4rem 2rem;
            color: var(--text-muted);
        }}

        .empty-state h3 {{
            font-size: 1.25rem;
            font-weight: 600;
            color: var(--text-main);
            margin-bottom: 0.5rem;
        }}

        /* Job Card */
        .job-card {{
            background: var(--bg-surface);
            border: 1px solid var(--border-color);
            border-radius: 0.75rem;
            display: flex;
            flex-direction: column;
            position: relative;
            transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
            overflow: hidden;
        }}

        .job-card:hover {{
            transform: translateY(-2px);
            border-color: var(--border-hover);
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.3), 0 0 1px 1px rgba(99, 102, 241, 0.1);
        }}

        .job-card.is-hidden {{
            opacity: 0.4;
        }}

        .card-header {{
            padding: 1.25rem;
            display: flex;
            gap: 1rem;
            align-items: flex-start;
            border-bottom: 1px solid rgba(55, 65, 81, 0.4);
            background: rgba(31, 41, 55, 0.2);
        }}

        .company-logo {{
            width: 3.5rem;
            height: 3.5rem;
            background: white;
            border-radius: 0.5rem;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 0.25rem;
            overflow: hidden;
            flex-shrink: 0;
            box-shadow: 0 2px 8px rgba(0,0,0,0.15);
        }}

        .company-logo img {{
            max-width: 100%;
            max-height: 100%;
            object-fit: contain;
        }}

        .company-logo-text {{
            width: 3.5rem;
            height: 3.5rem;
            background: var(--primary-gradient);
            color: white;
            border-radius: 0.5rem;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            font-size: 1.25rem;
            flex-shrink: 0;
            box-shadow: 0 2px 8px rgba(99, 102, 241, 0.2);
            text-transform: uppercase;
        }}

        .header-info {{
            flex: 1;
            min-width: 0;
        }}

        .company-name {{
            font-size: 0.8rem;
            font-weight: 700;
            color: var(--primary);
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 0.25rem;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }}

        .job-title {{
            font-size: 1rem;
            font-weight: 600;
            color: var(--text-main);
            line-height: 1.35;
            cursor: pointer;
            display: -webkit-box;
            -webkit-line-clamp: 2;
            -webkit-box-orient: vertical;
            overflow: hidden;
        }}

        .job-title:hover {{
            color: var(--primary);
            text-decoration: underline;
        }}

        .card-body {{
            padding: 1.25rem;
            flex: 1;
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }}

        .badges-row {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
        }}

        .badge {{
            padding: 0.25rem 0.6rem;
            border-radius: 0.25rem;
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.025em;
            display: flex;
            align-items: center;
            gap: 0.35rem;
        }}

        .badge-contract {{
            background: rgba(31, 41, 55, 0.8);
            border: 1px solid var(--border-color);
        }}
        
        .badge-contract.CDI {{ border-color: var(--color-cdi); color: var(--color-cdi); background: rgba(16, 185, 129, 0.06); }}
        .badge-contract.CDD {{ border-color: var(--color-cdd); color: var(--color-cdd); background: rgba(59, 130, 246, 0.06); }}
        .badge-contract[class*="Stage"] {{ border-color: var(--color-stage); color: var(--color-stage); background: rgba(245, 158, 11, 0.06); }}
        .badge-contract[class*="apprentissage"], .badge-contract[class*="alternance"], .badge-contract[class*="professionnalisation"] {{ border-color: var(--color-alternance); color: var(--color-alternance); background: rgba(139, 92, 246, 0.06); }}

        .badge-location {{
            background: rgba(31, 41, 55, 0.8);
            border: 1px solid var(--border-color);
            color: var(--text-muted);
        }}

        .badge-education {{
            background: rgba(31, 41, 55, 0.8);
            border: 1px solid var(--border-color);
            color: var(--text-muted);
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            max-width: 180px;
        }}

        .mission-snippet {{
            font-size: 0.85rem;
            color: var(--text-muted);
            line-height: 1.5;
            display: -webkit-box;
            -webkit-line-clamp: 3;
            -webkit-box-orient: vertical;
            overflow: hidden;
            flex: 1;
        }}

        .card-footer {{
            padding: 0.75rem 1.25rem;
            border-top: 1px solid rgba(55, 65, 81, 0.4);
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: rgba(17, 24, 39, 0.2);
        }}

        .published-date {{
            font-size: 0.75rem;
            color: var(--text-dark);
        }}

        .card-actions {{
            display: flex;
            gap: 0.25rem;
        }}

        .btn-icon {{
            width: 2.2rem;
            height: 2.2rem;
            border-radius: 0.5rem;
            border: 1px solid transparent;
            background: transparent;
            color: var(--text-muted);
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1rem;
            transition: all 0.2s ease;
        }}

        .btn-icon:hover {{
            background: rgba(31, 41, 55, 0.8);
            color: var(--text-main);
        }}

        .btn-icon.action-favorite:hover, .btn-icon.action-favorite.active {{
            color: var(--color-favorite);
            background: rgba(245, 158, 11, 0.08);
            border-color: rgba(245, 158, 11, 0.2);
        }}

        .btn-icon.action-applied:hover, .btn-icon.action-applied.active {{
            color: var(--color-applied);
            background: rgba(59, 130, 246, 0.08);
            border-color: rgba(59, 130, 246, 0.2);
        }}

        .btn-icon.action-hide:hover, .btn-icon.action-hide.active {{
            color: var(--accent);
            background: rgba(217, 70, 239, 0.08);
            border-color: rgba(217, 70, 239, 0.2);
        }}

        /* State badges on card */
        .card-status-badges {{
            position: absolute;
            top: 0.75rem;
            right: 0.75rem;
            display: flex;
            flex-direction: column;
            gap: 0.25rem;
            pointer-events: none;
            z-index: 10;
        }}

        .status-pill {{
            font-size: 0.65rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            padding: 0.15rem 0.4rem;
            border-radius: 0.25rem;
            color: white;
            box-shadow: 0 2px 4px rgba(0,0,0,0.2);
        }}

        .status-pill.pill-new {{
            background: var(--color-new);
            animation: pulse-green 2s infinite;
        }}

        .status-pill.pill-favorite {{
            background: var(--color-favorite);
        }}

        .status-pill.pill-applied {{
            background: var(--color-applied);
        }}

        @keyframes pulse-green {{
            0% {{ box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7); }}
            70% {{ box-shadow: 0 0 0 6px rgba(16, 185, 129, 0); }}
            100% {{ box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }}
        }}

        /* Highlight classes */
        mark.hl-impose {{
            background: rgba(16, 185, 129, 0.25);
            color: #10B981;
            padding: 0 0.1rem;
            border-radius: 0.15rem;
            border-bottom: 2px solid #10B981;
        }}

        /* Drawer / Side panel */
        .drawer-backdrop {{
            position: fixed;
            top: 0;
            left: 0;
            width: 100vw;
            height: 100vh;
            background: rgba(0,0,0,0.6);
            backdrop-filter: blur(4px);
            z-index: 100;
            opacity: 0;
            pointer-events: none;
            transition: opacity 0.3s ease;
        }}

        .drawer-backdrop.open {{
            opacity: 1;
            pointer-events: auto;
        }}

        .drawer {{
            position: fixed;
            top: 0;
            right: -600px;
            width: 580px;
            max-width: 90vw;
            height: 100vh;
            background: var(--bg-surface);
            border-left: 1px solid var(--border-color);
            box-shadow: -10px 0 30px rgba(0,0,0,0.5);
            z-index: 101;
            display: flex;
            flex-direction: column;
            transition: right 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }}

        .drawer.open {{
            right: 0;
        }}

        .drawer-header {{
            padding: 1.5rem;
            border-bottom: 1px solid var(--border-color);
            background: rgba(31, 41, 55, 0.3);
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }}

        .drawer-header-top {{
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
        }}

        .drawer-company-logo {{
            width: 4rem;
            height: 4rem;
            background: white;
            border-radius: 0.5rem;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 0.25rem;
            box-shadow: 0 2px 10px rgba(0,0,0,0.15);
        }}

        .drawer-company-logo img {{
            max-width: 100%;
            max-height: 100%;
            object-fit: contain;
        }}

        .btn-close {{
            background: rgba(31, 41, 55, 0.6);
            border: 1px solid var(--border-color);
            color: var(--text-muted);
            width: 2.2rem;
            height: 2.2rem;
            border-radius: 0.5rem;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.25rem;
            transition: all 0.2s ease;
        }}

        .btn-close:hover {{
            background: var(--primary-gradient);
            color: white;
            border-color: transparent;
        }}

        .drawer-title {{
            font-size: 1.25rem;
            font-weight: 700;
            color: var(--text-main);
            line-height: 1.35;
        }}

        .drawer-company {{
            font-size: 0.9rem;
            font-weight: 600;
            color: var(--primary);
            text-transform: uppercase;
        }}

        .drawer-badges {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
            margin-top: 0.25rem;
        }}

        .drawer-body {{
            flex: 1;
            overflow-y: auto;
            padding: 1.5rem;
            display: flex;
            flex-direction: column;
            gap: 1.5rem;
        }}

        .drawer-section {{
            display: flex;
            flex-direction: column;
            gap: 0.75rem;
        }}

        .drawer-section h3 {{
            font-size: 1rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: var(--text-muted);
            border-left: 3px solid var(--primary);
            padding-left: 0.5rem;
        }}

        .drawer-content-text {{
            font-size: 0.9rem;
            color: var(--text-main);
            line-height: 1.6;
            white-space: pre-wrap;
        }}

        .drawer-footer {{
            padding: 1.25rem 1.5rem;
            border-top: 1px solid var(--border-color);
            background: rgba(17, 24, 39, 0.4);
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 1rem;
        }}

        .btn-apply {{
            flex: 1;
            background: var(--primary-gradient);
            color: white;
            text-decoration: none;
            padding: 0.75rem 1.5rem;
            border-radius: 0.5rem;
            font-weight: 600;
            font-size: 0.9rem;
            text-align: center;
            box-shadow: 0 4px 15px rgba(99, 102, 241, 0.3);
            transition: all 0.2s ease;
        }}

        .btn-apply:hover {{
            box-shadow: 0 6px 20px rgba(99, 102, 241, 0.5);
            transform: translateY(-1px);
        }}

        .drawer-actions {{
            display: flex;
            gap: 0.5rem;
        }}

        /* Scrollbars customization */
        ::-webkit-scrollbar {{
            width: 8px;
            height: 8px;
        }}

        ::-webkit-scrollbar-track {{
            background: var(--bg-base);
        }}

        ::-webkit-scrollbar-thumb {{
            background: var(--border-color);
            border-radius: 0.25rem;
        }}

        ::-webkit-scrollbar-thumb:hover {{
            background: var(--border-hover);
        }}
    </style>
</head>
<body>
    <header>
        <div class="brand-container">
            <div class="brand-logo">EJ</div>
            <div class="brand-title">Engagement Jeunes - Dashboard</div>
        </div>
        
        <div class="stats-summary">
            <div class="stat-badge stat-total">Total: <span id="stat-total-val">0</span></div>
            <div class="stat-badge stat-new">Nouveaux: <span id="stat-new-val">0</span></div>
            <div class="stat-badge stat-applied">Postulés: <span id="stat-applied-val">0</span></div>
            <div class="stat-badge stat-filtered" style="border-color: var(--primary); background: rgba(99, 102, 241, 0.1);">Résultats: <span id="stat-filtered-val">0</span></div>
        </div>

        <label class="import-zone" id="drop-zone">
            <svg class="import-icon" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="17 8 12 3 7 8"></polyline><line x1="12" y1="3" x2="12" y2="15"></line></svg>
            <div class="import-text" id="import-text-label">Glissez ou cliquez pour importer un HTML</div>
            <input type="file" id="file-input" accept=".html,.txt">
        </label>
    </header>

    <div class="app-container">
        <!-- Sidebar - Filters -->
        <aside class="sidebar">
            <div class="filter-section">
                <label>Recherches Sauvegardées</label>
                <div class="saved-searches-list" id="saved-searches-list">
                    <!-- Chargé dynamiquement -->
                </div>
                <button class="btn-action-global" style="margin-top: 0.5rem; width: 100%;" id="btn-save-current-search">Sauvegarder la recherche</button>
            </div>

            <div class="filter-section">
                <label for="search-input">Recherche globale</label>
                <input type="text" id="search-input" class="input-text" placeholder="Titre, entreprise, missions...">
            </div>

            <div class="filter-section">
                <label for="impose-input">Mots-clés requis (Imposer)</label>
                <input type="text" id="impose-input" class="input-text" placeholder="Ex: data, python, dev">
                <p class="keywords-hint">Séparez par des virgules. L'offre doit contenir TOUS ces mots.</p>
            </div>

            <div class="filter-section">
                <label for="exclude-input">Mots-clés à exclure</label>
                <input type="text" id="exclude-input" class="input-text" placeholder="Ex: senior, stage, consulting">
                <p class="keywords-hint">Séparez par des virgules. L'offre ne doit contenir AUCUN de ces mots.</p>
            </div>

            <div class="filter-section">
                <label for="location-input">Localisation</label>
                <input type="text" id="location-input" class="input-text" placeholder="Ex: Paris, 92, Lyon">
            </div>

            <div class="filter-section">
                <label>Types de Contrat</label>
                <div class="contract-list" id="contract-filter-list">
                    <!-- Loaded dynamically -->
                </div>
            </div>
        </aside>

        <!-- Main Content area -->
        <main class="main-content">
            <!-- Toolbar -->
            <div class="toolbar">
                <div class="toolbar-left">
                    <button class="tab-btn active" data-tab="all" id="tab-all">Toutes</button>
                    <button class="tab-btn" data-tab="new" id="tab-new">Non lues</button>
                    <button class="tab-btn" data-tab="favorite" id="tab-fav">Favoris</button>
                    <button class="tab-btn" data-tab="applied" id="tab-app">Postulées</button>
                    <button class="tab-btn" data-tab="hidden" id="tab-hid">Masquées</button>
                </div>
                <div class="toolbar-right">
                    <button class="btn-action-global" id="btn-mark-all-read">Tout marquer comme lu</button>
                    <button class="btn-action-global" id="btn-export-backup">Exporter Sauvegarde</button>
                    <button class="btn-action-global" id="btn-clear-db" style="background: rgba(239, 68, 68, 0.1); border-color: rgba(239, 68, 68, 0.2); color: #F87171;">Vider la base</button>
                    <select class="sort-select" id="sort-select">
                        <option value="date-desc">Plus récent d'abord</option>
                        <option value="date-asc">Plus ancien d'abord</option>
                        <option value="title-asc">Titre A-Z</option>
                        <option value="company-asc">Entreprise A-Z</option>
                    </select>
                </div>
            </div>

            <!-- Offers scroll container -->
            <div class="offers-scroll-container">
                <div class="offers-grid" id="offers-grid">
                    <!-- Rendered dynamically -->
                </div>
            </div>
        </main>
    </div>

    <!-- Drawer details -->
    <div class="drawer-backdrop" id="drawer-backdrop"></div>
    <div class="drawer" id="drawer">
        <div class="drawer-header">
            <div class="drawer-header-top">
                <div class="drawer-company-logo" id="drawer-logo-container"></div>
                <button class="btn-close" id="drawer-close-btn">&times;</button>
            </div>
            <div>
                <span class="drawer-company" id="drawer-company-name">ENTREPRISE</span>
                <h2 class="drawer-title" id="drawer-job-title">Titre de l'offre d'emploi</h2>
                <div class="drawer-badges" id="drawer-badges-container"></div>
            </div>
        </div>
        <div class="drawer-body">
            <div class="drawer-section">
                <h3>Description de la mission</h3>
                <div class="drawer-content-text" id="drawer-description">
                    Contenu complet de l'offre...
                </div>
            </div>

            <div class="drawer-section" style="border-top: 1px solid var(--border-color); padding-top: 1.5rem; margin-top: 1.5rem;">
                <h3 style="display: flex; align-items: center; gap: 0.5rem; color: var(--accent);">
                    <span>⚡</span> Assistant IA Gemini
                </h3>
                
                <!-- Alert Key Missing -->
                <div class="gemini-key-missing-alert" id="gemini-key-alert">
                    <p style="font-size: 0.8rem; color: var(--text-muted); margin-bottom: 0.75rem; line-height: 1.4;">
                        Pour analyser cette offre et rédiger une lettre de motivation, entrez votre clé d'API Gemini gratuite (disponible sur <a href="https://aistudio.google.com/" target="_blank" style="color: var(--primary); text-decoration: underline; font-weight: 500;">Google AI Studio</a>) :
                    </p>
                    <div style="display: flex; gap: 0.5rem;">
                        <input type="password" id="gemini-api-key-input" class="input-text" style="font-size: 0.8rem; padding: 0.4rem; flex: 1;" placeholder="Clé API AI Studio (AIzaSy...)">
                        <button class="btn-action-global" style="white-space: nowrap; padding: 0.4rem 0.8rem;" id="btn-save-gemini-key">Enregistrer</button>
                    </div>
                </div>

                <!-- Gemini Actions & Output -->
                <div class="gemini-actions-container" id="gemini-actions-container" style="display: none;">
                    <div style="display: flex; gap: 0.5rem; align-items: center; margin-bottom: 0.75rem;">
                        <label for="gemini-model-select" style="font-size: 0.75rem; color: var(--text-muted); white-space: nowrap;">Modèle IA :</label>
                        <select id="gemini-model-select" class="sort-select" style="flex: 1; font-size: 0.75rem; padding: 0.25rem 0.5rem; height: auto;">
                            <!-- Gemini 3.x series -->
                            <option value="gemini-3.5-flash" selected>Gemini 3.5 Flash (Recommandé)</option>
                            <option value="gemini-3-flash">Gemini 3 Flash (Rapide)</option>
                            <option value="gemini-3.1-flash-lite">Gemini 3.1 Flash Lite</option>
                            <option value="gemini-3.1-pro-preview">Gemini 3.1 Pro (Précis)</option>
                            
                            <!-- Gemini 2.5 series -->
                            <option value="gemini-2.5-flash">Gemini 2.5 Flash</option>
                            <option value="gemini-2.5-pro">Gemini 2.5 Pro</option>
                            <option value="gemini-2.5-flash-lite">Gemini 2.5 Flash Lite</option>
                            
                            <!-- Gemma 4 open models -->
                            <option value="gemma-4-31b">Gemma 4 31B Dense</option>
                            <option value="gemma-4-12b">Gemma 4 12B</option>
                            <option value="gemma-4-26b">Gemma 4 26B MoE</option>
                        </select>
                        <button class="btn-action-global" style="font-size: 0.75rem; padding: 0.25rem 0.5rem;" id="btn-change-api-key" title="Changer la clé API">🔑 Clé</button>
                    </div>

                    <div style="display: flex; gap: 0.75rem; margin-bottom: 1rem;">
                        <button class="btn-action-global" style="flex: 1; display: flex; align-items: center; justify-content: center; gap: 0.4rem; padding: 0.5rem;" id="btn-gemini-analyze">
                            <span>🧠</span> Analyser l'offre
                        </button>
                        <button class="btn-action-global" style="flex: 1; display: flex; align-items: center; justify-content: center; gap: 0.4rem; padding: 0.5rem;" id="btn-gemini-write-lm">
                            <span>📝</span> Rédiger la lettre
                        </button>
                    </div>

                    <div class="gemini-output-box" id="gemini-output-box" style="display: none;">
                        <div class="gemini-loading-spinner" id="gemini-loading" style="display: none;">
                            <div class="spinner"></div>
                            <span style="font-size: 0.8rem; font-weight: 500;">Analyse par l'IA en cours...</span>
                        </div>
                        <div class="gemini-output-content" id="gemini-output-content">
                            <!-- Contenu injecté dynamiquement -->
                        </div>
                    </div>
                </div>
            </div>
        </div>
        <div class="drawer-footer">
            <a href="#" target="_blank" class="btn-apply" id="drawer-apply-link">Postuler sur Engagement Jeunes</a>
            <div class="drawer-actions">
                <button class="btn-icon action-favorite" id="drawer-fav-btn" title="Favori">★</button>
                <button class="btn-icon action-applied" id="drawer-app-btn" title="Postulé">✔</button>
                <button class="btn-icon action-hide" id="drawer-hide-btn" title="Masquer">🗑</button>
            </div>
        </div>
    </div>

    <script>
        // Database seed injection
        const INITIAL_OFFERS = {offers_json};

        // Candidate Context Injection
        const CV_TEXT = `{cv_text}`;
        const LM1_TEXT = `{lm1_text}`;
        const LM2_TEXT = `{lm2_text}`;

        // State variables
        let offers = [];
        let savedSearches = [];
        let activeTab = 'all'; // all, new, favorite, applied, hidden
        let selectedContracts = new Set();
        let selectedJob = null;

        // Normalization helper for accent-insensitive search
        function normalizeText(text) {{
            if (!text) return '';
            return text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
        }}

        // Initialize App
        function init() {{
            // Load from LocalStorage or seed with INITIAL_OFFERS
            const stored = localStorage.getItem('ej_offers');
            if (stored) {{
                try {{
                    offers = JSON.parse(stored);
                }} catch(e) {{
                    console.error("Error parsing LocalStorage ej_offers, resetting to seed", e);
                    offers = [...INITIAL_OFFERS];
                }}
            }} else {{
                offers = [...INITIAL_OFFERS];
                saveToStorage();
            }}

            // Load saved searches
            const storedSearches = localStorage.getItem('ej_saved_searches');
            if (storedSearches) {{
                try {{
                    savedSearches = JSON.parse(storedSearches);
                }} catch(e) {{
                    console.error("Error parsing LocalStorage ej_saved_searches", e);
                    savedSearches = [];
                }}
            }}

            // Setup listeners
            setupEventListeners();
            
            // Render contract filter checklist & UI
            buildContractFilter();
            renderSavedSearches();
            render();
        }}

        function saveToStorage() {{
            localStorage.setItem('ej_offers', JSON.stringify(offers));
            updateHeaderStats();
        }}

        function updateHeaderStats() {{
            document.getElementById('stat-total-val').textContent = offers.filter(o => !o.isHidden).length;
            document.getElementById('stat-new-val').textContent = offers.filter(o => o.isNew && !o.isHidden).length;
            document.getElementById('stat-applied-val').textContent = offers.filter(o => o.isApplied && !o.isHidden).length;
        }}

        function setupEventListeners() {{
            // Saved searches button
            document.getElementById('btn-save-current-search').addEventListener('click', saveCurrentSearch);

            // Gemini API Key & actions
            document.getElementById('btn-save-gemini-key').addEventListener('click', () => {{
                const val = document.getElementById('gemini-api-key-input').value.trim();
                if (val) {{
                    localStorage.setItem('ej_gemini_key', val);
                    checkGeminiKey();
                }}
            }});
            document.getElementById('gemini-model-select').addEventListener('change', (e) => {{
                localStorage.setItem('ej_gemini_model', e.target.value);
            }});
            document.getElementById('btn-change-api-key').addEventListener('click', () => {{
                const val = prompt("Saisir votre nouvelle clé API Gemini :");
                if (val !== null && val.trim() !== '') {{
                    localStorage.setItem('ej_gemini_key', val.trim());
                    checkGeminiKey();
                }}
            }});
            document.getElementById('btn-gemini-analyze').addEventListener('click', runGeminiAnalysis);
            document.getElementById('btn-gemini-write-lm').addEventListener('click', runGeminiCoverLetter);

            // Sidebar Inputs
            document.getElementById('search-input').addEventListener('input', render);
            document.getElementById('impose-input').addEventListener('input', render);
            document.getElementById('exclude-input').addEventListener('input', render);
            document.getElementById('location-input').addEventListener('input', render);
            
            // Sort
            document.getElementById('sort-select').addEventListener('change', render);

            // Tabs/Toolbar
            document.querySelectorAll('.tab-btn').forEach(btn => {{
                btn.addEventListener('click', (e) => {{
                    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
                    btn.classList.add('active');
                    activeTab = btn.dataset.tab;
                    render();
                }});
            }});

            // Global Actions
            document.getElementById('btn-mark-all-read').addEventListener('click', () => {{
                offers.forEach(o => o.isNew = false);
                saveToStorage();
                render();
            }});

            document.getElementById('btn-export-backup').addEventListener('click', exportBackup);
            document.getElementById('btn-clear-db').addEventListener('click', () => {{
                if (confirm("Êtes-vous sûr de vouloir vider TOUTES les offres de la base ? Cette action est irréversible (sauf si vous avez une sauvegarde).")) {{
                    offers = [];
                    saveToStorage();
                    buildContractFilter();
                    render();
                }}
            }});

            // Drawer Close
            document.getElementById('drawer-close-btn').addEventListener('click', closeDrawer);
            document.getElementById('drawer-backdrop').addEventListener('click', closeDrawer);

            // Drawer offer status buttons
            document.getElementById('drawer-fav-btn').addEventListener('click', () => {{
                if (selectedJob) {{
                    toggleStatus(selectedJob.id, 'isFavorite');
                    updateDrawerButtons();
                }}
            }});
            document.getElementById('drawer-app-btn').addEventListener('click', () => {{
                if (selectedJob) {{
                    toggleStatus(selectedJob.id, 'isApplied');
                    updateDrawerButtons();
                }}
            }});
            document.getElementById('drawer-hide-btn').addEventListener('click', () => {{
                if (selectedJob) {{
                    toggleStatus(selectedJob.id, 'isHidden');
                    closeDrawer();
                }}
            }});

            // Import File Handler
            const fileInput = document.getElementById('file-input');
            fileInput.addEventListener('change', handleFileSelect);

            const dropZone = document.getElementById('drop-zone');
            dropZone.addEventListener('dragover', (e) => {{
                e.preventDefault();
                dropZone.style.borderColor = 'var(--primary)';
                dropZone.style.background = 'rgba(99, 102, 241, 0.1)';
            }});
            dropZone.addEventListener('dragleave', () => {{
                dropZone.style.borderColor = 'var(--border-color)';
                dropZone.style.background = 'rgba(17, 24, 39, 0.4)';
            }});
            dropZone.addEventListener('drop', (e) => {{
                e.preventDefault();
                dropZone.style.borderColor = 'var(--border-color)';
                dropZone.style.background = 'rgba(17, 24, 39, 0.4)';
                
                if (e.dataTransfer.files.length > 0) {{
                    const file = e.dataTransfer.files[0];
                    processImportFile(file);
                }}
            }});
        }}

        // Extract contract types & build filters sidebar
        function buildContractFilter() {{
            const contractCounts = {{}};
            offers.forEach(o => {{
                if (!o.isHidden) {{
                    const key = o.contract || 'N/A';
                    contractCounts[key] = (contractCounts[key] || 0) + 1;
                }}
            }});

            const container = document.getElementById('contract-filter-list');
            container.innerHTML = '';
            
            // Sort by count descending
            const sortedContracts = Object.keys(contractCounts).sort((a,b) => contractCounts[b] - contractCounts[a]);

            sortedContracts.forEach(contract => {{
                const item = document.createElement('div');
                item.className = 'contract-item';
                
                const checkboxLabel = document.createElement('label');
                checkboxLabel.className = 'checkbox-container';
                
                const checkbox = document.createElement('input');
                checkbox.type = 'checkbox';
                checkbox.value = contract;
                checkbox.checked = selectedContracts.has(contract);
                checkbox.addEventListener('change', (e) => {{
                    if (e.target.checked) {{
                        selectedContracts.add(contract);
                    }} else {{
                        selectedContracts.delete(contract);
                    }}
                    render();
                }});

                checkboxLabel.appendChild(checkbox);
                checkboxLabel.appendChild(document.createTextNode(contract));
                
                const countBadge = document.createElement('span');
                countBadge.className = 'contract-count';
                countBadge.textContent = contractCounts[contract];

                item.appendChild(checkboxLabel);
                item.appendChild(countBadge);
                container.appendChild(item);
            }});
        }}

        // Dynamic HTML Parser (JS DOMParser)
        function parseHTMLContent(htmlText) {{
            const parser = new DOMParser();
            const doc = parser.parseFromString(htmlText, "text/html");
            const jobElements = doc.querySelectorAll('li[id^="job_"]');
            const parsedJobs = [];

            jobElements.forEach(el => {{
                const id = el.id.replace('job_', '');
                
                // Title and Detail Link
                const titleLink = el.querySelector('h2 a[href*="/detail-offre/"]');
                const title = titleLink ? titleLink.textContent.trim() : '';
                const detailLink = titleLink ? titleLink.getAttribute('href') : '';
                
                // Company
                const companyLink = el.querySelector('.ff-gt-pressura-light a');
                const company = companyLink ? companyLink.textContent.trim() : '';
                const companyText = el.querySelector('.ff-gt-pressura-light');
                const companyName = company || (companyText ? companyText.textContent.trim() : '');

                // Logo
                const img = el.querySelector('img');
                let logo = img ? img.getAttribute('src') : '';
                if (!logo) {{
                    const textLogoDiv = el.querySelector('div[class*="text-white bg-ej"]');
                    if (textLogoDiv) {{
                        logo = 'TEXT:' + textLogoDiv.textContent.trim();
                    }}
                }}

                // Date
                let publishedDate = '';
                const paragraphs = el.querySelectorAll('p');
                for (const p of paragraphs) {{
                    if (p.textContent.includes('Publi')) {{
                        const match = p.textContent.match(/(\d{{2}}\/\d{{2}}\/\d{{4}})/);
                        if (match) {{
                            publishedDate = match[1];
                            break;
                        }}
                    }}
                }}

                // DL characteristics
                let contract = '';
                let location = '';
                let education = '';
                const dts = el.querySelectorAll('dt');
                dts.forEach(dt => {{
                    const label = dt.textContent.trim();
                    const dd = dt.nextElementSibling;
                    if (dd && dd.tagName === 'DD') {{
                        const val = dd.textContent.trim();
                        if (label.includes('Contrat')) {{
                            contract = val;
                        }} else if (label.includes('Localisation')) {{
                            location = val;
                        }} else if (label.includes('études') || label.includes('tudes')) {{
                            education = val;
                        }}
                    }}
                }});

                // Missions
                const aside = el.querySelector('aside.mission-collapse, aside[id^="missions"]');
                let missions = '';
                if (aside) {{
                    let clone = aside.cloneNode(true);
                    clone.querySelectorAll('br').forEach(br => br.replaceWith('\\n'));
                    clone.querySelectorAll('li').forEach(li => li.replaceWith('\\n- ' + li.textContent.trim()));
                    missions = clone.textContent.trim();
                }}

                if (title) {{
                    parsedJobs.push({{
                        id: id,
                        title: title,
                        company: companyName || 'Inconnu',
                        logo: logo,
                        published_date: publishedDate,
                        contract: contract || 'N/A',
                        location: location || 'Non spécifié',
                        education: education || 'Non spécifié',
                        missions: missions || 'Aucune description fournie.',
                        url: detailLink ? (detailLink.startsWith('http') ? detailLink : 'https://www.engagement-jeunes.com' + detailLink) : null
                    }});
                }}
            }});

            return parsedJobs;
        }}

        function handleFileSelect(e) {{
            if (e.target.files.length > 0) {{
                processImportFile(e.target.files[0]);
            }}
        }}

        function processImportFile(file) {{
            const label = document.getElementById('import-text-label');
            label.textContent = "Lecture du fichier...";

            const reader = new FileReader();
            reader.onload = function(e) {{
                try {{
                    const text = e.target.result;
                    const newOffers = parseHTMLContent(text);
                    
                    if (newOffers.length === 0) {{
                        alert("Aucune offre trouvée dans ce fichier. Assurez-vous d'avoir glissé le fichier HTML de la liste des offres.");
                        label.textContent = "Glissez ou cliquez pour importer un HTML";
                        return;
                    }}

                    // Merge logic
                    let addedCount = 0;
                    let updatedCount = 0;

                    newOffers.forEach(newO => {{
                        const existingIdx = offers.findIndex(o => o.id === newO.id);
                        if (existingIdx === -1) {{
                            // Brand new offer
                            offers.push({{
                                ...newO,
                                isNew: true,
                                isFavorite: false,
                                isApplied: false,
                                isHidden: false,
                                importedAt: Date.now()
                            }});
                            addedCount++;
                        }} else {{
                            // Update existing fields (in case updated) but preserve state flags
                            offers[existingIdx] = {{
                                ...offers[existingIdx],
                                ...newO
                            }};
                            updatedCount++;
                        }}
                    }});

                    saveToStorage();
                    buildContractFilter();
                    render();

                    label.textContent = `Succès ! +${{addedCount}} nouvelles, ${{updatedCount}} mises à jour`;
                    setTimeout(() => {{
                        label.textContent = "Glissez ou cliquez pour importer un HTML";
                    }}, 4000);

                }} catch (err) {{
                    console.error(err);
                    alert("Erreur lors de l'analyse du fichier : " + err.message);
                    label.textContent = "Erreur lors de l'import";
                }}
            }};
            reader.readAsText(file, "utf-8");
        }}

        function exportBackup() {{
            const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(offers, null, 2));
            const downloadAnchor = document.createElement('a');
            downloadAnchor.setAttribute("href", dataStr);
            downloadAnchor.setAttribute("download", `sauvegarde_offres_${{new Date().toISOString().slice(0,10)}}.json`);
            document.body.appendChild(downloadAnchor);
            downloadAnchor.click();
            downloadAnchor.remove();
        }}

        // Helper functions for Saved Searches
        function renderSavedSearches() {{
            const container = document.getElementById('saved-searches-list');
            container.innerHTML = '';

            if (savedSearches.length === 0) {{
                container.innerHTML = '<div style="font-size:0.75rem;color:var(--text-dark);font-style:italic;text-align:center;padding:0.25rem;">Aucune recherche</div>';
                return;
            }}

            savedSearches.forEach(search => {{
                const item = document.createElement('div');
                item.className = 'saved-search-item';
                item.addEventListener('click', () => applySavedSearch(search.id));

                const nameSpan = document.createElement('span');
                nameSpan.className = 'saved-search-name';
                nameSpan.textContent = search.name;
                nameSpan.title = search.name;

                const deleteBtn = document.createElement('button');
                deleteBtn.className = 'btn-delete-search';
                deleteBtn.innerHTML = '&times;';
                deleteBtn.title = "Supprimer cette recherche";
                deleteBtn.addEventListener('click', (e) => {{
                    e.stopPropagation();
                    deleteSavedSearch(search.id);
                }});

                item.appendChild(nameSpan);
                item.appendChild(deleteBtn);
                container.appendChild(item);
            }});
        }}

        function saveCurrentSearch() {{
            const name = prompt("Nom de la recherche à sauvegarder (ex: 'CDI Paris', 'Alternance Python') :");
            if (!name || name.trim() === '') return;

            const newSearch = {{
                id: Date.now().toString(),
                name: name.trim(),
                search: document.getElementById('search-input').value,
                impose: document.getElementById('impose-input').value,
                exclude: document.getElementById('exclude-input').value,
                location: document.getElementById('location-input').value,
                contracts: Array.from(selectedContracts),
                sortBy: document.getElementById('sort-select').value
            }};

            savedSearches.push(newSearch);
            localStorage.setItem('ej_saved_searches', JSON.stringify(savedSearches));
            renderSavedSearches();
        }}

        function deleteSavedSearch(id) {{
            savedSearches = savedSearches.filter(s => s.id !== id);
            localStorage.setItem('ej_saved_searches', JSON.stringify(savedSearches));
            renderSavedSearches();
        }}

        function applySavedSearch(id) {{
            const search = savedSearches.find(s => s.id === id);
            if (!search) return;

            // Set inputs
            document.getElementById('search-input').value = search.search || '';
            document.getElementById('impose-input').value = search.impose || '';
            document.getElementById('exclude-input').value = search.exclude || '';
            document.getElementById('location-input').value = search.location || '';
            
            // Set contracts Set
            selectedContracts = new Set(search.contracts || []);
            
            // Update checkbox UI
            document.querySelectorAll('#contract-filter-list input[type="checkbox"]').forEach(cb => {{
                cb.checked = selectedContracts.has(cb.value);
            }});

            // Set sort dropdown
            document.getElementById('sort-select').value = search.sortBy || 'date-desc';

            render();
        }}

        // Gemini AI Assistant Helper Functions
        function checkGeminiKey() {{
            const key = localStorage.getItem('ej_gemini_key');
            if (key) {{
                document.getElementById('gemini-key-alert').style.display = 'none';
                document.getElementById('gemini-actions-container').style.display = 'block';
                
                // Restore model from LocalStorage
                const storedModel = localStorage.getItem('ej_gemini_model') || 'gemini-3.5-flash';
                document.getElementById('gemini-model-select').value = storedModel;
            }} else {{
                document.getElementById('gemini-key-alert').style.display = 'block';
                document.getElementById('gemini-actions-container').style.display = 'none';
            }}
        }}

        async function callGeminiAPI(prompt, systemInstruction = '') {{
            const key = localStorage.getItem('ej_gemini_key');
            if (!key) return null;

            const model = document.getElementById('gemini-model-select').value;
            const url = `https://generativelanguage.googleapis.com/v1beta/models/${{model}}:generateContent?key=${{key}}`;
            
            const payload = {{
                contents: [
                    {{
                        parts: [{{ text: prompt }}]
                    }}
                ],
                generationConfig: {{
                    temperature: 0.3
                }}
            }};

            if (systemInstruction) {{
                payload.systemInstruction = {{
                    parts: [{{ text: systemInstruction }}]
                }};
            }}

            const response = await fetch(url, {{
                method: 'POST',
                headers: {{
                    'Content-Type': 'application/json'
                }},
                body: JSON.stringify(payload)
            }});

            if (!response.ok) {{
                const errData = await response.json().catch(() => ({{}}));
                throw new Error(errData.error?.message || `HTTP ${{response.status}}`);
            }}

            const data = await response.json();
            return data.candidates?.[0]?.content?.parts?.[0]?.text || '';
        }}

        async function runGeminiAnalysis() {{
            if (!selectedJob) return;

            const outputBox = document.getElementById('gemini-output-box');
            const loading = document.getElementById('gemini-loading');
            const content = document.getElementById('gemini-output-content');

            outputBox.style.display = 'block';
            loading.style.display = 'flex';
            content.innerHTML = '';

            const systemInstruction = "Tu es un assistant de recrutement expert. Ton but est d'analyser de façon constructive la pertinence d'une offre d'emploi pour le candidat Quentin Waroquet, d'après son CV.";
            const prompt = `Voici le CV de Quentin Waroquet:
${{CV_TEXT}}

Voici l'offre d'emploi à analyser:
Titre: ${{selectedJob.title}}
Entreprise: ${{selectedJob.company}}
Contrat: ${{selectedJob.contract}}
Localisation: ${{selectedJob.location}}
Niveau d'études: ${{selectedJob.education}}
Description/Missions:
${{selectedJob.missions}}

Fais une analyse constructive et donne une recommandation structurée. Retourne uniquement du code HTML propre à insérer dans une page, sans les balises <html> ni <body>, contenant :
1. Une boîte de recommandation avec une classe CSS "gemini-badge gemini-badge-green" pour [À POSTULER ABSOLUMENT] si le profil colle très bien, "gemini-badge gemini-badge-orange" pour [INTÉRESSANT] si cela correspond en partie, ou "gemini-badge gemini-badge-red" pour [PEU ADAPTÉ] si les compétences requises s'écartent trop du CV de Quentin.
2. Une section "<h4>Pourquoi l'offre correspond (Points Forts)</h4>" contenant une liste <ul> des correspondances fortes de compétences techniques.
3. Une section "<h4>Points de vigilance / Écarts</h4>" contenant une liste <ul> des technos absentes du CV ou de décalage géographique/niveau.
4. Une section "<h4>Conseil pour postuler</h4>" contenant un court paragraphe avec un argument clé à mettre en valeur.`;

            try {{
                const text = await callGeminiAPI(prompt, systemInstruction);
                loading.style.display = 'none';
                
                let cleanHTML = text.trim();
                if (cleanHTML.startsWith('```html')) {{
                    cleanHTML = cleanHTML.substring(7);
                }}
                if (cleanHTML.endsWith('```')) {{
                    cleanHTML = cleanHTML.substring(0, cleanHTML.length - 3);
                }}
                content.innerHTML = cleanHTML;
            }} catch (err) {{
                loading.style.display = 'none';
                content.innerHTML = `<p style="color:#EF4444;font-weight:600;">Erreur lors de l'appel Gemini : ${{err.message}}</p>
                <div class="copy-key-btn-container">
                    <button class="btn-action-global" id="btn-reset-key" style="font-size:0.75rem;padding:0.25rem 0.5rem;background:rgba(239, 68, 68, 0.1);">Réinitialiser la clé API</button>
                </div>`;
                document.getElementById('btn-reset-key').addEventListener('click', () => {{
                    localStorage.removeItem('ej_gemini_key');
                    checkGeminiKey();
                    outputBox.style.display = 'none';
                }});
            }}
        }}

        async function runGeminiCoverLetter() {{
            if (!selectedJob) return;

            const outputBox = document.getElementById('gemini-output-box');
            const loading = document.getElementById('gemini-loading');
            const content = document.getElementById('gemini-output-content');

            outputBox.style.display = 'block';
            loading.style.display = 'flex';
            content.innerHTML = '';

            const prompt = `Rédige une lettre de motivation personnalisée pour Quentin Waroquet pour l'offre suivante :
Titre du poste: ${{selectedJob.title}}
Entreprise: ${{selectedJob.company}}
Contrat: ${{selectedJob.contract}}
Localisation: ${{selectedJob.location}}
Description de l'offre:
${{selectedJob.missions}}

Voici le CV de Quentin Waroquet:
${{CV_TEXT}}

Voici deux exemples de ses lettres de motivation précédentes pour t'inspirer de ses coordonnées, de son style, de sa signature et de sa structure (garde les mêmes coordonnées en en-tête !) :
Exemple 1:
${{LM1_TEXT}}

Exemple 2:
${{LM2_TEXT}}

Génère une lettre de motivation moderne, percutante et professionnelle. Remplis correctement le destinataire avec le nom de l'entreprise s'il est connu, mets la date du jour, et adapte le contenu pour lier les compétences de Quentin (Data Engineer, Big Data, Python, Spark, etc.) aux besoins de l'offre.
Retourne uniquement la lettre au format texte brut, prête à être copiée.`;

            try {{
                const text = await callGeminiAPI(prompt);
                loading.style.display = 'none';
                
                content.innerHTML = `
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.5rem;">
                        <h4 style="margin:0;">Lettre de motivation générée</h4>
                        <button class="btn-action-global" style="font-size:0.75rem; padding:0.25rem 0.5rem;" id="btn-copy-lm">Copier</button>
                    </div>
                    <textarea id="gemini-lm-textarea" class="input-text" style="width:100%; height:320px; font-family:monospace; font-size:0.75rem; background:rgba(17,24,39,0.8); color:var(--text-main); border-color:var(--border-color); padding:0.5rem; resize:vertical;">${{text}}</textarea>
                `;

                document.getElementById('btn-copy-lm').addEventListener('click', () => {{
                    const ta = document.getElementById('gemini-lm-textarea');
                    ta.select();
                    document.execCommand('copy');
                    const btn = document.getElementById('btn-copy-lm');
                    btn.textContent = 'Copié !';
                    setTimeout(() => btn.textContent = 'Copier', 2000);
                }});
            }} catch (err) {{
                loading.style.display = 'none';
                content.innerHTML = `<p style="color:#EF4444;font-weight:600;">Erreur lors de l'appel Gemini : ${{err.message}}</p>
                <div class="copy-key-btn-container">
                    <button class="btn-action-global" id="btn-reset-key-lm" style="font-size:0.75rem;padding:0.25rem 0.5rem;background:rgba(239, 68, 68, 0.1);">Réinitialiser la clé API</button>
                </div>`;
                document.getElementById('btn-reset-key-lm').addEventListener('click', () => {{
                    localStorage.removeItem('ej_gemini_key');
                    checkGeminiKey();
                    outputBox.style.display = 'none';
                }});
            }}
        }}

        // Render card listings
        function render() {{
            const grid = document.getElementById('offers-grid');
            grid.innerHTML = '';

            // Inputs value
            const query = normalizeText(document.getElementById('search-input').value);
            
            // Strict keywords to impose (all must match)
            const imposeRaw = document.getElementById('impose-input').value;
            const imposeKeywords = imposeRaw.split(',').map(k => normalizeText(k.trim())).filter(k => k.length > 0);
            
            // Keywords to exclude (any will exclude)
            const excludeRaw = document.getElementById('exclude-input').value;
            const excludeKeywords = excludeRaw.split(',').map(k => normalizeText(k.trim())).filter(k => k.length > 0);

            const locationQuery = normalizeText(document.getElementById('location-input').value);

            // Filter offers
            let filtered = offers.filter(job => {{
                // Tab filter
                if (activeTab === 'new' && (!job.isNew || job.isHidden)) return false;
                if (activeTab === 'favorite' && (!job.isFavorite || job.isHidden)) return false;
                if (activeTab === 'applied' && (!job.isApplied || job.isHidden)) return false;
                if (activeTab === 'hidden' && !job.isHidden) return false;
                if (activeTab !== 'hidden' && job.isHidden) return false; // Default: hide hidden jobs in other tabs

                // Global search query (title, company, missions)
                const titleNorm = normalizeText(job.title);
                const companyNorm = normalizeText(job.company);
                const descNorm = normalizeText(job.missions);
                const locNorm = normalizeText(job.location);

                if (query) {{
                    const matchesQuery = titleNorm.includes(query) || 
                                         companyNorm.includes(query) || 
                                         descNorm.includes(query) || 
                                         locNorm.includes(query);
                    if (!matchesQuery) return false;
                }}

                // Must-Have Keywords (Imposer)
                if (imposeKeywords.length > 0) {{
                    const matchesAll = imposeKeywords.every(k => 
                        titleNorm.includes(k) || descNorm.includes(k) || companyNorm.includes(k)
                    );
                    if (!matchesAll) return false;
                }}

                // Exclude Keywords
                if (excludeKeywords.length > 0) {{
                    const matchesAnyExclude = excludeKeywords.some(k => 
                        titleNorm.includes(k) || descNorm.includes(k) || companyNorm.includes(k)
                    );
                    if (matchesAnyExclude) return false;
                }}

                // Location Filter
                if (locationQuery) {{
                    if (!locNorm.includes(locationQuery)) return false;
                }}

                // Contract Filter
                if (selectedContracts.size > 0) {{
                    if (!selectedContracts.has(job.contract)) return false;
                }}

                return true;
            }});

            // Sort
            const sortBy = document.getElementById('sort-select').value;
            filtered.sort((a, b) => {{
                if (sortBy === 'date-desc') {{
                    // published date parsing DD/MM/YYYY
                    const parseDate = str => {{
                        if (!str) return 0;
                        const parts = str.split('/');
                        return new Date(parts[2], parts[1]-1, parts[0]).getTime();
                    }};
                    return parseDate(b.published_date) - parseDate(a.published_date);
                }} else if (sortBy === 'date-asc') {{
                    const parseDate = str => {{
                        if (!str) return 0;
                        const parts = str.split('/');
                        return new Date(parts[2], parts[1]-1, parts[0]).getTime();
                    }};
                    return parseDate(a.published_date) - parseDate(b.published_date);
                }} else if (sortBy === 'title-asc') {{
                    return a.title.localeCompare(b.title);
                }} else if (sortBy === 'company-asc') {{
                    return a.company.localeCompare(b.company);
                }}
                return 0;
            }});

            // Update filtered count badge
            document.getElementById('stat-filtered-val').textContent = filtered.length;

            // Render count
            if (filtered.length === 0) {{
                grid.innerHTML = `
                    <div class="empty-state">
                        <h3>Aucune offre ne correspond à vos critères</h3>
                        <p>Essayez de modifier vos filtres ou d'importer de nouvelles offres.</p>
                    </div>
                `;
                return;
            }}

            filtered.forEach(job => {{
                const card = document.createElement('article');
                card.className = `job-card ${{job.isHidden ? 'is-hidden' : ''}}`;
                card.id = `card-${{job.id}}`;

                // logo section
                let logoHtml = '';
                if (job.logo && job.logo.startsWith('TEXT:')) {{
                    const text = job.logo.replace('TEXT:', '');
                    logoHtml = `<div class="company-logo-text">${{text}}</div>`;
                }} else if (job.logo) {{
                    logoHtml = `
                        <div class="company-logo">
                            <img src="${{job.logo}}" alt="${{job.company}} logo" onerror="this.outerHTML='<div class=&quot;company-logo-text&quot;>${{job.company.slice(0,2)}}</div>'">
                        </div>
                    `;
                }} else {{
                    logoHtml = `<div class="company-logo-text">${{job.company.slice(0,2)}}</div>`;
                }}

                // Status badges list
                let statusBadges = '';
                if (job.isNew) statusBadges += `<span class="status-pill pill-new">Nouveau</span>`;
                if (job.isFavorite) statusBadges += `<span class="status-pill pill-favorite">Favori</span>`;
                if (job.isApplied) statusBadges += `<span class="status-pill pill-applied">Postulé</span>`;

                // Highlighted Title if impose keywords exist
                let displayTitle = job.title;
                if (imposeKeywords.length > 0) {{
                    imposeKeywords.forEach(k => {{
                        const regex = new RegExp(`(${{k}})`, 'gi');
                        displayTitle = displayTitle.replace(regex, '<mark class="hl-impose">$1</mark>');
                    }});
                }}

                card.innerHTML = `
                    <div class="card-status-badges">${{statusBadges}}</div>
                    <div class="card-header">
                        ${{logoHtml}}
                        <div class="header-info">
                            <div class="company-name" title="${{job.company}}">${{job.company}}</div>
                            <h3 class="job-title" onclick="openJob('${{job.id}}')">${{displayTitle}}</h3>
                        </div>
                    </div>
                    <div class="card-body">
                        <div class="badges-row">
                            <span class="badge badge-contract ${{job.contract}}">${{job.contract}}</span>
                            <span class="badge badge-location" title="${{job.location}}">📍 ${{job.location}}</span>
                            <span class="badge badge-education" title="${{job.education}}">🎓 ${{job.education}}</span>
                        </div>
                        <p class="mission-snippet">${{job.missions}}</p>
                    </div>
                    <div class="card-footer">
                        <span class="published-date">Publié le ${{job.published_date || 'N/A'}}</span>
                        <div class="card-actions">
                            <button class="btn-icon action-favorite ${{job.isFavorite ? 'active' : ''}}" onclick="event.stopPropagation(); toggleStatus('${{job.id}}', 'isFavorite')" title="Favori">★</button>
                            <button class="btn-icon action-applied ${{job.isApplied ? 'active' : ''}}" onclick="event.stopPropagation(); toggleStatus('${{job.id}}', 'isApplied')" title="Marquer comme postulé">✔</button>
                            <button class="btn-icon action-hide" onclick="event.stopPropagation(); toggleStatus('${{job.id}}', 'isHidden')" title="Masquer l'offre">🗑</button>
                        </div>
                    </div>
                `;

                grid.appendChild(card);
            }});
        }}

        function toggleStatus(id, field) {{
            const job = offers.find(o => o.id === id);
            if (job) {{
                job[field] = !job[field];
                
                // If we mark it read, remove the new badge
                if (field === 'isFavorite' || field === 'isApplied') {{
                    job.isNew = false;
                }}

                saveToStorage();
                render();
            }}
        }}

        function openJob(id) {{
            const job = offers.find(o => o.id === id);
            if (!job) return;

            selectedJob = job;
            
            // Mark read when opening
            if (job.isNew) {{
                job.isNew = false;
                saveToStorage();
            }}

            // Populate drawer
            document.getElementById('drawer-company-name').textContent = job.company;
            document.getElementById('drawer-job-title').textContent = job.title;
            
            // Badges
            const badgesContainer = document.getElementById('drawer-badges-container');
            badgesContainer.innerHTML = `
                <span class="badge badge-contract ${{job.contract}}">${{job.contract}}</span>
                <span class="badge badge-location">📍 ${{job.location}}</span>
                <span class="badge badge-education">🎓 ${{job.education}}</span>
            `;

            // Logo
            const logoContainer = document.getElementById('drawer-logo-container');
            logoContainer.innerHTML = '';
            if (job.logo && job.logo.startsWith('TEXT:')) {{
                const text = job.logo.replace('TEXT:', '');
                logoContainer.innerHTML = `<div class="company-logo-text" style="width:100%;height:100%;font-size:1.5rem;">${{text}}</div>`;
            }} else if (job.logo) {{
                logoContainer.innerHTML = `<img src="${{job.logo}}" alt="${{job.company}} logo">`;
            }} else {{
                logoContainer.innerHTML = `<div class="company-logo-text" style="width:100%;height:100%;font-size:1.5rem;">${{job.company.slice(0,2)}}</div>`;
            }}

            // Missions text
            const descDiv = document.getElementById('drawer-description');
            descDiv.textContent = job.missions;

            // Highlight keywords in drawer description
            const imposeRaw = document.getElementById('impose-input').value;
            const keywords = imposeRaw.split(',').map(k => k.trim()).filter(k => k.length > 0);
            if (keywords.length > 0) {{
                let text = descDiv.innerHTML;
                keywords.forEach(k => {{
                    const regex = new RegExp(`(${{k}})`, 'gi');
                    text = text.replace(regex, '<mark class="hl-impose">$1</mark>');
                }});
                descDiv.innerHTML = text;
            }}

            // Link
            const applyLink = document.getElementById('drawer-apply-link');
            if (job.url) {{
                applyLink.setAttribute('href', job.url);
                applyLink.style.display = 'block';
            }} else {{
                applyLink.style.display = 'none';
            }}

            updateDrawerButtons();

            // Reset Gemini assistant display
            checkGeminiKey();
            document.getElementById('gemini-output-box').style.display = 'none';
            document.getElementById('gemini-output-content').innerHTML = '';

            // Open drawer
            document.getElementById('drawer-backdrop').classList.add('open');
            document.getElementById('drawer').classList.add('open');
        }}

        function closeDrawer() {{
            document.getElementById('drawer-backdrop').classList.remove('open');
            document.getElementById('drawer').classList.remove('open');
            selectedJob = null;
        }}

        function updateDrawerButtons() {{
            if (!selectedJob) return;
            
            const favBtn = document.getElementById('drawer-fav-btn');
            const appBtn = document.getElementById('drawer-app-btn');

            if (selectedJob.isFavorite) favBtn.classList.add('active');
            else favBtn.classList.remove('active');

            if (selectedJob.isApplied) appBtn.classList.add('active');
            else appBtn.classList.remove('active');
        }}

        // Run
        window.addEventListener('DOMContentLoaded', init);
    </script>
</body>
</html>
"""
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"Generated autonomous page: {output_file}")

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
    dest_file = "c:/Users/Quentin/Documents/cdi/tools/engagement-jeunes/index.html"
    print("Starting with an empty offers list.")
    
    print("Generating the dashboard page...")
    generate_index_html(offers, cv_text, lm1_text, lm2_text, dest_file)
    print("Done!")
