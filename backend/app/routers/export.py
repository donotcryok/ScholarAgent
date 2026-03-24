"""
数据导出 API 路由
支持 CSV 和 PDF 格式导出
"""
import io
import csv
import json
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.database import get_db
from app.models.models import Paper, Author, Citation, Scholar
from app.schemas.schemas import ApiResponse

router = APIRouter(prefix="/export", tags=["export"])


# ==================== CSV 导出 ====================

@router.get("/papers/csv")
async def export_papers_csv(
    ccf_rank: Optional[str] = None,
    core_rank: Optional[str] = None,
    year_from: Optional[int] = None,
    year_to: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """
    导出论文数据为 CSV 格式
    
    Args:
        ccf_rank: CCF 评级筛选
        core_rank: CORE 评级筛选
        year_from: 起始年份
        year_to: 结束年份
    """
    query = db.query(Paper)
    
    # 应用筛选
    if ccf_rank:
        query = query.filter(Paper.ccf_rank == ccf_rank)
    if core_rank:
        query = query.filter(Paper.core_rank == core_rank)
    if year_from:
        query = query.filter(Paper.year >= year_from)
    if year_to:
        query = query.filter(Paper.year <= year_to)
    
    papers = query.order_by(Paper.year.desc()).all()
    
    # 创建 CSV
    output = io.StringIO()
    writer = csv.writer(output)
    
    # 写入表头
    writer.writerow([
        'ID', '标题', '年份', '发表场所', 'CCF评级', 'CORE评级',
        '引用次数', 'DOI', '作者', '摘要', '创建时间'
    ])
    
    # 写入数据
    for paper in papers:
        # 解析作者列表
        authors = ""
        if paper.authors_list:
            try:
                authors_data = json.loads(paper.authors_list)
                if isinstance(authors_data, list):
                    authors = "; ".join([
                        a.get("name", a) if isinstance(a, dict) else a
                        for a in authors_data
                    ])
            except:
                authors = paper.authors_list
        
        writer.writerow([
            paper.id,
            paper.title,
            paper.year or '',
            paper.venue or '',
            paper.ccf_rank or '',
            paper.core_rank or '',
            paper.citation_count or 0,
            paper.doi or '',
            authors,
            paper.abstract or '',
            paper.created_at.strftime('%Y-%m-%d %H:%M:%S') if paper.created_at else ''
        ])
    
    output.seek(0)
    
    # 生成文件名
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"papers_export_{timestamp}.csv"
    
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode('utf-8-sig')),  # BOM for Excel
        media_type='text/csv',
        headers={'Content-Disposition': f'attachment; filename="{filename}"'}
    )


@router.get("/citations/csv")
async def export_citations_csv(
    paper_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """
    导出引用数据为 CSV 格式
    
    Args:
        paper_id: 论文ID筛选（可选）
    """
    query = db.query(Citation)
    
    if paper_id:
        query = query.filter(Citation.original_paper_id == paper_id)
    
    citations = query.order_by(Citation.citing_year.desc()).all()
    
    # 创建 CSV
    output = io.StringIO()
    writer = csv.writer(output)
    
    # 写入表头
    writer.writerow([
        'ID', '被引论文ID', '被引论文标题', '引用论文标题', 
        '引用论文发表场所', '引用年份', '引用论文作者', '创建时间'
    ])
    
    # 写入数据
    for citation in citations:
        writer.writerow([
            citation.id,
            citation.original_paper_id,
            citation.original_paper.title if citation.original_paper else '',
            citation.citing_paper_title,
            citation.citing_paper_venue or '',
            citation.citing_year or '',
            citation.citing_paper_authors or '',
            citation.created_at.strftime('%Y-%m-%d %H:%M:%S') if citation.created_at else ''
        ])
    
    output.seek(0)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"citations_export_{timestamp}.csv"
    
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode('utf-8-sig')),
        media_type='text/csv',
        headers={'Content-Disposition': f'attachment; filename="{filename}"'}
    )


