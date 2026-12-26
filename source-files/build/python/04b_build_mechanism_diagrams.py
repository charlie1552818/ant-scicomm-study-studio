import pathlib
import shutil
import subprocess
import tempfile
import pymupdf

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent.parent
OUT_DIRS = [
    BASE_DIR / "build" / "latex" / "journal" / "figures",
    BASE_DIR / "build" / "latex" / "report" / "figures",
    BASE_DIR / "data" / "network_analysis" / "figures",
]
for d in OUT_DIRS:
    d.mkdir(parents=True, exist_ok=True)

TEX_HEADER = r"""\documentclass[tikz,border=4pt]{standalone}
\usepackage{ctex}
\setCJKmainfont[BoldFont=SimSun,BoldFeatures={FakeBold=2.2}]{SimSun}
\setCJKsansfont[BoldFont=SimHei,BoldFeatures={FakeBold=1.8}]{SimHei}
\setmainfont{Times New Roman}
\setsansfont{Calibri}
\usepackage{tikz}
\usetikzlibrary{arrows.meta,positioning,fit,calc,shapes.arrows}
\definecolor{arrowFill}{HTML}{262626}
"""

TEX_FIG_PROCESS = TEX_HEADER + r"""
\begin{document}
\begin{tikzpicture}[
  outer/.style={rectangle, rounded corners=11pt, draw=black, line width=0.45pt, fill=white,
                minimum width=3.56cm, minimum height=2.26cm},
  inner/.style={rectangle, rounded corners=8.5pt, draw=black, line width=0.40pt, fill=white,
                text width=3.18cm, minimum height=0.96cm, align=center,
                font=\rmfamily\fontsize{7.4pt}{10.2pt}\selectfont, text=black,
                inner xsep=3pt, inner ysep=3pt},
  steptitle/.style={font=\rmfamily\fontsize{10.0pt}{12pt}\selectfont, text=black, align=center}
]
\def\stepx{4.26}

\node[outer] (o1) at (0*\stepx, 0) {};
\node[steptitle] at ($(o1.north)+(0,-0.50cm)$) {共同任务界定};
\node[inner] (i1) at ($(o1.south)+(0,0.64cm)$) {15项自主与31项共定\\科普卫星、科考与{\sffamily STEAM}};

\node[outer] (o2) at (1*\stepx, 0) {};
\node[steptitle] at ($(o2.north)+(0,-0.50cm)$) {资源和角色配置};
\node[inner] (i2) at ($(o2.south)+(0,0.64cm)$) {6类校外角色与资助\\器材类与设施类分化};

\node[outer] (o3) at (2*\stepx, 0) {};
\node[steptitle] at ($(o3.north)+(0,-0.50cm)$) {主体正式联结};
\node[inner] (i3) at ($(o3.south)+(0,0.64cm)$) {联合主办、协办协议\\跨区共办与P23联结};

\node[outer] (o4) at (3*\stepx, 0) {};
\node[steptitle] at ($(o4.north)+(0,-0.50cm)$) {传播活动实施};
\node[inner] (i4) at ($(o4.south)+(0,0.64cm)$) {42项实操互动与展示\\通用载体支撑类别连通};

\node[outer] (o5) at (4*\stepx, 0) {};
\node[steptitle] at ($(o5.north)+(0,-0.50cm)$) {延续与反馈};
\node[inner] (i5) at ($(o5.south)+(0,0.64cm)$) {29项续办与伙伴延续\\经费或专用设施依托};

\foreach \i/\j in {1/2, 2/3, 3/4, 4/5}{
  \path ($(o\i.east)!0.5!(o\j.west)$) coordinate (m\i);
  \filldraw[fill=arrowFill, draw=black, line width=0.45pt]
    ($(m\i)+(-0.28cm, 0.055cm)$) -- ($(m\i)+(0.08cm, 0.055cm)$) -- ($(m\i)+(0.08cm, 0.125cm)$)
    -- ($(m\i)+(0.29cm, 0cm)$) -- ($(m\i)+(0.08cm, -0.125cm)$) -- ($(m\i)+(0.08cm, -0.055cm)$)
    -- ($(m\i)+(-0.28cm, -0.055cm)$) -- cycle;
}
\end{tikzpicture}
\end{document}
"""

