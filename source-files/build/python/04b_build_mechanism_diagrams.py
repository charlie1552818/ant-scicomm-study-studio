# -*- coding: utf-8 -*-
"""
使用 XeLaTeX + TikZ 独立编译两幅纯黑白灰度矢量机制框图（严格遵循锐利直角、浅灰分层底纹、
纯白原子子框、正交实心箭头与黑白印刷规范）：
1. fig_process_translation.png   —— 高校科技传播行动者网络的转译过程
2. fig_dual_mechanism.png        —— 高校科技传播行动者网络的双重转译与关系维系机制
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
\setCJKmainfont{SimSun}[AutoFakeBold=2.2]
\setCJKsansfont{SimHei}[AutoFakeBold=1.8]
\setmainfont{Times New Roman}
\usepackage{tikz}
\usetikzlibrary{arrows.meta,positioning,fit,calc}
\definecolor{bwInk}{HTML}{1A1A1A}
\definecolor{bwDark}{HTML}{3D3D3D}
\definecolor{bwMid}{HTML}{7A7A7A}
\definecolor{bwHdr}{HTML}{E6E6E6}
\definecolor{bwBg}{HTML}{F5F5F5}
"""

TEX_FIG_PROCESS = TEX_HEADER + r"""
\begin{document}
\begin{tikzpicture}[
  font=\sffamily\fontsize{8.5pt}{11pt}\selectfont,
  hdr/.style={rectangle, draw=bwInk, line width=0.65pt, fill=bwHdr,
              text width=2.82cm, minimum height=0.66cm, align=center,
              font=\sffamily\bfseries\fontsize{8.5pt}{10.5pt}\selectfont, text=bwInk,
              inner xsep=3pt, inner ysep=2.5pt},
  body/.style={rectangle, draw=bwInk, line width=0.65pt, fill=white,
               text width=2.82cm, minimum height=1.18cm, align=center,
               font=\rmfamily\fontsize{7.8pt}{10.4pt}\selectfont, text=bwInk,
               inner xsep=3pt, inner ysep=3.5pt},
  arr/.style={-{Stealth[length=2.2mm,width=1.6mm]}, draw=bwInk, line width=0.8pt}
]
\node[hdr]  (h1) at (0,0)      {共同任务确立};
\node[body, below=0pt of h1] (b1) {科普卫星、海洋科考\\工程体验与STEAM};

\node[hdr]  (h2) at (3.65,0)   {资源与角色配置};
\node[body, below=0pt of h2] (b2) {高校知识、企业设备\\组织渠道与资金支持};

\node[hdr]  (h3) at (7.30,0)   {主体正式联结};
\node[body, below=0pt of h3] (b3) {联合主办、协办\\资助与合作协议};

\node[hdr]  (h4) at (10.95,0)  {传播活动实施};
\node[body, below=0pt of h4] (b4) {实验展示、制作比赛\\科考研学与互动体验};

\node[hdr]  (h5) at (14.60,0)  {延续与反馈};
\node[body, below=0pt of h5] (b5) {跨年度重复实施\\合作关系持续运行};

\foreach \i/\j in {1/2, 2/3, 3/4, 4/5}{
  \draw[arr] ($(h\i.north east)!0.5!(b\i.south east)$) -- ($(h\j.north west)!0.5!(b\j.south west)$);
}
\end{tikzpicture}
\end{document}
"""