@router.get("/scholars/csv")
async def export_scholars_csv(
    db: Session = Depends(get_db)
):
    """导出学者数据为 CSV 格式"""
    scholars = db.query(Scholar).order_by(Scholar.citation_count.desc()).all()
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    writer.writerow([
        'ID', '姓名', '机构', 'H-Index', '总引用数',
        'Google Scholar ID', 'Semantic Scholar ID', '是否大佬',
        '研究兴趣', '荣誉', '备注', '最后同步时间'
    ])
    
    for scholar in scholars:
        # 解析 JSON 字段
        interests = ""
        if scholar.research_interests:
            try:
                interests_data = json.loads(scholar.research_interests)
                if isinstance(interests_data, list):
                    interests = "; ".join(interests_data)
            except:
                interests = scholar.research_interests
        
        honors = ""
        if scholar.honors:
            try:
                honors_data = json.loads(scholar.honors)
                if isinstance(honors_data, list):
                    honors = "; ".join(honors_data)
            except:
                honors = scholar.honors
        
        writer.writerow([
            scholar.id,
            scholar.name,
            scholar.institution or '',
            scholar.h_index or 0,
            scholar.citation_count or 0,
            scholar.google_scholar_id or '',
            scholar.semantic_scholar_id or '',
            '是' if scholar.is_big_shot else '否',
            interests,
            honors,
            scholar.notes or '',
            scholar.last_synced_at.strftime('%Y-%m-%d %H:%M:%S') if scholar.last_synced_at else ''
        ])
    
    output.seek(0)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"scholars_export_{timestamp}.csv"
    
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode('utf-8-sig')),
        media_type='text/csv',
        headers={'Content-Disposition': f'attachment; filename="{filename}"'}
    )


# ==================== PDF 导出 ====================

@router.get("/papers/pdf")
async def export_papers_pdf(
    ccf_rank: Optional[str] = None,
    core_rank: Optional[str] = None,
    year_from: Optional[int] = None,
    year_to: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """
    导出论文数据为 PDF 格式
    生成格式化的论文列表报告
    """
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
    except ImportError:
        raise HTTPException(
            status_code=500, 
            detail="PDF generation requires reportlab package. Install with: pip install reportlab"
        )
    
    query = db.query(Paper)
    
    if ccf_rank:
        query = query.filter(Paper.ccf_rank == ccf_rank)
    if core_rank:
        query = query.filter(Paper.core_rank == core_rank)
    if year_from:
        query = query.filter(Paper.year >= year_from)
    if year_to:
        query = query.filter(Paper.year <= year_to)
    
    papers = query.order_by(Paper.year.desc()).all()
    
    # 创建 PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    
    # 尝试注册中文字体（如果可用）
    try:
        pdfmetrics.registerFont(TTFont('SimHei', '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'))
        styles.add(ParagraphStyle(
            name='ChineseTitle',
            fontName='SimHei',
            fontSize=18,
            spaceAfter=20
        ))
        styles.add(ParagraphStyle(
            name='ChineseNormal',
            fontName='SimHei',
            fontSize=10
        ))
        title_style = styles['ChineseTitle']
        normal_style = styles['ChineseNormal']
    except:
        title_style = styles['Title']
        normal_style = styles['Normal']
    
    elements = []
    
    # 标题
    elements.append(Paragraph("Scholar Agent - Paper Export Report", title_style))
    elements.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", normal_style))
    elements.append(Paragraph(f"Total Papers: {len(papers)}", normal_style))
    elements.append(Spacer(1, 20))
    
    # 论文列表
    for i, paper in enumerate(papers, 1):
        # 标题
        title_text = f"{i}. {paper.title}"
        elements.append(Paragraph(title_text, styles['Heading2']))
        
        # 详情表格
        data = [
            ['Year:', str(paper.year or 'N/A')],
            ['Venue:', paper.venue or 'N/A'],
            ['CCF Rank:', paper.ccf_rank or 'N/A'],
            ['CORE Rank:', paper.core_rank or 'N/A'],
            ['Citations:', str(paper.citation_count or 0)],
            ['DOI:', paper.doi or 'N/A'],
        ]
        
        # 作者
        if paper.authors_list:
            try:
                authors_data = json.loads(paper.authors_list)
                if isinstance(authors_data, list):
                    authors = ", ".join([
                        a.get("name", a) if isinstance(a, dict) else a
                        for a in authors_data[:5]
                    ])
                    if len(authors_data) > 5:
                        authors += f" et al. ({len(authors_data)} authors)"
                    data.append(['Authors:', authors])
            except:
                pass
        
        table = Table(data, colWidths=[1.2*inch, 5*inch])
        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.grey),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ]))
        
        elements.append(table)
        elements.append(Spacer(1, 15))
    
    doc.build(elements)
    buffer.seek(0)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"papers_export_{timestamp}.pdf"
    
    return StreamingResponse(
        buffer,
        media_type='application/pdf',
        headers={'Content-Disposition': f'attachment; filename="{filename}"'}
    )


