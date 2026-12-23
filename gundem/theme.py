"""Panel görsel dili: lacivert/amber/gri palet, düz dolgu, gölgesiz, yalnızca yatay çizgiler.
Başlıklar Montserrat, kaynak notu ve gövde alt metni Times New Roman. Palet dışı renk kullanılmaz."""

LACIVERT = "#0B3C5D"
AMBER = "#D9822B"
METIN = "#1D1D1B"
ZEMIN = "#E6EEF3"
ACIK_GRI = "#C5CED6"
GRI = "#4A5560"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;600;700&display=swap');
html, body, [class*="css"], .stApp {{ font-family: 'Montserrat', Arial, sans-serif; color: {METIN}; }}
h1, h2, h3, h4 {{ font-family: 'Montserrat', Arial, sans-serif !important; color: {LACIVERT} !important; font-weight: 700 !important; }}
[data-testid="stMainBlockContainer"] {{ padding-top: 3rem; }}
h1 {{ border-bottom: 3px solid {LACIVERT}; padding-bottom: .35rem; letter-spacing: -.01em; }}
h2, h3 {{ border-bottom: 1px solid {ACIK_GRI}; padding-bottom: .2rem; }}
a, a:visited, [data-testid="stMarkdownContainer"] a {{ color: {LACIVERT} !important; }}
a:hover, [data-testid="stMarkdownContainer"] a:hover {{ color: {AMBER} !important; }}
/* kaynak notu ve açıklamalar: Times New Roman, gri */
[data-testid="stCaptionContainer"], .kaynak {{ font-family: 'Times New Roman', Times, serif !important; color: {GRI} !important; font-size: .9rem; }}
/* düğme ve girdiler: düz dolgu, gölge yok */
.stButton>button, .stDownloadButton>button {{ background: {LACIVERT}; color: #fff; border: 0; border-radius: 2px; box-shadow: none; }}
.stButton>button:hover {{ background: {AMBER}; color: #fff; }}
[data-baseweb="tag"] {{ background-color: {ZEMIN} !important; color: {LACIVERT} !important; border-radius: 2px; }}
[data-testid="stExpander"] {{ border: 1px solid {ACIK_GRI}; border-radius: 2px; box-shadow: none; }}
[data-testid="stAlert"] {{ background: {ZEMIN}; color: {METIN}; border-left: 4px solid {LACIVERT}; border-radius: 2px; }}
/* haber listesi */
.konu {{ display: inline-block; background: {ZEMIN}; color: {LACIVERT}; font-size: .72rem; padding: 0 .45rem;
        margin: .05rem .25rem 0 0; border-radius: 2px; font-weight: 600; }}
.hkaynak {{ color: {GRI}; font-family: 'Times New Roman', Times, serif; }}
/* öneri kartları */
.firsat {{ border: 1px solid {ACIK_GRI}; border-top: 4px solid {LACIVERT}; padding: .6rem .8rem; margin-bottom: .7rem; }}
.firsat .fb {{ font-weight: 700; color: {LACIVERT}; font-size: 1rem; }}
.firsat .puan {{ float: right; background: {LACIVERT}; color: #fff; font-weight: 700; font-size: .8rem;
                padding: 0 .5rem; border-radius: 2px; }}
.firsat ul {{ margin: .35rem 0 0 1rem; padding: 0; font-size: .88rem; }}
.firsat .ozet {{ font-family: 'Times New Roman', Times, serif; color: {GRI}; font-size: .9rem; margin-top: .15rem; }}
.firsat .alt {{ font-weight: 700; font-size: .78rem; color: {GRI}; margin: .6rem 0 .1rem; letter-spacing: .02em; }}
.firsat .tez {{ font-size: .97rem; font-weight: 600; margin: .35rem 0 .2rem; }}
.firsat .hb {{ padding: .25rem 0; border-bottom: 1px solid {ACIK_GRI}; font-size: .92rem; }}
.firsat .hb:last-child {{ border-bottom: 0; }}
.guncel {{ font-family: 'Times New Roman', Times, serif; color: {GRI}; font-size: .9rem; margin: .45rem 0 .8rem; }}
/* göstergeler */
.gosterge {{ border-top: 4px solid {LACIVERT}; padding: .4rem 0 .7rem; }}
.gosterge .ad {{ font-weight: 600; font-size: .85rem; color: {GRI}; }}
.gosterge .deger {{ font-weight: 700; font-size: 1.45rem; color: {LACIVERT}; line-height: 1.3; }}
.yayin {{ padding: .55rem 0; border-bottom: 1px solid {ACIK_GRI}; }}
.yayin .bas {{ font-weight: 600; }}
/* ay takvimi */
.ay-baslik {{ background: {LACIVERT}; color: #fff; font-weight: 700; padding: .5rem .8rem; letter-spacing: .02em; margin-top: 1.2rem; }}
table.takvim {{ width: 100%; border-collapse: collapse; table-layout: fixed; }}
table.takvim th {{ background: {ZEMIN}; color: {LACIVERT}; font-size: .78rem; padding: .3rem; text-align: center; border-bottom: 2px solid {LACIVERT}; }}
table.takvim td {{ vertical-align: top; height: 110px; padding: .25rem .35rem; border-bottom: 1px solid {ACIK_GRI};
                  border-right: 0; font-size: .72rem; line-height: 1.25; }}
table.takvim td.bos {{ background: #fff; }}
table.takvim td.hs {{ background: #F5F8FA; }}
table.takvim td.bugun {{ outline: 2px solid {AMBER}; outline-offset: -2px; }}
table.takvim td.gecmis {{ opacity: .55; }}
.gn {{ font-weight: 700; font-size: .85rem; color: {METIN}; }}
td.bugun .gn {{ color: {AMBER}; }}
.ev {{ margin-top: .2rem; padding-left: .7rem; text-indent: -.7rem; color: {METIN}; }}
@media (max-width: 760px) {{ table.takvim td {{ height: 90px; font-size: .62rem; }} }}
</style>
"""
