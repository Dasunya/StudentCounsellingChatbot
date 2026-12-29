"""Render a focused figure from the actual ontology.ttl triples."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from rdflib import Graph, Namespace, RDFS
import math

BASE = Path(__file__).resolve().parents[1]
C = Namespace("http://example.org/counselling#")
graph = Graph().parse(BASE / "ontology.ttl", format="turtle")
image = Image.new("RGB", (1600, 920), "#f5f7fb")
draw = ImageDraw.Draw(image)
font_dir = Path("C:/Windows/Fonts")
def font(size, bold=False):
    return ImageFont.truetype(str(font_dir / ("segoeuib.ttf" if bold else "segoeui.ttf")), size)
def label(node):
    return str(graph.value(node, RDFS.label) or str(node).split("#")[-1])
def card(box, title, subtitle, fill):
    draw.rounded_rectangle(box, radius=20, fill=fill, outline="#a7b6cb", width=2)
    x, y, _, _ = box
    draw.text((x+22, y+15), title, font=font(29, True), fill="#192c46")
    draw.text((x+22, y+57), subtitle, font=font(21), fill="#405773")
def arrow(start, end, text):
    draw.line([start, end], fill="#526c8a", width=4)
    angle = math.atan2(end[1]-start[1], end[0]-start[0])
    points = [end, (end[0]-16*math.cos(angle-0.5), end[1]-16*math.sin(angle-0.5)),
              (end[0]-16*math.cos(angle+0.5), end[1]-16*math.sin(angle+0.5))]
    draw.polygon(points, fill="#526c8a")
    x, y = (start[0]+end[0])//2, (start[1]+end[1])//2
    bounds = draw.textbbox((0,0), text, font=font(23, True))
    w = bounds[2]+20
    draw.rounded_rectangle((x-w//2,y-19,x+w//2,y+19), radius=8, fill="#f5f7fb")
    draw.text((x-w//2+10,y-16), text, font=font(23, True), fill="#304d70")
draw.text((65,36), "Mira ontology · selected relationships", font=font(43, True), fill="#192c46")
draw.text((65,96), "RDF projection from ontology.ttl", font=font(25), fill="#405773")
left = [(65,245,465,355), (65,575,465,685)]
right = [(1040,165,1535,275), (1040,330,1535,440),
         (1040,495,1535,605), (1040,660,1535,770)]
subjects = [C.ExamStress, C.AcademicDifficulty]
targets = [(C.ExamStress,C.recommendsResource,C.WHOStressGuide),
           (C.ExamStress,C.supportedBy,C.KDUCounselling),
           (C.AcademicDifficulty,C.recommendsResource,C.KDUHandbook),
           (C.AcademicDifficulty,C.supportedBy,C.KDUMentoring)]
for i,(s,p,o) in enumerate(targets):
    if (s,p,o) not in graph:
        raise ValueError(f"Missing ontology triple: {s} {p} {o}")
    b = left[subjects.index(s)]
    arrow((b[2],(b[1]+b[3])//2), (right[i][0],(right[i][1]+right[i][3])//2),
          str(p).split("#")[-1])
for s,b in zip(subjects,left):
    card(b,label(s),"Student concern","#dce9ff")
for (_,_,o),b in zip(targets,right):
    card(b,label(o),"Guidance document" if o in (C.WHOStressGuide,C.KDUHandbook) else "Referral service","#e1f2e9")
draw.text((65,844), "Selected edges only. Class definitions and all relationships are in ontology.ttl.",
          font=font(23), fill="#405773")
image.save(BASE / "evidence" / "E5-ontology-figure.png")
