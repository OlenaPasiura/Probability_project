"""Keep tables (and their captions) on one page: keepNext on table paragraphs, cantSplit rows."""
import re, sys, zipfile, shutil
src = sys.argv[1]; tmp = src + '.tmp'
with zipfile.ZipFile(src) as z:
    items = {n: z.read(n) for n in z.namelist()}
d = items['word/document.xml'].decode()

def keep(p):  # add keepNext to a paragraph
    if '<w:pPr>' in p:
        return p.replace('<w:pPr>', '<w:pPr><w:keepNext/><w:keepLines/>', 1)
    return re.sub(r'(<w:p(?: [^>]*)?>)', r'\1<w:pPr><w:keepNext/><w:keepLines/></w:pPr>', p, count=1)

def fix_tbl(m):
    t = m.group(0)
    rows = re.findall(r'<w:tr[ >].*?</w:tr>', t, re.S)
    for r in rows[:-1]:  # all rows but last keep with next
        nr = re.sub(r'<w:p(?: [^>]*)?>.*?</w:p>', lambda pm: keep(pm.group(0)), r, flags=re.S)
        t = t.replace(r, nr, 1)
    t = re.sub(r'<w:trPr>', '<w:trPr><w:cantSplit/>', t)
    t = re.sub(r'(<w:tr(?: [^>]*)?>)(?!<w:trPr>)', r'\1<w:trPr><w:cantSplit/></w:trPr>', t)
    return t
d = re.sub(r'<w:tbl>.*?</w:tbl>', fix_tbl, d, flags=re.S)
# caption paragraphs ("Table N.") keep with the table that follows
d = re.sub(r'<w:p(?: [^>]*)?>(?:(?!</w:p>).)*?Table \d+\..*?</w:p>', lambda m: keep(m.group(0)), d, flags=re.S)
items['word/document.xml'] = d.encode()
with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as z:
    for n, b in items.items(): z.writestr(n, b)
shutil.move(tmp, src)