TEX_FIG_DUAL = TEX_HEADER + r"""
\begin{document}
\begin{tikzpicture}[
  font=\rmfamily\fontsize{8.5pt}{11pt}\selectfont,
  topbox/.style={rectangle, draw=bwInk, line width=0.85pt, fill=bwHdr,
                 minimum width=8.6cm, minimum height=0.92cm, align=center, text=bwInk, inner sep=4pt},
  modhdr/.style={rectangle, draw=bwInk, line width=0.65pt, fill=bwHdr,
                 minimum width=5.6cm, minimum height=0.68cm, align=center, text=bwInk, inner sep=2pt},
  atom/.style={rectangle, draw=bwDark, line width=0.55pt, fill=white,
               minimum width=5.0cm, minimum height=0.62cm, align=center,
               font=\rmfamily\fontsize{8.2pt}{10.5pt}\selectfont, text=bwInk, inner sep=3pt},
  midbox/.style={rectangle, draw=bwInk, line width=0.85pt, fill=bwHdr,
                 minimum width=8.6cm, minimum height=0.92cm, align=center, text=bwInk, inner sep=4pt},
  botatom/.style={rectangle, draw=bwDark, line width=0.6pt, fill=white,
                  text width=4.35cm, minimum height=0.64cm, align=center,
                  font=\rmfamily\fontsize{8.2pt}{10.5pt}\selectfont, text=bwInk,
                  inner xsep=3pt, inner ysep=3pt},
  arr/.style={-{Stealth[length=2.2mm,width=1.6mm]}, draw=bwInk, line width=0.8pt}
]
% 顶层起点
\node[topbox] (top) at (0, 0) {
  {\sffamily\bfseries\fontsize{9.2pt}{11pt}\selectfont 共同传播任务}\\[2pt]
  {\fontsize{8pt}{10pt}\selectfont 航天教育\quad 海洋科考\quad 工程实践\quad STEAM教育}
};

% 左栏：关系转译
\node[modhdr] (lhdr) at (-3.25, -1.55) {
  {\sffamily\bfseries\fontsize{8.8pt}{10.5pt}\selectfont 关系转译}\quad{\fontsize{7.8pt}{10pt}\selectfont 异质行动者的组织联结}
};
\node[atom] (l1) at (-3.25, -2.45) {合作协议与需求对接};
\node[atom] (l2) at (-3.25, -3.28) {主体征召与角色配置};
\node[atom] (l3) at (-3.25, -4.11) {知识、技术与经费资源配置};
\node[atom] (l4) at (-3.25, -4.94) {异质主体组织联结与跨地区共办};
\node[rectangle, draw=bwInk, dashed, line width=0.7pt, fill=bwBg, inner sep=5pt,
      fit=(lhdr)(l1)(l2)(l3)(l4)] (lbox) {};

% 重绘左栏前景节点使之位于容器上方
\node[modhdr] at (lhdr) {
  {\sffamily\bfseries\fontsize{8.8pt}{10.5pt}\selectfont 关系转译}\quad{\fontsize{7.8pt}{10pt}\selectfont 异质行动者的组织联结}
};
\node[atom] at (l1) {合作协议与需求对接};
\node[atom] at (l2) {主体征召与角色配置};
\node[atom] at (l3) {知识、技术与经费资源配置};
\node[atom] at (l4) {异质主体组织联结与跨地区共办};

% 右栏：知识转译
\node[modhdr] (rhdr) at (3.25, -1.55) {
  {\sffamily\bfseries\fontsize{8.8pt}{10.5pt}\selectfont 知识转译}\quad{\fontsize{7.8pt}{10pt}\selectfont 技术中介与知识呈现}
};
\node[atom] (r1) at (3.25, -2.45) {专业科学知识与科研资源};
\node[atom] (r2) at (3.25, -3.28) {便携器材与专用科研设施};
\node[atom] (r3) at (3.25, -4.11) {课程设计与情境呈现};
\node[atom] (r4) at (3.25, -4.94) {设备演示、实践操作与互动体验};
\node[rectangle, draw=bwInk, dashed, line width=0.7pt, fill=bwBg, inner sep=5pt,
      fit=(rhdr)(r1)(r2)(r3)(r4)] (rbox) {};

\node[modhdr] at (rhdr) {
  {\sffamily\bfseries\fontsize{8.8pt}{10.5pt}\selectfont 知识转译}\quad{\fontsize{7.8pt}{10pt}\selectfont 技术中介与知识呈现}
};
\node[atom] at (r1) {专业科学知识与科研资源};
\node[atom] at (r2) {便携器材与专用科研设施};
\node[atom] at (r3) {课程设计与情境呈现};
\node[atom] at (r4) {设备演示、实践操作与互动体验};

% 中下汇合：项目实施与组织动员
\node[midbox] (mid) at (0, -6.85) {
  {\sffamily\bfseries\fontsize{9.2pt}{11pt}\selectfont 项目实施与组织动员}\\[2pt]
  {\fontsize{8pt}{10pt}\selectfont 科普课程\quad 机器人赛事\quad 实践工作坊\quad 科考研学}
};

% 底层：持续动员与网络维系
\node[botatom] (b1) at (-2.42, -9.17) {项目跨年度实施与经费设施依托};
\node[botatom] (b2) at (2.42, -9.17)  {合作伙伴重复参与与校际协同};
\node[font=\sffamily\bfseries\fontsize{8.8pt}{10.5pt}\selectfont, text=bwInk] (btitle) at (0, -8.45) {持续动员与网络维系};
\node[rectangle, draw=bwInk, line width=0.8pt, fill=bwBg, inner sep=5pt,
      fit=(btitle)(b1)(b2)] (bbox) {};
\node[font=\sffamily\bfseries\fontsize{8.8pt}{10.5pt}\selectfont, text=bwInk] at (btitle) {持续动员与网络维系};
\node[botatom] at (b1) {项目跨年度实施与经费设施依托};
\node[botatom] at (b2) {合作伙伴重复参与与校际协同};

% 正交箭头连接
\draw[line width=0.8pt, draw=bwInk] (top.south) -- ++(0, -0.26) coordinate (sp1);
\draw[arr] (sp1) -| (lbox.north);
\draw[arr] (sp1) -| (rbox.north);

\draw[line width=0.8pt, draw=bwInk] (lbox.south) -- ++(0, -0.34) coordinate (jl);
\draw[line width=0.8pt, draw=bwInk] (rbox.south) -- ++(0, -0.34) coordinate (jr);
\draw[line width=0.8pt, draw=bwInk] (jl) -- (jr);
\draw[arr] ($(jl)!0.5!(jr)$) -- (mid.north);

\draw[arr] (mid.south) -- (bbox.north);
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
