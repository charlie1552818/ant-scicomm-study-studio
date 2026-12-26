# -*- coding: utf-8 -*-
"""
使用 XeLaTeX + TikZ 独立编译两幅严格沿用 _original.docx 绘图风格的纯黑白矢量机制框图：
- 100% 纯白填充、细黑边框、大圆角矩形（零灰底填充、零分隔标题条）；
- 图 2（fig_process_translation.png）：外圆角白框嵌套内圆角白框 + 宋体标题 + 实心黑灰块状右箭头；
- 图 3（fig_dual_mechanism.png）：虚线圆角分栏 + 宋体加粗栏题直接置于白底 + 白色圆角胶囊子框 + 锐利黑直角箭头。
"""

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

# 对应原稿 image1.emf：五个大圆角纯白细线外框 + 宋体常规大字标题 + 统一高度两行内圆角白框 + 实心黑灰块状右箭头
TEX_FIG_PROCESS = TEX_HEADER + r"""
\begin{document}
\begin{tikzpicture}[
  outer/.style={rectangle, rounded corners=11pt, draw=black, line width=0.45pt, fill=white,
                minimum width=3.20cm, minimum height=2.20cm},
  inner/.style={rectangle, rounded corners=8.5pt, draw=black, line width=0.40pt, fill=white,
                text width=2.76cm, minimum height=0.92cm, align=center,
                font=\rmfamily\fontsize{7.4pt}{10.0pt}\selectfont, text=black,
                inner xsep=3pt, inner ysep=3pt},
  steptitle/.style={font=\rmfamily\fontsize{10.0pt}{12pt}\selectfont, text=black, align=center}
]
\def\stepx{3.92}

% 1
\node[outer] (o1) at (0*\stepx, 0) {};
\node[steptitle] at ($(o1.north)+(0,-0.52cm)$) {共同任务界定};
\node[inner] (i1) at ($(o1.south)+(0,0.62cm)$) {科普卫星、海洋科考\\工程体验与{\sffamily STEAM}};

% 2
\node[outer] (o2) at (1*\stepx, 0) {};
\node[steptitle] at ($(o2.north)+(0,-0.52cm)$) {资源和角色配置};
\node[inner] (i2) at ($(o2.south)+(0,0.62cm)$) {高校知识、企业设备\\组织渠道与资金支持};

% 3
\node[outer] (o3) at (2*\stepx, 0) {};
\node[steptitle] at ($(o3.north)+(0,-0.52cm)$) {主体正式联结};
\node[inner] (i3) at ($(o3.south)+(0,0.62cm)$) {联合主办、协办\\资助或合作协议};

% 4
\node[outer] (o4) at (3*\stepx, 0) {};
\node[steptitle] at ($(o4.north)+(0,-0.52cm)$) {传播活动实施};
\node[inner] (i4) at ($(o4.south)+(0,0.62cm)$) {实验展示、制作比赛\\科考研学与互动体验};

% 5
\node[outer] (o5) at (4*\stepx, 0) {};
\node[steptitle] at ($(o5.north)+(0,-0.52cm)$) {延续与反馈};
\node[inner] (i5) at ($(o5.south)+(0,0.62cm)$) {跨年度重复实施\\合作关系再出现};

% 实心多边形块状右箭头（严格复现原稿 image1.emf 块状箭头造型，纯黑白灰度印刷）
\foreach \i/\j in {1/2, 2/3, 3/4, 4/5}{
  \path ($(o\i.east)!0.5!(o\j.west)$) coordinate (m\i);
  \filldraw[fill=arrowFill, draw=black, line width=0.45pt]
    ($(m\i)+(-0.30cm, 0.055cm)$) -- ($(m\i)+(0.08cm, 0.055cm)$) -- ($(m\i)+(0.08cm, 0.125cm)$)
    -- ($(m\i)+(0.31cm, 0cm)$) -- ($(m\i)+(0.08cm, -0.125cm)$) -- ($(m\i)+(0.08cm, -0.055cm)$)
    -- ($(m\i)+(-0.30cm, -0.055cm)$) -- cycle;
}
\end{tikzpicture}
\end{document}
"""