# ==================== BibTeX 导出 ====================

@router.get("/papers/bibtex")
async def export_papers_bibtex(
    paper_ids: Optional[str] = Query(None, description="Comma-separated paper IDs"),
    db: Session = Depends(get_db)
):
    """
    导出论文为 BibTeX 格式
    便于导入 LaTeX 或文献管理软件
    """
    query = db.query(Paper)
    
    if paper_ids:
        ids = [int(id.strip()) for id in paper_ids.split(',') if id.strip().isdigit()]
        query = query.filter(Paper.id.in_(ids))
    
    papers = query.order_by(Paper.year.desc()).all()
    
    bibtex_entries = []
    
    for paper in papers:
        # 生成 citation key
        first_author = "Unknown"
        if paper.authors_list:
            try:
                authors_data = json.loads(paper.authors_list)
                if authors_data:
                    first = authors_data[0]
                    first_author = first.get("name", first) if isinstance(first, dict) else first
                    first_author = first_author.split()[-1]  # 取姓氏
            except:
                pass
        
        year_str = str(paper.year or 'XXXX')
        citation_key = f"{first_author}{year_str}"
        
        # 确定条目类型
        venue = paper.venue or ""
        venue_lower = venue.lower()
        if any(x in venue_lower for x in ['conference', 'proceedings', 'symposium']):
            entry_type = "inproceedings"
        elif any(x in venue_lower for x in ['journal', 'transactions', 'letters']):
            entry_type = "article"
        else:
            entry_type = "misc"
        
        # 构建 BibTeX 条目
        lines = [f"@{entry_type}{{{citation_key},"]
        lines.append(f"  title = {{{paper.title}}},")
        
        if paper.authors_list:
            try:
                authors_data = json.loads(paper.authors_list)
                if isinstance(authors_data, list):
                    authors = " and ".join([
                        a.get("name", a) if isinstance(a, dict) else a
                        for a in authors_data
                    ])
                    lines.append(f"  author = {{{authors}}},")
            except:
                pass
        
        if paper.year:
            lines.append(f"  year = {{{paper.year}}},")
        
        if paper.venue:
            if entry_type == "article":
                lines.append(f"  journal = {{{paper.venue}}},")
            else:
                lines.append(f"  booktitle = {{{paper.venue}}},")
        
        if paper.doi:
            lines.append(f"  doi = {{{paper.doi}}},")
        
        lines.append("}")
        
        bibtex_entries.append('\n'.join(lines))
    
    content = '\n\n'.join(bibtex_entries)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"papers_export_{timestamp}.bib"
    
    return StreamingResponse(
        io.BytesIO(content.encode('utf-8')),
        media_type='text/plain',
        headers={'Content-Disposition': f'attachment; filename="{filename}"'}
    )


