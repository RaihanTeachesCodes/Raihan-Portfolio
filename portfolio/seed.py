"""First-run content: everything that was hard-coded in the original HTML pages."""
import json
import secrets
import shutil
from pathlib import Path

from flask import current_app

from .db import uploads_dir
from .media import SHAPES, save_image


def _img(rel: str, shape: str) -> str:
    path = Path(current_app.config["ASSETS_DIR"]) / "images" / rel
    return save_image(path, SHAPES[shape]) if path.is_file() else ""


def seed(conn):
    cv_src = Path(current_app.config["ASSETS_DIR"]) / "docs" / "Raihan_Insan_Habibi_CV_2026.pdf"
    cv_file = ""
    if cv_src.is_file():
        cv_file = f"{secrets.token_hex(8)}.pdf"
        shutil.copyfile(cv_src, uploads_dir() / cv_file)

    settings = {
        "brand_name": "Raihan Portfolio",
        "page_title": "Raihan Insan Habibi | Cloud Portfolio",
        "meta_description": "Portfolio of Raihan Insan Habibi, Azure Cloud Administrator and IT System Administrator.",
        "meta_keywords": "Raihan Insan Habibi, Azure, Microsoft 365, Intune, Entra ID, cloud administrator, portfolio",
        "full_name": "Raihan Insan Habibi",
        "role": "Azure Cloud Administrator and IT System Administrator",
        "hero_summary": "I support Microsoft 365, Intune, Entra ID, and cloud migrations while building secure and reliable IT operations.",
        "hero_photo": _img("about/me1.png", "hero"),
        "companies_heading": "Companies I Have Worked With",
        "about_intro": "Cloud-focused IT professional with 3+ years of experience across Microsoft 365 administration, cloud support, migration, and enterprise operations.",
        "about_photo": _img("about/me.jpg", "about"),
        "about_heading": "Azure cloud and systems specialist turning *business requirements* into *secure and reliable IT operations*.",
        "about_body": (
            "<p>I am Raihan Insan Habibi, currently working as an L3 Microsoft Administrator at CloudNow Solutions "
            "while pursuing a scholarship degree in Cloud Computing at the International University of Applied "
            "Sciences, Germany.</p><p>My focus areas include Microsoft Intune, Microsoft 365, Exchange Online, "
            "SharePoint Online, Entra ID, Azure infrastructure, security and compliance, migration execution, and "
            "technical troubleshooting.</p>"
        ),
        "resume_heading": "Education & Experience",
        "resume_intro": "Hands-on experience supporting enterprise IT operations, cloud platform administration, and migration projects.",
        "expertise_heading": "Core Expertise",
        "expertise_intro": "Practical capabilities I bring to cloud operations, platform reliability, and enterprise IT support.",
        "projects_intro": "These projects and initiatives are based on my direct work in cloud operations, IT support, migration planning, and automation.",
        "blog_heading": "Insights",
        "blog_intro": "Career highlights, lessons learned, and practical notes from cloud administration, support operations, and migration projects.",
        "author_photo": _img("blog/author.jpg", "avatar"),
        "author_bio": "Azure Cloud Administrator and IT System Administrator based in Surabaya, Indonesia.",
        "contact_heading": "Contact Raihan",
        "contact_intro": "I am open to cloud administration, Microsoft 365 projects, migration support, and IT operations roles.",
        "cta_heading": "Need help with Microsoft cloud operations or migration?",
        "cta_text": "I am available for cloud administration, migration support, and IT operations consulting.",
        "cta_button": "Let's Talk",
        "email": "Raihanhabibi2002@gmail.com",
        "phone": "+62 882-0011-43840",
        "location": "Surabaya, Indonesia",
        "linkedin_url": "https://www.linkedin.com/in/raihaninsanhabibi/",
        "github_url": "https://github.com/RaihanTeachesCodes",
        "formspree_url": "https://formspree.io/f/xqedypkj",
        "cv_file": cv_file,
        "cv_download_name": "Raihan_Insan_Habibi_CV_2026.pdf",
    }
    conn.executemany("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", settings.items())

    conn.executemany(
        "INSERT INTO stats (number, label, sort_order) VALUES (?, ?, ?)",
        [(3, "Years Of Experience", 1), (1000, "Users Supported", 2),
         (90, "SLA Maintained (Percent)", 3), (24, "Support Coverage (Hours)", 4)],
    )

    conn.executemany(
        "INSERT INTO experience (date_range, org, role, description, sort_order) VALUES (?, ?, ?, ?, ?)",
        [
            ("Feb 2025 - Present", "CloudNow Solutions, Canada (Hybrid)", "L3 Microsoft Administrator",
             "Manage Microsoft Intune, Microsoft 365, Exchange Online, SharePoint Online, Entra ID, Azure infrastructure, and technical troubleshooting. Contribute to migration execution, security and compliance, reporting, and sales support.", 1),
            ("May 2024 - Oct 2024", "PT Menara Sinar Semesta (Cloudku)", "IT Support and System Administrator",
             "Delivered 24/7 support, managed ticket operations, and supported 1000+ users. Led intern mentoring in cloud and networking topics, maintained SLA above 90 percent, and supported product launch and upsell activities.", 2),
            ("Sep 2022 - Apr 2024", "IKEA Indonesia", "IT Store Support Analyst",
             "Supported ERP operations using Microsoft Dynamics, maintained green IT audit scores, and helped launch warehouse and store infrastructure by ensuring application, network, security, and hardware readiness.", 3),
            ("Sep 2024 - 2027", "International University of Applied Sciences, Germany", "BSc Cloud Computing (Scholarship)",
             "Pursuing an online degree focused on cloud architecture, infrastructure, and modern IT operations.", 4),
        ],
    )

    conn.executemany(
        "INSERT INTO expertise (icon, title, description, sort_order) VALUES (?, ?, ?, ?)",
        [
            ("ri-global-fill", "Microsoft Cloud Administration",
             "Microsoft 365, Intune, Exchange Online, SharePoint Online, and Entra ID administration.", 1),
            ("ri-quill-pen-line", "Infrastructure and Security",
             "Azure infrastructure operations, access control, compliance checks, and security best practices.", 2),
            ("ri-pantone-fill", "Support and Automation",
             "Technical troubleshooting, migration support, and automation workflows with Python and modern tooling.", 3),
        ],
    )

    for i in range(1, 6):
        conn.execute("INSERT INTO logos (name, image, sort_order) VALUES (?, ?, ?)",
                     (f"Company {i}", _img(f"client-logos/partner{i}.png", "logo"), i))

    gallery = [_img(f"projects/single-project{i}.jpg", "gallery") for i in range(1, 5)]
    projects = [
        dict(slug="on-premises-to-azure-migration", title="On-Premises to Azure Migration Support",
             category="Cloud Migration", cover=_img("projects/work1.jpg", "project"),
             summary="Migration-focused work involving infrastructure readiness, Microsoft cloud administration, identity alignment, and post-migration technical support.",
             year="2025", client="CloudNow Solutions", services="Azure and Microsoft 365 Administration",
             project_type="Cloud Migration",
             body=("<p>This project focused on helping enterprise workloads move from on-premises environments into "
                   "Azure while maintaining user continuity and service reliability.</p><p>Scope included Intune "
                   "administration, Microsoft 365 platform support, Entra ID alignment, security and compliance "
                   "checks, troubleshooting, and operational documentation for smooth handover.</p>"),
             gallery=json.dumps([g for g in gallery if g])),
        dict(slug="ai-smart-home-jarvis", title="AI Smart Home System Inspired by Jarvis",
             category="Automation", cover=_img("projects/work2.jpg", "project")),
        dict(slug="ikea-warehouse-store-it-launch", title="IKEA Warehouse and Store IT Launch Support",
             category="IT Operations", cover=_img("projects/work3.jpg", "project")),
        dict(slug="customer-support-ticket-operations", title="24/7 Customer Support and Ticket Operations",
             category="Cloud Support", cover=_img("projects/work4.jpg", "project")),
        dict(slug="intern-mentorship", title="Intern Mentorship in Cloud and Networking",
             category="Leadership", cover=_img("projects/work5.jpg", "project")),
    ]
    for order, p in enumerate(projects, start=1):
        p["sort_order"] = order
        cols = ", ".join(p)
        conn.execute(f"INSERT INTO projects ({cols}) VALUES ({', '.join('?' * len(p))})", list(p.values()))

    posts = [
        dict(slug="from-it-support-to-l3-microsoft-administration",
             title="From IT Support to L3 Microsoft Administration",
             eyebrow="CloudNow Solutions", category="Career", published_at="2026-02-21",
             excerpt="A practical journey through enterprise support, cloud administration, and migration-focused operations.",
             cover=_img("blog/blog1.jpg", "blog"), tags="Azure, Microsoft 365, Cloud Migration",
             body=("<p>I started in IT support, handling operational tickets, troubleshooting user issues, and "
                   "supporting day-to-day service continuity. That foundation shaped my approach to reliability and "
                   "user-focused IT delivery.</p><blockquote>3+ years in IT operations with hands-on work in "
                   "Microsoft 365, Intune, Entra ID, Azure administration, migration support, and enterprise "
                   "troubleshooting.</blockquote><p>Today, I focus on cloud platform administration and secure "
                   "operations while studying Cloud Computing at the International University of Applied Sciences, "
                   "Germany on scholarship.</p>")),
        dict(slug="supporting-1000-users-sla-above-90-percent",
             title="Supporting 1000+ Users While Maintaining SLA Above 90 Percent",
             eyebrow="Cloudku Experience", category="Support", published_at="2026-02-14",
             excerpt="What 24/7 support and ticket operations at Cloudku taught me.",
             cover=_img("blog/blog2.jpg", "blog"), tags="Support, SLA, Mentoring",
             body=("<p>At PT Menara Sinar Semesta (Cloudku) I delivered 24/7 support, managed ticket operations, "
                   "and supported 1000+ users. I led intern mentoring in cloud and networking topics, maintained "
                   "SLA above 90 percent, and supported product launch and upsell activities.</p>")),
        dict(slug="erp-audit-readiness-store-opening-it",
             title="Supporting ERP, Audit Readiness, and Store Opening IT Operations",
             eyebrow="IKEA Indonesia", category="Operations", published_at="2026-02-07",
             excerpt="Keeping store IT ready: ERP support, audits, and launching new sites at IKEA Indonesia.",
             cover=_img("blog/blog3.jpg", "blog"), tags="ERP, Microsoft Dynamics, IT Operations",
             body=("<p>At IKEA Indonesia I supported ERP operations using Microsoft Dynamics, maintained green IT "
                   "audit scores, and helped launch warehouse and store infrastructure by ensuring application, "
                   "network, security, and hardware readiness.</p>")),
    ]
    for p in posts:
        p["published"] = 1
        cols = ", ".join(p)
        conn.execute(f"INSERT INTO posts ({cols}) VALUES ({', '.join('?' * len(p))})", list(p.values()))