# 对应原稿 image2.emf：纯白底色、细黑实线/虚线大圆角框、无灰底标题条、白色胶囊子框、黑折线粗箭头
TEX_FIG_DUAL = TEX_HEADER + r"""
\begin{document}
\begin{tikzpicture}[
  font=\rmfamily\fontsize{9.5pt}{11.5pt}\selectfont,
  mainbox/.style={rectangle, rounded corners=15pt, draw=black, line width=0.55pt, fill=white,
                  minimum width=8.2cm, minimum height=1.52cm, align=center, text=black,
                  inner xsep=10pt, inner ysep=6pt},
  pill/.style={rectangle, rounded corners=11.5pt, draw=black, line width=0.5pt, fill=white,
               minimum width=5.45cm, minimum height=0.88cm, align=center,
               font=\rmfamily\fontsize{9.4pt}{11.2pt}\selectfont, text=black,
               inner xsep=6pt, inner ysep=3pt},
  botpill/.style={rectangle, rounded corners=11.5pt, draw=black, line width=0.5pt, fill=white,
                  minimum width=5.25cm, minimum height=0.88cm, align=center,
                  font=\rmfamily\fontsize{9.4pt}{11.2pt}\selectfont, text=black,
                  inner xsep=6pt, inner ysep=3pt},
  colbox/.style={rectangle, rounded corners=17pt, draw=black, dashed,
                 dash pattern=on 3.2pt off 2.2pt, line width=0.55pt, fill=white},
  botouter/.style={rectangle, rounded corners=18pt, draw=black, line width=0.55pt, fill=white},
  stem/.style={draw=black, line width=0.75pt},
  drop/.style={-{Latex[length=2.8mm,width=1.8mm]}, draw=black, line width=1.45pt}
]
% 顶层起点
\node[mainbox] (top) at (0, 0) {
  {\rmfamily\bfseries\fontsize{11.5pt}{13.5pt}\selectfont 共同传播任务}\\[4pt]
  {\rmfamily\fontsize{8.8pt}{10.5pt}\selectfont 航天教育、海洋科考、工程实践、{\sffamily STEAM}教育}
};

% 左栏：关系转译（虚线大圆角白框，标题直接置于白底，下方四个白色圆角胶囊）
\def\colx{3.95}
\node[align=center, text=black] (lhdr) at (-\colx, -2.55) {
  {\rmfamily\bfseries\fontsize{11.2pt}{13pt}\selectfont 关系转译}\\[3pt]
  {\rmfamily\fontsize{8.8pt}{10.5pt}\selectfont 异质行动者的组织联结}
};
\node[pill] (l1) at (-\colx, -3.72) {合作协议与需求对接};
\node[pill] (l2) at (-\colx, -4.98) {主体征召与角色配置};
\node[pill] (l3) at (-\colx, -6.24) {知识、技术与经费资源配置};
\node[pill] (l4) at (-\colx, -7.50) {异质主体组织联结与跨地区共办};
\node[colbox, inner xsep=11pt, inner ysep=10pt, fit=(lhdr)(l1)(l2)(l3)(l4)] (lbox) {};
% 前景节点置顶
\node[align=center, text=black] at (lhdr) {
  {\rmfamily\bfseries\fontsize{11.2pt}{13pt}\selectfont 关系转译}\\[3pt]
  {\rmfamily\fontsize{8.8pt}{10.5pt}\selectfont 异质行动者的组织联结}
};
\node[pill] at (l1) {合作协议与需求对接};
\node[pill] at (l2) {主体征召与角色配置};
\node[pill] at (l3) {知识、技术与经费资源配置};
\node[pill] at (l4) {异质主体组织联结与跨地区共办};

% 右栏：知识转译
\node[align=center, text=black] (rhdr) at (\colx, -2.55) {
  {\rmfamily\bfseries\fontsize{11.2pt}{13pt}\selectfont 知识转译}\\[3pt]
  {\rmfamily\fontsize{8.8pt}{10.5pt}\selectfont 技术中介与知识呈现}
};
\node[pill] (r1) at (\colx, -3.72) {专业科学知识与科研资源};
\node[pill] (r2) at (\colx, -4.98) {便携器材与专用科研设施};
\node[pill] (r3) at (\colx, -6.24) {课程设计与情境呈现};
\node[pill] (r4) at (\colx, -7.50) {设备演示、实践操作与互动体验};
\node[colbox, inner xsep=11pt, inner ysep=10pt, fit=(rhdr)(r1)(r2)(r3)(r4)] (rbox) {};
\node[align=center, text=black] at (rhdr) {
  {\rmfamily\bfseries\fontsize{11.2pt}{13pt}\selectfont 知识转译}\\[3pt]
  {\rmfamily\fontsize{8.8pt}{10.5pt}\selectfont 技术中介与知识呈现}
};
\node[pill] at (r1) {专业科学知识与科研资源};
\node[pill] at (r2) {便携器材与专用科研设施};
\node[pill] at (r3) {课程设计与情境呈现};
\node[pill] at (r4) {设备演示、实践操作与互动体验};

% 中下汇合：项目实施与组织动员
\node[mainbox] (mid) at (0, -9.95) {
  {\rmfamily\bfseries\fontsize{11.5pt}{13.5pt}\selectfont 项目实施与组织动员}\\[4pt]
  {\rmfamily\fontsize{8.8pt}{10.5pt}\selectfont 科普课程、机器人赛事、实践工作坊、科考研学}
};

% 底层：持续动员与网络维系（大圆角白框 + 顶置加粗宋体标题 + 并排双白底胶囊）
\node[font=\rmfamily\bfseries\fontsize{11.2pt}{13pt}\selectfont, text=black] (btitle) at (0, -11.98) {持续动员与网络维系};
\node[botpill] (b1) at (-2.95, -12.92) {项目跨年度实施与经费设施依托};
\node[botpill] (b2) at (2.95, -12.92)  {合作伙伴重复参与与校际协同};
\node[botouter, inner xsep=14pt, inner ysep=10pt, fit=(btitle)(b1)(b2)] (bbox) {};
\node[font=\rmfamily\bfseries\fontsize{11.2pt}{13pt}\selectfont, text=black] at (btitle) {持续动员与网络维系};
\node[botpill] at (b1) {项目跨年度实施与经费设施依托};
\node[botpill] at (b2) {合作伙伴重复参与与校际协同};

% 锐利正交连接线与粗黑落点箭头（严格对应原稿 image2.emf 比例与线重）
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