@router.get("/paper/{paper_id}/bibtex", response_model=ApiResponse)
async def get_paper_bibtex(paper_id: int, db: Session = Depends(get_db)):
    """
    获取单篇论文的 BibTeX 格式
    用于前端一键复制功能
    """
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="论文不存在")
    
    # 生成 citation key
    first_author = "Unknown"
    if paper.authors_list:
        try:
            authors_data = json.loads(paper.authors_list)
            if authors_data:
                first = authors_data[0]
                first_author = first.get("name", first) if isinstance(first, dict) else first
                first_author = first_author.split()[-1]  # 取姓氏
        except:
            pass
    
    year_str = str(paper.year or 'XXXX')
    citation_key = f"{first_author}{year_str}"
    
    # 确定条目类型
    venue = paper.venue or ""
    venue_lower = venue.lower()
    if any(x in venue_lower for x in ['conference', 'proceedings', 'symposium']):
        entry_type = "inproceedings"
    elif any(x in venue_lower for x in ['journal', 'transactions', 'letters']):
        entry_type = "article"
    else:
        entry_type = "misc"
    
    # 构建 BibTeX 条目
    lines = [f"@{entry_type}{{{citation_key},"]
    lines.append(f"  title = {{{paper.title}}},")
    
    if paper.authors_list:
        try:
            authors_data = json.loads(paper.authors_list)
            if isinstance(authors_data, list):
                authors = " and ".join([
                    a.get("name", a) if isinstance(a, dict) else a
                    for a in authors_data
                ])
                lines.append(f"  author = {{{authors}}},")
        except:
            pass
    
    if paper.year:
        lines.append(f"  year = {{{paper.year}}},")
    
    if paper.venue:
        if entry_type == "article":
            lines.append(f"  journal = {{{paper.venue}}},")
        else:
            lines.append(f"  booktitle = {{{paper.venue}}},")
    
    if paper.doi:
        lines.append(f"  doi = {{{paper.doi}}},")
    
    lines.append("}")
    
    bibtex = '\n'.join(lines)
    
    return ApiResponse(
        code=200,
        message="success",
        data={"bibtex": bibtex, "citation_key": citation_key}
    )


# ==================== JSON 导出 ====================

@router.get("/papers/json")
async def export_papers_json(
    ccf_rank: Optional[str] = None,
    core_rank: Optional[str] = None,
    year_from: Optional[int] = None,
    year_to: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """导出论文数据为 JSON 格式"""
    query = db.query(Paper)
    
    if ccf_rank:
        query = query.filter(Paper.ccf_rank == ccf_rank)
    if core_rank:
        query = query.filter(Paper.core_rank == core_rank)
    if year_from:
        query = query.filter(Paper.year >= year_from)
    if year_to:
        query = query.filter(Paper.year <= year_to)
    
    papers = query.order_by(Paper.year.desc()).all()
    
    data = []
    for paper in papers:
        paper_data = {
            "id": paper.id,
            "title": paper.title,
            "year": paper.year,
            "venue": paper.venue,
            "ccf_rank": paper.ccf_rank,
            "core_rank": paper.core_rank,
            "citation_count": paper.citation_count,
            "doi": paper.doi,
            "abstract": paper.abstract,
            "source_url": paper.source_url,
            "created_at": paper.created_at.isoformat() if paper.created_at else None,
            "updated_at": paper.updated_at.isoformat() if paper.updated_at else None,
        }
        
        # 解析作者
        if paper.authors_list:
            try:
                paper_data["authors"] = json.loads(paper.authors_list)
            except:
                paper_data["authors"] = paper.authors_list
        
        # 解析研究领域
        if paper.research_fields:
            try:
                paper_data["research_fields"] = json.loads(paper.research_fields)
            except:
                paper_data["research_fields"] = paper.research_fields
        
        data.append(paper_data)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"papers_export_{timestamp}.json"
    
    return StreamingResponse(
        io.BytesIO(json.dumps(data, ensure_ascii=False, indent=2).encode('utf-8')),
        media_type='application/json',
        headers={'Content-Disposition': f'attachment; filename="{filename}"'}
    )