TEX_FIG_DUAL = TEX_HEADER + r"""
\begin{document}
\begin{tikzpicture}[
  font=\rmfamily\fontsize{9.5pt}{11.5pt}\selectfont,
  mainbox/.style={rectangle, rounded corners=15pt, draw=black, line width=0.55pt, fill=white,
                  minimum width=9.4cm, minimum height=1.52cm, align=center, text=black,
                  inner xsep=10pt, inner ysep=6pt},
  pill/.style={rectangle, rounded corners=11.5pt, draw=black, line width=0.5pt, fill=white,
               minimum width=6.30cm, minimum height=0.88cm, align=center,
               font=\rmfamily\fontsize{9.0pt}{11.0pt}\selectfont, text=black,
               inner xsep=7pt, inner ysep=3pt},
  botpill/.style={rectangle, rounded corners=11.5pt, draw=black, line width=0.5pt, fill=white,
                  minimum width=6.15cm, minimum height=0.88cm, align=center,
                  font=\rmfamily\fontsize{9.0pt}{11.0pt}\selectfont, text=black,
                  inner xsep=7pt, inner ysep=3pt},
  colbox/.style={rectangle, rounded corners=17pt, draw=black, dashed,
                 dash pattern=on 3.2pt off 2.2pt, line width=0.55pt, fill=white},
  botouter/.style={rectangle, rounded corners=18pt, draw=black, line width=0.55pt, fill=white},
  stem/.style={draw=black, line width=0.75pt},
  drop/.style={-{Latex[length=2.8mm,width=1.8mm]}, draw=black, line width=1.45pt}
]
\node[mainbox] (top) at (0, 0) {
  {\rmfamily\bfseries\fontsize{11.5pt}{13.5pt}\selectfont 共同传播任务}\\[4pt]
  {\rmfamily\fontsize{8.8pt}{10.5pt}\selectfont 航天教育、海洋科考、工程实践与{\sffamily STEAM}教育}
};

\def\colx{4.32}
\node[align=center, text=black] (lhdr) at (-\colx, -2.55) {
  {\rmfamily\bfseries\fontsize{11.2pt}{13pt}\selectfont 关系转译}\\[3pt]
  {\rmfamily\fontsize{8.6pt}{10.4pt}\selectfont 人类行动者组织联结与网络结构}
};
\node[pill] (l1) at (-\colx, -3.72) {自主设题与合作协议对接};
\node[pill] (l2) at (-\colx, -4.98) {6类校外角色分工与资金技术投入};
\node[pill] (l3) at (-\colx, -6.24) {节点强度集聚与7个局域社群分化};
\node[pill] (l4) at (-\colx, -7.50) {跨法域共办与关键项目P23联结};
\node[colbox, inner xsep=11pt, inner ysep=10pt, fit=(lhdr)(l1)(l2)(l3)(l4)] (lbox) {};
\node[align=center, text=black] at (lhdr) {
  {\rmfamily\bfseries\fontsize{11.2pt}{13pt}\selectfont 关系转译}\\[3pt]
  {\rmfamily\fontsize{8.6pt}{10.4pt}\selectfont 人类行动者组织联结与网络结构}
};
\node[pill] at (l1) {自主设题与合作协议对接};
\node[pill] at (l2) {6类校外角色分工与资金技术投入};
\node[pill] at (l3) {节点强度集聚与7个局域社群分化};
\node[pill] at (l4) {跨法域共办与关键项目P23联结};

\node[align=center, text=black] (rhdr) at (\colx, -2.55) {
  {\rmfamily\bfseries\fontsize{11.2pt}{13pt}\selectfont 知识转译}\\[3pt]
  {\rmfamily\fontsize{8.6pt}{10.4pt}\selectfont 非人载体中介与零模型组合分化}
};
\node[pill] (r1) at (\colx, -3.72) {科研知识情境呈现与42项实操互动};
\node[pill] (r2) at (\colx, -4.98) {器材类与设施类显著分离且极少同用};
\node[pill] (r3) at (\colx, -6.24) {通用载体N02、N08、N10高中心性连通};
\node[pill] (r4) at (\colx, -7.50) {类别共享全连通与跨校设施自有隔离};
\node[colbox, inner xsep=11pt, inner ysep=10pt, fit=(rhdr)(r1)(r2)(r3)(r4)] (rbox) {};
\node[align=center, text=black] at (rhdr) {
  {\rmfamily\bfseries\fontsize{11.2pt}{13pt}\selectfont 知识转译}\\[3pt]
  {\rmfamily\fontsize{8.6pt}{10.4pt}\selectfont 非人载体中介与零模型组合分化}
};
\node[pill] at (r1) {科研知识情境呈现与42项实操互动};
\node[pill] at (r2) {器材类与设施类显著分离且极少同用};
\node[pill] at (r3) {通用载体N02、N08、N10高中心性连通};
\node[pill] at (r4) {类别共享全连通与跨校设施自有隔离};

\node[mainbox] (mid) at (0, -9.95) {
  {\rmfamily\bfseries\fontsize{11.5pt}{13.5pt}\selectfont 项目实施与组织动员}\\[4pt]
  {\rmfamily\fontsize{8.2pt}{10.5pt}\selectfont 69个节点的完整网络全连通与59个节点的人类行动者网络局域分化并存}
};

\node[font=\rmfamily\bfseries\fontsize{11.2pt}{13pt}\selectfont, text=black] (btitle) at (0, -11.98) {持续动员与网络维系};
\node[botpill] (b1) at (-3.40, -12.92) {经费资助或专用设施双侧依托促成续办};
\node[botpill] (b2) at (3.40, -12.92)  {9家伙伴延续与相近载体高校共办拓展};
\node[botouter, inner xsep=14pt, inner ysep=10pt, fit=(btitle)(b1)(b2)] (bbox) {};
\node[font=\rmfamily\bfseries\fontsize{11.2pt}{13pt}\selectfont, text=black] at (btitle) {持续动员与网络维系};
\node[botpill] at (b1) {经费资助或专用设施双侧依托促成续办};
\node[botpill] at (b2) {9家伙伴延续与相近载体高校共办拓展};

\draw[stem] (top.south) -- ++(0, -0.34) coordinate (sp);
\draw[stem] (sp -| lbox.north) -- (sp -| rbox.north);
\draw[drop] (sp -| lbox.north) -- (lbox.north);
\draw[drop] (sp -| rbox.north) -- (rbox.north);

\draw[stem] (lbox.south) -- ++(0, -0.40) coordinate (jl);
\draw[stem] (rbox.south) -- ++(0, -0.40) coordinate (jr);
\draw[stem] (jl) -- (jr);
\draw[drop] ($(jl)!0.5!(jr)$) -- (mid.north);

\draw[drop] (mid.south) -- (bbox.north);
\end{tikzpicture}
\end{document}
"""

def compile_diagram(tex_src, stem):
    td = pathlib.Path(tempfile.mkdtemp(prefix=f"diag_{stem}_"))
    tex_path = td / f"{stem}.tex"
    tex_path.write_text(tex_src, encoding="utf-8")
    r = subprocess.run(
        ["xelatex", "-interaction=nonstopmode", "-halt-on-error", f"{stem}.tex"],
        cwd=td, capture_output=True, text=True,
    )
    if r.returncode != 0:
        raise RuntimeError(f"XeLaTeX failed for {stem}:\n{r.stdout[-800:]}")
    pdf_path = td / f"{stem}.pdf"
    doc = pymupdf.open(pdf_path)
    pix = doc[0].get_pixmap(dpi=600, alpha=False)
    png_path = td / f"{stem}.png"
    pix.save(png_path)
    doc.close()
    for d in OUT_DIRS:
        shutil.copy2(png_path, d / f"{stem}.png")
    print(f"Built {stem}.png: {pix.width}x{pix.height} -> copied to {len(OUT_DIRS)} dirs")

if __name__ == "__main__":
    compile_diagram(TEX_FIG_PROCESS, "fig_process_translation")
    compile_diagram(TEX_FIG_DUAL, "fig_dual_mechanism")
