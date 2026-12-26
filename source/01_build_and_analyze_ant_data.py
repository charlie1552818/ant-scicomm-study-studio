# -*- coding: utf-8 -*-
"""
粤港澳大湾区高校科技传播行动者网络（ANT）全样本建库、文本分析与人—物异质加权协同网络消融分析脚本
目录规范（遵循根目录 AGENTS.md）：
- 原始网页档案读取：data/raw_projects/P01..P46*.txt
- 结构化编码与文本分析输出：data/coded_dataset/
- 异质加权网络、去非人/去人类消融与敏感性分析输出：data/network_analysis/
- 论文制表数据输出：data/tables/
"""

import csv
import json
import math
import pathlib
import re
from collections import Counter, defaultdict

import networkx as nx
import numpy as np

# ==============================================================================
# 0. 路径配置（严格对齐 academic management 根目录结构）
# ==============================================================================
SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent.parent  # academic management/
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw_projects"
CODED_DIR = DATA_DIR / "coded_dataset"
NET_DIR = DATA_DIR / "network_analysis"
TAB_DIR = DATA_DIR / "tables"

for d in (CODED_DIR, NET_DIR, TAB_DIR):
    d.mkdir(parents=True, exist_ok=True)

INDICATORS = ["T", "H", "C", "X", "R", "V"]

# 10 类标准化非人行动者载体词典（用于人—物异质网络与知识转译谱系分析）
NONHUMAN_DICT = {
    "N01": "机器人与无人系统",
    "N02": "精密分析与工程实验设备",
    "N03": "数字制造与创客装备",
    "N04": "人工智能与数字交互媒介",
    "N05": "航天卫星与空间探测设施",
    "N06": "海洋科考与海岸生态设施",
    "N07": "生命医学与模式生物载体",
    "N08": "自然标本馆与专题科普展厅",
    "N09": "流动科普载具与野外考场",
    "N10": "标准化STEAM课程与赛事规程",
}

UNI_META = {
    "广东工业大学": ("广东", "理工科特色高校"),
    "华南理工大学": ("广东", "理工科特色高校"),
    "南方科技大学": ("广东", "理工科特色高校"),
    "香港科技大学": ("香港", "理工科特色高校"),
    "香港理工大学": ("香港", "理工科特色高校"),
    "澳门科技大学": ("澳门", "理工科特色高校"),
    "中山大学": ("广东", "综合性高校"),
    "深圳大学": ("广东", "综合性高校"),
    "香港大学": ("香港", "综合性高校"),
    "香港中文大学": ("香港", "综合性高校"),
    "澳门大学": ("澳门", "综合性高校"),
}

