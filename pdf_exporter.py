"""
Generate a polished PDF report from an ATS analysis using ReportLab.
"""
import os
import tempfile
from datetime import datetime


def generate_pdf_report(analysis, data: dict) -> str:
    """Render analysis data to a temporary PDF file; returns the file path."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        HRFlowable, KeepTogether
    )
    from reportlab.lib.enums import TA_CENTER, TA_LEFT

    # ── Colors ──────────────────────────────────────────────────────────────
    NAVY   = colors.HexColor('#1a2b4a')
    BLUE   = colors.HexColor('#2563eb')
    LIGHT  = colors.HexColor('#eff6ff')
    GREEN  = colors.HexColor('#16a34a')
    ORANGE = colors.HexColor('#d97706')
    RED    = colors.HexColor('#dc2626')
    GRAY   = colors.HexColor('#6b7280')
    WHITE  = colors.white

    # ── Styles ───────────────────────────────────────────────────────────────
    styles = getSampleStyleSheet()
    title_style   = ParagraphStyle('Title2',   fontSize=22, textColor=WHITE,   spaceAfter=4,  alignment=TA_CENTER, fontName='Helvetica-Bold')
    sub_style     = ParagraphStyle('Sub',      fontSize=10, textColor=LIGHT,   spaceAfter=2,  alignment=TA_CENTER)
    h2_style      = ParagraphStyle('H2',       fontSize=13, textColor=NAVY,    spaceBefore=12, spaceAfter=4, fontName='Helvetica-Bold')
    body_style    = ParagraphStyle('Body2',    fontSize=9,  textColor=colors.HexColor('#374151'), spaceAfter=3, leading=14)
    bullet_style  = ParagraphStyle('Bullet',   fontSize=9,  textColor=colors.HexColor('#374151'), spaceAfter=2, leftIndent=12, bulletIndent=0)
    verdict_style = ParagraphStyle('Verdict',  fontSize=10, textColor=NAVY,    spaceBefore=4, spaceAfter=4, leading=16)
    small_style   = ParagraphStyle('Small',    fontSize=8,  textColor=GRAY)

    # ── Output path ──────────────────────────────────────────────────────────
    tmp_dir  = tempfile.gettempdir()
    pdf_path = os.path.join(tmp_dir, f'ats_report_{analysis.id}.pdf')

    doc = SimpleDocTemplate(
        pdf_path, pagesize=A4,
        leftMargin=18*mm, rightMargin=18*mm,
        topMargin=12*mm, bottomMargin=18*mm
    )

    story = []

    # ── Header banner ────────────────────────────────────────────────────────
    header_data = [[
        Paragraph('ATS Resume Analysis Report', title_style),
        Paragraph(f'Generated: {datetime.now().strftime("%B %d, %Y")}', sub_style),
    ]]
    header_table = Table(header_data, colWidths=[doc.width])
    header_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), NAVY),
        ('ROUNDEDCORNERS', [6, 6, 6, 6]),
        ('TOPPADDING',  (0,0), (-1,-1), 14),
        ('BOTTOMPADDING',(0,0),(-1,-1), 14),
        ('LEFTPADDING', (0,0), (-1,-1), 16),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 8*mm))

    # ── Score + Meta row ─────────────────────────────────────────────────────
    score       = data.get('ats_score', 0)
    score_color = GREEN if score >= 70 else (ORANGE if score >= 45 else RED)
    tier_label  = ('Excellent' if score >= 80 else 'Good' if score >= 60 else 'Fair' if score >= 40 else 'Needs Work')

    meta_data = [[
        Paragraph(f'<font size="32" color="{score_color.hexval()}"><b>{score}</b></font><br/>'
                  f'<font size="10" color="#6b7280">ATS Score / 100</font>', ParagraphStyle('ScoreCell', alignment=TA_CENTER)),
        Table([
            [Paragraph('<b>Resume File</b>', small_style), Paragraph(analysis.filename, body_style)],
            [Paragraph('<b>Target Role</b>', small_style), Paragraph(analysis.job_role or '—', body_style)],
            [Paragraph('<b>Score Tier</b>',  small_style), Paragraph(tier_label, body_style)],
            [Paragraph('<b>Analyzed</b>',    small_style), Paragraph(analysis.created_at.strftime('%b %d, %Y %H:%M'), body_style)],
        ], colWidths=[40*mm, 90*mm]),
    ]]
    meta_table = Table(meta_data, colWidths=[55*mm, doc.width - 55*mm])
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), LIGHT),
        ('VALIGN',     (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0),(-1,-1), 10),
        ('LEFTPADDING',(0,0), (-1,-1), 12),
        ('BOX',        (0,0), (-1,-1), 0.5, colors.HexColor('#bfdbfe')),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 5*mm))

    # ── Score Breakdown ──────────────────────────────────────────────────────
    story.append(Paragraph('Score Breakdown', h2_style))
    story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#e5e7eb')))
    story.append(Spacer(1, 2*mm))

    breakdown = data.get('score_breakdown', {})
    bd_rows = [
        ['Category',      'Score', 'Max', 'Bar'],
        ['Skills',         breakdown.get('skills_score',    0), 25,  ''],
        ['Experience',     breakdown.get('experience_score', 0), 25, ''],
        ['Education',      breakdown.get('education_score',  0), 20, ''],
        ['Keywords',       breakdown.get('keywords_score',   0), 20, ''],
        ['Formatting',     breakdown.get('formatting_score', 0), 10, ''],
    ]
    bd_table = Table(bd_rows, colWidths=[70*mm, 25*mm, 20*mm, doc.width - 115*mm])
    bd_table.setStyle(TableStyle([
        ('BACKGROUND',    (0,0), (-1,0), NAVY),
        ('TEXTCOLOR',     (0,0), (-1,0), WHITE),
        ('FONTNAME',      (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE',      (0,0), (-1,-1), 9),
        ('ROWBACKGROUNDS',(0,1), (-1,-1), [colors.white, LIGHT]),
        ('GRID',          (0,0), (-1,-1), 0.3, colors.HexColor('#e5e7eb')),
        ('TOPPADDING',    (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING',   (0,0), (-1,-1), 8),
    ]))
    story.append(bd_table)
    story.append(Spacer(1, 5*mm))

    # ── Helper: chip list ────────────────────────────────────────────────────
    def chip_paragraph(items, color=BLUE):
        if not items:
            return Paragraph('<i>None detected</i>', body_style)
        chips = '  '.join(f'<font color="{color.hexval()}">▸</font> {i}' for i in items)
        return Paragraph(chips, bullet_style)

    # ── Skills ───────────────────────────────────────────────────────────────
    story.append(Paragraph('Skills Detected', h2_style))
    story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#e5e7eb')))
    story.append(chip_paragraph(data.get('skills_extracted', []), BLUE))
    story.append(Spacer(1, 3*mm))

    story.append(Paragraph('Missing Skills', h2_style))
    story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#e5e7eb')))
    story.append(chip_paragraph(data.get('missing_skills', []), RED))
    story.append(Spacer(1, 3*mm))

    # ── Experience ───────────────────────────────────────────────────────────
    exp = data.get('experience_analysis', {})
    story.append(Paragraph('Experience Analysis', h2_style))
    story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#e5e7eb')))
    story.append(Paragraph(
        f'<b>Level:</b> {exp.get("level","—")}  &nbsp; <b>Total Years:</b> {exp.get("total_years","—")}',
        body_style))
    story.append(Paragraph(exp.get('summary', ''), verdict_style))
    for h in exp.get('highlights', []):
        story.append(Paragraph(f'• {h}', bullet_style))
    story.append(Spacer(1, 3*mm))

    # ── Education ────────────────────────────────────────────────────────────
    edu = data.get('education_analysis', {})
    story.append(Paragraph('Education', h2_style))
    story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#e5e7eb')))
    story.append(Paragraph(f'<b>Highest Degree:</b> {edu.get("highest_degree","—")}', body_style))
    story.append(Paragraph(edu.get('summary',''), body_style))
    story.append(Spacer(1, 3*mm))

    # ── Job Matches ───────────────────────────────────────────────────────────
    matches = data.get('top_job_matches', [])
    if matches:
        story.append(Paragraph('Top Job Role Matches', h2_style))
        story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#e5e7eb')))
        jm_rows = [['Role', 'Match %', 'Reason']]
        for m in matches[:5]:
            jm_rows.append([m.get('role',''), f"{m.get('match_percent',0)}%", m.get('reason','')])
        jm_table = Table(jm_rows, colWidths=[60*mm, 25*mm, doc.width - 85*mm])
        jm_table.setStyle(TableStyle([
            ('BACKGROUND',    (0,0), (-1,0), NAVY),
            ('TEXTCOLOR',     (0,0), (-1,0), WHITE),
            ('FONTNAME',      (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE',      (0,0), (-1,-1), 9),
            ('ROWBACKGROUNDS',(0,1), (-1,-1), [colors.white, LIGHT]),
            ('GRID',          (0,0), (-1,-1), 0.3, colors.HexColor('#e5e7eb')),
            ('TOPPADDING',    (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
            ('LEFTPADDING',   (0,0), (-1,-1), 8),
        ]))
        story.append(jm_table)
        story.append(Spacer(1, 3*mm))

    # ── Strengths & Weaknesses ───────────────────────────────────────────────
    sw_data = [[
        [Paragraph('<b>Strengths</b>', ParagraphStyle('H3', fontSize=11, textColor=GREEN, spaceBefore=0))] +
        [Paragraph(f'✓ {s}', bullet_style) for s in data.get('strengths', [])],
        [Paragraph('<b>Weaknesses</b>', ParagraphStyle('H3', fontSize=11, textColor=RED, spaceBefore=0))] +
        [Paragraph(f'✗ {w}', bullet_style) for w in data.get('weaknesses', [])],
    ]]
    sw_table = Table(sw_data, colWidths=[doc.width/2 - 3*mm, doc.width/2 - 3*mm], hAlign='LEFT')
    sw_table.setStyle(TableStyle([
        ('VALIGN',      (0,0), (-1,-1), 'TOP'),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING',(0,0), (-1,-1), 8),
        ('TOPPADDING',  (0,0), (-1,-1), 8),
        ('BOTTOMPADDING',(0,0),(-1,-1), 8),
        ('BOX',         (0,0), (0,0), 0.5, colors.HexColor('#bbf7d0')),
        ('BOX',         (1,0), (1,0), 0.5, colors.HexColor('#fecaca')),
        ('BACKGROUND',  (0,0), (0,0), colors.HexColor('#f0fdf4')),
        ('BACKGROUND',  (1,0), (1,0), colors.HexColor('#fef2f2')),
    ]))
    story.append(Paragraph('Strengths & Weaknesses', h2_style))
    story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#e5e7eb')))
    story.append(sw_table)
    story.append(Spacer(1, 3*mm))

    # ── Improvement Suggestions ───────────────────────────────────────────────
    story.append(Paragraph('Improvement Suggestions', h2_style))
    story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#e5e7eb')))
    priority_color = {'High': RED, 'Medium': ORANGE, 'Low': GREEN}
    for s in data.get('improvement_suggestions', []):
        pri = s.get('priority', 'Medium')
        col = priority_color.get(pri, GRAY)
        story.append(Paragraph(
            f'<font color="{col.hexval()}"><b>[{pri}]</b></font>  {s.get("suggestion","")}',
            bullet_style
        ))
    story.append(Spacer(1, 3*mm))

    # ── Verdict ───────────────────────────────────────────────────────────────
    story.append(Paragraph('Overall Verdict', h2_style))
    story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#e5e7eb')))
    verdict_box = Table([[Paragraph(data.get('overall_verdict', ''), verdict_style)]],
                        colWidths=[doc.width])
    verdict_box.setStyle(TableStyle([
        ('BACKGROUND',    (0,0), (-1,-1), LIGHT),
        ('LEFTPADDING',   (0,0), (-1,-1), 12),
        ('RIGHTPADDING',  (0,0), (-1,-1), 12),
        ('TOPPADDING',    (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,-1), 10),
        ('BOX',           (0,0), (-1,-1), 0.8, BLUE),
    ]))
    story.append(verdict_box)

    # ── Footer ────────────────────────────────────────────────────────────────
    story.append(Spacer(1, 6*mm))
    story.append(HRFlowable(width='100%', thickness=0.3, color=GRAY))
    story.append(Paragraph(
        'Generated by ATS Resume Analyzer · AI-powered career intelligence',
        ParagraphStyle('Footer', fontSize=7, textColor=GRAY, alignment=TA_CENTER, spaceBefore=3)
    ))

    doc.build(story)
    return pdf_path