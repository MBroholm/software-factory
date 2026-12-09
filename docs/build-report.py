"""Render the editable report.html and shared architecture diagram to five-page PDF.

Use a temporary environment with reportlab==5.1.3 installed; no factory runtime dependency.
Run from any directory: python docs/build-report.py
"""
from pathlib import Path
import xml.etree.ElementTree as ET
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon
from reportlab.graphics import renderSVG
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.pagesizes import A4

ROOT = Path(__file__).resolve().parents[1]
INK = colors.HexColor('#173044')
TEAL = colors.HexColor('#164e63')
NS = '{http://www.w3.org/1999/xhtml}'

def architecture():
    d = Drawing(480, 190)
    def box(x,y,w,title,subtitle,fill='#edf5f8'):
        d.add(Rect(x,y,w,37,rx=4,fillColor=colors.HexColor(fill),strokeColor=TEAL,strokeWidth=.7))
        d.add(String(x+w/2,y+22,title,fontName='Helvetica-Bold',fontSize=9,textAnchor='middle',fillColor=INK))
        d.add(String(x+w/2,y+9,subtitle,fontName='Helvetica',fontSize=7,textAnchor='middle',fillColor=INK))
    def arrow(x,y,x2,y2,both=False):
        d.add(Line(x,y,x2,y2,strokeColor=TEAL,strokeWidth=.8))
        import math
        def head(a,b,c,e):
            v=math.atan2(e-b,c-a);n=4
            d.add(Polygon([c,e,c-n*math.cos(v-.45),e-n*math.sin(v-.45),c-n*math.cos(v+.45),e-n*math.sin(v+.45)],fillColor=TEAL,strokeColor=TEAL))
        head(x,y,x2,y2)
        if both: head(x2,y2,x,y)
    box(0,130,85,'Owner','approval / review','#fff2dd')
    box(115,130,90,'GitHub','issues / PRs')
    box(245,130,95,'n8n','four workflows')
    box(380,130,100,'Runner','GitHub + Docker')
    box(380,65,100,'Coding agent','model-only network','#f4eefa')
    box(245,65,95,'Verifier','offline tests','#f4eefa')
    box(380,0,100,'Model gateway','provider sign-in')
    box(245,0,95,'Model service','external provider','#f3f4f6')
    arrow(85,148,115,148,True);arrow(205,148,245,148,True);arrow(340,148,380,148,True)
    arrow(160,183,160,167);d.add(Line(160,183,430,183,strokeColor=TEAL,strokeWidth=.8));arrow(430,183,430,167)
    arrow(430,130,430,102);arrow(395,130,330,102)
    arrow(430,65,430,37,True);arrow(380,18,340,18,True)
    d.add(String(0,94,'Permanent: n8n, runner, gateway',fontSize=8,fillColor=INK))
    d.add(String(0,80,'Per task: coding agent, verifier',fontSize=8,fillColor=INK))
    d.add(String(0,66,'Setup jobs omitted',fontSize=8,fillColor=INK))
    return d

def tag(e): return e.tag.removeprefix(NS)
def inline(e):
    s=e.text or ''
    for child in e:
        t=tag(child)
        if t=='br': s+='<br/>'
        elif t in ('b','i'): s+=f'<{t}>{inline(child)}</{t}>'
        elif t=='a': s+=f'<a href="{child.attrib["href"]}" color="#176580">{inline(child)}</a>'
        else: raise ValueError(f'Unsupported inline tag {t}')
        s+=child.tail or ''
    return s

styles={
 'p':ParagraphStyle('body',fontName='Helvetica',fontSize=10.2,leading=13.7,textColor=INK,spaceAfter=8),
 'small':ParagraphStyle('small',fontName='Helvetica',fontSize=8.1,leading=10.4,textColor=INK,spaceAfter=7),
 'h1':ParagraphStyle('title',fontName='Helvetica-Bold',fontSize=24,leading=28,textColor=TEAL,spaceAfter=8),
 'h2':ParagraphStyle('heading',fontName='Helvetica-Bold',fontSize=16,leading=20,textColor=TEAL,spaceAfter=11),
 'h3':ParagraphStyle('subheading',fontName='Helvetica-Bold',fontSize=10.5,leading=14,textColor=TEAL,spaceBefore=5,spaceAfter=5),
 'cell':ParagraphStyle('cell',fontName='Helvetica',fontSize=8.5,leading=11,textColor=INK,alignment=TA_LEFT),
 'notice':ParagraphStyle('notice',fontName='Helvetica',fontSize=9,leading=12,textColor=INK,backColor=colors.HexColor('#edf5f8'),borderPadding=7,spaceBefore=6,spaceAfter=10),
}

def footer(canvas, doc):
    canvas.setFont('Helvetica',8);canvas.setFillColor(TEAL)
    canvas.drawString(43,818,'SOFTWARE FACTORY  /  EXAM REPORT DRAFT')
    canvas.drawString(43,25,'8 December 2026  |  Owner review required before submission')
    canvas.drawRightString(552,25,f'{doc.page} / 5')

if __name__=='__main__':
    renderSVG.drawToFile(architecture(),str(ROOT/'docs/architecture.svg'))
    tree=ET.parse(ROOT/'docs/report.html');pages=tree.getroot().find(NS+'body').findall(NS+'section')
    assert len(pages)==5
    flow=[]
    for index,page in enumerate(pages):
        if index: flow.append(PageBreak())
        for e in page:
            t=tag(e)
            if t in ('p','h1','h2','h3'):
                flow.append(Paragraph(inline(e),styles.get(e.attrib.get('class'),styles[t])))
            elif t=='img': flow.extend([architecture(),Spacer(1,8)])
            elif t=='table':
                rows=[]
                for row in e:
                    cells=[]
                    for c in row:
                        value=inline(c)
                        if tag(c)=='th':value='<b>'+value+'</b>'
                        cells.append(Paragraph(value,styles['cell']))
                    rows.append(cells)
                widths=[89,421] if len(rows[0])==2 else [60,122,328]
                table=Table(rows,colWidths=widths,hAlign='LEFT')
                table.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#edf5f8')),('LINEBELOW',(0,0),(-1,-1),.4,colors.HexColor('#ccd7df')),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
                flow.extend([table,Spacer(1,9)])
            else:raise ValueError(t)
    destination=ROOT/'output/pdf/software-factory-report.pdf';destination.parent.mkdir(parents=True,exist_ok=True)
    doc=SimpleDocTemplate(str(destination),pagesize=A4,rightMargin=43,leftMargin=43,topMargin=43,bottomMargin=43,title='Software Factory - exam report draft',author='Project owner review pending')
    doc.build(flow,onFirstPage=footer,onLaterPages=footer)
    if doc.page != 5:
        raise ValueError(f'Report rendered to {doc.page} pages; shorten content to fit five.')
    print(destination)