# ==============================================================================
# 1. 46 项经官网核验并留存 data/raw_projects/ 原文档案的科技传播项目（P01–P46）
#    - P01–P20：严格保留原稿 6 所理工科特色高校编号
#    - P21–P22：南方科技大学补强（均存官网原文）
#    - P23–P46：新增 5 所粤港澳综合性高校（中山大学、深圳大学、香港大学、香港中文大学、澳门大学）
#    - duration_years：持续实施年数/届数权重（1年=1，跨2年/两学年=2，3年=3，4年=4，5年=5）
#    - 2026-12-23 按主办单位官网回查校正 P01、P03、P14、P43、P46 的年份编码，依据见 data/coded_dataset/05_followup_2026.csv：
#      年数统计至 2025 年；2025 年前后仅有一次记录的项目计入 2026 年活动；单一学年计 1 年
# ==============================================================================
PROJECTS = [
    # --- 广东工业大学（广东·理工型，6项）---
    {
        "id": "P01", "university": "广东工业大学", "years": "2024—2025", "duration_years": 2,
        "title": "“萌芽”工程训练体验营",
        "T": 1, "H": 1, "C": 0, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、项目延续",
        "nonhuman_nodes": ["N01", "N02", "N03"],
        "named_tech": "工程训练国家级实验教学示范中心激光加工、3D打印、智能机器人与数控车床",
        "schools_n": 1, "participants_n": 120,
        "official_url": "https://etc.gdut.edu.cn/info/1033/1944.htm",
        "raw_file": "P01_official_raw.txt",
        "external_actors": [],
    },
    {
        "id": "P02", "university": "广东工业大学", "years": "2024", "duration_years": 1,
        "title": "少年宫队长学校科普基地研学",
        "T": 1, "H": 1, "C": 0, "X": 0, "R": 0, "V": 0,
        "confirmed_tags": "互动",
        "nonhuman_nodes": ["N01", "N03", "N08"],
        "named_tech": "广东省科普教育基地集成电路认知体验馆、3D打印、激光切割与无人机飞控",
        "schools_n": 1, "participants_n": 130,
        "official_url": "https://cxcy.gdut.edu.cn/info/1112/3225.htm",
        "raw_file": "P02_official_raw.txt",
        "external_actors": [],
    },
    {
        "id": "P03", "university": "广东工业大学", "years": "2024、2026", "duration_years": 2,
        "title": "香港林大辉中学科创工作坊",
        "T": 1, "H": 1, "C": 0, "X": 0, "R": 1, "V": 1,
        "confirmed_tags": "互动、项目延续、跨境来访",
        "nonhuman_nodes": ["N01", "N03", "N04", "N08"],
        "named_tech": "工大创谷、集成电路体验馆、无人机、VR与AI体验设备、3D打印与激光切割设备",
        "schools_n": 1, "participants_n": None,
        "official_url": "https://cxcy.gdut.edu.cn/info/1112/3322.htm",
        "raw_file": "P03_official_raw.txt",
        "external_actors": [],
    },
    {
        "id": "P04", "university": "广东工业大学", "years": "2025", "duration_years": 1,
        "title": "分析测试中心电子显微科普研学",
        "T": 1, "H": 1, "C": 0, "X": 0, "R": 0, "V": 0,
        "confirmed_tags": "互动",
        "nonhuman_nodes": ["N02", "N04"],
        "named_tech": "分析测试中心扫描电子显微镜、大型仪器虚拟仿真与光谱平台",
        "schools_n": 1, "participants_n": 100,
        "official_url": "https://atc.gdut.edu.cn/info/1033/3104.htm",
        "raw_file": "P04_official_raw.txt",
        "external_actors": [],
    },
    {
        "id": "P05", "university": "广东工业大学", "years": "2025", "duration_years": 1,
        "title": "水下智能清淤机器人主题科普",
        "T": 1, "H": 1, "C": 1, "X": 1, "R": 0, "V": 0,
        "confirmed_tags": "互动、合作/支持、粤港正式共办",
        "nonhuman_nodes": ["N01", "N02"],
        "named_tech": "水下智能不停产清淤机器人样机、动力与避障实验系统",
        "schools_n": 2, "participants_n": 150,
        "official_url": "https://tmjtxy.gdut.edu.cn/info/1039/5046.htm",
        "raw_file": "P05_official_raw.txt",
        "external_actors": [
            ("广州市水务局", "政府与公共部门", "联合主办", "行业与组织资源", 0, 0),
            ("广州市水务科技协同创新中心", "科研院所与协同平台", "联合主办", "科研与组织资源", 0, 0),
            ("广州水务协会", "行业与教育社团", "联合主办", "行业与组织资源", 0, 0),
            ("香港科技大学", "样本高校", "协办", "高校协同资源", 1, 0),
            ("广州市城市排水有限公司", "科技与行业企业", "协办", "企业与工程场景资源", 0, 0),
        ],
    },
    {
        "id": "P06", "university": "广东工业大学", "years": "2025", "duration_years": 1,
        "title": "粤港无人机创新创业工作坊",
        "T": 1, "H": 1, "C": 1, "X": 1, "R": 0, "V": 0,
        "confirmed_tags": "互动、合作/支持、粤港正式共办",
        "nonhuman_nodes": ["N01", "N03", "N10"],
        "named_tech": "工大创谷港澳融合中心、模块化免焊无人机组装套件、飞控传感器与飞行汽车原型机",
        "schools_n": 2, "participants_n": 30,
        "official_url": "https://cxcy.gdut.edu.cn/info/1080/3579.htm",
        "raw_file": "P06_official_raw.txt",
        "external_actors": [
            ("香港岭南大学", "合作高校", "联合主办", "高校教育资源", 1, 0),
        ],
    },
    # --- 华南理工大学（广东·理工型，3项）---
    {
        "id": "P07", "university": "华南理工大学", "years": "2024", "duration_years": 1,
        "title": "全国科普日AI及工程展览",
        "T": 1, "H": 1, "C": 0, "X": 0, "R": 0, "V": 0,
        "confirmed_tags": "互动",
        "nonhuman_nodes": ["N01", "N03", "N04", "N08"],
        "named_tech": "250平方米人工智能科普展厅、重点实验室、3D打印、智能车队、VR骑行与互动机器人",
        "schools_n": None, "participants_n": None,
        "official_url": "https://news.scut.edu.cn/2024/0924/c41a50096/page.htm",
        "raw_file": "P07_official_raw.txt",
        "external_actors": [],
    },
    {
        "id": "P08", "university": "华南理工大学", "years": "2025", "duration_years": 1,
        "title": "全国科技活动周系列科普",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 0, "V": 0,
        "confirmed_tags": "互动、合作/支持",
        "nonhuman_nodes": ["N02", "N04", "N08", "N10"],
        "named_tech": "图书馆科普教育基地展厅、AI科普展项、概率探究套件与节能实验教具",
        "schools_n": 2, "participants_n": 700,
        "official_url": "https://news.scut.edu.cn/2025/0616/c55a57627/page.htm",
        "raw_file": "P08_official_raw.txt",
        "external_actors": [
            ("广东省科学院智能制造研究所", "科研院所与协同平台", "合作开展", "科研技术资源", 0, 0),
            ("荔湾区图书馆", "科普场馆与公共文化机构", "合作开展", "公共文化场地资源", 0, 0),
        ],
    },
    {
        "id": "P09", "university": "华南理工大学", "years": "2024", "duration_years": 1,
        "title": "东莞塘厦中学科技研学",
        "T": 1, "H": 0, "C": 0, "X": 0, "R": 0, "V": 0,
        "confirmed_tags": "无附加编码",
        "nonhuman_nodes": ["N03", "N04", "N08"],
        "named_tech": "广州国际校区创新工场、图书馆及大数据与人工智能主题科普报告设施",
        "schools_n": 1, "participants_n": 300,
        "official_url": "https://news.scut.edu.cn/2024/0530/c41a49175/page.htm",
        "raw_file": "P09_official_raw.txt",
        "external_actors": [],
    },
    # --- 南方科技大学（广东·理工型，原P10 + 补强P21/P22，共3项）---
    {
        "id": "P10", "university": "南方科技大学", "years": "2021—2025", "duration_years": 5,
        "title": "“两颗种子”公益科普计划",
        "T": 1, "H": 1, "C": 0, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、项目延续",
        "nonhuman_nodes": ["N02", "N05", "N10"],
        "named_tech": "化学系实验室、化学发光与化学花园实验装置、深空探测与火星陨石科普教具",
        "schools_n": 3, "participants_n": 120,
        "official_url": "https://ess.sustech.edu.cn/New-detail-id-938.html",
        "raw_file": "P10_official_raw.txt",
        "external_actors": [],
    },
    # --- 香港科技大学（香港·理工型，4项）---
    {
        "id": "P11", "university": "香港科技大学", "years": "2023—2025", "duration_years": 3,
        "title": "水底机器人大赛",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、合作/支持、项目延续",
        "nonhuman_nodes": ["N01", "N10"],
        "named_tech": "港科大环球社会中心水底机器人ROV自主组装平台与水下任务控制系统",
        "schools_n": 86, "participants_n": 900,
        "official_url": "https://seng.hkust.edu.hk/news/20240611/hkust-underwater-robot-competition-2024-promotes-steam-education-and-inclusion-among-youth-and-educators",
        "raw_file": "P11_official_raw.txt",
        "external_actors": [
            ("香港上海汇丰银行基金", "金融与公益资助机构", "项目支持", "外部资助资源", 0, 1),
        ],
    },
    {
        "id": "P12", "university": "香港科技大学", "years": "2023—2025", "duration_years": 3,
        "title": "HKUST—ExxonMobil iSTEAM机器人挑战",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、合作/支持、项目延续",
        "nonhuman_nodes": ["N01", "N03", "N04", "N10"],
        "named_tech": "工程共享空间、micro:bit编程控制器、击剑与举重机器人机电套件",
        "schools_n": 19, "participants_n": 310,
        "official_url": "https://seng.hkust.edu.hk/news/20241124/hkust-exxonmobil-isteam-program-2024-promotes-steam-education-among-150-students-and-teachers",
        "raw_file": "P12_official_raw.txt",
        "external_actors": [
            ("埃克森美孚香港有限公司", "科技与行业企业", "项目支持", "企业资助与支持资源", 0, 1),
        ],
    },
    {
        "id": "P13", "university": "香港科技大学", "years": "2024—2025", "duration_years": 2,
        "title": "Robot Explorer Cup机器人探索杯",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、合作/支持、项目延续",
        "nonhuman_nodes": ["N01", "N04", "N10"],
        "named_tech": "港科大工学院极地救援竞赛机器人、结构设计与编程控制平台",
        "schools_n": 17, "participants_n": 116,
        "official_url": "https://seng.hkust.edu.hk/news/20251118/fourth-robot-explorer-cup-showcase-innovation-and-community-engagement",
        "raw_file": "P13_official_raw.txt",
        "external_actors": [
            ("中国银行香港", "金融与公益资助机构", "资助与项目支持", "经费资源", 0, 1),
        ],
    },
    {
        "id": "P14", "university": "香港科技大学", "years": "2024—2025", "duration_years": 2,
        "title": "STEAM Day@HKUST",
        "T": 1, "H": 1, "C": 0, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、项目延续",
        "nonhuman_nodes": ["N01", "N02", "N04"],
        "named_tech": "港科大工学院6大系实验室、机器人、电子电路、滑翔机与VR/AR体验站",
        "schools_n": None, "participants_n": 2000,
        "official_url": "https://seng.hkust.edu.hk/news/20250124/steam-dayhkust-sparked-inspiration-future-engineers",
        "raw_file": "P14_official_raw.txt",
        "external_actors": [],
    },
    # --- 香港理工大学（香港·理工型，3项）---
    {
        "id": "P15", "university": "香港理工大学", "years": "2023—2025", "duration_years": 2,
        "title": "Blooming Mechanical Flowers机械花STEAM项目",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、合作/支持、项目延续",
        "nonhuman_nodes": ["N03", "N04", "N10"],
        "named_tech": "港理工设计学院数字制造工坊、3D打印机械花部件、机电驱动与编程控制器",
        "schools_n": 20, "participants_n": 600,
        "official_url": "https://www.polyu.edu.hk/sd/news-and-events/events/2025/5/20-mechanical-flower-exhibition-2025/",
        "raw_file": "P15_official_raw.txt",
        "external_actors": [
            ("香港教育工作者联会", "行业与教育社团", "项目组织", "教育组织渠道资源", 0, 1),
            ("中国银行香港", "金融与公益资助机构", "资金资助", "经费资源", 0, 1),
        ],
    },
    {
        "id": "P16", "university": "香港理工大学", "years": "2024", "duration_years": 1,
        "title": "港澳水中无人系统挑战赛",
        "T": 1, "H": 0, "C": 1, "X": 0, "R": 0, "V": 0,
        "confirmed_tags": "合作/支持",
        "nonhuman_nodes": ["N01", "N10"],
        "named_tech": "港理工赛马会综艺馆、水中无人系统及海洋工程竞赛装备",
        "schools_n": 60, "participants_n": 700,
        "official_url": "https://www.polyu.edu.hk/rio/news/2024/20240704---underwater-unmanned-systems-challenge/?sc_lang=sc",
        "raw_file": "P16_official_raw.txt",
        "external_actors": [
            ("香港科普科幻教育中心", "行业与教育社团", "主办", "科普组织资源", 0, 0),
            ("油尖旺青年社", "行业与教育社团", "合办", "社会组织资源", 0, 0),
        ],
    },
    {
        "id": "P17", "university": "香港理工大学", "years": "2024—2025", "duration_years": 1,
        "title": "Fun-Tech Competition数字技术科普",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 0, "V": 0,
        "confirmed_tags": "互动、合作/支持",
        "nonhuman_nodes": ["N04", "N10"],
        "named_tech": "港理工HiVE与CAVE沉浸式虚拟现实装置、360度VR视频、AR、RFID与Python平台",
        "schools_n": 29, "participants_n": 225,
        "official_url": "https://polyufuntech.com/",
        "raw_file": "P17_official_raw.txt",
        "external_actors": [
            ("香港创新科技署", "政府与公共部门", "项目资助", "公共资金支持资源", 0, 0),
        ],
    },
    # --- 澳门科技大学（澳门·理工型，3项）---
    {
        "id": "P18", "university": "澳门科技大学", "years": "2022—2023", "duration_years": 2,
        "title": "“澳门学生科普卫星一号”教育项目",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、合作/支持、项目延续",
        "nonhuman_nodes": ["N05", "N10"],
        "named_tech": "“澳门学生科普卫星一号”8U立方星、月球与行星科学国家重点实验室、卫星地面测控模型",
        "schools_n": 2, "participants_n": 30,
        "official_url": "https://www.must.edu.mo/news/48259-article1220154708",
        "raw_file": "P18_official_raw.txt",
        "external_actors": [
            ("澳门中华教育会", "行业与教育社团", "合作签约与推广", "教育组织渠道资源", 0, 0),
            ("澳门天主教学校联会", "行业与教育社团", "合作签约与推广", "教育组织渠道资源", 0, 0),
            ("航天东方红卫星有限公司", "科技与行业企业", "卫星研制与签约", "航天工程技术资源", 1, 0),
            ("北京天链测控技术有限公司", "科技与行业企业", "科普讲解与指导", "航天测控技术资源", 1, 0),
        ],
    },
    {
        "id": "P19", "university": "澳门科技大学", "years": "2024", "duration_years": 1,
        "title": "“澳科一号”卫星科普教育",
        "T": 1, "H": 0, "C": 0, "X": 0, "R": 0, "V": 0,
        "confirmed_tags": "无附加编码",
        "nonhuman_nodes": ["N05"],
        "named_tech": "“澳门科学一号”卫星数据中心及澳科大卫星地面站",
        "schools_n": None, "participants_n": 50,
        "official_url": "https://mista.must.edu.mo/id-2964/article/view/id-23613.html",
        "raw_file": "P19_official_raw.txt",
        "external_actors": [],
    },
    {
        "id": "P20", "university": "澳门科技大学", "years": "2024", "duration_years": 1,
        "title": "“走进科大，畅想未来”高中生研学营",
        "T": 1, "H": 0, "C": 0, "X": 0, "R": 0, "V": 1,
        "confirmed_tags": "跨境来访",
        "nonhuman_nodes": ["N05", "N07", "N08"],
        "named_tech": "月球与行星科学及中药质量研究两个国家重点实验室、校史馆与澳门科学馆研学路线",
        "schools_n": 2, "participants_n": 29,
        "official_url": "https://mtdc.must.edu.mo/id-14964/article/view/id-30647.html",
        "raw_file": "P20_official_raw.txt",
        "external_actors": [],
    },
    # --- 南方科技大学补强（广东·理工型，2项：P21–P22）---
    {
        "id": "P21", "university": "南方科技大学", "years": "2024", "duration_years": 1,
        "title": "“与人工智能同行”系列科普公开课",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 0, "V": 0,
        "confirmed_tags": "互动、合作/支持",
        "nonhuman_nodes": ["N04", "N08", "N10"],
        "named_tech": "生物医学工程系计算神经与控制实验室人工智能前沿科普课程与深圳市科学馆场馆",
        "schools_n": None, "participants_n": 600,
        "official_url": "https://bme.sustech.edu.cn/1891.html",
        "raw_file": "P21_sustech_ai_public_course.txt",
        "external_actors": [
            ("深圳市科学技术协会", "政府与公共部门", "指导与支持", "科协组织资源", 0, 0),
            ("深圳市科学馆", "科普场馆与公共文化机构", "场地与联合承办", "公共科普场馆资源", 0, 0),
            ("深圳市电子学会人工智能专委会", "行业与教育社团", "协同支持", "学会专业资源", 0, 0),
        ],
    },
    {
        "id": "P22", "university": "南方科技大学", "years": "2024", "duration_years": 1,
        "title": "深圳图书馆化学公益科普实验系列活动",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 0, "V": 0,
        "confirmed_tags": "互动、合作/支持",
        "nonhuman_nodes": ["N02", "N10"],
        "named_tech": "化学实验教学中心酸碱指示剂、芳香提取与温变画实操实验器材套件",
        "schools_n": None, "participants_n": None,
        "official_url": "https://chemlab.chem.sustech.edu.cn/New-tzdetail-id-164.html",
        "raw_file": "P22_sustech_szlib_chemistry.txt",
        "external_actors": [
            ("深圳图书馆", "科普场馆与公共文化机构", "邀请主办与场地提供", "公共文化场馆资源", 0, 0),
        ],
    },
    # --- 中山大学（广东·综合型，5项：P23–P27）---
    {
        "id": "P23", "university": "中山大学", "years": "2022—2025", "duration_years": 4,
        "title": "“中山大学”号科考船港澳高校师生研学计划",
        "T": 1, "H": 1, "C": 1, "X": 1, "R": 1, "V": 1,
        "confirmed_tags": "互动、合作/支持、粤港澳正式共办、项目延续、跨境来访",
        "nonhuman_nodes": ["N05", "N06", "N08"],
        "named_tech": "114.3米“中山大学”号海洋综合科考实习船、船载实验室、海琴号6000米深海遥控潜水器ROV与巡天望远镜展厅",
        "schools_n": 3, "participants_n": None,
        "official_url": "https://coe.sysu.edu.cn/article/235",
        "raw_file": "P23_sysu_ship_gba_exchange.txt",
        "external_actors": [
            ("教育部港澳台事务办公室", "政府与公共部门", "连续四年立项资助", "国家专项经费资源", 0, 1),
            ("澳门大学", "样本高校", "跨境研学联动高校", "港澳高校协同资源", 1, 1),
            ("香港科技大学", "样本高校", "跨境研学联动高校", "港澳高校协同资源", 1, 0),
            ("南方海洋科学与工程广东省实验室", "科研院所与协同平台", "科普展厅协同开放", "省级海洋科研平台资源", 0, 1),
        ],
    },
    {
        "id": "P24", "university": "中山大学", "years": "2024—2025", "duration_years": 2,
        "title": "“中山大学”号科考船全国科普日公众开放",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、合作/支持、项目延续",
        "nonhuman_nodes": ["N02", "N06"],
        "named_tech": "“中山大学”号科考船甲板绞车、探测仪器、船载实验室与模拟海洋环境实验系统",
        "schools_n": 2, "participants_n": 72,
        "official_url": "http://www.news.cn/science/20240917/66ae2da91528499eb2c8a0037def33b8/c.html",
        "raw_file": "P24_sysu_ship_public_openday.txt",
        "external_actors": [
            ("中国公众科学素质促进联合体", "行业与教育社团", "重大科技设施开放联动", "全国科普联合平台资源", 0, 0),
        ],
    },
    {
        "id": "P25", "university": "中山大学", "years": "2022—2025", "duration_years": 4,
        "title": "天琴中心空间引力波科普基地与“观天测海”活动",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、合作/支持、项目延续",
        "nonhuman_nodes": ["N05", "N06", "N08"],
        "named_tech": "天琴计划激光测距台站、1.2米口径激光测距望远镜、山洞实验室与地面模拟装置",
        "schools_n": 2, "participants_n": 300,
        "official_url": "https://tianqin.sysu.edu.cn/article/613",
        "raw_file": "P25_sysu_tianqin_scicomm.txt",
        "external_actors": [
            ("南方海洋科学与工程广东省实验室", "科研院所与协同平台", "联合主办", "省级海洋科研平台资源", 0, 1),
            ("广东省科学技术协会", "政府与公共部门", "省级科普教育基地认定", "省级科普制度资源", 0, 1),
        ],
    },
    {
        "id": "P26", "university": "中山大学", "years": "2023—2025", "duration_years": 3,
        "title": "中山大学医学标本馆科技活动周科学探秘",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、合作/支持、项目延续",
        "nonhuman_nodes": ["N07", "N08"],
        "named_tech": "人体解剖学、组织胚胎学、病理学与微生物学标本馆、人文展厅及急救实操器材",
        "schools_n": None, "participants_n": None,
        "official_url": "https://zssom.sysu.edu.cn/article/11422",
        "raw_file": "P26_sysu_medical_specimen_museum.txt",
        "external_actors": [
            ("广州市科学技术局", "政府与公共部门", "市科技活动周统筹联动", "市级科技行政资源", 0, 1),
        ],
    },
    {
        "id": "P27", "university": "中山大学", "years": "2024", "duration_years": 1,
        "title": "分析测试中心大型仪器实验室开放日",
        "T": 1, "H": 1, "C": 0, "X": 0, "R": 0, "V": 0,
        "confirmed_tags": "互动",
        "nonhuman_nodes": ["N02"],
        "named_tech": "X射线光电子能谱仪、质谱成像系统、固体核磁共振波谱仪、扫描电镜与光学显微镜",
        "schools_n": None, "participants_n": 100,
        "official_url": "https://iarc.sysu.edu.cn/article/885",
        "raw_file": "P27_sysu_iarc_lab_openday.txt",
        "external_actors": [],
    },
    # --- 深圳大学（广东·综合型，4项：P28–P31）---
    {
        "id": "P28", "university": "深圳大学", "years": "2025—2026", "duration_years": 2,
        "title": "实验动物科普教育基地西丽湖Open Day生命医学科普",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、合作/支持、项目延续",
        "nonhuman_nodes": ["N02", "N07"],
        "named_tech": "标准化屏障设施、小动物活体成像与超声设备、模式动物观察区及细胞显微观察装置",
        "schools_n": None, "participants_n": 300,
        "official_url": "https://med.szu.edu.cn/xwzx/xbxw/content_12437",
        "raw_file": "P28_szu_lab_animal_xilihu_openday.txt",
        "external_actors": [
            ("西丽湖国际科教城X9高校院所联盟", "科研院所与协同平台", "开放日统筹主办", "区域高校联盟平台资源", 0, 1),
        ],
    },
    {
        "id": "P29", "university": "深圳大学", "years": "2025", "duration_years": 1,
        "title": "材料学院西丽湖论坛校园开放日互动实验",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 0, "V": 0,
        "confirmed_tags": "互动、合作/支持",
        "nonhuman_nodes": ["N02", "N03"],
        "named_tech": "锌离子电池实验套件、万能材料试验机、扫描电子显微镜与光固化3D打印机",
        "schools_n": 3, "participants_n": 130,
        "official_url": "https://cmse.szu.edu.cn/info/1056/8463.htm",
        "raw_file": "P29_szu_materials_xilihu_openday.txt",
        "external_actors": [
            ("西丽湖国际科教城X9高校院所联盟", "科研院所与协同平台", "开放日统筹主办", "区域高校联盟平台资源", 0, 0),
        ],
    },
    {
        "id": "P30", "university": "深圳大学", "years": "2024—2025", "duration_years": 2,
        "title": "生命与海洋科学学院“自然科普教育周”暨科普月活动",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、合作/支持、项目延续",
        "nonhuman_nodes": ["N02", "N06", "N08"],
        "named_tech": "生命与海洋科学展览馆、鱼类与贝壳标本馆、GC-MS/ICP-MS大型设备共享平台与植物萃取教具",
        "schools_n": 4, "participants_n": None,
        "official_url": "https://bio.szu.edu.cn/info/1050/3243.htm",
        "raw_file": "P30_szu_life_marine_science_week.txt",
        "external_actors": [
            ("深圳市科学技术协会", "政府与公共部门", "市级科普基地指导", "科协组织资源", 0, 1),
        ],
    },
    {
        "id": "P31", "university": "深圳大学", "years": "2023—2025", "duration_years": 3,
        "title": "土木与交通工程学院“小小科学家”数智土木研学与省展",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、合作/支持、项目延续",
        "nonhuman_nodes": ["N02", "N04", "N08"],
        "named_tech": "结构工程实验室大型反力墙、无线智能振动监测与评估系统、BIM与数字孪生展示平台",
        "schools_n": 5, "participants_n": 265,
        "official_url": "https://celab.szu.edu.cn/kpjyjd/ztkphd.htm",
        "raw_file": "P31_szu_civil_little_scientist.txt",
        "external_actors": [
            ("广东科学中心", "科普场馆与公共文化机构", "省级科普创新展平台", "省级大型科普场馆资源", 0, 0),
        ],
    },
    # --- 香港大学（香港·综合型，5项：P32–P36）---
    {
        "id": "P32", "university": "香港大学", "years": "2023—2025", "duration_years": 3,
        "title": "HKU Junior Science Institute少年科学研究所计划",
        "T": 1, "H": 1, "C": 0, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、项目延续",
        "nonhuman_nodes": ["N02", "N04", "N06", "N07", "N09", "N10"],
        "named_tech": "理学院跨学科教学实验室、珊瑚修复与微塑料检测装置、超导实验、天文望远镜与地质野外考察",
        "schools_n": None, "participants_n": 710,
        "official_url": "https://www.scifac.hku.hk/photo-gallery/jsi2425sem1",
        "raw_file": "P32_hku_junior_science_institute.txt",
        "external_actors": [],
    },
    {
        "id": "P33", "university": "香港大学", "years": "2024—2025", "duration_years": 2,
        "title": "太古海洋科普枢纽（Swire Coastal Outreach Hub）海岸保育计划",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、合作/支持、项目延续",
        "nonhuman_nodes": ["N06", "N08", "N09"],
        "named_tech": "鹤咀海岸保护区太古海洋科普枢纽沉浸式生态展馆、珊瑚礁与海洋生物多样性展示及科学家导览",
        "schools_n": None, "participants_n": None,
        "official_url": "https://www.scifac.hku.hk/news/swire-coastal-outreach-hub-opens-to-promote-marine-conservation-and-research",
        "raw_file": "P33_hku_swire_coastal_outreach_hub.txt",
        "external_actors": [
            ("太古集团慈善信托基金", "金融与公益资助机构", "场馆建设与项目资助", "公益信托经费资源", 0, 1),
        ],
    },
    {
        "id": "P34", "university": "香港大学", "years": "2023—2025", "duration_years": 3,
        "title": "许士芬地质博物馆公开展览与恐龙化石科普导览",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、合作/支持、项目延续",
        "nonhuman_nodes": ["N04", "N08"],
        "named_tech": "许士芬地质博物馆矿物岩石与赤洲恐龙化石标本库、360度虚拟导览系统",
        "schools_n": None, "participants_n": None,
        "official_url": "https://shmuseum.hku.hk/news-and-events/events/public-talk-and-museum-guided-tour-on-everything-you-need-to-know-about-the-dinosaur-world",
        "raw_file": "P34_hku_stephen_hui_geological_museum.txt",
        "external_actors": [
            ("中国科学院古脊椎动物与古人类研究所", "科研院所与协同平台", "恐龙化石合作鉴定与科普联动", "国家级古生物科研资源", 1, 0),
        ],
    },
    {
        "id": "P35", "university": "香港大学", "years": "2024", "duration_years": 1,
        "title": "粤港澳大湾区行星科学外展科普计划",
        "T": 1, "H": 1, "C": 1, "X": 1, "R": 0, "V": 1,
        "confirmed_tags": "互动、合作/支持、粤港正式共办、跨境来访",
        "nonhuman_nodes": ["N05", "N10"],
        "named_tech": "校园陨石监测仪观测站、极光与行星科学暑期研学课程体系",
        "schools_n": 2, "participants_n": None,
        "official_url": "https://www.earthsciences.hku.hk/museum_and_outreach/outreach/15/",
        "raw_file": "P35_hku_sysu_gba_planetary_outreach.txt",
        "external_actors": [
            ("中山大学", "样本高校", "跨法域合作共办高校", "内地高校科研协同资源", 1, 0),
            ("耀中耀华教育网络", "行业与教育社团", "跨境中小学合作承办", "跨境基础教育网络资源", 1, 0),
        ],
    },
    {
        "id": "P36", "university": "香港大学", "years": "2023—2025", "duration_years": 3,
        "title": "全港校际地质探索赛（Inter-Secondary School Geology Quest）",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、合作/支持、项目延续",
        "nonhuman_nodes": ["N08", "N09", "N10"],
        "named_tech": "许士芬地质博物馆藏品、香港化石实操工作坊、地质公园野外考场与校际竞赛规程",
        "schools_n": 33, "participants_n": 220,
        "official_url": "https://www.earthsciences.hku.hk/museum_and_outreach/outreach/30/",
        "raw_file": "P36_hku_cuhk_geology_quest.txt",
        "external_actors": [
            ("香港中文大学", "样本高校", "跨校联合协办", "香港高校协同资源", 0, 1),
            ("香港联合国教科文组织世界地质公园", "科普场馆与公共文化机构", "合作主办与地学场地", "世界地质公园公共资源", 0, 1),
            ("香港地质学会", "行业与教育社团", "专业学会联办", "专业学会人力与评审资源", 0, 1),
            ("野外动向", "行业与教育社团", "传播推广与赛事协同", "户外生态教育传媒资源", 0, 1),
        ],
    },
    # --- 香港中文大学（香港·综合型，5项：P37–P41）---
    {
        "id": "P37", "university": "香港中文大学", "years": "2023—2025", "duration_years": 3,
        "title": "少年英才科学院（SAYT）暑期与秋季科学课程",
        "T": 1, "H": 1, "C": 0, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、项目延续",
        "nonhuman_nodes": ["N02", "N07", "N10"],
        "named_tech": "理学院物理、化学、生命科学、地球与环境科学教学实验室及24至26门学分制科学强化课程",
        "schools_n": None, "participants_n": None,
        "official_url": "https://www.summer.cuhk.edu.hk/2022/04/29/cuhk-sayt-summer-2024/",
        "raw_file": "P37_cuhk_sayt_science_academy.txt",
        "external_actors": [],
    },
    {
        "id": "P38", "university": "香港中文大学", "years": "2023—2025", "duration_years": 3,
        "title": "赛马会气候变化博物馆（MoCC）主题展览与低碳工作坊",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、合作/支持、项目延续",
        "nonhuman_nodes": ["N06", "N08", "N09"],
        "named_tech": "极地科考与气候变化专题展厅、流动气候博物馆（Mobile MoCC）、低碳饮食与环保升级再造工作坊",
        "schools_n": None, "participants_n": None,
        "official_url": "https://www.mocc.cuhk.edu.hk/en-gb/news/2024",
        "raw_file": "P38_cuhk_mocc_climate_museum.txt",
        "external_actors": [
            ("香港赛马会慈善信托基金", "金融与公益资助机构", "长期冠名资助", "公益信托经费资源", 0, 1),
            ("环境及自然保育基金", "政府与公共部门", "专题工作坊资助", "特区公共环保经费资源", 0, 1),
        ],
    },
    {
        "id": "P39", "university": "香港中文大学", "years": "2023—2025", "duration_years": 3,
        "title": "赛马会“智”为未来计划（CUHK Jockey Club AI for the Future）",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、合作/支持、项目延续",
        "nonhuman_nodes": ["N04", "N10"],
        "named_tech": "香港初中人工智能课程教材套件、生成式AI视觉创作工具、AIoT iPort实验设备、AI实验室开放日与暑期营",
        "schools_n": None, "participants_n": None,
        "official_url": "https://www.platform-aiforfuture.com/en/ai-summit-2025/",
        "raw_file": "P39_cuhk_jc_ai_for_future.txt",
        "external_actors": [
            ("香港赛马会慈善信托基金", "金融与公益资助机构", "长期项目资助", "公益信托经费资源", 0, 1),
            ("香港电脑教育学会", "行业与教育社团", "峰会与学校推广协办", "中学教师专业学会资源", 0, 1),
            ("资讯科技教育领袖协会", "行业与教育社团", "峰会与课程实施协办", "学校资讯科技领袖资源", 0, 1),
            ("麻省理工学院香港创新中心", "科研院所与协同平台", "峰会合作交流", "国际创新教育平台资源", 0, 0),
        ],
    },
    {
        "id": "P40", "university": "香港中文大学", "years": "2023—2025", "duration_years": 3,
        "title": "胡秀英植物标本馆“胡秀英日”植物科学科普活动",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、合作/支持、项目延续",
        "nonhuman_nodes": ["N07", "N08", "N10"],
        "named_tech": "胡秀英植物标本馆珍稀植物标本库、科学植物绘图现场演示与植物艺术竞赛体系",
        "schools_n": None, "participants_n": 100,
        "official_url": "https://www.cpr.cuhk.edu.hk/en/press/cuhk-organises-13th-shiu-ying-hu-day-to-promote-botanical-education-and-research-2/",
        "raw_file": "P40_cuhk_shiu_ying_hu_herbarium.txt",
        "external_actors": [
            ("哈佛大学植物标本馆", "科研院所与协同平台", "国际植物学评审与交流", "国际学术标本研究资源", 0, 0),
        ],
    },
    {
        "id": "P41", "university": "香港中文大学", "years": "2023—2025", "duration_years": 3,
        "title": "粤港澳大湾区青少年数学英才培训计划（TPYMT）",
        "T": 1, "H": 1, "C": 1, "X": 1, "R": 1, "V": 1,
        "confirmed_tags": "互动、合作/支持、粤港正式共办、项目延续、跨境来访",
        "nonhuman_nodes": ["N10"],
        "named_tech": "两周密集式大湾区高中生前沿数学与STEM科研训练课程体系",
        "schools_n": None, "participants_n": None,
        "official_url": "https://tpymt.math.cuhk.edu.hk/",
        "raw_file": "P41_cuhk_szri_gba_math_talent.txt",
        "external_actors": [
            ("香港中文大学深圳研究院", "科研院所与协同平台", "粤港联合主办", "内地跨境研究院资源", 1, 1),
            ("TUYF慈善信托基金", "金融与公益资助机构", "连续项目资助", "公益信托经费资源", 0, 1),
        ],
    },
    # --- 澳门大学（澳门·综合型，5项：P42–P46）---
    {
        "id": "P42", "university": "澳门大学", "years": "2022—2025", "duration_years": 4,
        "title": "澳门中小学生科技实践基地与科普推广中心协同项目",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、合作/支持、项目延续",
        "nonhuman_nodes": ["N02", "N07", "N08", "N10"],
        "named_tech": "N21科研大楼生物及医学实验室、科学与工程工作室、多功能创意空间与中小学教师STEM培训体系",
        "schools_n": None, "participants_n": None,
        "official_url": "https://umstem.um.edu.mo/about-us/introduction/?lang=zh-hant",
        "raw_file": "P42_um_macao_stem_base_csep.txt",
        "external_actors": [
            ("澳门科学技术发展基金", "政府与公共部门", "备忘录共建与资助", "特区科技基金资源", 0, 1),
            ("澳门教育及青年发展局", "政府与公共部门", "共建单位", "特区教育行政资源", 0, 1),
            ("澳门中华教育会", "行业与教育社团", "共建单位", "教育组织渠道资源", 0, 1),
            ("澳门天主教学校联会", "行业与教育社团", "共建单位", "教育组织渠道资源", 0, 1),
            ("澳门科学馆", "科普场馆与公共文化机构", "共建单位", "特区科普场馆资源", 0, 1),
            ("澳门邮电局", "政府与公共部门", "共建单位", "公共科普协同资源", 0, 1),
        ],
    },
    {
        "id": "P43", "university": "澳门大学", "years": "2022—2023", "duration_years": 1,
        "title": "澳大—中银“科普外展计划”流动科普车进校园",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 0, "V": 0,
        "confirmed_tags": "互动、合作/支持",
        "nonhuman_nodes": ["N01", "N02", "N09"],
        "named_tech": "流动式科普推广车、光路演示实验器材、无人机与教学机器人",
        "schools_n": 4, "participants_n": 500,
        "official_url": "https://www.gov.mo/zh-hant/news/945272/",
        "raw_file": "P43_um_boc_outreach_bus.txt",
        "external_actors": [
            ("中国银行澳门分行", "金融与公益资助机构", "冠名赞助与联合外展", "金融经费与志愿团队资源", 0, 1),
        ],
    },
    {
        "id": "P44", "university": "澳门大学", "years": "2022—2025", "duration_years": 3,
        "title": "中银科创菁英挑战赛（BOC STEM Talent Challenge）",
        "T": 1, "H": 1, "C": 1, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、合作/支持、项目延续",
        "nonhuman_nodes": ["N05", "N10"],
        "named_tech": "北斗卫星导航系统实验套件、赛前专题培训工作坊与全澳中学竞赛规程",
        "schools_n": None, "participants_n": None,
        "official_url": "https://umstem.um.edu.mo/2024%E4%B8%AD%E9%8A%80%E7%A7%91%E5%89%B5%E8%8F%81%E8%8B%B1%E6%8C%91%E6%88%B0%E8%B3%BD-%E6%96%BC2024%E5%B9%B412%E6%9C%881%E6%97%A5%E9%96%8B%E5%A7%8B%E5%A0%B1%E5%90%8D/?lang=zh-hant",
        "raw_file": "P44_um_boc_stem_talent_challenge.txt",
        "external_actors": [
            ("中国银行澳门分行", "金融与公益资助机构", "连续三届赞助", "经费资源", 0, 1),
            ("澳门科学馆", "科普场馆与公共文化机构", "连续支持与颁奖场地", "特区科普场馆资源", 0, 1),
        ],
    },
    {
        "id": "P45", "university": "澳门大学", "years": "2023—2025", "duration_years": 3,
        "title": "澳门大学科技学院多学科暑期科普夏令营",
        "T": 1, "H": 1, "C": 0, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、项目延续",
        "nonhuman_nodes": ["N01", "N02", "N03", "N04", "N06", "N10"],
        "named_tech": "微电子与智慧城市物联网国家重点实验室、人工智能芯片设计平台、四足机器狗与机械臂、3D打印与氢燃料电池、自动驾驶传感器及海洋实验室",
        "schools_n": None, "participants_n": None,
        "official_url": "https://fsc.um.edu.mo/zh-hant/academics/summer-camp/summer-camp-2025/",
        "raw_file": "P45_um_fst_science_summer_camps.txt",
        "external_actors": [],
    },
    {
        "id": "P46", "university": "澳门大学", "years": "2025—2026", "duration_years": 2,
        "title": "中华医药研究院开放日模式生物科普工作坊",
        "T": 1, "H": 1, "C": 0, "X": 0, "R": 1, "V": 0,
        "confirmed_tags": "互动、项目延续",
        "nonhuman_nodes": ["N07", "N08"],
        "named_tech": "中药机制与质量全国重点实验室斑马鱼模式生物研究平台、中医药科普展与互动工作坊",
        "schools_n": None, "participants_n": 300,
        "official_url": "https://sklmqcm.um.edu.mo/20250117/?lang=zh-hant",
        "raw_file": "P46_um_icms_openday_zebrafish.txt",
        "external_actors": [],
    },
]

# 补充每项高校地区与类型
for p in PROJECTS:
    reg, utype = UNI_META[p["university"]]
    p["region"] = reg
    p["uni_type"] = utype
    p["knowledge_score"] = p["T"] + p["H"]
    p["relation_score"] = p["C"] + p["X"] + p["R"] + p["V"]
    p["total_score"] = p["knowledge_score"] + p["relation_score"]


def write_csv(path, fieldnames, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow(r)


# ==============================================================================
# 2. 对 data/raw_projects/ 全部 46 份官网原文开展自动化文本分析
# ==============================================================================
LEXICON = {
    "human_org_cues": [
        "主办", "协办", "联合", "赞助", "资助", "支持", "合作", "共建", "签约", "备忘录", "联盟",
        "organized", "organised", "funded", "sponsored", "supported", "collaborat", "partner", "co-organized"
    ],
    "nonhuman_tech_cues": [
        "实验室", "机器人", "无人机", "卫星", "科考船", "博物馆", "标本", "显微镜", "设备", "装置",
        "3D打印", "仪器", "芯片", "斑马鱼", "望远镜", "平台", "套件",
        "laboratory", "laboratories", "museum", "robot", "specimen", "fossil", "sensor", "microprobe", "kit", "ai"
    ],
    "interaction_cues": [
        "互动", "体验", "动手", "实践", "实操", "工作坊", "问答", "参观", "竞赛", "比赛", "挑战赛", "演示",
        "hands-on", "workshop", "interactive", "guided tour", "competition", "demonstration", "experiment"
    ],
    "cross_border_cues": [
        "粤港澳", "大湾区", "跨境", "粤港", "港澳", "内地与港澳", "Greater Bay Area", "GBA", "cross-border"
    ],
    "continuity_cues": [
        "连续", "届", "学年", "年度", "常态化", "长期", "历年", "持续", "annual", "consecutive", "every year", "series", "since 20"
    ],
}


def run_textual_analysis():
    rows = []
    for p in PROJECTS:
        fp = RAW_DIR / p["raw_file"]
        assert fp.exists(), f"Missing raw archive: {fp}"
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        low = txt.lower()
        cjk_chars = len(re.findall(r"[\u4e00-\u9fff]", txt))
        en_words = len(re.findall(r"[A-Za-z]{2,}", txt))
        lang = "中文为主" if cjk_chars >= en_words else "英文为主"
        rec = {
            "id": p["id"],
            "university": p["university"],
            "uni_type": p["uni_type"],
            "region": p["region"],
            "raw_file": p["raw_file"],
            "char_count": len(txt),
            "language": lang,
        }
        for dim, kws in LEXICON.items():
            hits = sum(low.count(kw.lower()) for kw in kws)
            rec[dim] = hits
        rows.append(rec)
    write_csv(
        CODED_DIR / "04_textual_analysis_keywords.csv",
        ["id", "university", "uni_type", "region", "raw_file", "char_count", "language"] + list(LEXICON.keys()),
        rows,
    )
    return rows


# ==============================================================================
# 3. 构建人—物异质加权协同网络 G_full 及其剥离消融子网 G_-N / G_-H
# ==============================================================================
def ordered_subgraph(G, keep):
    """按原图次序复制子图，使 Louvain 结果不随运行变化。"""
    keep, H = set(keep), nx.Graph()
    H.add_nodes_from((n, d) for n, d in G.nodes(data=True) if n in keep)
    H.add_edges_from((u, v, d) for u, v, d in G.edges(data=True) if u in keep and v in keep)
    return H


def build_networks():
    # Node registry
    node_meta = {}
    for uni, (reg, utype) in UNI_META.items():
        node_meta[uni] = {
            "label": uni,
            "layer": "人类-样本高校",
            "sub_type": utype,
            "region": reg,
            "uni_type": utype,
        }
    for code, name in NONHUMAN_DICT.items():
        node_meta[code] = {
            "label": name,
            "layer": "非人-技术载体",
            "sub_type": "非人行动者",
            "region": "跨法域共享载体",
            "uni_type": "非人载体",
        }

    # External actor region attribution (based on official jurisdiction)
    EXT_REGIONS = {
        "广州市水务局": "广东", "广州市水务科技协同创新中心": "广东", "广州水务协会": "广东",
        "广州市城市排水有限公司": "广东", "广东省科学院智能制造研究所": "广东", "荔湾区图书馆": "广东",
        "深圳市科学技术协会": "广东", "深圳市科学馆": "广东", "深圳市电子学会人工智能专委会": "广东",
        "深圳图书馆": "广东", "教育部港澳台事务办公室": "内地/国家", "南方海洋科学与工程广东省实验室": "广东",
        "中国公众科学素质促进联合体": "内地/国家", "广东省科学技术协会": "广东", "广州市科学技术局": "广东",
        "西丽湖国际科教城X9高校院所联盟": "广东", "广东科学中心": "广东",
        "香港中文大学深圳研究院": "广东",
        "香港岭南大学": "香港", "香港上海汇丰银行基金": "香港", "埃克森美孚香港有限公司": "香港",
        "中国银行香港": "香港", "香港教育工作者联会": "香港", "香港科普科幻教育中心": "香港",
        "油尖旺青年社": "香港", "香港创新科技署": "香港", "太古集团慈善信托基金": "香港",
        "香港联合国教科文组织世界地质公园": "香港", "香港地质学会": "香港", "野外动向": "香港",
        "香港赛马会慈善信托基金": "香港", "环境及自然保育基金": "香港", "香港电脑教育学会": "香港",
        "资讯科技教育领袖协会": "香港", "麻省理工学院香港创新中心": "香港", "TUYF慈善信托基金": "香港",
        "耀中耀华教育网络": "粤港跨境", "哈佛大学植物标本馆": "国际",
        "中国科学院古脊椎动物与古人类研究所": "内地/国家",
        "澳门中华教育会": "澳门", "澳门天主教学校联会": "澳门", "澳门科学技术发展基金": "澳门",
        "澳门教育及青年发展局": "澳门", "澳门科学馆": "澳门", "澳门邮电局": "澳门",
        "中国银行澳门分行": "澳门",
        "航天东方红卫星有限公司": "内地/国家", "北京天链测控技术有限公司": "内地/国家",
    }

    for p in PROJECTS:
        for actor, acat, role, rtype, cj, rec_flag in p["external_actors"]:
            if actor not in node_meta:
                node_meta[actor] = {
                    "label": actor,
                    "layer": "人类-外部机构",
                    "sub_type": acat,
                    "region": EXT_REGIONS.get(actor, p["region"]),
                    "uni_type": "外部机构",
                }

    # Accumulate weighted and unweighted co-mobilization edges across all 46 projects
    edge_w_years = defaultdict(int)
    edge_w_projs = defaultdict(int)
    edge_projs = defaultdict(list)

    for p in PROJECTS:
        w = p["duration_years"]
        h_set = [p["university"]] + [ea[0] for ea in p["external_actors"]]
        # deduplicate preserving order
        h_nodes = list(dict.fromkeys(h_set))
        n_nodes = list(dict.fromkeys(p["nonhuman_nodes"]))
        all_p_nodes = h_nodes + n_nodes

        for i in range(len(all_p_nodes)):
            for j in range(i + 1, len(all_p_nodes)):
                u, v = sorted((all_p_nodes[i], all_p_nodes[j]))
                edge_w_years[(u, v)] += w
                edge_w_projs[(u, v)] += 1
                edge_projs[(u, v)].append(p["id"])

    G_full = nx.Graph()
    for nid, meta in node_meta.items():
        G_full.add_node(nid, **meta)

    for (u, v), wy in edge_w_years.items():
        lu = node_meta[u]["layer"].startswith("人类")
        lv = node_meta[v]["layer"].startswith("人类")
        if lu and lv:
            elayer = "人—人"
        elif (not lu) and (not lv):
            elayer = "物—物"
        else:
            elayer = "人—物"
        ru, rv = node_meta[u]["region"], node_meta[v]["region"]
        def _jur(r):
            return "内地" if r in ("广东", "内地/国家") else r
        is_cj = 1 if (lu and lv and _jur(ru) != _jur(rv)) else 0
        G_full.add_edge(
            u, v,
            weight_years=wy,
            weight_projects=edge_w_projs[(u, v)],
            dist_years=1.0 / wy,
            dist_projects=1.0 / edge_w_projs[(u, v)],
            edge_layer=elayer,
            cross_jurisdiction=is_cj,
            projects="、".join(edge_projs[(u, v)]),
        )

    human_nodes = [n for n, d in G_full.nodes(data=True) if d["layer"].startswith("人类")]
    nonhuman_nodes = [n for n, d in G_full.nodes(data=True) if d["layer"].startswith("非人")]
    G_human = ordered_subgraph(G_full, human_nodes)
    G_nonhuman = ordered_subgraph(G_full, nonhuman_nodes)
    return G_full, G_human, G_nonhuman, node_meta


def weighted_global_efficiency(G, dist_attr=None):
    n = G.number_of_nodes()
    if n <= 1:
        return 0.0
    total = 0.0
    for s in G.nodes():
        if dist_attr is None:
            lengths = nx.single_source_shortest_path_length(G, s)
        else:
            lengths = nx.single_source_dijkstra_path_length(G, s, weight=dist_attr)
        for t, d in lengths.items():
            if t != s and d > 0:
                total += 1.0 / d
    return total / (n * (n - 1))


def compute_graph_metrics(G, name, weighted=True):
    n = G.number_of_nodes()
    m = G.number_of_edges()
    w_attr = "weight_years" if weighted else "weight_projects"
    d_attr = "dist_years" if weighted else None

    total_w = sum(d[w_attr] for _, _, d in G.edges(data=True))
    density = nx.density(G) if n > 1 else 0.0
    comps = list(nx.connected_components(G))
    lcc_n = max((len(c) for c in comps), default=0)
    lcc_pct = 100.0 * lcc_n / n if n > 0 else 0.0
    isolates = sum(1 for _, deg in G.degree() if deg == 0)

    mean_deg = float(np.mean([deg for _, deg in G.degree()])) if n > 0 else 0.0
    strengths = [val for _, val in G.degree(weight=w_attr)]
    mean_str = float(np.mean(strengths)) if n > 0 else 0.0
    mean_ew = total_w / m if m > 0 else 0.0

    # Global efficiency (unweighted + duration-weighted)
    eff_unw = weighted_global_efficiency(G, dist_attr=None)
    eff_w = weighted_global_efficiency(G, dist_attr=d_attr) if weighted else eff_unw

    # Clustering (unweighted & weighted)
    clust_unw = nx.average_clustering(G) if n > 0 else 0.0
    clust_w = nx.average_clustering(G, weight=w_attr) if (n > 0 and m > 0) else 0.0

    # Louvain modularity (deterministic seed)
    if m > 0:
        comms = nx.community.louvain_communities(G, weight=w_attr, seed=2026)
        mod_q = nx.community.modularity(G, comms, weight=w_attr)
        n_comms = len(comms)
    else:
        mod_q = 0.0
        n_comms = n

    # Cross-jurisdiction edges & weight (among human-human edges)
    hh_edges = [(u, v, d) for u, v, d in G.edges(data=True) if d["edge_layer"] == "人—人"]
    cj_e = sum(1 for _, _, d in hh_edges if d["cross_jurisdiction"] == 1)
    cj_w = sum(d[w_attr] for _, _, d in hh_edges if d["cross_jurisdiction"] == 1)
    hh_total_w = sum(d[w_attr] for _, _, d in hh_edges)

    # Edge-layer composition
    layer_cnt = Counter(d["edge_layer"] for _, _, d in G.edges(data=True))

    return {
        "network": name,
        "weighted_mode": "持续年数加权" if weighted else "未加权项目频次",
        "nodes_N": n,
        "edges_E": m,
        "total_weight": total_w,
        "density": round(density, 4),
        "lcc_nodes": lcc_n,
        "lcc_pct": round(lcc_pct, 1),
        "components": len(comps),
        "isolates": isolates,
        "mean_degree": round(mean_deg, 2),
        "mean_strength": round(mean_str, 2),
        "mean_edge_weight": round(mean_ew, 2),
        "global_eff_unw": round(eff_unw, 4),
        "global_eff_w": round(eff_w, 4),
        "clustering_unw": round(clust_unw, 4),
        "clustering_w": round(clust_w, 4),
        "modularity_Q": round(mod_q, 4),
        "n_communities": n_comms,
        "hh_edges": len(hh_edges),
        "cj_edges": cj_e,
        "cj_edge_pct_of_hh": round(100.0 * cj_e / len(hh_edges), 1) if hh_edges else 0.0,
        "cj_weight_pct_of_hh": round(100.0 * cj_w / hh_total_w, 1) if hh_total_w else 0.0,
        "edges_HH": layer_cnt.get("人—人", 0),
        "edges_HN": layer_cnt.get("人—物", 0),
        "edges_NN": layer_cnt.get("物—物", 0),
    }


def shannon_diversity(counts):
    tot = sum(counts.values())
    if tot == 0:
        return 0.0
    return -sum((c / tot) * math.log(c / tot) for c in counts.values() if c > 0)


def build_project_subset_graph(proj_subset, node_meta):
    """Build weighted heterogeneous network restricted to a subset of projects (e.g., STEM vs Comprehensive, or 1-yr vs Multi-yr)."""
    G = nx.Graph()
    ew = defaultdict(int)
    ep = defaultdict(int)
    used_nodes = {}      # 按出现次序保存节点，使结果不随运行变化
    for p in proj_subset:
        w = p["duration_years"]
        h_nodes = list(dict.fromkeys([p["university"]] + [ea[0] for ea in p["external_actors"]]))
        n_nodes = list(dict.fromkeys(p["nonhuman_nodes"]))
        all_n = h_nodes + n_nodes
        used_nodes.update(dict.fromkeys(all_n))
        for i in range(len(all_n)):
            for j in range(i + 1, len(all_n)):
                u, v = sorted((all_n[i], all_n[j]))
                ew[(u, v)] += w
                ep[(u, v)] += 1
    for nd in used_nodes:
        G.add_node(nd, **node_meta[nd])
    for (u, v), wy in ew.items():
        lu = node_meta[u]["layer"].startswith("人类")
        lv = node_meta[v]["layer"].startswith("人类")
        elayer = "人—人" if (lu and lv) else ("物—物" if (not lu and not lv) else "人—物")
        def _jur2(r):
            return "内地" if r in ("广东", "内地/国家") else r
        is_cj = 1 if (lu and lv and _jur2(node_meta[u]["region"]) != _jur2(node_meta[v]["region"])) else 0
        G.add_edge(u, v, weight_years=wy, weight_projects=ep[(u, v)], dist_years=1.0 / wy, edge_layer=elayer, cross_jurisdiction=is_cj)
    return G


def main():
    assert len(PROJECTS) == 46, f"Expected 46 projects, got {len(PROJECTS)}"

    # 1. Textual analysis of all 46 raw official archives
    txt_rows = run_textual_analysis()

    # 2. Save Master Coded Dataset CSVs into data/coded_dataset/
    proj_csv_rows = []
    ext_csv_rows = []
    nh_csv_rows = []
    for p in PROJECTS:
        ext_names = "；".join(ea[0] for ea in p["external_actors"]) if p["external_actors"] else "无"
        nh_codes = ";".join(p["nonhuman_nodes"])
        nh_names = "、".join(NONHUMAN_DICT[c] for c in p["nonhuman_nodes"])
        proj_csv_rows.append({
            "id": p["id"], "region": p["region"], "uni_type": p["uni_type"],
            "university": p["university"], "years": p["years"], "duration_years": p["duration_years"],
            "title": p["title"], "T": p["T"], "H": p["H"], "C": p["C"], "X": p["X"], "R": p["R"], "V": p["V"],
            "knowledge_score": p["knowledge_score"], "relation_score": p["relation_score"], "total_score": p["total_score"],
            "external_actor_count": len(p["external_actors"]), "human_external_actors": ext_names,
            "nonhuman_count": len(p["nonhuman_nodes"]), "nonhuman_codes": nh_codes, "nonhuman_names": nh_names,
            "named_tech": p["named_tech"], "schools_n": p["schools_n"] if p["schools_n"] is not None else "",
            "participants_n": p["participants_n"] if p["participants_n"] is not None else "",
            "confirmed_tags": p["confirmed_tags"], "official_url": p["official_url"], "raw_file": p["raw_file"],
        })
        for actor, acat, role, rtype, cj, rec_flag in p["external_actors"]:
            ext_csv_rows.append({
                "id": p["id"], "region": p["region"], "uni_type": p["uni_type"],
                "university": p["university"], "project": p["title"],
                "actor": actor, "actor_category": acat, "role": role,
                "resource_type": rtype, "cross_jurisdiction": cj,
                "duration_years": p["duration_years"], "is_recurring_partner": rec_flag,
            })
        for code in p["nonhuman_nodes"]:
            nh_csv_rows.append({
                "id": p["id"], "region": p["region"], "uni_type": p["uni_type"],
                "university": p["university"], "project": p["title"],
                "nonhuman_code": code, "nonhuman_name": NONHUMAN_DICT[code],
                "named_tech": p["named_tech"], "has_interaction": p["H"],
                "duration_years": p["duration_years"],
            })

    write_csv(CODED_DIR / "01_gba_46_projects_coding.csv", list(proj_csv_rows[0].keys()), proj_csv_rows)
    write_csv(CODED_DIR / "02_human_external_actors.csv", list(ext_csv_rows[0].keys()), ext_csv_rows)
    write_csv(CODED_DIR / "03_nonhuman_actors_mapping.csv", list(nh_csv_rows[0].keys()), nh_csv_rows)

    # 3. Build Heterogeneous Network & Ablation Networks
    G_full, G_human, G_nonhuman, node_meta = build_networks()

    ablation_rows = [
        compute_graph_metrics(G_full, "完整人—物异质协同网络（加权）", weighted=True),
        compute_graph_metrics(G_human, "去除非人行动者：纯人类网络（加权）", weighted=True),
        compute_graph_metrics(G_nonhuman, "去除人类行动者：纯非人网络（加权）", weighted=True),
        compute_graph_metrics(G_full, "完整人—物异质协同网络（未加权对照）", weighted=False),
        compute_graph_metrics(G_human, "去除非人行动者：纯人类网络（未加权对照）", weighted=False),
        compute_graph_metrics(G_nonhuman, "去除人类行动者：纯非人网络（未加权对照）", weighted=False),
    ]
    write_csv(NET_DIR / "ablation_comparison.csv", list(ablation_rows[0].keys()), ablation_rows)

    # 4. Node-level Centrality, Structural Holes (Burt Constraint & Effective Size), k-core, Resilience Ratio
    bet_w = nx.betweenness_centrality(G_full, weight="dist_years", normalized=True)
    bet_unw = nx.betweenness_centrality(G_full, normalized=True)
    clo_w = nx.closeness_centrality(G_full, distance="dist_years")
    bet_h_w = nx.betweenness_centrality(G_human, weight="dist_years", normalized=True)
    bet_n_w = nx.betweenness_centrality(G_nonhuman, weight="dist_years", normalized=True)
    constraint_w = nx.constraint(G_full, weight="weight_years")
    eff_size_w = nx.effective_size(G_full, weight="weight_years")
    core_num = nx.core_number(G_full)
    comms_full = nx.community.louvain_communities(G_full, weight="weight_years", seed=2026)
    node_comm = {}
    for ci, cset in enumerate(comms_full, start=1):
        for nd in cset:
            node_comm[nd] = ci

    # Also compute per-node project count & duration-weighted participation
    node_proj_cnt = Counter()
    node_dur_sum = Counter()
    for p in PROJECTS:
        pset = set([p["university"]] + [ea[0] for ea in p["external_actors"]] + p["nonhuman_nodes"])
        for nd in pset:
            node_proj_cnt[nd] += 1
            node_dur_sum[nd] += p["duration_years"]

    node_rows = []
    for nd, d in G_full.nodes(data=True):
        deg = G_full.degree(nd)
        str_w = G_full.degree(nd, weight="weight_years")
        str_p = G_full.degree(nd, weight="weight_projects")
        avg_w = str_w / str_p if str_p > 0 else 0.0
        c_val = constraint_w.get(nd, float("nan"))
        es_val = eff_size_w.get(nd, float("nan"))
        node_rows.append({
            "node_id": nd,
            "label": d["label"],
            "layer": d["layer"],
            "sub_type": d["sub_type"],
            "region": d["region"],
            "uni_type": d["uni_type"],
            "n_projects": node_proj_cnt[nd],
            "total_duration_years": node_dur_sum[nd],
            "degree_unw": deg,
            "strength_w": str_w,
            "strength_proj": str_p,
            "resilience_ratio": round(avg_w, 2),
            "betweenness_full_w": round(bet_w[nd], 4),
            "betweenness_full_unw": round(bet_unw[nd], 4),
            "betweenness_human_w": round(bet_h_w.get(nd, 0.0), 4),
            "betweenness_nonhuman_w": round(bet_n_w.get(nd, 0.0), 4),
            "closeness_w": round(clo_w[nd], 4),
            "burt_constraint": round(c_val, 4) if not math.isnan(c_val) else "",
            "effective_size": round(es_val, 2) if not math.isnan(es_val) else "",
            "k_core": core_num[nd],
            "community": node_comm.get(nd, 0),
        })
    node_rows.sort(key=lambda r: (-r["betweenness_full_w"], -r["strength_w"], r["node_id"]))
    write_csv(NET_DIR / "nodes_full.csv", list(node_rows[0].keys()), node_rows)

    edge_rows = []
    for u, v, d in G_full.edges(data=True):
        edge_rows.append({
            "source": u, "target": v,
            "source_label": node_meta[u]["label"], "target_label": node_meta[v]["label"],
            "source_layer": node_meta[u]["layer"], "target_layer": node_meta[v]["layer"],
            "edge_layer": d["edge_layer"],
            "weight_years": d["weight_years"],
            "weight_projects": d["weight_projects"],
            "cross_jurisdiction": d["cross_jurisdiction"],
            "projects": d["projects"],
        })
    edge_rows.sort(key=lambda r: (-r["weight_years"], r["edge_layer"], r["source"]))
    write_csv(NET_DIR / "edges_full.csv", list(edge_rows[0].keys()), edge_rows)

    # 5. Targeted Removal & Duration Weighting Sensitivity Analysis
    def remove_nodes_copy(G, drop_fn):
        keep = [n for n, d in G.nodes(data=True) if not drop_fn(n, d)]
        return ordered_subgraph(G, keep)

    # Sub-networks by project duration (1-year vs multi-year)
    G_1yr = build_project_subset_graph([p for p in PROJECTS if p["duration_years"] == 1], node_meta)
    G_multi = build_project_subset_graph([p for p in PROJECTS if p["duration_years"] >= 2], node_meta)
    G_1yr_H = ordered_subgraph(G_1yr, [n for n, d in G_1yr.nodes(data=True) if d["layer"].startswith("人类")])
    G_multi_H = ordered_subgraph(G_multi, [n for n, d in G_multi.nodes(data=True) if d["layer"].startswith("人类")])

    # Targeted removals from G_full and G_human
    top3_nh = [r["node_id"] for r in sorted([x for x in node_rows if x["layer"] == "非人-技术载体"], key=lambda x: -x["betweenness_full_w"])[:3]]
    sens_specs = [
        ("基准：完整人—物异质加权网络", G_full),
        ("剥离全部非人行动者（仅留人类网络）", G_human),
        ("剥离全部人类行动者（仅留非人网络）", G_nonhuman),
        ("从全网移除前3位非人枢纽（" + "、".join(top3_nh) + "）", remove_nodes_copy(G_full, lambda n, d: n in top3_nh)),
        ("从纯人类网移除金融与公益资助机构", remove_nodes_copy(G_human, lambda n, d: d["sub_type"] == "金融与公益资助机构")),
        ("从纯人类网移除科普场馆与行业社团", remove_nodes_copy(G_human, lambda n, d: d["sub_type"] in ("科普场馆与公共文化机构", "行业与教育社团"))),
        ("从纯人类网移除高校间直连边（仅保留高校—校外边）", None),
        (f"子样本：仅单年度项目（w=1，n={sum(p['duration_years'] == 1 for p in PROJECTS)}）人—物网络", G_1yr),
        (f"子样本：仅跨年度项目（w>=2，n={sum(p['duration_years'] >= 2 for p in PROJECTS)}）人—物网络", G_multi),
        ("子样本：仅单年度项目（w=1）纯人类网络", G_1yr_H),
        ("子样本：仅跨年度项目（w>=2）纯人类网络", G_multi_H),
    ]
    sens_rows = []
    for label, Gx in sens_specs:
        if Gx is None:
            Gx = G_human.copy()
            to_drop = [(u, v) for u, v in Gx.edges() if Gx.nodes[u]["layer"] == "人类-样本高校" and Gx.nodes[v]["layer"] == "人类-样本高校"]
            Gx.remove_edges_from(to_drop)
        m = compute_graph_metrics(Gx, label, weighted=True)
        sens_rows.append(m)
    write_csv(NET_DIR / "targeted_removal_sensitivity.csv", list(sens_rows[0].keys()), sens_rows)

    # 6. STEM vs Comprehensive & 3-Region Comparisons
    def group_profile(group_name, sub_projs):
        n_p = len(sub_projs)
        G_sub = build_project_subset_graph(sub_projs, node_meta)
        G_sub_H = ordered_subgraph(G_sub, [n for n, d in G_sub.nodes(data=True) if d["layer"].startswith("人类")])
        nh_counts = Counter(c for p in sub_projs for c in p["nonhuman_nodes"])
        ext_cnts = [len(p["external_actors"]) for p in sub_projs]
        m_full = compute_graph_metrics(G_sub, group_name, weighted=True)
        m_h = compute_graph_metrics(G_sub_H, group_name + "_H", weighted=True)
        return {
            "group": group_name,
            "n_universities": len(set(p["university"] for p in sub_projs)),
            "n_projects": n_p,
            "T_pct": round(100.0 * sum(p["T"] for p in sub_projs) / n_p, 1),
            "H_pct": round(100.0 * sum(p["H"] for p in sub_projs) / n_p, 1),
            "C_pct": round(100.0 * sum(p["C"] for p in sub_projs) / n_p, 1),
            "X_pct": round(100.0 * sum(p["X"] for p in sub_projs) / n_p, 1),
            "R_pct": round(100.0 * sum(p["R"] for p in sub_projs) / n_p, 1),
            "V_pct": round(100.0 * sum(p["V"] for p in sub_projs) / n_p, 1),
            "mean_duration_years": round(float(np.mean([p["duration_years"] for p in sub_projs])), 2),
            "mean_external_actors": round(float(np.mean(ext_cnts)), 2),
            "mean_nonhuman_types": round(float(np.mean([len(p["nonhuman_nodes"]) for p in sub_projs])), 2),
            "nonhuman_categories_covered": len(nh_counts),
            "nonhuman_shannon_H": round(shannon_diversity(nh_counts), 3),
            "full_lcc_pct": m_full["lcc_pct"],
            "human_lcc_pct": m_h["lcc_pct"],
            "human_components": m_h["components"],
            "full_global_eff_w": m_full["global_eff_w"],
            "human_global_eff_w": m_h["global_eff_w"],
        }

    type_rows = [
        group_profile("理工科特色高校", [p for p in PROJECTS if p["uni_type"] == "理工科特色高校"]),
        group_profile("综合性高校", [p for p in PROJECTS if p["uni_type"] == "综合性高校"]),
        group_profile("全样本合计", PROJECTS),
    ]
    write_csv(NET_DIR / "subnetwork_stem_vs_comp.csv", list(type_rows[0].keys()), type_rows)

    reg_rows = [
        group_profile("广东", [p for p in PROJECTS if p["region"] == "广东"]),
        group_profile("香港", [p for p in PROJECTS if p["region"] == "香港"]),
        group_profile("澳门", [p for p in PROJECTS if p["region"] == "澳门"]),
    ]
    write_csv(NET_DIR / "subnetwork_3regions.csv", list(reg_rows[0].keys()), reg_rows)

    # 7. Non-human category breakdown (STEM vs Comprehensive & duration weight)
    nh_summary = []
    for code, name in NONHUMAN_DICT.items():
        sub = [p for p in PROJECTS if code in p["nonhuman_nodes"]]
        n_stem = sum(1 for p in sub if p["uni_type"] == "理工科特色高校")
        n_comp = sum(1 for p in sub if p["uni_type"] == "综合性高校")
        n_gd = sum(1 for p in sub if p["region"] == "广东")
        n_hk = sum(1 for p in sub if p["region"] == "香港")
        n_mo = sum(1 for p in sub if p["region"] == "澳门")
        w_sum = sum(p["duration_years"] for p in sub)
        h_rate = round(100.0 * sum(p["H"] for p in sub) / len(sub), 1) if sub else 0.0
        nd_info = next(r for r in node_rows if r["node_id"] == code)
        nh_summary.append({
            "code": code, "name": name,
            "n_projects": len(sub), "pct_projects": round(100.0 * len(sub) / len(PROJECTS), 1),
            "stem_n": n_stem, "comp_n": n_comp,
            "gd_n": n_gd, "hk_n": n_hk, "mo_n": n_mo,
            "total_duration_weight": w_sum, "mean_duration": round(w_sum / len(sub), 2) if sub else 0.0,
            "interaction_pct": h_rate,
            "full_strength_w": nd_info["strength_w"],
            "full_betweenness_w": nd_info["betweenness_full_w"],
            "nonhuman_betweenness_w": nd_info["betweenness_nonhuman_w"],
        })
    nh_summary.sort(key=lambda r: (-r["n_projects"], -r["total_duration_weight"]))
    write_csv(TAB_DIR / "Table_nonhuman_carriers.csv", list(nh_summary[0].keys()), nh_summary)

    # 8. University sample composition table (11 universities)
    uni_order = [
        "广东工业大学", "华南理工大学", "南方科技大学", "中山大学", "深圳大学",
        "香港科技大学", "香港理工大学", "香港大学", "香港中文大学",
        "澳门科技大学", "澳门大学",
    ]
    uni_rows = []
    for u in uni_order:
        sub = [p for p in PROJECTS if p["university"] == u]
        reg, utype = UNI_META[u]
        nh_set = set(c for p in sub for c in p["nonhuman_nodes"])
        ext_set = set(ea[0] for p in sub for ea in p["external_actors"])
        uni_rows.append({
            "region": reg, "uni_type": utype, "university": u,
            "n_projects": len(sub),
            "H_n": sum(p["H"] for p in sub),
            "C_n": sum(p["C"] for p in sub),
            "X_n": sum(p["X"] for p in sub),
            "R_n": sum(p["R"] for p in sub),
            "V_n": sum(p["V"] for p in sub),
            "total_duration_weight": sum(p["duration_years"] for p in sub),
            "n_ext_partners": len(ext_set),
            "n_nh_types": len(nh_set),
            "project_ids": "、".join(p["id"] for p in sub),
        })
    write_csv(TAB_DIR / "Table_university_sample.csv", list(uni_rows[0].keys()), uni_rows)

    # 9. Print comprehensive verification digest
    print("=== 1. SAMPLE OVERVIEW (N=46, 11 Universities) ===")
    for r in type_rows:
        print(f"  {r['group']:10s} | {r['n_universities']:2d}校 {r['n_projects']:2d}项 | H={r['H_pct']:5.1f}% C={r['C_pct']:5.1f}% X={r['X_pct']:4.1f}% R={r['R_pct']:5.1f}% V={r['V_pct']:4.1f}% | 均持续年数={r['mean_duration_years']:.2f} | 均校外伙伴={r['mean_external_actors']:.2f} | 非人载体H'={r['nonhuman_shannon_H']:.3f}")

    print("\n=== 2. THREE REGIONS ===")
    for r in reg_rows:
        print(f"  {r['group']:6s} | {r['n_universities']:2d}校 {r['n_projects']:2d}项 | H={r['H_pct']:5.1f}% C={r['C_pct']:5.1f}% X={r['X_pct']:4.1f}% R={r['R_pct']:5.1f}% V={r['V_pct']:4.1f}% | 均持续年数={r['mean_duration_years']:.2f} | 人网LCC={r['human_lcc_pct']:5.1f}%")

    print("\n=== 3. CORE NETWORK ABLATION COMPARISON (G_full vs G_-N vs G_-H; Weighted vs Unweighted) ===")
    for r in ablation_rows:
        print(f"  {r['network']:28s} | N={r['nodes_N']:2d} E={r['edges_E']:3d} W={r['total_weight']:4d} | Dens={r['density']:.4f} | LCC={r['lcc_nodes']:2d}({r['lcc_pct']:5.1f}%) | Comp={r['components']:2d} Iso={r['isolates']:2d} | EffW={r['global_eff_w']:.4f} EffU={r['global_eff_unw']:.4f} | Str={r['mean_strength']:5.2f} AvgEW={r['mean_edge_weight']:.2f} | Q={r['modularity_Q']:.4f}")

    print("\n=== 4. TARGETED REMOVAL & DURATION SENSITIVITY ===")
    for r in sens_rows:
        print(f"  {r['network']:34s} | N={r['nodes_N']:2d} E={r['edges_E']:3d} | LCC={r['lcc_nodes']:2d}({r['lcc_pct']:5.1f}%) | Comp={r['components']:2d} | EffW={r['global_eff_w']:.4f} | Q={r['modularity_Q']:.4f}")

    print("\n=== 5. TOP 12 NODES IN FULL WEIGHTED NETWORK (Betweenness & Strength) ===")
    for r in node_rows[:12]:
        print(f"  {r['label']:22s} [{r['layer']:8s}] | deg={r['degree_unw']:2d} strW={r['strength_w']:3d} avgW={r['resilience_ratio']:4.2f} | betFull={r['betweenness_full_w']:.4f} betH={r['betweenness_human_w']:.4f} | BurtC={str(r['burt_constraint']):6s} EffSz={str(r['effective_size']):5s}")

    print("\n=== 6. TOP 10 HUMAN NODES IN HUMAN-ONLY NETWORK (G_-N) ===")
    human_only_sorted = sorted([r for r in node_rows if r["layer"].startswith("人类")], key=lambda x: (-x["betweenness_human_w"], -x["strength_w"]))
    for r in human_only_sorted[:10]:
        print(f"  {r['label']:22s} [{r['sub_type']:10s}] | betH={r['betweenness_human_w']:.4f} | degFull={r['degree_unw']:2d} strW={r['strength_w']:3d} avgW={r['resilience_ratio']:4.2f}")

    print("\n=== 7. NON-HUMAN CARRIERS (STEM vs COMPREHENSIVE) ===")
    for r in nh_summary:
        print(f"  {r['code']} {r['name']:14s} | N={r['n_projects']:2d} ({r['pct_projects']:4.1f}%) | 理工={r['stem_n']:2d} 综合={r['comp_n']:2d} | 粤{r['gd_n']}/港{r['hk_n']}/澳{r['mo_n']} | 权重={r['total_duration_weight']:2d} 均年={r['mean_duration']:.2f} | betFull={r['full_betweenness_w']:.4f}")

    # Save master JSON summary for downstream R & manuscript scripts
    summary = {
        "n_projects": len(PROJECTS),
        "n_universities": len(UNI_META),
        "ablation": ablation_rows,
        "sensitivity": sens_rows,
        "type_comparison": type_rows,
        "region_comparison": reg_rows,
        "top_nodes_full": node_rows[:15],
        "top_human_nodes": human_only_sorted[:12],
        "nonhuman_summary": nh_summary,
        "textual_summary": {
            "total_files": len(txt_rows),
            "total_chars": sum(r["char_count"] for r in txt_rows),
            "cn_files": sum(1 for r in txt_rows if r["language"] == "中文为主"),
            "en_files": sum(1 for r in txt_rows if r["language"] == "英文为主"),
        },
    }
    (NET_DIR / "network_metrics_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nALL DATA & NETWORK OUTPUTS SAVED TO data/ SUCCESSFULLY!")


if __name__ == "__main__":
    main()
